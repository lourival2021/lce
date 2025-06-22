from django.contrib.auth.decorators import login_required
from .models import Empresa
from django.shortcuts import render, redirect, get_object_or_404
from .forms import EmpresaEditForm
from django.contrib import messages
import os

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