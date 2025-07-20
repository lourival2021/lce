from django.contrib import messages
from .models import ECG,ECGAutomatico
from pacientes.models import Paciente
from usuarios.models import Empresa
from .forms import ECGForm,LaudoForm
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required, user_passes_test
import logging

logger = logging.getLogger(__name__)


@login_required
def ecg_form(request):
    laudos_padrao = ECGAutomatico.objects.all()
    
    if request.method == "POST":
        form = ECGForm(user=request.user, data=request.POST or None, files=request.FILES or None)
        if form.is_valid():
            logger.debug("Formulário válido para novo ECG")
            ecg = form.save(commit=False)
            ecg.usuario = request.user
            # Verificar e salvar o arquivo
            if 'tracado_ecg' in request.FILES:
                ecg.tracado_ecg = request.FILES['tracado_ecg']
            ecg.save()  # Salva o objeto, incluindo o arquivo
            logger.debug(f"ECG salvo com laudo: '{ecg.laudo}' e tracado_ecg: '{ecg.tracado_ecg}'")
            messages.success(request, 'ECG criado com sucesso!')
            return redirect('ecg_detail',id=ecg.id)
        else:
            logger.debug(f"Formulário inválido: {form.errors}")
    else:
        form = ECGForm(user=request.user)
        logger.debug("Formulário inicializado para novo ECG")

    return render(request, 'exames/exame_form.html', {
        'form': form,
        'laudos_padrao': laudos_padrao
    })


import csv
from django.shortcuts import get_object_or_404, render
from django.http import HttpResponseRedirect
from django.urls import reverse

def ecg_detail(request, id):
    ecg = get_object_or_404(ECG, pk=id)
    exames = ECG.objects.filter(usuario=request.user, paciente=id)

    if request.method == 'POST' or (not ecg.fc or not ecg.pr or not ecg.qrs or not ecg.qt or not ecg.qtc or not hasattr(ecg, 'eixo_cardiaco')):
        ecg.calcular()
        ecg.save()

    ecg_data = {}
    ref_ranges = ecg.get_reference_ranges()

    if ecg.paciente and ecg.paciente.data_nascimento:
        ecg_data['idade_anos'] = ref_ranges['idade_anos']
        ecg_data['fc_ref'] = f"{ref_ranges['fc_ref'][0]}-{ref_ranges['fc_ref'][1]} bpm"
        ecg_data['pr_ref'] = f"{ref_ranges['pr_ref'][0]}-{ref_ranges['pr_ref'][1]} ms"
        ecg_data['qrs_ref'] = f"{ref_ranges['qrs_ref'][0]}-{ref_ranges['qrs_ref'][1]} ms"
        ecg_data['qtc_ref'] = f"{ref_ranges['qtc_ref'][0]}-{ref_ranges['qtc_ref'][1]} ms"
        ecg_data['fc_status'] = ecg.get_status(ecg.fc, ref_ranges['fc_ref'])
        ecg_data['pr_status'] = ecg.get_status(ecg.pr, ref_ranges['pr_ref'])
        ecg_data['qrs_status'] = ecg.get_status(ecg.qrs, ref_ranges['qrs_ref'])
        ecg_data['qtc_status'] = ecg.get_status(ecg.qtc, ref_ranges['qtc_ref'])
        ecg_data['fc'] = f"{ecg.fc:.0f} bpm" if ecg.fc else 'Não calculado'
        ecg_data['pr'] = f"{ecg.pr:.0f} ms" if ecg.pr else 'Não calculado'
        ecg_data['qrs'] = f"{ecg.qrs:.0f} ms" if ecg.qrs else 'Não calculado'
        ecg_data['qt'] = f"{ecg.qt:.0f} ms" if ecg.qt else 'Não calculado'
        ecg_data['qtc'] = f"{ecg.qtc:.0f} ms" if ecg.qtc else 'Não calculado'
        ecg_data['eixo_cardiaco'] = getattr(ecg, 'eixo_cardiaco', 'Não determinado')
        ecg_data['eixo_cardiaco_angulo'] = ecg.eixo_cardiaco_angulo if ecg.eixo_cardiaco_angulo is not None else None  # Passa o valor numérico puro

    # Processar traçado ECG 
    ecg_trace_data = []

    if request.method == 'POST':
        form = ECGForm(user=request.user, instance=ecg, data=request.POST or None)
        if form.is_valid():
            ecg = form.save(commit=False)
            ecg.calcular()
            ecg.save()
            return HttpResponseRedirect(reverse('exame_list', args=[id]))
    else:
        form = ECGForm(instance=ecg, user=request.user)

    return render(request, 'exames/detail.html', {
        'ecg': ecg,
        'ecg_data': ecg_data,
        'form': form,
        'exames': exames,
        'ecg_trace_data': ecg_trace_data
    })


@login_required
def ecg_delete(request, exame_id):
    exame = get_object_or_404(ECG, id=exame_id)
    if request.method == 'POST':
        print(f"Tentando excluir exame: {exame.id}")  # Log para debug
        try:
            exame.delete()
            messages.success(request, 'Exame excluído com sucesso!')
            return redirect('ecg_list')
        except Exception as e:
            print(f"Erro ao excluir: {e}")  # Log do erro
            messages.error(request, f'Erro ao excluir exame: {e}')
            return redirect('ecg_list')


@login_required
def ecg_edit(request, id):
    ecg = get_object_or_404(ECG, pk=id)
    laudos_padrao = ECGAutomatico.objects.all()

    logger.debug(f"Editando ECG ID: {id}, Laudo atual: '{ecg.laudo}'")

    if request.method == 'POST':
        form = ECGForm(user=request.user, instance=ecg, data=request.POST, files=request.FILES)
        logger.debug(f"Valor inicial de eixo_cardiaco_angulo: {form.initial.get('eixo_cardiaco_angulo')}")
        logger.debug(f"Valor no objeto ECG: {ecg.eixo_cardiaco_angulo}")
        if form.is_valid():
            logger.debug("Formulário válido para edição")
            ecg = form.save(commit=False)
            ecg.usuario = request.user

            # Verificar se o campo 'tracado_ecg' deve ser limpo
            if form.cleaned_data['tracado_ecg'] is False:  # Usuário marcou "Clear"
                if ecg.tracado_ecg:  # Se há um arquivo existente
                    ecg.tracado_ecg.delete()  # Remove o arquivo existente
                    ecg.tracado_ecg = None  # Define o campo como None
            elif 'tracado_ecg' in request.FILES:  # Novo arquivo enviado
                ecg.tracado_ecg = request.FILES['tracado_ecg']

            ecg.save()  # Salva o objeto, incluindo possíveis alterações no arquivo
            logger.debug(f"ECG salvo com laudo: '{ecg.laudo}' e tracado_ecg: '{ecg.tracado_ecg}'")
            messages.success(request, 'ECG atualizado com sucesso!')
            return redirect('ecg_detail', id=ecg.id)
        else:
            logger.debug(f"Formulário inválido: {form.errors}")
    else:
        form = ECGForm(instance=ecg, user=request.user)
        logger.debug(f"Formulário inicializado com laudo: '{form.initial.get('laudo', '')}'")

    return render(request, 'exames/exame_form.html', {'form': form, 'laudos_padrao': laudos_padrao})


@login_required
def ecg_impresso(request, id):
    # Buscar o exame específico pelo pk
    exame = get_object_or_404(ECG, pk=id)
    empresa = get_object_or_404(Empresa, usuario=request.user)
    
    # Executar o cálculo dinâmico
    exame.calcular()
    exame.save()  # Salva os valores calculados no banco de dados

    # Obter intervalos de referência
    ref_ranges = exame.get_reference_ranges()

    # Preparar o contexto com os dados do modelo
    context = {
        'exame': exame,
        'empresa': empresa,
        'paciente': exame.paciente,
        'medico': exame.medico,
        'cpf': exame.medico.cpf,
        'crm': exame.medico.crm,
        'convenio': exame.paciente.convenio,
        'email': empresa.email,
        'ecg_data': {
            'fc': f"{exame.fc:.0f} bpm" if exame.fc else 'Não calculado',
            'fc_ref': f"{ref_ranges['fc_ref'][0]}-{ref_ranges['fc_ref'][1]} bpm",
            'fc_status': exame.get_status(exame.fc, ref_ranges['fc_ref']),
            'pr': f"{exame.pr:.0f} ms" if exame.pr else 'Não calculado',
            'pr_ref': f"{ref_ranges['pr_ref'][0]}-{ref_ranges['pr_ref'][1]} ms",
            'pr_status': exame.get_status(exame.pr, ref_ranges['pr_ref']),
            'qrs': f"{exame.qrs:.0f} ms" if exame.qrs else 'Não calculado',
            'qrs_ref': f"{ref_ranges['qrs_ref'][0]}-{ref_ranges['qrs_ref'][1]} ms",
            'qrs_status': exame.get_status(exame.qrs, ref_ranges['qrs_ref']),
            'qt': f"{exame.qt:.0f} ms" if exame.qt else 'Não calculado',
            'qt_ref': '—',
            'qt_status': 'nao-calculado',
            'qtc': f"{exame.qtc:.0f} ms" if exame.qtc else 'Não calculado',
            'qtc_ref': f"{ref_ranges['qtc_ref'][0]}-{ref_ranges['qtc_ref'][1]} ms",
            'qtc_status': exame.get_status(exame.qtc, ref_ranges['qtc_ref']),
            'qtc_method': exame.qtc_method,
            'eixo_cardiaco_angulo': exame.eixo_cardiaco_angulo
        },
      
    }

    return render(request, 'exames/exame_impresso.html', context)


def is_admin(user):
    if user.groups.filter(name='Pacientes').exists():
        return False  # Pacientes serão redirecionados
    return user.groups.filter(name='Administradores').exists()

@login_required
@user_passes_test(is_admin, login_url='/portal/laudos/')
def ecg_list(request):
    if request.user.groups.filter(name='Pacientes').exists():
        return redirect('portal_paciente')  # Redireciona pacientes para /pacientes/portal_paciente/

    exames = ECG.objects.none()  # Inicializa como queryset vazio
    try:
        if not request.user.is_superuser:
            empresa = Empresa.objects.get(usuario=request.user)
            exames = ECG.objects.filter(usuario=request.user).select_related('paciente', 'medico')
            pacientes = Paciente.objects.filter(empresa=empresa).select_related('usuario', 'endereco', 'convenio')
        else:
            # Superusuário vê todos os exames e pacientes
            exames = ECG.objects.all().select_related('paciente', 'medico')
            pacientes = Paciente.objects.all().select_related('usuario', 'endereco', 'convenio')
            empresa = None  # Não associado a uma empresa específica
    except Empresa.DoesNotExist:
        if not request.user.is_superuser:
            messages.error(request, 'Usuário não está associado a uma empresa. Por favor, configure sua empresa.')
            exames = ECG.objects.none()
            pacientes = []
            empresa = None
        else:
            # Superusuário não precisa de empresa
            exames = ECG.objects.all().select_related('paciente', 'medico')
            pacientes = Paciente.objects.all().select_related('usuario', 'endereco', 'convenio')
            empresa = None

    return render(request, 'exames/exame_list.html', {
        'pacientes': pacientes,
        'empresa': empresa,
        'exames': exames,
    })

############################################################################

@login_required
def ecgautomatico_list(request):
    laudos = ECGAutomatico.objects.filter(usuario=request.user)
    return render(request, 'exames/laudo_list.html', {'laudos': laudos})

@login_required
def ecgautomatico_form(request):
    laudos = ECGAutomatico.objects.all()
    if request.method == 'POST':
        form = LaudoForm(request.POST)
        if form.is_valid():
            laudo = form.save(commit=False)
            laudo.usuario = request.user
            
            laudo.save()
            return redirect('ecgautomatico_list')
    else:
        form = LaudoForm()
    return render(request, 'exames/laudo_form.html', {'form': form,'laudos': laudos})

@login_required
def ecgautomatico_edit(request, id):
    # Busca o laudo específico com base no pk
    laudo = get_object_or_404(ECGAutomatico, pk=id)

    if request.method == 'POST':
        form = LaudoForm(request.POST, instance=laudo)  
        if form.is_valid():
            laudo = form.save(commit=False)
            laudo.usuario = request.user
            laudo.save()
            messages.success(request, 'Laudo atualizado com sucesso!')
            return redirect('ecgautomatico_list')  
    else:
        form = LaudoForm(instance=laudo)  

    return render(request, 'exames/laudo_form.html', {'form': form})

@login_required
def ecgautomatico_delete(request, laudo_id):
    laudo = get_object_or_404(ECGAutomatico, id=laudo_id)

    if request.method == 'POST':
        try:
            laudo.delete()
            messages.success(request, 'Laudo excluído com sucesso!')
        except Exception as e:
            messages.error(request, f'Erro ao excluir laudo: {e}')
    return redirect('ecgautomatico_list')

#########################################################################

@login_required
def portal_paciente(request):
    try:
        paciente = Paciente.objects.get(usuario=request.user)
        laudos = ECG.objects.filter(paciente=paciente)
   
        return render(request, 'exames/portal_paciente.html', {
            'paciente': paciente,
            'laudos': laudos,
            'empresa': paciente.empresa,
        })
    except Paciente.DoesNotExist:
        messages.error(request, 'Você não está registrado como paciente.')
        return render(request, 'exames/portal_paciente.html', {
            'paciente': None,
            'laudos': [],
            'empresa': None,
        })


@login_required
def portal_paciente_impresso(request, id):
    try:
        paciente = Paciente.objects.get(usuario=request.user)
        exame = get_object_or_404(ECG, pk=id, paciente=paciente)
        empresa = paciente.empresa if paciente.empresa else None
        
        exame.calcular()
        exame.save()

        ref_ranges = exame.get_reference_ranges()

        context = {
            'exame': exame,
            'empresa': empresa,
            'paciente': exame.paciente,
            'medico': exame.medico,
            'cpf': exame.medico.cpf if exame.medico else 'Não informado',
            'crm': exame.medico.crm if exame.medico else 'Não informado',
            'ecg_data': {
                'fc': f"{exame.fc:.0f} bpm" if exame.fc else 'Não calculado',
                'fc_ref': f"{ref_ranges['fc_ref'][0]}-{ref_ranges['fc_ref'][1]} bpm",
                'fc_status': exame.get_status(exame.fc, ref_ranges['fc_ref']),
                'pr': f"{exame.pr:.0f} ms" if exame.pr else 'Não calculado',
                'pr_ref': f"{ref_ranges['pr_ref'][0]}-{ref_ranges['pr_ref'][1]} ms",
                'pr_status': exame.get_status(exame.pr, ref_ranges['pr_ref']),
                'qrs': f"{exame.qrs:.0f} ms" if exame.qrs else 'Não calculado',
                'qrs_ref': f"{ref_ranges['qrs_ref'][0]}-{ref_ranges['qrs_ref'][1]} ms",
                'qrs_status': exame.get_status(exame.qrs, ref_ranges['qrs_ref']),
                'qt': f"{exame.qt:.0f} ms" if exame.qt else 'Não calculado',
                'qt_ref': '—',
                'qt_status': 'nao-calculado',
                'qtc': f"{exame.qtc:.0f} ms" if exame.qtc else 'Não calculado',
                'qtc_ref': f"{ref_ranges['qtc_ref'][0]}-{ref_ranges['qtc_ref'][1]} ms",
                'qtc_status': exame.get_status(exame.qtc, ref_ranges['qtc_ref']),
                'qtc_method': exame.qtc_method,
                'eixo_cardiaco_angulo': exame.eixo_cardiaco_angulo
            },
            'convenio': 'LABORATORIO MARECHAL',
        }

        return render(request, 'exames/exame_impresso.html', context)
    except Paciente.DoesNotExist:
        messages.error(request, 'Você não está registrado como paciente.')
        return redirect('portal_paciente')
    except ECG.DoesNotExist:
        messages.error(request, 'Exame não encontrado ou você não tem permissão para acessá-lo.')
        return redirect('portal_paciente')
    

#######################################################################

