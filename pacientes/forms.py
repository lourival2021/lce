from django import forms
from .models import Paciente
from django.core.validators import RegexValidator
import re


class PacienteForm(forms.ModelForm):
    class Meta:
        model = Paciente
        fields = ['nome', 'telefone', 'email', 'cpf', 'data_nascimento', 'sexo', 'convenio', 'numero_carteira','peso','altura','historico_medico']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'cpf': forms.TextInput(attrs={'class': 'form-control'}),
            'data_nascimento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'},format='%Y-%m-%d'),
            'sexo': forms.Select(attrs={'class': 'form-control'}),
            'convenio': forms.Select(attrs={'class': 'form-control'}),
            'numero_carteira': forms.TextInput(attrs={'class': 'form-control'}),
            'peso': forms.NumberInput(attrs={'class': 'form-control'}),
            'altura': forms.NumberInput(attrs={'class': 'form-control'}),
        }
    
        def clean_conteudo(self):
            historico_medico = self.cleaned_data['historico_medico']
            # Remove HTML tags using regex
            clean_historico_medico = re.sub(r'<[^>]+>', '', historico_medico)
            return clean_historico_medico