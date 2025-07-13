from django import forms
from .models import ECG
from profissionais.models import Medico
from django.core.exceptions import ValidationError
from .models import ECG,ECGAutomatico
import re


class LaudoForm(forms.ModelForm):
    class Meta:
        model = ECGAutomatico
        fields = ['titulo', 'categoria','conteudo']

    def clean_conteudo(self):
        conteudo = self.cleaned_data['conteudo']
        # Remove HTML tags using regex
        clean_conteudo = re.sub(r'<[^>]+>', '', conteudo)
        return clean_conteudo
    
    
class ECGForm(forms.ModelForm):
    class Meta:
        model = ECG
        fields = ['paciente', 'medico', 'peso','altura','ritmo', 'fc_quadrados', 'pr_quadrados', 
                  'qrs_quadrados', 'qt_quadrados', 'qtc_method', 'i_amplitude_mV', 'avf_amplitude_mV', 'eixo_cardiaco_angulo', 'laudo']
        widgets = {
            'laudo': forms.Textarea(attrs={
                'rows': 4,
                'id': 'id_laudo',
            }),
        }

    #def __init__(self, *args, **kwargs):
       # super().__init__(*args, **kwargs)

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if user and user.is_authenticated:
            self.fields['medico'].queryset = Medico.objects.filter(usuario=user)
        else:
            self.fields['medico'].queryset = Medico.objects.none()  # Sem opções se não logado


    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('qt_quadrados') and cleaned_data['qt_quadrados'] > 15:
            raise ValidationError("O número de quadrados para QT deve ser entre 1 e 15.")
        if cleaned_data.get('fc_quadrados') and cleaned_data['fc_quadrados'] > 50:
            raise ValidationError("O número de quadrados para FC deve ser entre 1 e 50.")
        return cleaned_data