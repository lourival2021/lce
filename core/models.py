from django.db import models
from django.contrib.auth.models import User
import uuid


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
    numero = models.CharField(max_length=10)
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
    telefone = models.CharField(max_length=20)
    email = models.EmailField(unique=True)
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
   
    class Meta:
        abstract = True
        db_table = 'tb_pessoa'  # Nome no banco


class CategoriaMedica(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nome
   
    class Meta:
        db_table = 'tb_categoria_medica'  # Nome no banco


class CategoriaConvenio(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nome
   
    class Meta:
        db_table = 'tb_categoria_convenio'  # Nome no banco

    
class Especialidade(models.Model):
    codigo = models.CharField(max_length=10, unique=True)
    nome = models.CharField(max_length=100, unique=True)
    descricao = models.TextField()
    categoria = models.ForeignKey('CategoriaMedica', on_delete=models.PROTECT, related_name='especialidades')
   
    def __str__(self):
        return self.nome
    
    class Meta:
        db_table = 'tb_especialidade'  # Nome no banco


class Convenio(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome = models.CharField(max_length=100, unique=True)
     #CRIADO TB_CONVENIO_CATEGORIA PELA RELAÇÃO ManyToManyField
    categoria = models.ManyToManyField(
        'CategoriaConvenio',
        related_name='convenios',
        verbose_name='Categorias do Convênio',
        blank=True
    )
    cnpj = models.CharField(max_length=18, unique=True)
    telefone = models.CharField(max_length=20)
    email = models.EmailField(unique=True)
    endereco = models.OneToOneField(
        'Endereco',
        on_delete=models.SET_NULL,
        null=True,
        blank=True  # <- permite que fique vazio no formulário
    )
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.nome
    
    class Meta:
        db_table = 'tb_convenio'  # Nome no banco


class Compromisso(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    medico = models.ForeignKey('profissionais.Medico', on_delete=models.CASCADE, related_name='compromissos')
    empresa = models.ForeignKey('usuarios.Empresa', on_delete=models.SET_NULL, null=True, blank=True, related_name='compromissos')
    paciente = models.ForeignKey('pacientes.Paciente', on_delete=models.CASCADE, related_name='compromissos')
    data_inicio = models.DateTimeField()
    data_fim = models.DateTimeField()
    titulo = models.CharField(max_length=200, default="Consulta")
    descricao = models.TextField(blank=True, null=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.titulo} - {self.paciente.nome} ({self.data_inicio})"

    class Meta:
        db_table = 'tb_compromisso'
        indexes = [
            models.Index(fields=['medico', 'data_inicio']),
            models.Index(fields=['paciente']),
        ]
       


