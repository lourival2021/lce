from django.contrib import messages
from .models import ECG,ECGAutomatico
from pacientes.models import Paciente
from .forms import ECGForm,LaudoForm,FormularioPA
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required, user_passes_test
import logging
from usuarios.models import Subscription,Perfil
from django.utils import timezone
import json
from .models import MedicaoPA
from django.core.serializers.json import DjangoJSONEncoder
from .utils import LMS_IMC  # Importar LMS_IMC
import math
import pytz

logger = logging.getLogger(__name__)


@login_required
def ecg_form(request, id):
    laudos_padrao = ECGAutomatico.objects.all()
    request.session['current_paciente_id'] = str(id)
    # Buscar paciente pelo id fornecido na URL
    paciente = None
    initial = {}
    try:
        paciente = Paciente.objects.get(id=id)
        initial['paciente'] = paciente
    except (Paciente.DoesNotExist, ValueError):
        logger.warning(f"Paciente com ID {id} não encontrado ou inválido")
        messages.error(request, "Paciente inválido. Selecione um paciente válido.")
        return redirect('portal_paciente')  # Redireciona se o paciente não for encontrado
    
    form = ECGForm(user=request.user, initial=initial)
    
    if request.method == "POST":
        form = ECGForm(user=request.user, data=request.POST, files=request.FILES)
        if form.is_valid():
            logger.debug("Formulário válido para novo ECG")
            ecg = form.save(commit=False)
            ecg.usuario = request.user
            if 'tracado_ecg' in request.FILES:
                ecg.tracado_ecg = request.FILES['tracado_ecg']
            ecg.save()
            logger.debug(f"ECG salvo com laudo: '{ecg.laudo}' e tracado_ecg: '{ecg.tracado_ecg}'")
            messages.success(request, 'ECG criado com sucesso!')
            return redirect('ecg_detail', id=ecg.id)
        else:
            logger.debug(f"Formulário inválido: {form.errors}")
            # Preservar paciente dos dados do formulário, se disponível
            if form.cleaned_data.get('paciente'):
                paciente = form.cleaned_data['paciente']
    
    context = {
        'form': form,
        'laudos_padrao': laudos_padrao,
        'paciente': paciente,
        'current_paciente': paciente,
    }
    return render(request, 'exames/ecg_form.html', context)


@login_required
def ecg_detail(request, id):
    ecg = get_object_or_404(ECG, pk=id)
    request.session['current_paciente_id'] = str(id)
    # Verificar se o paciente está associado
    if not ecg.paciente:
        messages.error(request, "Este exame não está associado a um paciente.")
        return redirect('portal_paciente')
    
    # Filtrar exames pelo paciente do ECG, não pelo id do exame
    exames = ECG.objects.filter(usuario=request.user, paciente=ecg.paciente).select_related('paciente')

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
        ecg_data['eixo_cardiaco_angulo'] = ecg.eixo_cardiaco_angulo if ecg.eixo_cardiaco_angulo is not None else None

    # Processar traçado ECG
    ecg_trace_data = []

    if request.method == 'POST':
        form = ECGForm(user=request.user, instance=ecg, data=request.POST or None)
        if form.is_valid():
            ecg = form.save(commit=False)
            ecg.calcular()
            ecg.save()
            # Corrigir redirecionamento para laudo_list com paciente.id
            return HttpResponseRedirect(reverse('laudo_list', kwargs={'id': ecg.paciente.id}))
    else:
        form = ECGForm(instance=ecg, user=request.user)

    return render(request, 'exames/ecg_detail.html', {
        'ecg': ecg,
        'ecg_data': ecg_data,
        'form': form,
        'exames': exames,
        'ecg_trace_data': ecg_trace_data,
        'paciente': ecg.paciente,  # Adicionado explicitamente
        'current_paciente': ecg.paciente,
    })



@login_required
def ecg_inativar(request, exame_id):
    exame = get_object_or_404(ECG, id=exame_id)
    if request.method == 'POST':
        logger.debug(f"Tentando inativar exame: {exame.id} para paciente: {exame.paciente.id}")
        try:
            exame.ativo = False
            exame.save()
            messages.success(request, 'Exame inativado com sucesso!')
            logger.info(f"Exame {exame.id} inativado com sucesso pelo usuário {request.user.id}")
            return HttpResponseRedirect(reverse('laudo_list', kwargs={'id': exame.paciente.id}))
        except Exception as e:
            logger.error(f"Erro ao inativar exame {exame.id}: {str(e)}")
            messages.error(request, f'Erro ao inativar exame: {str(e)}')
            return HttpResponseRedirect(reverse('laudo_list', kwargs={'id': exame.paciente.id}))
    else:
        logger.warning(f"Método não permitido para inativação do exame {exame.id} pelo usuário {request.user.id}")
        messages.error(request, 'Método não permitido. Use POST para inativar.')
        return HttpResponseRedirect(reverse('laudo_list', kwargs={'id': exame.paciente.id}))
    

@login_required
def ecg_edit(request, id):
    ecg = get_object_or_404(ECG, pk=id)
    request.session['current_paciente_id'] = str(id)
    # Verificar se o paciente está associado
    if not ecg.paciente:
        messages.error(request, "Este exame não está associado a um paciente.")
        return redirect('portal_paciente')
    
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
            if form.cleaned_data.get('tracado_ecg') is False:  # Usuário marcou "Clear"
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

    return render(request, 'exames/ecg_form.html', {
        'form': form,
        'laudos_padrao': laudos_padrao,
        'ecg': ecg,
        'paciente': ecg.paciente,  # Adicionado para o template
        'current_paciente': ecg.paciente,
    })


def is_admin(user):
    if user.groups.filter(name='Pacientes').exists():
        return False  # Pacientes serão redirecionados
    return user.groups.filter(name='Administradores').exists()


from django.http import HttpResponse
from django.template.loader import render_to_string
from weasyprint import HTML, CSS

@login_required
def ecg_impresso(request, id):
    # Buscar o exame específico pelo pk
    exame = get_object_or_404(ECG, pk=id)

    # Verifica se o exame pertence ao usuário logado (para não superusuários)
    if not request.user.is_superuser and exame.usuario != request.user:
        logger.warning(f"Usuário {request.user.id} ({request.user.email}) tentou acessar ECG ID: {id} "
                      f"associado ao usuário {exame.usuario.id} ({exame.usuario.email})")
        messages.error(request, "Você não tem permissão para acessar este exame.")
        return redirect('ecg_app:portal_paciente')

    try:
        perfil = request.user.perfil
    except Perfil.DoesNotExist:
        logger.error(f"Usuário {request.user.id} não tem perfil associado")
        messages.error(request, 'Usuário não está associado a um perfil. Por favor, configure seu perfil.')
        return redirect('edit_perfil_comum')

    # Executar o cálculo dinâmico
    exame.calcular()
    exame.save()  # Salva os valores calculados no banco de dados

    # Obter intervalos de referência
    ref_ranges = exame.get_reference_ranges()

    # Preparar informações do médico
    try:
        medico_perfil = exame.usuario.perfil
        medico_nome = medico_perfil.nome
        medico_cpf = medico_perfil.cpf
        medico_crm = medico_perfil.crm
        medico_especialidade = medico_perfil.especialidade.nome if medico_perfil.especialidade else 'Não informado'
    except Perfil.DoesNotExist:
        medico_nome = 'Não informado'
        medico_cpf = 'Não informado'
        medico_crm = 'Não informado'
        medico_especialidade = 'Não informado'

    # Preparar o contexto com os dados do modelo
    context = {
        'exame': exame,
        'perfil': perfil,
        'paciente': exame.paciente,
        'medico_nome': medico_nome,
        'medico_cpf': medico_cpf,
        'medico_crm': medico_crm,
        'medico_especialidade': medico_especialidade,
        'email': perfil.usuario.email,  # Usa o e-mail do usuário logado
        'endereco': perfil.endereco,  # Usa o endereço do perfil
        'logo': perfil.logo,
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

    # Renderizar o template como string
    html_string = render_to_string('exames/ecg_impresso.html', context)

    # Definir CSS para a página A4
    css = CSS(string='''
        @page {
            size: A4;
            margin: 1cm;
        }
        body {
            page-break-inside: avoid;
        }
    ''')

    # Converter HTML em PDF
    html = HTML(string=html_string, base_url=request.build_absolute_uri('/'))
    pdf_file = html.write_pdf(stylesheets=[css])

    # Enviar o PDF como resposta
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="relatorio_ecg.pdf"'
    response.write(pdf_file)

    logger.debug(f"PDF gerado para ECG ID: {id}, usuário: {request.user.id}")
    return response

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

fuso_sp = pytz.timezone('America/Sao_Paulo')
logger = logging.getLogger(__name__)

def is_admin(user):
    if user.groups.filter(name='Pacientes').exists():
        return False  # Pacientes serão redirecionados
    return user.groups.filter(name='Administradores').exists()

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .utils import calcular_idade, classificar_imc_pediatrico, calcular_faixas_imc
from django.core.serializers.json import DjangoJSONEncoder
import json
import logging
from django.utils import timezone

logger = logging.getLogger(__name__)

@login_required
def laudo_list(request, id):
    if request.user.groups.filter(name='Pacientes').exists():
        logger.debug(f"Usuário {request.user.id} redirecionado: pertence ao grupo 'Pacientes'")
        return redirect('ecg_app:portal_paciente')

    # Carrega o paciente
    paciente = get_object_or_404(Paciente, id=id)

    # Verifica se o paciente pertence ao usuário logado (para não superusuários)
    if not request.user.is_superuser and paciente.perfil.usuario != request.user:
        logger.warning(f"Usuário {request.user.id} ({request.user.email}) tentou acessar laudos do paciente ID: {id} "
                      f"associado ao usuário {paciente.perfil.usuario.id} ({paciente.perfil.usuario.email})")
        messages.error(request, "Você não tem permissão para acessar os laudos deste paciente.")
        return redirect('ecg_app:portal_paciente')

    # Calcula a idade do paciente
    idade = calcular_idade(paciente.data_nascimento)
    IDADE_MAX_PEDIATRICA = 19
    is_pediatrico = idade <= IDADE_MAX_PEDIATRICA

    # Inicializar variáveis
    exames = ECG.objects.none()
    medicoes_pa = MedicaoPA.objects.none()
    pacientes = []

    # Filtrar dados com base no tipo de usuário
    try:
        if not request.user.is_superuser:
            perfil = request.user.perfil
            exames = ECG.objects.filter(usuario=request.user, paciente=paciente).select_related('paciente').order_by('data_exame')
            medicoes_pa = MedicaoPA.objects.filter(paciente=paciente).select_related('paciente').order_by('criado_em')
            pacientes = Paciente.objects.filter(perfil__usuario=request.user).select_related('perfil__usuario', 'endereco')
        else:
            exames = ECG.objects.filter(paciente=paciente).select_related('paciente').order_by('data_exame')
            medicoes_pa = MedicaoPA.objects.filter(paciente=paciente).select_related('paciente').order_by('criado_em')
            pacientes = Paciente.objects.all().select_related('perfil__usuario', 'endereco')
    except Perfil.DoesNotExist:
        if not request.user.is_superuser:
            logger.error(f"Usuário {request.user.id} não tem perfil associado")
            messages.error(request, 'Usuário não está associado a um perfil. Por favor, configure seu perfil.')
            pacientes = []
        else:
            exames = ECG.objects.filter(paciente=paciente).select_related('paciente').order_by('data_exame')
            medicoes_pa = MedicaoPA.objects.filter(paciente=paciente).select_related('paciente').order_by('criado_em')
            pacientes = Paciente.objects.all().select_related('perfil__usuario', 'endereco')

    # Dados para o gráfico de ECG
    ecg_data = {
        'datas': [exame.data_exame.strftime("%Y-%m-%d") for exame in exames],
        'fc': [exame.fc for exame in exames],
        'pr': [exame.pr for exame in exames],
        'qrs': [exame.qrs for exame in exames],
        'qtc': [exame.qtc for exame in exames]
    }

    # Dados para os gráficos de PA e IMC
    pa_imc_data = {
        'datas': [],
        'pa_sistolica': [],
        'pa_diastolica': [],
        'percentil_sistolica': [],
        'percentil_diastolica': [],
        'imc': [],
        'percentil_imc': [],
        'classificacoes_imc': [],
        'faixas_imc': {'abaixo_peso': [], 'normal': [], 'sobrepeso': [], 'obesidade': []}
    }

    fuso_sp = timezone.get_fixed_timezone(-180)  # -3 horas para São Paulo
    for medicao in medicoes_pa:
        pa_imc_data['datas'].append(medicao.criado_em.astimezone(fuso_sp).strftime('%Y-%m-%dT%H:%M'))
        pa_imc_data['pa_sistolica'].append(medicao.pa_sistolica)
        pa_imc_data['pa_diastolica'].append(medicao.pa_diastolica)
        pa_imc_data['percentil_sistolica'].append(medicao.percentil_sistolica if medicao.percentil_sistolica else None)
        pa_imc_data['percentil_diastolica'].append(medicao.percentil_diastolica if medicao.percentil_diastolica else None)

        # Calcular IMC apenas para pacientes pediátricos
        if is_pediatrico and medicao.peso and medicao.altura:
            altura_m = medicao.altura / 100
            imc = medicao.peso / (altura_m ** 2)
            pa_imc_data['imc'].append(round(imc, 2))
            percentil_imc = medicao.percentil_imc if medicao.percentil_imc else None
            pa_imc_data['percentil_imc'].append(percentil_imc)
            pa_imc_data['classificacoes_imc'].append(classificar_imc_pediatrico(percentil_imc) if percentil_imc else "-")
            faixas_imc = calcular_faixas_imc(idade, medicao.paciente.sexo)
            pa_imc_data['faixas_imc']['abaixo_peso'].append(faixas_imc['abaixo_peso'])
            pa_imc_data['faixas_imc']['normal'].append(faixas_imc['normal'])
            pa_imc_data['faixas_imc']['sobrepeso'].append(faixas_imc['sobrepeso'])
            pa_imc_data['faixas_imc']['obesidade'].append(faixas_imc['obesidade'])
        else:
            pa_imc_data['imc'].append(None)
            pa_imc_data['percentil_imc'].append(None)
            pa_imc_data['classificacoes_imc'].append("-")
            pa_imc_data['faixas_imc']['abaixo_peso'].append(None)
            pa_imc_data['faixas_imc']['normal'].append(None)
            pa_imc_data['faixas_imc']['sobrepeso'].append(None)
            pa_imc_data['faixas_imc']['obesidade'].append(None)

    
    context = {
        'ecg_data': json.dumps(ecg_data, cls=DjangoJSONEncoder),
        'pa_imc_data': json.dumps(pa_imc_data, cls=DjangoJSONEncoder),
        'pacientes': pacientes,
        'exames': exames,
        'medicoes_pa': medicoes_pa,
        'current_paciente': paciente,
        'is_pediatrico': is_pediatrico,  # Passar para o template
    }

    logger.debug(f"Dados enviados para o template: ecg_data={context['ecg_data']}, pa_imc_data={context['pa_imc_data']}")
    return render(request, 'exames/ecg_list.html', context)
############################################################################

from .utils import calcular_idade, calcular_percentil_pa, calcular_percentil_imc, classificar_imc_pediatrico

def is_admin(user):
    return user.is_superuser or user.groups.filter(name='Administradores').exists()

@login_required
@user_passes_test(is_admin, login_url='/portal/laudos/')
def medpa_form(request, id):
    try:
        paciente = Paciente.objects.get(id=id)
    except Paciente.DoesNotExist:
        messages.error(request, "Paciente não encontrado.")
        return redirect('portal_paciente')
    
    # Calcula a idade do paciente
    idade = calcular_idade(paciente.data_nascimento)
    IDADE_MAX_PEDIATRICA = 19
    is_pediatrico = idade <= IDADE_MAX_PEDIATRICA

    formulario = FormularioPA()
    context = {
        'current_paciente': paciente,
        'formulario': formulario,
        'is_pediatrico': is_pediatrico,
    }
    
    if request.method == 'POST':
        formulario = FormularioPA(request.POST)
        if formulario.is_valid():
            # Verificar restrição de idade para IMC
            peso = formulario.cleaned_data.get('peso')
            altura = formulario.cleaned_data.get('altura')
            if not is_pediatrico and (peso or altura):
                messages.error(request, "O cálculo de IMC é exclusivo para pacientes pediátricos (idade até 19 anos).")
                logger.warning(f"Tentativa de salvar IMC para paciente adulto ID {id} (idade {idade}).")
                return render(request, 'exames/medpa_form.html', context)
            
            medicao = formulario.save(commit=False)
            medicao.paciente = paciente

            # 🔹 Idade e sexo direto do paciente
            sexo = paciente.sexo

            # Percentis de PA
            percentil_altura, percentil_sistolica, percentil_diastolica = calcular_percentil_pa(
                idade,
                sexo,
                medicao.pa_sistolica,
                medicao.pa_diastolica,
                medicao.altura
            )

            # Percentil de IMC (apenas para pacientes pediátricos)
            if is_pediatrico and peso and altura:
                imc, percentil_imc = calcular_percentil_imc(
                    idade,
                    sexo,
                    peso,
                    altura
                )
                medicao.imc = imc
                medicao.percentil_imc = percentil_imc
            else:
                medicao.imc = None
                medicao.percentil_imc = None

            # Guardar valores
            medicao.percentil_altura = percentil_altura
            medicao.percentil_sistolica = percentil_sistolica
            medicao.percentil_diastolica = percentil_diastolica
            medicao.save()

            messages.success(request, "Medição salva com sucesso.")
            return redirect('laudo_list', id=paciente.id)
        else:
            messages.error(request, "Por favor, corrija os erros no formulário.")
    
    return render(request, 'exames/medpa_form.html', context)

#########################################################################

@login_required
@user_passes_test(is_admin, login_url='/portal/laudos/')
def inativar_medicao(request, medicao_id):
    medicao = get_object_or_404(MedicaoPA, id=medicao_id)
    if request.method == 'POST':
        paciente_id = medicao.paciente.id
        logger.debug(f"Tentando inativar medição PA: {medicao.id} para paciente: {paciente_id}")
        try:
            medicao.ativo = False
            medicao.save()
            messages.success(request, 'Medição inativada com sucesso!')
            logger.info(f"Medição PA {medicao.id} inativada com sucesso pelo usuário {request.user.id}")
            return redirect('laudo_list', id=paciente_id)
        except Exception as e:
            logger.error(f"Erro ao inativar medição PA {medicao.id}: {str(e)}")
            messages.error(request, f'Erro ao inativar medição: {str(e)}')
            return redirect('laudo_list', id=paciente_id)
    return render(request, 'exames/inativar_medicao.html', {'medicao': medicao})