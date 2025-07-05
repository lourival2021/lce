from django.db import models
from core.models import Pessoa
from django.contrib.auth.models import User
import uuid
import re
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User, Group
from django.core.mail import send_mail


# Validação opcional para garantir apenas 11 dígitos numéricos
def validate_cpf(value):
    if not re.match(r'^\d{11}$', value):
        raise ValidationError('CPF deve conter exatamente 11 dígitos numéricos.')


class Paciente(Pessoa):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cpf = models.CharField(max_length=11, unique=True, validators=[validate_cpf])
    data_nascimento = models.DateField()
    sexo = models.CharField(
        max_length=1,
        choices=[('M', 'Masculino'), ('F', 'Feminino'), ('O', 'Outro')],
    )
    peso = models.FloatField('Peso (kg)', null=True, blank=True)
    altura = models.FloatField('Altura (cm)', null=True, blank=True)
    convenio = models.ForeignKey(
        'core.Convenio',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Convênio Médico"
    )
    historico_medico = models.TextField('Histórico do Paciente', blank=True)
    numero_carteira = models.CharField(max_length=50, unique=True)
    endereco = models.OneToOneField(
        'core.Endereco',
        on_delete=models.SET_NULL,
        null=True,
        blank=True  # <- permite que fique vazio no formulário
    )
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    empresa = models.ForeignKey(
        'usuarios.Empresa',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pacientes',
        verbose_name="Empresa/Clínica"
    )

    def save(self, *args, **kwargs):
        # Apenas salva o estado, sem criar usuário
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} - {self.cpf}"
    
    class Meta:
        db_table = 'tb_paciente'  # Nome no banco
        indexes = [
            models.Index(fields=['cpf']),
            models.Index(fields=['usuario']),
            models.Index(fields=['empresa']),
        ]