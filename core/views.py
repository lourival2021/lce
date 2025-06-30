# views.py
from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from pacientes.models import Paciente  # ajuste se estiver em outro app
from profissionais.models import Medico
from laudos.models import ECG
from .forms import ConvenioForm,EnderecoForm,EspecialidadeForm
from .models import Convenio,Especialidade
from django.shortcuts import render,redirect, get_object_or_404
from django.contrib import messages


class Dashboard(LoginRequiredMixin, TemplateView):
    login_url = '/accounts/login/'
    template_name = 'dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_pacientes'] = Paciente.objects.filter(usuario=self.request.user).count()
        context['total_medicos'] = Medico.objects.filter(usuario=self.request.user).count()
        context['total_ecg'] = ECG.objects.filter(usuario=self.request.user).count()
        return context
    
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
    especialidades = Especialidade.objects.filter(usuario=request.user)
    return render(request, 'core/especialidade_list.html', {'especialidades': especialidades})

@login_required
def especialidade_form(request):
    especialidades = Especialidade.objects.all()
    if request.method == 'POST':
        form = EspecialidadeForm(request.POST)
        if form.is_valid():
            especialidade = form.save(commit=False)
            especialidade.usuario = request.user
            
            especialidade.save()
            return redirect('especialidade_list')
    else:
        form = EspecialidadeForm()
    return render(request, 'core/especialidade_form.html', {'form': form,'especialidades': especialidades})

@login_required
def especialidade_edit(request, id):
    # Busca o laudo específico com base no pk
    especialidade = get_object_or_404(Especialidade, pk=id)

    if request.method == 'POST':
        form = EspecialidadeForm(request.POST, instance=especialidade)  
        if form.is_valid():
            especialidade = form.save(commit=False)
            especialidade.usuario = request.user
            especialidade.save()
            messages.success(request, 'Especialidade atualizado com sucesso!')
            return redirect('especialidade_list')  
    else:
        form = EspecialidadeForm(instance=especialidade)  

    return render(request, 'core/especialidade_form.html', {'form': form})

@login_required
def especialidade_delete(request, especialidade_id):
    especialidade = get_object_or_404(Especialidade, id=especialidade_id)

    if request.method == 'POST':
        try:
            especialidade.delete()
            messages.success(request, 'Especialidade excluído com sucesso!')
        except Exception as e:
            messages.error(request, f'Erro ao excluir especialidade: {e}')
    return redirect('especialidade_list')






      