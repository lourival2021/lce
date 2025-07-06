# views.py
from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import ConvenioForm,EnderecoForm,EspecialidadeForm
from .models import Convenio,Especialidade
from django.shortcuts import render,redirect, get_object_or_404
from django.contrib import messages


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







      