from django import forms
from .models import Endereco,Convenio,Especialidade,Compromisso
from usuarios.models import Empresa
from pacientes.models import Paciente
from django.db import models
import re


class EnderecoForm(forms.ModelForm):
    class Meta:
        model = Endereco
        fields = ['rua', 'numero', 'bairro', 'cidade', 'estado', 'cep', 'complemento']
        widgets = {
            'rua': forms.TextInput(attrs={'class': 'form-control'}),
            'numero': forms.TextInput(attrs={'class': 'form-control'}),
            'bairro': forms.TextInput(attrs={'class': 'form-control'}),
            'cidade': forms.TextInput(attrs={'class': 'form-control'}),
            'estado': forms.Select(attrs={'class': 'form-control'}),
            'cep': forms.TextInput(attrs={'class': 'form-control'}),
            'complemento': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = False  # torna todos os campos opcionais


class ConvenioForm(forms.ModelForm):
    class Meta:
        model = Convenio
        fields = ['nome', 'categoria', 'cnpj', 'telefone', 'email']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'categoria': forms.CheckboxSelectMultiple(),  # ← mais amigável que SelectMultiple
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'cnpj': forms.TextInput(attrs={'class': 'form-control'}),
        }


class EspecialidadeForm(forms.ModelForm):
    class Meta:
        model = Especialidade
        fields = ['codigo', 'nome', 'descricao', 'categoria']
        widgets = {
            'codigo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex.: 01',
                'maxlength': '10'
            }),
            'nome': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Digite o nome da especialidade'
            }),
            'descricao': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Digite a descrição da especialidade'
            }),
            'categoria': forms.Select(attrs={
                'class': 'form-control',
                'placeholder': 'Selecione uma categoria'
            }),
        }
        labels = {
            'codigo': 'Código',
            'nome': 'Nome',
            'descricao': 'Descrição',
            'categoria': 'Categoria',
        }

    def clean_codigo(self):
        codigo = self.cleaned_data['codigo']
        # Valida que o código tem exatamente 2 dígitos numéricos
        if not re.match(r'^\d{2}$', codigo):
            raise forms.ValidationError('O código deve conter exatamente 2 dígitos numéricos.')
        return codigo
    

from django.utils import timezone

# core/forms.py
from django import forms
from django.utils import timezone


# core/forms.py
from django import forms
from django.utils import timezone
from .models import Compromisso



class CompromissoForm(forms.ModelForm):
    class Meta:
        model = Compromisso
        fields = ['paciente', 'empresa', 'data_inicio', 'data_fim', 'titulo', 'descricao']
        widgets = {
            'data_inicio': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'data_fim': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'descricao': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        medico = kwargs.pop('medico', None)
        super().__init__(*args, **kwargs)
        if medico:
            self.fields['empresa'].queryset = Empresa.objects.filter(usuario=medico.usuario)
            self.fields['paciente'].queryset = Paciente.objects.filter(
                models.Q(empresa__in=Empresa.objects.filter(usuario=medico.usuario)) | models.Q(empresa__isnull=True)
            )
        # Definir valores iniciais para os campos de data
        if self.instance and hasattr(self.instance, 'pk') and self.instance.pk:
            self.initial['data_inicio'] = self.instance.data_inicio.astimezone(timezone.get_current_timezone()).strftime('%Y-%m-%dT%H:%M') if self.instance.data_inicio else ''
            self.initial['data_fim'] = self.instance.data_fim.astimezone(timezone.get_current_timezone()).strftime('%Y-%m-%dT%H:%M') if self.instance.data_fim else ''
        # Para novos compromissos, usar valores de GET se disponíveis
        elif 'data_inicio' in self.data:
            self.initial['data_inicio'] = self.data.get('data_inicio')
            self.initial['data_fim'] = self.data.get('data_fim')

    def clean_data_inicio(self):
        data = self.cleaned_data['data_inicio']
        if data:
            if timezone.is_naive(data):
                return timezone.make_aware(data, timezone.get_current_timezone())
            return data
        return data

    def clean_data_fim(self):
        data = self.cleaned_data['data_fim']
        if data:
            if timezone.is_naive(data):
                return timezone.make_aware(data, timezone.get_current_timezone())
            return data
        return data