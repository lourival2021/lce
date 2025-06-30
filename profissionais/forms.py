from django import forms
from .models import Medico
from core.models import Especialidade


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

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if user and user.is_authenticated:
            self.fields['especialidade'].queryset = Especialidade.objects.filter(usuario=user)
        else:
            self.fields['especialidade'].queryset = Especialidade.objects.none()  # Sem opções se não logado
