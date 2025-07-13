from django.db import models
import math
from django.contrib.auth.models import User
from django.utils import timezone
import uuid


class ECG(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    paciente = models.ForeignKey('pacientes.Paciente', on_delete=models.CASCADE)
    medico = models.ForeignKey('profissionais.Medico', on_delete=models.CASCADE)
    peso = models.FloatField('Peso (kg)', null=True, blank=True)
    altura = models.FloatField('Altura (cm)', null=True, blank=True)
    usuario = models.ForeignKey('auth.User', on_delete=models.CASCADE)

    data_exame = models.DateField(auto_now_add=True)
    eixo_cardiaco_angulo = models.FloatField(
        null=True, blank=True, help_text="Ângulo do eixo cardíaco em graus (manual ou calculado)",
        choices=[(-180, '-180°'), (-150, '-150°'), (-90, '-90°'), (-30, '-30°'), (0, '0°'), (30, '30°'), (90, '90°'), (150, '150°'), (180, '180°')]
    )

    ritmo = models.CharField(
        max_length=50,
        choices=[('Ritmo Sinusial', 'Ritmo Sinusial'),
                 ('Ritmo Juncial', 'Ritmo Juncial'), 
                 ('Ritmo Atrial Ectópico', 'Ritmo Atrial Ectópico'), 
                 ('Ritmo de Fibrilação Atrial', 'Ritmo de Fibrilação Atrial'),
                 ('Ritmo de Marca-Passo', 'Ritmo de Marca-Passo')],
    )
    
    fc_quadrados = models.FloatField('Nº Quadrado FC')
    pr_quadrados = models.FloatField('Nº Quadrado PR')
    qrs_quadrados = models.FloatField('Nº Quadrado QRS')
    qt_quadrados = models.FloatField('Nº Quadrado QT')

    fc = models.FloatField('Frequência Cardíaca (bpm)', null=True, blank=True)
    pr = models.FloatField('Intervalo PR (ms)', null=True, blank=True)
    qrs = models.FloatField('Intervalo QRS (ms)', null=True, blank=True)
    qt = models.FloatField('Intervalo QT (ms)', null=True, blank=True)
    qtc = models.FloatField('Intervalo QTc (ms)', null=True, blank=True)
    qtc_method = models.CharField(max_length=10, choices=[
        ('bazett', 'Bazett: QTc = QT/RR^1/2 FC>=60 OU <=90'),
        ('framingham', 'Framingham: QTc = QT + 0,154(1-RR)'),
        ('hodges', 'Hodges: QTc = QT + 1,75(FC-60) FC<60 ou FC>110')
    ])
    laudo = models.TextField('Espaço para Laudo', blank=True)

    i_amplitude_mV = models.FloatField('Amplitude Derivação I (mV)', null=True, blank=True, help_text="Amplitude da onda QRS na derivação I em mV")
    avf_amplitude_mV = models.FloatField('Amplitude Derivação aVF (mV)', null=True, blank=True, help_text="Amplitude da onda QRS na derivação aVF em mV")

    def calcular(self, update_laudo=True):
        """
        Calcula os campos automáticos e, opcionalmente, o laudo automático.
        
        Args:
            update_laudo (bool): Se True, atualiza o campo laudo; se False, preserva o laudo existente.
        """
        self.fc = None
        self.pr = None
        self.qrs = None
        self.qt = None
        self.qtc = None
        self.eixo_cardiaco = None

        if self.fc_quadrados and 1 <= self.fc_quadrados <= 50:
            self.fc = 300 / self.fc_quadrados

        if self.pr_quadrados and 1 <= self.pr_quadrados <= 10:
            self.pr = self.pr_quadrados * 40

        if self.qrs_quadrados and 1 <= self.qrs_quadrados <= 5:
            self.qrs = self.qrs_quadrados * 40

        if self.qt_quadrados and 1 <= self.qt_quadrados <= 15:
            self.qt = self.qt_quadrados * 40

        if self.qt is not None and self.fc is not None and self.fc > 0:
            rr = 60 / self.fc
            method = self.qtc_method or 'bazett'
            if method == 'bazett':
                self.qtc = self.qt / (rr ** 0.5)
            elif method == 'framingham':
                self.qtc = self.qt + 0.154 * (1 - rr)
            elif method == 'hodges':
                self.qtc = self.qt + 1.75 * (self.fc - 60)

        if self.eixo_cardiaco_angulo is None:
            if self.i_amplitude_mV is not None and self.avf_amplitude_mV is not None:
                i_amplitude = self.i_amplitude_mV
                avf_amplitude = self.avf_amplitude_mV
                if abs(i_amplitude) + abs(avf_amplitude) > 0:
                    angulo = math.atan2(avf_amplitude, i_amplitude) * (180 / math.pi)
                    angulo = 90 - angulo
                    self.eixo_cardiaco_angulo = angulo
                    if self.eixo_cardiaco_angulo > 180:
                        self.eixo_cardiaco_angulo -= 360
                    elif self.eixo_cardiaco_angulo < -180:
                        self.eixo_cardiaco_angulo += 360
                else:
                    self.eixo_cardiaco_angulo = 0
            else:
                self.eixo_cardiaco_angulo = None

        if self.eixo_cardiaco_angulo is not None:
            if -30 <= self.eixo_cardiaco_angulo <= 90:
                self.eixo_cardiaco = 'normal'
            elif -90 <= self.eixo_cardiaco_angulo < -30:
                self.eixo_cardiaco = 'desvio_esquerda'
            elif 90 < self.eixo_cardiaco_angulo <= 180 or -180 <= self.eixo_cardiaco_angulo < -90:
                self.eixo_cardiaco = 'desvio_direita'
            else:
                self.eixo_cardiaco = 'indeterminado'
        else:
            self.eixo_cardiaco = None

        if update_laudo and not self.laudo.strip():
            ref_ranges = self.get_reference_ranges()
            laudo_parts = []
            if self.ritmo:
                laudo_parts.append(f"Ritmo: {self.ritmo}")
            if self.fc is not None:
                status_fc = self.get_status(self.fc, ref_ranges['fc_ref'])
                laudo_parts.append(f"Frequência cardíaca {status_fc} ({self.fc:.0f} bpm)")
            if self.pr is not None:
                status_pr = self.get_status(self.pr, ref_ranges['pr_ref'])
                laudo_parts.append(f"Intervalo PR: {self.pr:.0f} ms ({status_pr})")
            if self.qrs is not None:
                status_qrs = self.get_status(self.qrs, ref_ranges['qrs_ref'])
                laudo_parts.append(f"Intervalo QRS: {self.qrs:.0f} ms ({status_qrs})")
            if self.qtc is not None:
                status_qtc = self.get_status(self.qtc, ref_ranges['qtc_ref'])
                laudo_parts.append(f"Intervalo QTc: {self.qtc:.0f} ms (método: {self.qtc_method}, {status_qtc})")
            if self.eixo_cardiaco_angulo is not None:
                laudo_parts.append(f"Eixo cardíaco: {self.eixo_cardiaco} ({self.eixo_cardiaco_angulo:.0f}°)")
            laudo_parts.append("Sem evidências de isquemia ou arritmia. Correlacionar com quadro clínico.")
            self.laudo = ". ".join(laudo_parts)

    def get_reference_ranges(self):
        idade = None
        sexo = None
        if self.paciente and self.paciente.data_nascimento:
            hoje = timezone.now().date()
            idade = hoje.year - self.paciente.data_nascimento.year - (
                (hoje.month, hoje.day) < (self.paciente.data_nascimento.month, self.paciente.data_nascimento.day)
            )
        if self.paciente and hasattr(self.paciente, 'sexo'):
            sexo = self.paciente.sexo.upper()

        fc_ref = (60, 100)
        pr_ref = (120, 200)
        qrs_ref = (70, 100)
        qtc_max = 450 if sexo == 'M' else 460

        if idade is not None:
            if idade < 12:
                fc_ref = (70, 120)
                qtc_max = 460
            elif 12 <= idade < 18:
                fc_ref = (60, 100)
                qtc_max = 460

        return {
            'fc_ref': fc_ref,
            'pr_ref': pr_ref,
            'qrs_ref': qrs_ref,
            'qtc_ref': (350, qtc_max),
            'idade_anos': idade,
            'sexo': sexo,
        }

    def get_status(self, value, ref_range):
        min_val, max_val = ref_range
        if value is None or min_val is None or max_val is None:
            return 'nao-calculado'
        return 'alterado' if value < min_val or value > max_val else 'normal'

    class Meta:
        db_table = 'tb_ecg'

    def __str__(self):
        return f"ECG - {self.paciente} - {self.data_exame}"

    def save(self, *args, calculate=True, **kwargs):
        """
        Salva o objeto ECG, chamando calcular() se necessário.
        
        Args:
            calculate (bool): Se True, chama calcular() se os campos automáticos estiverem vazios.
        """
        if calculate and (
            not self.fc or not self.pr or not self.qrs or not self.qt or not self.qtc or self.eixo_cardiaco_angulo is None
        ):
            self.calcular(update_laudo=not self.laudo.strip())
        super().save(*args, **kwargs)


class ECGAutomatico(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    titulo = models.CharField(max_length=100, unique=True)
    conteudo = models.TextField()
    categoria = models.ForeignKey('core.CategoriaMedica', on_delete=models.PROTECT, related_name='categorias')
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.titulo
    
    class Meta:
        db_table = 'tb_ecglaudo'

