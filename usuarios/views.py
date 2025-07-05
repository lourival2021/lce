from django.contrib.auth.decorators import login_required
from .models import Empresa
from django.shortcuts import render, redirect, get_object_or_404
from .forms import EmpresaEditForm
from django.contrib import messages
from django.contrib.auth.models import User, Group
from .forms import PerfilForm
from .models import Perfil


@login_required
def empresa_detail(request):
    empresa = get_object_or_404(Empresa, usuario=request.user)
    return render(request, 'usuarios/empresa_detail.html', {'empresa': empresa})


@login_required
def empresa_edit(request):
    empresa = get_object_or_404(Empresa, usuario=request.user)
    if request.method == 'POST':
        form = EmpresaEditForm(request.POST, request.FILES, instance=empresa)
        if form.is_valid():
            if empresa.logo and 'logo' in request.FILES:
                messages.warning(request, "A logo anterior foi substituída.")
            form.save()
            return redirect('empresa_detail')
    else:
        form = EmpresaEditForm(instance=empresa)
    return render(request, 'usuarios/empresa_edit.html', {'form': form})


@login_required
def empresa_setup(request):
    # Check if an Empresa already exists for the user
    if Empresa.objects.filter(usuario=request.user).exists():
        return redirect('empresa_detail')
    
    if request.method == 'POST':
        form = EmpresaEditForm(request.POST)
        if form.is_valid():
            empresa = form.save(commit=False)
            empresa.usuario = request.user
            empresa.save()
            return redirect('empresa_detail')
    else:
        form = EmpresaEditForm()
    return render(request, 'usuarios/empresa_setup.html', {'form': form})

############################################################################

@login_required
def edit_perfil_comum(request, username=None):
    if username and not request.user.is_superuser:
        return redirect('edit_perfil_comum')

    if username:
        user = get_object_or_404(User, username=username)
    else:
        user = request.user

    try:
        perfil = user.perfil
    except Perfil.DoesNotExist:
        perfil = None

    if request.method == 'POST':
        perfil_form = PerfilForm(request.POST, request.FILES, instance=perfil)
        if perfil_form.is_valid():
            perfil = perfil_form.save(commit=False)
            perfil.usuario = user
            perfil.save()
            messages.success(request, 'Perfil atualizado com sucesso!')
            return redirect('dashboard')
    else:
        perfil_form = PerfilForm(instance=perfil)
    return render(request, 'usuarios/edit_perfil_comum.html', {'perfil_form': perfil_form, 'user': user, 'perfil': perfil})
