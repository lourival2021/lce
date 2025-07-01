from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Medico
from .forms import MedicoForm
from core.forms import EnderecoForm
from django.contrib.auth.decorators import login_required


@login_required
def medico_create(request):
    medico_form = MedicoForm(user=request.user, data=request.POST or None)
    endereco_form = EnderecoForm(request.POST or None)

    if request.method == 'POST':
        print("POST recebido")
        print("Médico válido:", medico_form.is_valid())
        print("Erros do médico:", medico_form.errors)
        print("Endereço válido:", endereco_form.is_valid())
        print("Erros do endereço:", endereco_form.errors)

        if medico_form.is_valid() and endereco_form.is_valid():
            try:
                medico = medico_form.save(commit=False)
                medico.usuario = request.user

                endereco_data = endereco_form.cleaned_data
                if any(endereco_data.values()):
                    endereco = endereco_form.save(commit=False)
                    endereco.usuario = request.user
                    endereco.save()
                    medico.endereco = endereco

                medico.save()

                messages.success(request, 'Médico criado com sucesso!')
                return redirect('medico_list')
            except Exception as e:
                print("Erro ao salvar médico:", e)
                messages.error(request, 'Erro ao salvar médico.')

    return render(request, 'profissionais/medico_form.html', {
        'medico_form': medico_form,
        'endereco_form': endereco_form
    })


@login_required
def medico_edit(request, medico_id):
    medico = get_object_or_404(Medico, id=medico_id)
    endereco = medico.endereco if medico.endereco else None

    medico_form = MedicoForm(user=request.user, instance=medico, data=request.POST or None)
    endereco_form = EnderecoForm(request.POST or None, instance=endereco)

    if request.method == 'POST':
        if medico_form.is_valid() and endereco_form.is_valid():
            medico = medico_form.save(commit=False)
            medico.usuario = request.user  # garante que o médico está vinculado ao usuário

            endereco_data = endereco_form.cleaned_data
            if any(endereco_data.values()):
                endereco = endereco_form.save(commit=False)
                endereco.usuario = request.user
                endereco.save()
                medico.endereco = endereco
            else:
                if medico.endereco:
                    medico.endereco.delete()
                    medico.endereco = None

            medico.save()

            messages.success(request, 'Médico atualizado com sucesso!')
            return redirect('medico_list')

    return render(request, 'profissionais/medico_form.html', {
        'medico_form': medico_form,
        'endereco_form': endereco_form,
        'medico': medico
    })


@login_required
def medico_delete(request, medico_id):
    medico = get_object_or_404(Medico, id=medico_id)

    if request.method == 'POST':
        try:
            medico.delete()
            messages.success(request, 'Medico excluído com sucesso!')
        except Exception as e:
            messages.error(request, f'Erro ao excluir medico: {e}')
    return redirect('medico_list')


@login_required
def medico_list(request):
    if request.user.is_superuser:
        medicos = Medico.objects.all()
    else:
        medicos = Medico.objects.filter(usuario=request.user).order_by('especialidade')  # Pré-carrega endereços
    return render(request, 'profissionais/medico_list.html', {'medicos': medicos})
