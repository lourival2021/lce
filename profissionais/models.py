from django.db import models
from django.contrib.auth.models import User
from core.models import Pessoa
import uuid
from django.core.exceptions import ValidationError
import re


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



# Funcionário (pessoa física com cargo)
class Funcionario(Pessoa):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cpf = models.CharField(max_length=11, unique=True, validators=[validate_cpf])
    cargo = models.CharField(max_length=50)
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.nome
    
    class Meta:
        db_table = 'tb_funcionario'  # Nome no banco


class Medico(Pessoa):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cpf = models.CharField(max_length=11, unique=True, validators=[validate_cpf])
    crm = models.CharField(max_length=20, unique=True)
    especialidade = models.ForeignKey(
        'core.Especialidade',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Especialidade Médica"
    )
    endereco = models.OneToOneField(
        'core.Endereco',
        on_delete=models.SET_NULL,
        null=True,
        blank=True  # <- permite que fique vazio no formulário
    )
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    
    def __str__(self):
        return f"{self.nome} ({self.especialidade})"
    
    class Meta:
        db_table = 'tb_medico'  # Nome no banco



