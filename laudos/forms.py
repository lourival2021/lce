from django import forms
from django.core.exceptions import ValidationError
from .models import ECG,ECGAutomatico,MedicaoPA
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
        fields = ['paciente', 'peso','altura','ritmo', 'fc_quadrados', 'pr_quadrados', 
                  'qrs_quadrados', 'qt_quadrados', 'qtc_method', 'eixo_cardiaco_angulo', 'laudo','tracado_ecg']
        widgets = {
            'laudo': forms.Textarea(attrs={
                'rows': 4,
                'id': 'id_laudo',
            }),
            'paciente': forms.Select(attrs={
                'class': 'form-control',
                'disabled': 'disabled'  # <-- impede edição
            }),
        }

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Converte o valor inicial de eixo_cardiaco_angulo para string

        if 'eixo_cardiaco_angulo' in self.initial and self.initial['eixo_cardiaco_angulo'] is not None:
            self.initial['eixo_cardiaco_angulo'] = str(int(self.initial['eixo_cardiaco_angulo']))

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('qt_quadrados') and cleaned_data['qt_quadrados'] > 15:
            raise ValidationError("O número de quadrados para QT deve ser entre 1 e 15.")
        if cleaned_data.get('fc_quadrados') and cleaned_data['fc_quadrados'] > 50:
            raise ValidationError("O número de quadrados para FC deve ser entre 1 e 50.")
        return cleaned_data
    
    def clean_tracado_ecg(self):
        tracado = self.cleaned_data.get('tracado_ecg')
        if tracado and not tracado.name.endswith(('.jpg', '.png', '.pdf', '.xml')):
            raise forms.ValidationError("Apenas arquivos .jpg, .png, .pdf ou .xml são permitidos.")
        return tracado
    

class FormularioPA(forms.ModelForm):
    class Meta:
        model = MedicaoPA
        fields = ['idade', 'peso', 'sexo', 'altura', 'pa_sistolica', 'pa_diastolica']
        widgets = {
            'idade': forms.NumberInput(attrs={'min': 1, 'max': 17, 'class': 'form-control'}),
            'sexo': forms.Select(attrs={'class': 'form-control'}),
            'altura': forms.NumberInput(attrs={'step': '0.1', 'class': 'form-control'}),
            'peso': forms.NumberInput(attrs={'class': 'form-control'}),
            'pa_sistolica': forms.NumberInput(attrs={'class': 'form-control'}),
            'pa_diastolica': forms.NumberInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'idade': 'Idade (1-17 anos)',
            'sexo': 'Sexo',
            'altura': 'Altura (cm)',
            'pa_sistolica': 'PA Sistólica (mmHg)',
            'pa_diastolica': 'PA Diastólica (mmHg)',
        }

    def clean(self):
        cleaned_data = super().clean()
        idade = cleaned_data.get('idade')
        altura = cleaned_data.get('altura')
        pa_sistolica = cleaned_data.get('pa_sistolica')
        pa_diastolica = cleaned_data.get('pa_diastolica')
        if idade and not (1 <= idade <= 17):
            raise forms.ValidationError("Idade deve estar entre 1 e 17 anos.")
        if altura and not (50 <= altura <= 200):
            raise forms.ValidationError("Altura deve estar entre 50 e 200 cm.")
        if pa_sistolica and not (50 <= pa_sistolica <= 200):
            raise forms.ValidationError("PA sistólica deve estar entre 50 e 200 mmHg.")
        if pa_diastolica and not (30 <= pa_diastolica <= 120):
            raise forms.ValidationError("PA diastólica deve estar entre 30 e 120 mmHg.")
        return cleaned_data