# core/forms.py or usuarios/forms.py
from django import forms
from .models import Perfil
from core.models import Endereco
from django.contrib.auth.models import User
from django import forms
from django.contrib.auth.models import User
from .models import Perfil  # Ajuste conforme o caminho
import logging

logger = logging.getLogger(__name__)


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


class PerfilForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Perfil
        fields = ['nome', 'cpf', 'crm', 'especialidade', 'telefone', 'foto', 'logo']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'cpf': forms.TextInput(attrs={'class': 'form-control'}),
            'crm': forms.TextInput(attrs={'class': 'form-control'}),
            'especialidade': forms.Select(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'foto': forms.FileInput(attrs={'class': 'form-control-file'}),
            'logo': forms.FileInput(attrs={'class': 'form-control-file'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.usuario:
            self.fields['email'].initial = self.instance.usuario.email

    def clean(self):
        cleaned_data = super().clean()
        required_fields = ['nome', 'cpf', 'crm', 'telefone']
        for field in required_fields:
            if not cleaned_data.get(field):
                self.add_error(field, 'Este campo é obrigatório.')
        return cleaned_data

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if self.instance and self.instance.usuario:
            if User.objects.filter(email=email).exclude(id=self.instance.usuario.id).exists():
                raise forms.ValidationError("Este e-mail já está em uso por outro usuário.")
        else:
            if User.objects.filter(email=email).exists():
                raise forms.ValidationError("Este e-mail já está em uso.")
        logger.debug(f"Validação de e-mail: {email}")
        return email

    def clean_cpf(self):
        cpf = self.cleaned_data.get('cpf')
        if not cpf:
            raise forms.ValidationError("Este campo é obrigatório.")
        queryset = Perfil.objects.filter(cpf=cpf)
        if self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError("Este CPF já está registrado.")
        logger.debug(f"Validação de CPF: {cpf}")
        return cpf