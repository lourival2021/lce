from django import forms
from .models import Endereco,Convenio,Especialidade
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


