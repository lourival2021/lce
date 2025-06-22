from django import forms
from .models import Medico
from django.core.validators import RegexValidator


class MedicoForm(forms.ModelForm):
    class Meta:
        model = Medico
        fields = ['nome', 'telefone', 'email', 'cpf', 'crm', 'especialidade']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'cpf': forms.TextInput(attrs={'class': 'form-control'}),
            'crm': forms.TextInput(attrs={'class': 'form-control'}),
            'especialidade': forms.Select(attrs={'class': 'form-control'}),
        }
