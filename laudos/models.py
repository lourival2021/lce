from django.db import models
import math
from django.contrib.auth.models import User
from django.utils import timezone
import uuid
from django.core.exceptions import ValidationError
import os
import math
from django.contrib import messages
import logging
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from .utils import calcular

logger = logging.getLogger(__name__)


def get_foto_path(instance, filename):
    ext = filename.split('.')[-1]
    user = instance.usuario
    user_id = user.id

    # Se for uma criação (sem pk), gera nome único
    if not instance.pk:
        filename = f"tracado_ecg_{user_id}_{uuid.uuid4().hex[:8]}.{ext}"
    # Se for uma atualização, usa o mesmo nome baseado no pk
    else:
        filename = f"tracado_ecg_{user_id}.{ext}"

    return os.path.join('tracado_ecg', filename)


def validate_image_size(value):
    max_size_kb = 50  # Limite de 50 KB
    if value.size > max_size_kb * 1024:
        raise ValidationError(f'O tamanho da imagem não pode exceder {max_size_kb} KB. Tamanho atual: {value.size / 1024:.2f} KB.')


def get_foto_path(instance, filename):
    return f'ecg_tracados/{instance.paciente.id}/{filename}'

def validate_image_size(value):
    max_size = 50 * 1024 * 1024  # 50 MB
    if value.size > max_size:
        raise ValidationError(f"O arquivo deve ter no máximo 50 MB.")


class ECG(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    paciente = models.ForeignKey('pacientes.Paciente', on_delete=models.CASCADE)
    peso = models.FloatField('Peso (kg)')
    altura = models.FloatField('Altura (cm)')
    usuario = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    data_exame = models.DateField(auto_now_add=True)
    eixo_cardiaco_angulo = models.FloatField(
        help_text="Ângulo do eixo cardíaco em graus (manual ou calculado)",
        choices=[(-180, '-180°'), (-150, '-150°'), (-90, '-90°'), (-30, '-30°'), 
                 (0, '0°'), (30, '30°'), (90, '90°'), (150, '150°'), (180, '180°')]
    )
    ritmo = models.CharField(
        max_length=50,
        choices=[
            ('Ritmo Sinusial', 'Ritmo Sinusial'),
            ('Ritmo Juncial', 'Ritmo Juncial'),
            ('Ritmo Atrial Ectópico', 'Ritmo Atrial Ectópico'),
            ('Ritmo de Fibrilação Atrial', 'Ritmo de Fibrilação Atrial'),
            ('Ritmo de Marca-Passo', 'Ritmo de Marca-Passo'),
        ],
    )
    tracado_ecg = models.FileField(
        upload_to=get_foto_path,
        null=True,
        blank=True,
        help_text="Upload do traçado ECG (imagens ou dados compatíveis)",
        validators=[validate_image_size]
    )
    fc_quadrados = models.FloatField(
        'Nº Quadrado FC',
        help_text="Entre 7.5 e 25 quadrados (60-200 bpm).",
        validators=[
            MinValueValidator(7.5, message="O número de quadrados para FC deve corresponder a 60-200 bpm (7.5-25 quadrados)."),
            MaxValueValidator(25, message="O número de quadrados para FC deve corresponder a 60-200 bpm (7.5-25 quadrados).")
        ],
        blank=True,
        null=True
    )
    pr_quadrados = models.FloatField(
        'Nº Quadrado PR',
        help_text="Entre 2.5 e 5 quadrados (100-200 ms).",
        validators=[
            MinValueValidator(2.5, message="O número de quadrados para PR deve corresponder a 100-200 ms (2.5-5 quadrados)."),
            MaxValueValidator(5, message="O número de quadrados para PR deve corresponder a 100-200 ms (2.5-5 quadrados).")
        ],
        blank=True,
        null=True
    )
    qrs_quadrados = models.FloatField(
        'Nº Quadrado QRS',
        help_text="Entre 1.5 e 2.5 quadrados (60-100 ms).",
        validators=[
            MinValueValidator(1.5, message="O número de quadrados para QRS deve corresponder a 60-100 ms (1.5-2.5 quadrados)."),
            MaxValueValidator(2.5, message="O número de quadrados para QRS deve corresponder a 60-100 ms (1.5-2.5 quadrados).")
        ]
    )
    qt_quadrados = models.FloatField(
        'Nº Quadrado QT',
        help_text="Entre 8.75 e 11.5 quadrados (350-460 ms).",
        validators=[
            MinValueValidator(8.75, message="O número de quadrados para QT deve corresponder a 350-460 ms (8.75-11.5 quadrados)."),
            MaxValueValidator(11.5, message="O número de quadrados para QT deve corresponder a 350-460 ms (8.75-11.5 quadrados).")
        ]
    )
    fc = models.FloatField('FC (bpm)', null=True, help_text="Contar QRS em 6 segundos e multiplicar por 10 (ex.: 8 QRS → 80 bpm).", blank=True)
    pr = models.FloatField('PR (ms)', null=True, help_text="Entre 100 e 200 ms.", blank=True)
    qrs = models.FloatField('QRS (ms)', null=True, blank=True)
    qt = models.FloatField('QT (ms)', null=True, blank=True)
    qtc = models.FloatField('QTc (ms)', null=True, blank=True)
    qtc_method = models.CharField(
        max_length=10,
        help_text="Escolha a fórmula: Bazett (ideal 60-90 bpm), Framingham (ampla faixa), Hodges (<60 ou >110 bpm).",
        choices=[
            ('bazett', 'Bazett: QTc = QT/RR^1/2 FC>=60 OU <=90'),
            ('framingham', 'Framingham: QTc = QT + 0,154(1-RR)'),
            ('hodges', 'Hodges: QTc = QT + 1,75(FC-60) FC<60 ou FC>110'),
        ]
    )
    laudo = models.TextField('Espaço para Laudo', blank=True)
    ativo = models.BooleanField(default=True)
    i_amplitude_mV = models.FloatField(
        'Amplitude Derivação I (mV)', null=True, blank=True, 
        help_text="Amplitude da onda QRS na derivação I em mV"
    )
    avf_amplitude_mV = models.FloatField(
        'Amplitude Derivação aVF (mV)', null=True, blank=True, 
        help_text="Amplitude da onda QRS na derivação aVF em mV"
    )

    def clean(self):
        """Validações no nível do modelo."""
        if self.ritmo == 'Ritmo de Fibrilação Atrial':
            if self.fc_quadrados:
                raise ValidationError({
                    'fc_quadrados': "FC deve ser inserida manualmente em Fibrilação Atrial (ex.: contar QRS em 6 s × 10)."
                })
            if self.pr_quadrados:
                raise ValidationError({
                    'pr_quadrados': "O intervalo PR não é mensurável em Fibrilação Atrial."
                })
        if self.ritmo == 'Ritmo de Marca-Passo':
            if self.fc_quadrados or self.pr_quadrados:
                raise ValidationError({
                    'fc_quadrados': "FC e PR em Ritmo de Marca-Passo dependem do dispositivo. Insira valores manualmente, se necessário.",
                    'pr_quadrados': "FC e PR em Ritmo de Marca-Passo dependem do dispositivo. Insira valores manualmente, se necessário."
                })

    def save(self, *args, calculate=True, **kwargs):
        """Salva o objeto ECG, chamando calcular() se necessário."""
        self.clean()  # Executa validações do modelo
        if calculate and (
            not self.fc or not self.pr or not self.qrs or not self.qt or 
            not self.qtc or self.eixo_cardiaco_angulo is None
        ):
            calcular(self, update_laudo=not self.laudo.strip())
        super().save(*args, **kwargs)

        # Verifica se é uma atualização do traçado
        if self.pk:
            try:
                old_instance = ECG.objects.get(pk=self.pk)
                if old_instance.tracado_ecg and hasattr(old_instance.tracado_ecg, 'path') and \
                   os.path.isfile(old_instance.tracado_ecg.path):
                    if not self.tracado_ecg or old_instance.tracado_ecg.path != self.tracado_ecg.path:
                        try:
                            os.remove(old_instance.tracado_ecg.path)
                        except Exception as e:
                            logger.error(f"Erro ao remover arquivo antigo {old_instance.tracado_ecg.path}: {e}")
            except ECG.DoesNotExist:
                pass

    def delete(self, *args, **kwargs):
        """Remove o arquivo associado ao tracado_ecg antes de deletar o objeto."""
        if self.tracado_ecg and os.path.isfile(self.tracado_ecg.path):
            try:
                os.remove(self.tracado_ecg.path)
            except Exception as e:
                logger.error(f"Erro ao remover arquivo {self.tracado_ecg.path}: {e}")
        super().delete(*args, **kwargs)

    class Meta:
        db_table = 'tb_ecg'

    def __str__(self):
        status = "Ativo" if self.ativo else "Inativo"
        return f"ECG - {self.paciente} - {self.data_exame} ({status})"
    

class ECGAutomatico(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    titulo = models.CharField(max_length=100, unique=True)
    conteudo = models.TextField()
    categoria = models.ForeignKey('core.CategoriaMedica', default=1, on_delete=models.PROTECT, related_name='categorias')
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.titulo
    
    class Meta:
        db_table = 'tb_ecglaudo'


class MedicaoPA(models.Model):
    OPCOES_SEXO = [
        ('M', 'Masculino'),
        ('F', 'Feminino'),
    ]
    paciente = models.ForeignKey('pacientes.Paciente', on_delete=models.CASCADE, null=True, blank=True)
    altura = models.FloatField(
        help_text="Altura entre 50 e 250cm",
        validators=[
            MinValueValidator(50, message="A altura deve ser no mínimo 50 cm."),
            MaxValueValidator(250, message="A altura deve ser no máximo 250 cm.")
        ]
    )
    peso = models.FloatField(
        null=True, blank=True,
        help_text="Peso entre 2 e 300kg",
        validators=[
            MinValueValidator(2, message="O peso deve ser no mínimo 2 kg."),
            MaxValueValidator(300, message="O peso deve ser no máximo 300 kg.")
        ]
    )
    imc = models.FloatField(null=True, blank=True)
    pa_sistolica = models.IntegerField(
        help_text="Pressão sistólica entre 50 e 300mmHg",
        validators=[
            MinValueValidator(50, message="A pressão sistólica deve ser no mínimo 50 mmHg."),
            MaxValueValidator(300, message="A pressão sistólica deve ser no máximo 300 mmHg.")
        ]
    )
    pa_diastolica = models.IntegerField(
        help_text="Pressão diastólica entre 30 e 200mmHg",
        validators=[
            MinValueValidator(30, message="A pressão diastólica deve ser no mínimo 30 mmHg."),
            MaxValueValidator(200, message="A pressão diastólica deve ser no máximo 200 mmHg.")
        ]
    )
    percentil_altura = models.FloatField(null=True, blank=True)  # Percentil de altura
    percentil_sistolica = models.FloatField(null=True, blank=True)  # Percentil de PA sistólica
    percentil_diastolica = models.FloatField(null=True, blank=True)  # Percentil de PA diastólica
    percentil_imc = models.FloatField(null=True, blank=True)  # Percentil de IMC (novo campo)
    criado_em = models.DateTimeField(auto_now_add=True)  # Data de criação do registro
    ativo = models.BooleanField(default=True)

    def __str__(self):
        status = "Ativo" if self.ativo else "Inativo"
        return f"Medição de PA para {self.get_sexo_display()} de {self.idade} anos {status})"
    
    class Meta:
        db_table = 'tb_medicaopa'