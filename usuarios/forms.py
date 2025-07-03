# core/forms.py or usuarios/forms.py
from django import forms
from .models import Empresa,Perfil


class EmpresaEditForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = ['logo','nome', 'razao_social','cnpj','rua', 'numero', 'bairro', 'cidade', 'estado', 'cep', 'complemento', 'telefone', 'email']
        widgets = {
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
        }


class PerfilForm(forms.ModelForm):
    class Meta:
        model = Perfil
        fields = ['data_nascimento', 'bio', 'foto']