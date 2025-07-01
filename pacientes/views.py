from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Paciente
from usuarios.models import Empresa
from core.forms import EnderecoForm
from django.contrib.auth.models import User, Group
from django.core.mail import send_mail
from .forms import PacienteForm
import re
import secrets
import string
from django.contrib import messages
import re
import logging
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction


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
    paciente_form = PacienteForm(user=request.user, data=request.POST or None)
    endereco_form = EnderecoForm(request.POST or None)

    if request.method == 'POST':
        print("POST recebido")
        print("Paciente válido:", paciente_form.is_valid())
        print("Erros do paciente:", paciente_form.errors)
        print("Endereço válido:", endereco_form.is_valid())
        print("Erros do endereço:", endereco_form.errors)

        if paciente_form.is_valid() and endereco_form.is_valid():
            try:
                # Obtém a empresa do administrador logado
                try:
                    empresa = Empresa.objects.get(usuario=request.user)
                except Empresa.DoesNotExist:
                    messages.error(request, 'Usuário não está associado a uma empresa.')
                    return render(request, 'pacientes/paciente_form.html', {
                        'paciente_form': paciente_form,
                        'endereco_form': endereco_form
                    })

                # Cria o paciente
                paciente = paciente_form.save(commit=False)

                # Cria um novo usuário para o paciente
                username = re.sub(r'[.-]', '', paciente_form.cleaned_data['cpf'])
                temp_password = generate_temp_password()
                try:
                    email = paciente_form.cleaned_data['email']
                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        password=temp_password,
                    )
                    paciente_group, _ = Group.objects.get_or_create(name='Pacientes')
                    user.groups.add(paciente_group)
                    paciente.usuario = user
                except Exception as e:
                    messages.error(request, f'Erro ao criar usuário para o paciente: {e}')
                    return render(request, 'pacientes/paciente_form.html', {
                        'paciente_form': paciente_form,
                        'endereco_form': endereco_form
                    })

                # Vincula o paciente à empresa do administrador
                paciente.empresa = empresa

                # Verifica se o endereço foi preenchido
                endereco_data = endereco_form.cleaned_data
                if any(endereco_data.values()):
                    endereco = endereco_form.save(commit=False)
                    endereco.usuario = user  # Vincula o endereço ao usuário do paciente
                    endereco.save()
                    paciente.endereco = endereco

                # Salva o paciente
                paciente.save()

                # Envia e-mail com a senha temporária
                try:
                    send_mail(
                        subject='Bem-vindo ao Sistema - Sua Senha Temporária',
                        message=(
                            f'Olá, {paciente.nome}!\n\n'
                            f'Sua conta foi criada com sucesso na clínica {empresa.nome}.\n'
                            f'CPF: {paciente.cpf}\n'
                            f'Senha temporária: {temp_password}\n'
                            f'Por favor, altere sua senha ao fazer login.'
                        ),
                        from_email='seu-email@dominio.com',
                        recipient_list=[email],
                        fail_silently=False,
                    )
                except Exception as e:
                    print(f"Erro ao enviar e-mail: {e}")  # Substitua por logging em produção
                    messages.warning(request, 'Paciente criado, mas houve um erro ao enviar o e-mail com a senha.')

                messages.success(request, 'Paciente criado com sucesso!')
                return redirect('paciente_list')

            except Exception as e:
                print(f"Erro ao salvar paciente: {e}")
                messages.error(request, f'Erro ao salvar paciente: {e}')

    return render(request, 'pacientes/paciente_form.html', {
        'paciente_form': paciente_form,
        'endereco_form': endereco_form
    })


@login_required
@user_passes_test(is_admin, login_url='/pacientes/portal_paciente/')
def paciente_edit(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    endereco = paciente.endereco if paciente.endereco else None
    user = paciente.usuario  # Obtém o usuário associado

    paciente_form = PacienteForm(user=request.user, instance=paciente, data=request.POST or None)
    endereco_form = EnderecoForm(request.POST or None, instance=endereco)
    print(f"CPF original: {paciente.cpf}")  # Depuração
    print(f"Email original: {user.email if user else 'Nenhum'}")  # Depuração

    if request.method == 'POST':
        print("Dados POST:", request.POST)  # Depuração
        print("Paciente válido:", paciente_form.is_valid())  # Depuração
        print("Erros do paciente:", paciente_form.errors)  # Depuração
        print("Endereço válido:", endereco_form.is_valid())  # Depuração
        print("Erros do endereço:", endereco_form.errors)  # Depuração

        if paciente_form.is_valid() and endereco_form.is_valid():
            try:
                with transaction.atomic():
                    # Obtém o CPF e email originais
                    cpf_original = paciente.cpf
                    email_submetido = paciente_form.cleaned_data['email']
                    print(f"CPF submetido: {paciente_form.cleaned_data['cpf']}")  # Depuração
                    print(f"Email submetido: {email_submetido}")  # Depuração

                    # Se o email não mudou, prossegue normalmente
                    if user and user.email == email_submetido:
                        print("Email não mudou, prosseguindo")
                    else:
                        # Verifica se o novo email já existe em outro User, excluindo o atual
                        if user and User.objects.filter(email=email_submetido).exclude(id=user.id).exists():
                            messages.error(request, 'Este e-mail já está em uso por outro usuário. Por favor, use um e-mail diferente.')
                            return render(request, 'pacientes/paciente_form.html', {
                                'paciente_form': paciente_form,
                                'endereco_form': endereco_form,
                                'paciente': paciente
                            })

                    # Atualiza o paciente
                    paciente = paciente_form.save(commit=False)
                    if user:
                        user.email = email_submetido  # Atualiza o email no User
                        user.save()
                    paciente.save()

                    # Processa o endereço
                    endereco_data = endereco_form.cleaned_data
                    if any(endereco_data.values()):
                        endereco = endereco_form.save(commit=False)
                        endereco.usuario = paciente.usuario
                        endereco.save()
                        paciente.endereco = endereco
                    else:
                        if paciente.endereco:
                            paciente.endereco.delete()
                            paciente.endereco = None

                    print("Paciente salvo com sucesso")
                    messages.success(request, 'Paciente atualizado com sucesso!')
            except Exception as e:
                print(f"Erro: {str(e)}")
                messages.error(request, f'Erro ao atualizar paciente: {str(e)}')
            return redirect('paciente_list')
    else:
        print("Renderizando formulário")
        return render(request, 'pacientes/paciente_form.html', {
            'paciente_form': paciente_form,
            'endereco_form': endereco_form,
            'paciente': paciente
        })

    return render(request, 'pacientes/paciente_form.html', {
        'paciente_form': paciente_form,
        'endereco_form': endereco_form,
        'paciente': paciente
    })


@login_required
@user_passes_test(is_admin, login_url='/pacientes/portal_paciente/')
def paciente_delete(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)

    if request.method == 'POST':
        try:
            with transaction.atomic():
                # Obtém o usuário associado ao paciente
                user = paciente.usuario
                if user:
                    user.delete()  # Deleta o usuário (e o e-mail)
                else:
                    messages.warning(request, f"Nenhum usuário associado encontrado para o paciente {paciente.nome}")

                # Deleta o paciente
                paciente.delete()
                messages.success(request, 'Paciente excluído com sucesso!')
        except Exception as e:
            messages.error(request, f'Erro ao excluir paciente: {str(e)}')
    else:
        # Para requisições GET (caso o script não use POST), redireciona ou retorna erro
        messages.error(request, 'Método não permitido. Use POST para excluir.')
        return redirect('paciente_list')

    return redirect('paciente_list')


@login_required
def paciente_list(request):
    if request.user.groups.filter(name='Pacientes').exists():
        return redirect('paciente_list')  # Redireciona pacientes para /pacientes/portal_paciente/

    try:
        if not request.user.is_superuser:
            empresa = Empresa.objects.get(usuario=request.user)
            pacientes = Paciente.objects.filter(empresa=empresa).select_related('usuario', 'endereco', 'convenio')
        else:
            # Superusuário vê todos os pacientes
            pacientes = Paciente.objects.all().select_related('usuario', 'endereco', 'convenio')
            empresa = None  # Não associado a uma empresa específica
    except Empresa.DoesNotExist:
        if not request.user.is_superuser:
            messages.error(request, 'Usuário não está associado a uma empresa. Por favor, configure sua empresa.')
            return render(request, 'pacientes/paciente_list.html', {
                'pacientes': [],
                'empresa': None,
            })
        else:
            # Superusuário não precisa de empresa
            pacientes = Paciente.objects.all().select_related('usuario', 'endereco', 'convenio')
            empresa = None

    return render(request, 'pacientes/paciente_list.html', {
        'pacientes': pacientes,
        'empresa': empresa,
    })