from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Paciente
from .forms import PacienteForm
from core.forms import EnderecoForm
from django.urls import reverse
from django.contrib.auth.decorators import login_required


@login_required
def paciente_create(request):
    paciente_form = PacienteForm(request.POST or None)
    endereco_form = EnderecoForm(request.POST or None)

    if request.method == 'POST':
        print("POST recebido")
        print("Paciente válido:", paciente_form.is_valid())
        print("Erros do paciente:", paciente_form.errors)
        print("Endereço válido:", endereco_form.is_valid())
        print("Erros do endereço:", endereco_form.errors)

        if paciente_form.is_valid() and endereco_form.is_valid():
            try:
                paciente = paciente_form.save(commit=False)
                paciente.usuario = request.user

                # Verifica se pelo menos um campo do endereço foi preenchido
                endereco_data = endereco_form.cleaned_data
                if any(endereco_data.values()):
                    endereco = endereco_form.save(commit=False)
                    endereco.usuario = request.user
                    endereco.save()
                    paciente.endereco = endereco  # Relaciona paciente ao endereço

                paciente.save()
                messages.success(request, 'Paciente criado com sucesso!')
                return redirect('paciente_list')

            except Exception as e:
                print("Erro ao salvar paciente:", e)
                messages.error(request, 'Erro ao salvar paciente.')

    return render(request, 'pacientes/paciente_form.html', {
        'paciente_form': paciente_form,
        'endereco_form': endereco_form
    })


@login_required
def paciente_edit(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    endereco = paciente.endereco if paciente.endereco else None

    paciente_form = PacienteForm(request.POST or None, instance=paciente)
    endereco_form = EnderecoForm(request.POST or None, instance=endereco)

    if request.method == 'POST':
        if paciente_form.is_valid() and endereco_form.is_valid():
            paciente = paciente_form.save(commit=False)
            paciente.usuario = request.user  # Garante que o vínculo com o usuário continue

            endereco_data = endereco_form.cleaned_data
            if any(endereco_data.values()):
                endereco = endereco_form.save(commit=False)
                endereco.usuario = request.user
                endereco.save()
                paciente.endereco = endereco
            else:
                # Remove endereço se não foi preenchido e já existia
                if paciente.endereco:
                    paciente.endereco.delete()
                    paciente.endereco = None

            paciente.save()

            messages.success(request, 'Paciente atualizado com sucesso!')
            return redirect('paciente_list')

    return render(request, 'pacientes/paciente_form.html', {
        'paciente_form': paciente_form,
        'endereco_form': endereco_form,
        'paciente': paciente
    })


@login_required
def paciente_delete(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)

    if request.method == 'POST':
        try:
            paciente.delete()
            messages.success(request, 'Paciente excluído com sucesso!')
        except Exception as e:
            messages.error(request, f'Erro ao excluir paciente: {e}')
    return redirect('paciente_list')


@login_required
def paciente_list(request):
    pacientes = Paciente.objects.filter(usuario=request.user).order_by('nome')
    return render(request, 'pacientes/paciente_list.html', {'pacientes': pacientes})