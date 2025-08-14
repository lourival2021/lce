from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Paciente
from core.forms import EnderecoForm
from django.contrib.auth.models import User, Group
from django.core.mail import send_mail
from .forms import PacienteForm
import re
import secrets
import string
import logging
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from usuarios.models import Subscription,Perfil


# Configurar logging para depuração
logger = logging.getLogger(__name__)

# Função is_admin 
def is_admin(user):
    if user.groups.filter(name='Pacientes').exists():
        return False  # Pacientes serão redirecionados
    return user.groups.filter(name='Administradores').exists()

################################################################################
# Função geradora de senha temporaria

def generate_temp_password(length=12):
    """Gera uma senha temporária segura com o comprimento especificado."""
    characters = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(characters) for _ in range(length))


@login_required
def paciente_create(request):
    # Passar user=request.user e is_new=True para PacienteForm
    paciente_form = PacienteForm(user=request.user, is_new=True, data=request.POST or None)
    endereco_form = EnderecoForm(data=request.POST or None)

    if request.method == 'POST':
        if paciente_form.is_valid() and endereco_form.is_valid():
            try:
                perfil = getattr(request, 'tenant_perfil', None)
                if not perfil:
                    perfil = Perfil.objects.get(usuario=request.user)
                    logger.warning(f"tenant_perfil não definido para usuário {request.user.id}. Usando Perfil.objects.get.")

                paciente = paciente_form.save(commit=False)
                paciente.perfil = perfil

                endereco_data = endereco_form.cleaned_data
                if any(endereco_data.get(key) for key in ['rua', 'numero', 'cidade', 'estado', 'cep']):
                    endereco = endereco_form.save(commit=False)
                    endereco.usuario = request.user
                    endereco.save()
                    paciente.endereco = endereco
                else:
                    paciente.endereco = None

                paciente.save()
    
                messages.success(request, 'Paciente criado com sucesso!')
                logger.info(f"Paciente {paciente.nome} (ID: {paciente.id}) criado para perfil {perfil.nome} (ID: {perfil.usuario.id}) pelo usuário {request.user.id}.")
                return redirect('paciente_list')

            except Perfil.DoesNotExist:
                logger.error(f"Perfil não encontrado para usuário {request.user.id}")
                messages.error(request, 'Usuário não está associado a um perfil.')
                return render(request, 'pacientes/paciente_form.html', {
                    'paciente_form': paciente_form,
                    'endereco_form': endereco_form
                })
            except Exception as e:
                logger.error(f"Erro ao salvar paciente para usuário {request.user.id}: {e}")
                messages.error(request, f'Erro ao salvar paciente: {e}')

        else:
            messages.error(request, 'Por favor, corrija os erros no formulário.')
            logger.debug(f"Erros do paciente_form: {paciente_form.errors}")
            logger.debug(f"Erros do endereco_form: {endereco_form.errors}")

    return render(request, 'pacientes/paciente_form.html', {
        'paciente_form': paciente_form,
        'endereco_form': endereco_form
    })



def is_admin(user):
    return user.is_authenticated and (user.is_superuser or user.groups.filter(name='Administradores').exists())

@login_required
@user_passes_test(is_admin, login_url='/edit-perfil-comum/')
def paciente_edit(request, paciente_id):
    if not is_admin(request.user):
        messages.error(request, 'Acesso negado: apenas administradores podem editar pacientes. Complete seu perfil para continuar.')
        return redirect('edit_perfil_comum')

    paciente = get_object_or_404(Paciente, id=paciente_id)
    if not paciente.perfil:
        logger.error(f"Paciente ID: {paciente_id} não tem perfil associado")
        messages.error(request, 'Este paciente não está associado a um perfil.')
        return redirect('paciente_list')

    # Verifica se o paciente pertence ao usuário logado
    if paciente.perfil.usuario != request.user:
        logger.warning(f"Usuário {request.user.id} ({request.user.email}) tentou editar paciente ID: {paciente_id} "
                      f"associado ao usuário {paciente.perfil.usuario.id} ({paciente.perfil.usuario.email})")
        messages.error(request, 'Você não tem permissão para editar pacientes de outros usuários.')
        return redirect('paciente_list')

    endereco = paciente.endereco if paciente.endereco else None
    paciente_form = PacienteForm(user=request.user, instance=paciente, is_new=False, data=request.POST or None)
    endereco_form = EnderecoForm(data=request.POST or None, instance=endereco)

    if request.method == 'POST':
        if paciente_form.is_valid() and endereco_form.is_valid():
            try:
                with transaction.atomic():
                    paciente = paciente_form.save(commit=False)
                    # Garante que o perfil seja o do usuário logado
                    paciente.perfil = request.user.perfil
                    # O e-mail é salvo diretamente no campo email do Paciente
                    paciente.email = paciente_form.cleaned_data['email']
                    paciente.save()

                    endereco_data = endereco_form.cleaned_data
                    if any(endereco_data.get(key) for key in endereco_data):
                        endereco = endereco_form.save(commit=False)
                        endereco.save()
                        paciente.endereco = endereco
                    else:
                        if paciente.endereco:
                            paciente.endereco.delete()
                            paciente.endereco = None
                    paciente.save()

                    logger.info(f"Paciente ID: {paciente.id} ({paciente.nome}) atualizado com sucesso pelo usuário {request.user.id}")
                    messages.success(request, 'Paciente atualizado com sucesso!')
                    return redirect('paciente_list')
            except Exception as e:
                logger.error(f"Erro ao atualizar paciente ID: {paciente_id} pelo usuário {request.user.id}: {str(e)}")
                messages.error(request, f'Erro ao atualizar paciente: {str(e)}')
        else:
            logger.warning(f"Formulário inválido ao atualizar paciente ID: {paciente_id}. "
                          f"Erros: {paciente_form.errors}, {endereco_form.errors}")
            messages.error(request, 'Por favor, corrija os erros no formulário.')
    
    logger.debug(f"Renderizando formulário para paciente ID: {paciente_id}")
    request.session['current_paciente_id'] = str(paciente_id)
    return render(request, 'pacientes/paciente_form.html', {
        'paciente_form': paciente_form,
        'endereco_form': endereco_form,
        'paciente': paciente,
        'current_paciente': paciente,
    })


def is_admin(user):
    return user.is_authenticated and (user.is_superuser or user.groups.filter(name='Administradores').exists())

@login_required
@user_passes_test(is_admin, login_url='/edit-perfil-comum/')
def paciente_inativar(request, paciente_id):
    if not is_admin(request.user):
        messages.error(request, 'Acesso negado: apenas administradores podem inativar pacientes. Complete seu perfil para continuar.')
    
    paciente = get_object_or_404(Paciente, id=paciente_id)
    if not paciente.perfil:
        logger.error(f"Paciente ID: {paciente_id} não tem perfil associado")
        messages.error(request, 'Este paciente não está associado a um perfil.')
        return redirect('paciente_list')
    
    user = paciente.perfil.usuario
    perfil = paciente.perfil

    # Verifica se o paciente pertence ao usuário logado
    if user != request.user:
        logger.warning(f"Usuário {request.user.id} ({request.user.email}) tentou inativar paciente ID: {paciente_id} "
                      f"associado ao usuário {user.id} ({user.email})")
        messages.error(request, 'Você não tem permissão para inativar pacientes de outros usuários.')
        return redirect('paciente_list')

    if request.method == 'POST':
        try:
            with transaction.atomic():
                # Loga informações do paciente antes da inativação
                logger.debug(f"Tentando inativar paciente ID: {paciente_id} ({paciente.nome}), "
                             f"perfil PK: {perfil.pk}, usuário ID: {user.id} ({user.email})")

                # Inativa o paciente
                paciente.ativo = False
                paciente.save()
                logger.info(f"Paciente ID: {paciente_id} ({paciente.nome}) inativado com sucesso pelo usuário {request.user.id}")
                messages.success(request, 'Paciente inativado com sucesso!')
        except Exception as e:
            logger.error(f"Erro ao inativar paciente ID: {paciente_id} pelo usuário {request.user.id}: {str(e)}")
            messages.error(request, f'Erro ao inativar paciente: {str(e)}')
    else:
        logger.warning(f"Método não permitido para inativação do paciente ID: {paciente_id} pelo usuário {request.user.id}")
        messages.error(request, 'Método não permitido. Use POST para inativar.')
    
    return redirect('paciente_list')


@login_required
def paciente_list(request):
    try:
        if not request.user.is_superuser:
            if request.user.groups.filter(name='Pacientes').exists():
                paciente = Paciente.objects.get(perfil__usuario=request.user)
                perfil = paciente.perfil
                admin = perfil.usuario
                admin_subscription = Subscription.objects.filter(user=admin, status='active').first()
                if not admin_subscription:
                    logger.warning(f"Usuário {request.user.id} (Paciente) bloqueado: plano do administrador {admin.id} inativo.")
                    messages.error(request, 'Acesso bloqueado: o plano do administrador da clínica está inativo.')
                    return render(request, 'pacientes/paciente_list.html', {
                        'pacientes': [],
                        'perfil': perfil,
                    })
                logger.info(f"Usuário {request.user.id} (Paciente) associado ao perfil {perfil.nome} (ID: {perfil.usuario.id}).")
                pacientes = Paciente.objects.filter(perfil=perfil).select_related('perfil__usuario', 'endereco')
            else:
                perfil = Perfil.objects.get(usuario=request.user)
                admin_subscription = Subscription.objects.filter(user=request.user, status='active').first()
                if not admin_subscription:
                    logger.warning(f"Usuário {request.user.id} (Administrador) bloqueado: plano inativo.")
                    messages.error(request, 'Acesso bloqueado: seu plano está inativo.')
                    return render(request, 'pacientes/paciente_list.html', {
                        'pacientes': [],
                        'perfil': perfil,
                    })
                logger.info(f"Usuário {request.user.id} (Administrador) associado ao perfil {perfil.nome} (ID: {perfil.usuario.id}).")
                pacientes = Paciente.objects.filter(perfil=perfil).select_related('perfil__usuario', 'endereco')
            logger.info(f"Listando {pacientes.count()} pacientes para perfil {perfil.nome} (ID: {perfil.usuario.id}) do usuário {request.user.id}.")
        else:
            pacientes = Paciente.objects.all().select_related('perfil__usuario', 'endereco')
            perfil = None
            logger.info(f"Superusuário {request.user.id} listando todos os pacientes.")
    except Perfil.DoesNotExist:
        if not request.user.is_superuser:
            logger.error(f"Usuário {request.user.id} (Administrador) não está associado a um perfil.")
            messages.error(request, 'Usuário não está associado a um perfil. Por favor, configure seu perfil.')
            return render(request, 'pacientes/paciente_list.html', {
                'pacientes': [],
                'perfil': None,
            })
    except Paciente.DoesNotExist:
        logger.error(f"Usuário {request.user.id} no grupo 'Pacientes' mas sem perfil de Paciente.")
        messages.error(request, 'Perfil de paciente não encontrado.')
        return render(request, 'pacientes/paciente_list.html', {
            'pacientes': [],
            'perfil': None,
        })

    return render(request, 'pacientes/paciente_list.html', {
        'pacientes': pacientes,
        'perfil': perfil,
    })