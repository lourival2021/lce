from django import forms
from .models import Paciente
from usuarios.models import Perfil
import re
import logging

logger = logging.getLogger(__name__)

class PacienteForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Paciente
        fields = [
            'nome', 'nome_social', 'telefone', 'cpf', 'data_nascimento', 'sexo',
            'historico_medico', 'perfil','email'
        ]
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'nome_social': forms.TextInput(attrs={'class': 'form-control'}),
            'telefone': forms.TextInput(attrs={'class': 'form-control'}),
            'cpf': forms.TextInput(attrs={'class': 'form-control'}),
            'data_nascimento': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'},
                format='%Y-%m-%d'
            ),
            'sexo': forms.Select(attrs={'class': 'form-control'}),
            'historico_medico': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,   # altura próxima dos outros campos
                    'style': 'resize: vertical; max-height: 200px;'  # permite aumentar manualmente
                }
            ),
        }

    def __init__(self, user, *args, is_new=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.is_new = is_new
        # Restringe o campo perfil ao administrador logado
        if user and not user.is_superuser:
            try:
                perfil = user.perfil
                self.fields['perfil'].initial = perfil
                self.fields['perfil'].disabled = True
                self.fields['perfil'].required = False
                logger.debug(f"Perfil inicializado para usuário {user.id}: {perfil.nome}")
            except AttributeError:
                logger.warning(f"Usuário {user.id} não tem perfil associado")
                self.fields['perfil'].queryset = Perfil.objects.none()

        # Define o email inicial para edição
        if not is_new and self.instance and self.instance.email:
            self.fields['email'].initial = self.instance.email
            logger.debug(f"E-mail inicializado para paciente {self.instance.id}: {self.instance.email}")
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        # Verifica se o e-mail já está em uso por outro paciente
        if self.is_new:
            if Paciente.objects.filter(email=email).exists():
                logger.debug(f"E-mail {email} já está em uso (novo paciente)")
                raise forms.ValidationError("Este e-mail já está em uso por outro paciente.")
        else:
            if self.instance.pk and Paciente.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
                logger.debug(f"E-mail {email} já está em uso por outro paciente (editando paciente {self.instance.id})")
                raise forms.ValidationError("Este e-mail já está em uso por outro paciente.")
        return email

    def clean_cpf(self):
        cpf = self.cleaned_data.get('cpf')
        if not cpf:
            raise forms.ValidationError("Este campo é obrigatório.")
        queryset = Paciente.objects.filter(cpf=cpf)
        if self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            logger.debug(f"CPF {cpf} já está registrado")
            raise forms.ValidationError("Este CPF já está registrado.")
        return cpf

    def clean_numero_carteira(self):
        numero_carteira = self.cleaned_data.get('numero_carteira')
        if numero_carteira:
            queryset = Paciente.objects.filter(numero_carteira=numero_carteira)
            if self.instance.pk:
                queryset = queryset.exclude(pk=self.instance.pk)
            if queryset.exists():
                logger.debug(f"Número de carteira {numero_carteira} já está registrado")
                raise forms.ValidationError("Este número de carteira já está registrado.")
        return numero_carteira

    def clean_historico_medico(self):
        historico_medico = self.cleaned_data.get('historico_medico')
        if historico_medico:
            # Remove tags HTML para evitar XSS
            clean_historico_medico = re.sub(r'<[^>]+>', '', historico_medico)
            logger.debug(f"Historico médico limpo para paciente {self.instance.id or 'novo'}: {len(historico_medico)} -> {len(clean_historico_medico)} caracteres")
            return clean_historico_medico
        return historico_medico