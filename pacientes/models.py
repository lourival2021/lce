from django.db import models
from core.models import Pessoa
from django.contrib.auth.models import User
import uuid
import re
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User, Group
from django.core.mail import send_mail


def validate_cpf(value):
    """
    Valida se o CPF é válido de acordo com os dígitos verificadores.
    """
    # Remove qualquer caractere que não seja número
    cpf = re.sub(r'[^0-9]', '', value)

    # Verifica se tem 11 dígitos
    if len(cpf) != 11:
        raise ValidationError('CPF deve conter exatamente 11 dígitos numéricos.')

    # Verifica se todos os dígitos são iguais (ex: 11111111111)
    if cpf == cpf[0] * 11:
        raise ValidationError('CPF inválido.')

    # Cálculo dos dois dígitos verificadores
    def calcular_digito(cpf_parcial):
        soma = sum(int(digito) * peso for digito, peso in zip(cpf_parcial, range(len(cpf_parcial)+1, 1, -1)))
        resto = soma % 11
        return '0' if resto < 2 else str(11 - resto)

    primeiro_digito = calcular_digito(cpf[:9])
    segundo_digito = calcular_digito(cpf[:9] + primeiro_digito)

    if cpf[-2:] != primeiro_digito + segundo_digito:
        raise ValidationError('CPF inválido.')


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