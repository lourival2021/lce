from django.db import models
from django.contrib.auth.models import User
from core.models import Pessoa
import uuid
from django.core.exceptions import ValidationError
import re

# Validação opcional para garantir apenas 11 dígitos numéricos
def validate_cpf(value):
    if not re.match(r'^\d{11}$', value):
        raise ValidationError('CPF deve conter exatamente 11 dígitos numéricos.')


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
