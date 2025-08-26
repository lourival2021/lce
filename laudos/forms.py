from django import forms
from django.core.exceptions import ValidationError
from .models import ECG,ECGAutomatico,MedicaoPA
import re


class LaudoForm(forms.ModelForm):
    class Meta:
        model = ECGAutomatico
        fields = ['titulo', 'conteudo']

    def clean_conteudo(self):
        conteudo = self.cleaned_data['conteudo']
        # Remove HTML tags using regex
        clean_conteudo = re.sub(r'<[^>]+>', '', conteudo)
        return clean_conteudo
    

class ECGForm(forms.ModelForm):
    class Meta:
        model = ECG
        fields = ['paciente', 'peso', 'altura', 'ritmo', 'fc', 'fc_quadrados', 'pr', 'pr_quadrados', 
                  'qrs_quadrados', 'qt_quadrados', 'qtc_method', 'eixo_cardiaco_angulo', 
                  'laudo', 'tracado_ecg', 'i_amplitude_mV', 'avf_amplitude_mV']
        widgets = {
            'laudo': forms.Textarea(attrs={'rows': 4, 'id': 'id_laudo'}),
            'paciente': forms.Select(attrs={'class': 'form-control', 'disabled': 'disabled'}),
        }

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'paciente' in self.initial:
            self.fields['paciente'].required = False
            self.fields['paciente'].disabled = True
        if 'eixo_cardiaco_angulo' in self.initial and self.initial['eixo_cardiaco_angulo'] is not None:
            self.initial['eixo_cardiaco_angulo'] = str(int(self.initial['eixo_cardiaco_angulo']))

    def clean(self):
        cleaned_data = super().clean()
        paciente = cleaned_data.get('paciente') or self.initial.get('paciente')
        ritmo = cleaned_data.get('ritmo')
        fc_quadrados = cleaned_data.get('fc_quadrados')
        pr_quadrados = cleaned_data.get('pr_quadrados')

        if not paciente:
            raise ValidationError("Paciente não selecionado.")

        # Validações de ritmo
        if ritmo == 'Ritmo de Fibrilação Atrial':
            if fc_quadrados:
                raise ValidationError({
                    'fc_quadrados': "FC deve ser inserida manualmente em Fibrilação Atrial (ex.: contar QRS em 6 s × 10)."
                })
            if pr_quadrados:
                raise ValidationError({
                    'pr_quadrados': "O intervalo PR não é mensurável em Fibrilação Atrial."
                })

        if ritmo == 'Ritmo de Marca-Passo':
            if fc_quadrados or pr_quadrados:
                raise ValidationError({
                    'fc_quadrados': "FC e PR em Ritmo de Marca-Passo dependem do dispositivo. Insira valores manualmente, se necessário.",
                    'pr_quadrados': "FC e PR em Ritmo de Marca-Passo dependem do dispositivo. Insira valores manualmente, se necessário."
                })

        cleaned_data['paciente'] = paciente
        return cleaned_data

    def clean_tracado_ecg(self):
        tracado = self.cleaned_data.get('tracado_ecg')
        if tracado and not tracado.name.endswith(('.jpg', '.png', '.pdf', '.xml')):
            raise ValidationError("Apenas arquivos .jpg, .png, .pdf ou .xml são permitidos.")
        return tracado


class FormularioPA(forms.ModelForm):
    class Meta:
        model = MedicaoPA
        fields = ['peso', 'altura', 'pa_sistolica', 'pa_diastolica']
        widgets = {
            'altura': forms.NumberInput(attrs={'step': '0.1', 'class': 'form-control'}),
            'peso': forms.NumberInput(attrs={'class': 'form-control'}),
            'pa_sistolica': forms.NumberInput(attrs={'class': 'form-control'}),
            'pa_diastolica': forms.NumberInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'altura': 'Altura (cm)',
            'pa_sistolica': 'PA Sistólica (mmHg)',
            'pa_diastolica': 'PA Diastólica (mmHg)',
        }
        error_messages = {
            'altura': {'required': 'Informe a altura (cm).'},
            'peso': {'required': 'Informe o peso (kg).'},
            'pa_sistolica': {'required': 'Informe a pressão sistólica.'},
            'pa_diastolica': {'required': 'Informe a pressão diastólica.'},
        }

    def clean(self):
        cleaned_data = super().clean()
        altura = cleaned_data.get('altura')
        pa_sistolica = cleaned_data.get('pa_sistolica')
        pa_diastolica = cleaned_data.get('pa_diastolica')

        if altura and not (50 <= altura <= 200):
            self.add_error('altura', "Altura deve estar entre 50 e 200 cm.")
        if pa_sistolica and not (50 <= pa_sistolica <= 200):
            self.add_error('pa_sistolica', "PA sistólica deve estar entre 50 e 200 mmHg.")
        if pa_diastolica and not (30 <= pa_diastolica <= 120):
            self.add_error('pa_diastolica', "PA diastólica deve estar entre 30 e 120 mmHg.")

        return cleaned_data
