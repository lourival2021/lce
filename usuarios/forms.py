# core/forms.py or usuarios/forms.py
from django import forms
from django.contrib.auth.models import User
from .models import Empresa


class EmpresaEditForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = ['logo','nome', 'razao_social','cnpj','rua', 'numero', 'bairro', 'cidade', 'estado', 'cep', 'complemento', 'telefone', 'email']
        widgets = {
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
        }