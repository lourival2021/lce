from django.db import models
from django.contrib.auth.models import User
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


ESTADOS_BR = [
    ('AC', 'Acre'),
    ('AL', 'Alagoas'),
    ('AP', 'Amapá'),
    ('AM', 'Amazonas'),
    ('BA', 'Bahia'),
    ('CE', 'Ceará'),
    ('DF', 'Distrito Federal'),
    ('ES', 'Espírito Santo'),
    ('GO', 'Goiás'),
    ('MA', 'Maranhão'),
    ('MT', 'Mato Grosso'),
    ('MS', 'Mato Grosso do Sul'),
    ('MG', 'Minas Gerais'),
    ('PA', 'Pará'),
    ('PB', 'Paraíba'),
    ('PR', 'Paraná'),
    ('PE', 'Pernambuco'),
    ('PI', 'Piauí'),
    ('RJ', 'Rio de Janeiro'),
    ('RN', 'Rio Grande do Norte'),
    ('RS', 'Rio Grande do Sul'),
    ('RO', 'Rondônia'),
    ('RR', 'Roraima'),
    ('SC', 'Santa Catarina'),
    ('SP', 'São Paulo'),
    ('SE', 'Sergipe'),
    ('TO', 'Tocantins'),
]


class Endereco(models.Model):
    rua = models.CharField(max_length=100)
    numero = models.CharField(max_length=10, blank=True, null=True)  # Campo opcional
    bairro = models.CharField(max_length=100)
    cidade = models.CharField(max_length=100)
    estado = models.CharField(max_length=2, choices=ESTADOS_BR)
    cep = models.CharField(max_length=9)
    complemento = models.CharField(max_length=100, blank=True, null=True)
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.rua}, {self.numero} - {self.bairro}, {self.cidade}/{self.estado}"

    class Meta:
        db_table = 'tb_endereco'  # Nome no banco


# Classe abstrata base
class Pessoa(models.Model):
    nome = models.CharField(max_length=100)
    nome_social = models.CharField(max_length=100, blank=True, null=True, verbose_name="Nome Social")
    telefone = models.CharField(max_length=20)
    cpf = models.CharField(max_length=11, unique=True, validators=[validate_cpf])
   
    class Meta:
        abstract = True


class CategoriaMedica(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nome
   
    class Meta:
        db_table = 'tb_categoria_medica'  # Nome no banco


class Especialidade(models.Model):
    codigo = models.CharField(max_length=10, unique=True)
    nome = models.CharField(max_length=100, unique=True)
    descricao = models.TextField()
    categoria = models.ForeignKey('CategoriaMedica', on_delete=models.PROTECT, related_name='especialidades')
   
    def __str__(self):
        return self.nome
    
    class Meta:
        db_table = 'tb_especialidade'  # Nome no banco

       


