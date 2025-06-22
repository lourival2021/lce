from django.contrib import messages
from .models import ECG,ECGAutomatico
from usuarios.models import Empresa
from .forms import ECGForm,LaudoForm
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required


@login_required
def ecg_form(request):
    laudos_padrao = ECGAutomatico.objects.all()
    
    if request.method == "POST":
        form = ECGForm(request.POST)
        if form.is_valid():
            ecg = form.save(commit=False)
            ecg.usuario = request.user
            ecg.save()
            return redirect('ecg_list')
    else:
        form = ECGForm()

    return render(request, 'exames/exame_form.html', {
        'form': form,
        'laudos_padrao': laudos_padrao
    })


@login_required
def ecg_detail(request, pk):
    # Obtém o objeto ECG ou retorna 404 se não encontrado
    ecg = get_object_or_404(ECG, pk=pk)
    exames = ECG.objects.filter(usuario=request.user)
    
    # Garante que o cálculo seja executado antes de acessar os atributos calculados
    if request.method == 'POST' or (not ecg.fc or not ecg.pr or not ecg.qrs or not ecg.qt or not ecg.qtc or not hasattr(ecg, 'eixo_cardiaco')):
        ecg.calcular()
        ecg.save()

    # Prepara os dados calculados usando apenas os valores do modelo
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

        # Adiciona eixo_cardiaco e eixo_cardiaco_angulo ao ecg_data
        ecg_data['eixo_cardiaco'] = getattr(ecg, 'eixo_cardiaco', 'Não determinado')
        ecg_data['eixo_cardiaco_angulo'] = f"{ecg.eixo_cardiaco_angulo:.0f}°" if ecg.eixo_cardiaco_angulo is not None else 'Não calculado'

    # Suporte a edição (POST)
    if request.method == 'POST':
        form = ECGForm(request.POST, instance=ecg)
        if form.is_valid():
            ecg = form.save(commit=False)
            ecg.calcular()  # Recalcula apenas se necessário, respeitando eixo_cardiaco_angulo manual
            ecg.save()
            return HttpResponseRedirect(reverse('exame_list', args=[pk]))  # Corrige o redirecionamento
    else:
        form = ECGForm(instance=ecg)

    return render(request, 'exames/detail.html', {'ecg': ecg, 'ecg_data': ecg_data, 'form': form, 'exames': exames})


@login_required
def ecg_list(request):
    exames = ECG.objects.filter(usuario=request.user)
    return render(request, 'exames/exame_list.html', {'exames': exames})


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
def ecg_edit(request, pk):
    ecg = get_object_or_404(ECG, pk=pk)
    laudos_padrao = ECGAutomatico.objects.all()

    if request.method == 'POST':
        form = ECGForm(request.POST, instance=ecg)  # Passa a instância existente para edição
        if form.is_valid():
            ecg = form.save(commit=False)
            ecg.usuario = request.user
            ecg.save()
            messages.success(request, 'ECG atualizado com sucesso!')
            return redirect('ecg_list')  # Correção: 'exame_list' parece ser um erro de digitação
    else:
        form = ECGForm(instance=ecg)  # Preenche o formulário com os dados atuais do ECG

    return render(request, 'exames/exame_form.html', {'form': form, 'laudos_padrao': laudos_padrao})


@login_required
def ecg_impresso(request, pk):
    # Buscar o exame específico pelo pk
    exame = get_object_or_404(ECG, pk=pk)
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
            return redirect('laudo_list')
    else:
        form = LaudoForm()
    return render(request, 'exames/laudo_form.html', {'form': form,'laudos': laudos})

@login_required
def ecgautomatico_edit(request, pk):
    # Busca o laudo específico com base no pk
    laudo = get_object_or_404(ECGAutomatico, pk=pk)

    if request.method == 'POST':
        form = LaudoForm(request.POST, instance=laudo)  
        if form.is_valid():
            laudo = form.save(commit=False)
            laudo.usuario = request.user
            laudo.save()
            messages.success(request, 'Laudo atualizado com sucesso!')
            return redirect('laudo_list')  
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
    return redirect('laudo_list')

