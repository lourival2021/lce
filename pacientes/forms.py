from django import forms
from .models import Paciente
from core.models import Convenio
import re
from django.contrib.auth.models import User


class PacienteForm(forms.ModelForm):
    class Meta:
        model = Paciente
        fields = [
            'nome', 'telefone', 'email', 'cpf', 'data_nascimento', 'sexo',
            'convenio', 'numero_carteira', 'peso', 'altura', 'historico_medico'
        ]
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'cpf': forms.TextInput(attrs={'class': 'form-control'}),
            'data_nascimento': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'},
                format='%Y-%m-%d'
            ),
            'sexo': forms.Select(attrs={'class': 'form-control'}),
            'convenio': forms.Select(attrs={'class': 'form-control'}),
            'numero_carteira': forms.TextInput(attrs={'class': 'form-control'}),
            'peso': forms.NumberInput(attrs={'class': 'form-control'}),
            'altura': forms.NumberInput(attrs={'class': 'form-control'}),
            'historico_medico': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }

    def __init__(self, user, *args, **kwargs):
        # Extrai a flag is_new dos kwargs
        self.is_new = kwargs.pop('is_new', False)
        super().__init__(*args, **kwargs)
        if user and user.is_authenticated:
            self.fields['convenio'].queryset = Convenio.objects.filter(usuario=user)
        else:
            self.fields['convenio'].queryset = Convenio.objects.none()  # Sem opções se não logado

    def clean_cpf(self):
        cpf = self.cleaned_data['cpf']
        if self.instance.pk:
            if Paciente.objects.filter(cpf=cpf).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Este CPF já está registrado.')
        else:
            if Paciente.objects.filter(cpf=cpf).exists():
                raise forms.ValidationError('Este CPF já está registrado.')
        return cpf

    def clean_email(self):
        email = self.cleaned_data['email']
        # Para criação (is_new), verifica unicidade no User
        if self.is_new:
            if User.objects.filter(email=email).exists():
                raise forms.ValidationError('Este e-mail já está em uso por outro usuário. Por favor, use um e-mail diferente.')
        # Para edição, verifica excluindo o usuario atual
        elif self.instance.pk and hasattr(self.instance, 'usuario') and self.instance.usuario:
            if User.objects.filter(email=email).exclude(id=self.instance.usuario.id).exists():
                raise forms.ValidationError('Este e-mail já está em uso por outro usuário. Por favor, use um e-mail diferente.')
        return email

    def clean_historico_medico(self):
        historico_medico = self.cleaned_data['historico_medico']
        clean_historico_medico = re.sub(r'<[^>]+>', '', historico_medico)
        return clean_historico_medico