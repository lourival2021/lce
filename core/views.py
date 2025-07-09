from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import ConvenioForm,EnderecoForm,EspecialidadeForm
from .models import Convenio,Especialidade
from django.shortcuts import render,redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from .models import Compromisso
from .forms import CompromissoForm
from profissionais.models import Medico
import json
from django.utils import timezone
from django.http import Http404


class Dashboard(LoginRequiredMixin, TemplateView):
    login_url = '/accounts/login/'
    template_name = 'dashboard.html'

#################################################################

@login_required
def convenio_create(request):
    convenio_form = ConvenioForm(request.POST or None)
    endereco_form = EnderecoForm(request.POST or None)

    if request.method == 'POST':
        print("POST recebido")
        print("Convenio válido:", convenio_form.is_valid())
        print("Erros do convenio:", convenio_form.errors)
        print("Endereço válido:", endereco_form.is_valid())
        print("Erros do endereço:", endereco_form.errors)

        if convenio_form.is_valid() and endereco_form.is_valid():
            try:
                convenio = convenio_form.save(commit=False)
                convenio.usuario = request.user

                # Verifica se pelo menos um campo do endereço foi preenchido
                endereco_data = endereco_form.cleaned_data
                if any(endereco_data.values()):
                    endereco = endereco_form.save(commit=False)
                    endereco.usuario = request.user
                    endereco.save()
                    convenio.endereco = endereco  # Relaciona paciente ao endereço

                convenio.save()
                convenio_form.save_m2m() #PARA SALVAR MULTIPLAS CATEGORIAS
                messages.success(request, 'Convenio criado com sucesso!')
                return redirect('convenio_list')

            except Exception as e:
                print("Erro ao salvar convenio:", e)
                messages.error(request, 'Erro ao salvar convenio.')

    return render(request, 'core/convenio_form.html', {
        'convenio_form': convenio_form,
        'endereco_form': endereco_form
    })


@login_required
def convenio_edit(request, convenio_id):
    convenio = get_object_or_404(Convenio, id=convenio_id)
    endereco = convenio.endereco if convenio.endereco else None

    convenio_form = ConvenioForm(request.POST or None, instance=convenio)
    endereco_form = EnderecoForm(request.POST or None, instance=endereco)

    if request.method == 'POST':
        if convenio_form.is_valid() and endereco_form.is_valid():
            convenio = convenio_form.save(commit=False)
            convenio.usuario = request.user  # Garante que o vínculo com o usuário continue

            endereco_data = endereco_form.cleaned_data
            if any(endereco_data.values()):
                endereco = endereco_form.save(commit=False)
                endereco.usuario = request.user
                endereco.save()
                convenio.endereco = endereco
            else:
                # Remove endereço se não foi preenchido e já existia
                if convenio.endereco:
                    convenio.endereco.delete()
                    convenio.endereco = None

            convenio.save()
            convenio_form.save_m2m()

            messages.success(request, 'Convenio atualizado com sucesso!')
            return redirect('convenio_list')

    return render(request, 'core/convenio_form.html', {
        'convenio_form': convenio_form,
        'endereco_form': endereco_form,
        'convenio': convenio
    })


@login_required
def convenio_delete(request, convenio_id):
    convenio = get_object_or_404(Convenio, id=convenio_id)

    if request.method == 'POST':
        try:
            convenio.delete()
            messages.success(request, 'Convenio excluído com sucesso!')
        except Exception as e:
            messages.error(request, f'Erro ao excluir convenio: {e}')
    return redirect('convenio_list')
    

@login_required
def convenio_list(request):
    convenios = Convenio.objects.filter(usuario=request.user).order_by('nome')
    return render(request, 'core/convenio_list.html', {'convenios': convenios})

######################################################################

@login_required
def especialidade_list(request):
    especialidades = Especialidade.objects.all()
    return render(request, 'core/especialidade_list.html', {'especialidades': especialidades})

#########################################################################

@login_required
def calendario_view(request, id=None):
    if id:
        # Busca o médico específico pelo ID da URL
        medico = get_object_or_404(Medico, id=id)
    else:
        # Se não houver ID, busca todos os médicos do usuário
        medicos = Medico.objects.filter(usuario=request.user)
        if not medicos.exists():
            raise Http404("Nenhum médico associado encontrado.")
        medico = medicos.first()  # Usa o primeiro como padrão se nenhum ID for fornecido
    # Verifica se o usuário é superusuário ou o médico pertence a ele
    if not request.user.is_superuser and medico.usuario != request.user:
        raise Http404("Você não tem permissão para acessar esta agenda.")
    return render(request, 'core/calendario.html', {'medico': medico})


@login_required
def compromissos_json(request, id=None):  # Adicionado id como parâmetro opcional
    if id:
        medico = get_object_or_404(Medico, id=id)
    else:
        medicos = Medico.objects.filter(usuario=request.user)
        if not medicos.exists():
            raise Http404("Nenhum médico associado encontrado.")
        medico = medicos.first()
    if not request.user.is_superuser and medico.usuario != request.user:
        raise Http404("Você não tem permissão para acessar esta agenda.")
    compromissos = Compromisso.objects.filter(medico=medico)
    eventos = [
        {
            'id': str(compromisso.id),
            'title': compromisso.titulo,
            'start': compromisso.data_inicio.isoformat(),
            'end': compromisso.data_fim.isoformat(),
            'extendedProps': {
                'paciente': compromisso.paciente.nome,
                'cpf': compromisso.paciente.cpf,
                'empresa': compromisso.empresa.nome if compromisso.empresa else '',
                'descricao': compromisso.descricao,
            }
        } for compromisso in compromissos
    ]
    return JsonResponse(eventos, safe=False)


@login_required
def compromisso_create(request, id=None):  # Adicionado id como parâmetro opcional
    if id:
        medico = get_object_or_404(Medico, id=id)
    else:
        medicos = Medico.objects.filter(usuario=request.user)
        if not medicos.exists():
            raise Http404("Nenhum médico associado encontrado.")
        medico = medicos.first()
    if not request.user.is_superuser and medico.usuario != request.user:
        raise Http404("Você não tem permissão para criar compromissos para este médico.")

    if request.method == 'POST':
        form = CompromissoForm(request.POST, medico=medico)
        if form.is_valid():
            compromisso = form.save(commit=False)
            compromisso.medico = medico
            compromisso.save()
            messages.success(request, 'Compromisso criado com sucesso!')
            return redirect('calendario', id=medico.id)
    else:
        initial_data = {}
        if 'start' in request.GET and 'end' in request.GET:
            initial_data['data_inicio'] = request.GET['start']
            initial_data['data_fim'] = request.GET['end']
        form = CompromissoForm(medico=medico, initial=initial_data)
    return render(request, 'core/compromisso_form.html', {'form': form, 'medico': medico})


@login_required
def compromisso_edit(request, id):
    # Busca o compromisso específico pelo ID da URL
    compromisso = get_object_or_404(Compromisso, id=id)
    # Obtém o médico associado ao compromisso
    medico = compromisso.medico
    # Verifica se o usuário logado tem permissão para editar
    if not request.user.is_superuser and medico.usuario != request.user:
        raise Http404("Você não tem permissão para editar este compromisso.")

    if request.method == 'POST':
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            data = json.loads(request.body)
            compromisso.data_inicio = data.get('data_inicio')
            compromisso.data_fim = data.get('data_fim')
            compromisso.save()
            return JsonResponse({'success': True})
        form = CompromissoForm(request.POST, instance=compromisso, medico=medico)
        if form.is_valid():
            form.save()
            messages.success(request, 'Compromisso atualizado com sucesso!')
            return redirect('calendario', id=medico.id)  # Redireciona com o id do médico
    else:
        print(f"Data início: {compromisso.data_inicio}, Data fim: {compromisso.data_fim}")  # Depuração
        form = CompromissoForm(instance=compromisso, medico=medico)
    return render(request, 'core/compromisso_form.html', {'form': form, 'medico': medico})


@login_required
def compromisso_delete(request, id):
    # Busca o compromisso específico pelo ID da URL
    compromisso = get_object_or_404(Compromisso, id=id)
    # Obtém o médico associado ao compromisso
    medico = compromisso.medico
    # Verifica se o usuário logado tem permissão para excluir
    if not request.user.is_superuser and medico.usuario != request.user:
        raise Http404("Você não tem permissão para excluir este compromisso.")

    if request.method == 'POST':
        compromisso.delete()
        messages.success(request, 'Compromisso excluído com sucesso!')
        return redirect('calendario', id=medico.id)  # Adicionado id do médico no redirecionamento
    return render(request, 'core/compromisso_confirm_delete.html', {'compromisso': compromisso})
