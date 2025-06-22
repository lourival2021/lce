from django import forms
from .models import ECG
from django.utils import timezone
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
        fields = ['paciente', 'medico', 'ritmo', 'fc_quadrados', 'pr_quadrados', 
                  'qrs_quadrados', 'qt_quadrados', 'qtc_method', 'i_amplitude_mV','avf_amplitude_mV', 'eixo_cardiaco_angulo','laudo']
        widgets = {
            'laudo': forms.Textarea(attrs={
                'rows': 4,
                'id': 'id_laudo',  # forçando o id
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        ecg_instance = ECG(**cleaned_data)
        ecg_instance.calcular()

        # Validação de entrada
        if cleaned_data.get('qt_quadrados') and cleaned_data['qt_quadrados'] > 15:
            raise ValidationError("O número de quadrados para QT deve ser entre 1 e 15.")
        if cleaned_data.get('fc_quadrados') and cleaned_data['fc_quadrados'] > 50:
            raise ValidationError("O número de quadrados para FC deve ser entre 1 e 50.")

        # Preenchimento dos campos calculados
        cleaned_data['fc'] = ecg_instance.fc
        cleaned_data['pr'] = ecg_instance.pr
        cleaned_data['qrs'] = ecg_instance.qrs
        cleaned_data['qt'] = ecg_instance.qt
        cleaned_data['qtc'] = ecg_instance.qtc
        cleaned_data['laudo'] = ecg_instance.laudo

        # Ajuste para usar data_nascimento e sexo do Paciente
        if cleaned_data.get('paciente'):
            paciente = cleaned_data['paciente']
            data_nascimento = paciente.data_nascimento
            sexo = paciente.sexo
            if data_nascimento:
                today = timezone.now().date()
                diff = today - data_nascimento
                days = diff.days
                years = days // 365
                cleaned_data['idade_anos'] = years

                # Tabela de referência baseada nas diretrizes SBC/AHA
                if years < 1:
                    if days <= 30:  # RN
                        fc_ref = (120, 160)
                        pr_ref = (80, 110)
                        qrs_ref = (40, 70)
                        qtc_ref = (0, 490) if sexo == 'M' else (0, 500)
                    else:  # Lactente
                        fc_ref = (80, 140)
                        pr_ref = (90, 130)
                        qrs_ref = (50, 80)
                        qtc_ref = (0, 470) if sexo == 'M' else (0, 480)
                elif 1 <= years <= 3:
                    fc_ref = (80, 130)
                    pr_ref = (100, 150)
                    qrs_ref = (60, 90)
                    qtc_ref = (0, 460) if sexo == 'M' else (0, 470)
                elif 4 <= years <= 6:
                    fc_ref = (75, 115)
                    pr_ref = (100, 160)
                    qrs_ref = (60, 90)
                    qtc_ref = (0, 460) if sexo == 'M' else (0, 470)
                elif 7 <= years <= 11:
                    fc_ref = (70, 110)
                    pr_ref = (110, 170)
                    qrs_ref = (60, 90)
                    qtc_ref = (0, 460) if sexo == 'M' else (0, 470)
                elif 12 <= years <= 18:
                    fc_ref = (60, 100)
                    pr_ref = (120, 180)
                    qrs_ref = (70, 100)
                    qtc_ref = (0, 450) if sexo == 'M' else (0, 460)
                else:  # Adultos
                    fc_ref = (60, 100)
                    pr_ref = (120, 200) if sexo == 'M' else (120, 210)
                    qrs_ref = (70, 110) if sexo == 'M' else (70, 105)
                    qtc_ref = (0, 450) if sexo == 'M' else (0, 460)

                # Aplicação dos valores nos campos do form
                cleaned_data['fc_ref'] = f"{fc_ref[0]}-{fc_ref[1]} bpm"
                cleaned_data['pr_ref'] = f"{pr_ref[0]}-{pr_ref[1]} ms"
                cleaned_data['qrs_ref'] = f"{qrs_ref[0]}-{qrs_ref[1]} ms"
                cleaned_data['qtc_ref'] = f"{qtc_ref[0]}-{qtc_ref[1]} ms"

                # Comparação dos valores obtidos com os de referência
                cleaned_data['fc_status'] = 'normal' if cleaned_data.get('fc') and fc_ref[0] <= cleaned_data['fc'] <= fc_ref[1] else 'anomaly' if cleaned_data.get('fc') else None
                cleaned_data['pr_status'] = 'normal' if cleaned_data.get('pr') and pr_ref[0] <= cleaned_data['pr'] <= pr_ref[1] else 'anomaly' if cleaned_data.get('pr') else None
                cleaned_data['qrs_status'] = 'normal' if cleaned_data.get('qrs') and qrs_ref[0] <= cleaned_data['qrs'] <= qrs_ref[1] else 'anomaly' if cleaned_data.get('qrs') else None
                cleaned_data['qtc_status'] = 'normal' if cleaned_data.get('qtc') and qtc_ref[0] <= cleaned_data['qtc'] <= qtc_ref[1] else 'anomaly' if cleaned_data.get('qtc') else None

        return cleaned_data

    #def save(self, *args, **kwargs):
      #  instance = super().save(commit=False)
        #instance.data_exame = timezone.now().date()
        #instance.calcular()
        #instance.save()
        #return instance