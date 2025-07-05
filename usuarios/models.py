from django.db import models
from django.contrib.auth.models import User
import os
from uuid import uuid4
from django.utils.text import slugify
import uuid
from django.core.exceptions import ValidationError
import re

# Validação para CNPJ (14 dígitos numéricos)
def validate_cnpj(value):
    if not re.match(r'^\d{14}$', value):
        raise ValidationError('CNPJ deve conter exatamente 14 dígitos numéricos.')


def get_logo_path(instance, filename):
    ext = filename.split('.')[-1]
    nome_empresa = slugify(instance.nome or "empresa")

    # Se ainda não tiver ID, gera nome aleatório
    if not instance.id:
        filename = f"logo_{nome_empresa}_{uuid4().hex[:8]}.{ext}"
    else:
        filename = f"logo_{nome_empresa}_{instance.id}.{ext}"

    return os.path.join('logos', filename)


def get_foto_path(instance, filename):
    ext = filename.split('.')[-1]
    user = instance.usuario
    user_id = user.id

    if not instance.pk:
        filename = f"foto_{user_id}_{uuid.uuid4().hex[:8]}.{ext}"
    else:
        filename = f"foto_{user_id}.{ext}"

    return os.path.join('perfis', filename)

def validate_image_size(value):
    max_size_kb = 50  # Limite de 50 KB
    if value.size > max_size_kb * 1024:
        raise ValidationError(f'O tamanho da imagem não pode exceder {max_size_kb} KB. Tamanho atual: {value.size / 1024:.2f} KB.')
    
#######################################################################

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

class Empresa(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome = models.CharField(max_length=100)
    razao_social = models.CharField(max_length=100, unique=True)
    cnpj = models.CharField(max_length=14, unique=True, validators=[validate_cnpj])
    rua = models.CharField(max_length=100)
    numero = models.CharField(max_length=10)
    bairro = models.CharField(max_length=100)
    cidade = models.CharField(max_length=100)
    estado = models.CharField(max_length=2, choices=ESTADOS_BR)
    cep = models.CharField(max_length=9)
    complemento = models.CharField(max_length=100, blank=True, null=True)
    telefone = models.CharField(max_length=20)
    email = models.EmailField(unique=True)
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)

    # Campo para a logo da empresa com validação de tamanho
    logo = models.ImageField(
        upload_to=get_logo_path,
        blank=True,
        null=True,
        validators=[validate_image_size]  # Adiciona o validador de 50 KB
    )
    def clean(self):
        # Verifica se já existe um nome fantasia igual
        if Empresa.objects.filter(nome=self.nome).exclude(pk=self.pk).exists():
            raise ValidationError(
                {'nome': 'Este nome fantasia já está em uso. Considere adicionar um diferencial.'}
            )

    def save(self, *args, **kwargs):
        # Deleta o logo antigo se for alterado
        if self.pk:
            old = Empresa.objects.filter(pk=self.pk).first()
            if old and old.logo != self.logo and old.logo and os.path.isfile(old.logo.path):
                os.remove(old.logo.path)
        super().save(*args, **kwargs)


    def __str__(self):
        return f"{self.nome}"

    class Meta:
        db_table = 'tb_empresa'  # Nome no banco


class Perfil(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    data_nascimento = models.DateField(blank=True, null=True, verbose_name="Data de Nascimento")
    bio = models.TextField(blank=True, null=True, verbose_name="Biografia")
    foto = models.ImageField(
        upload_to=get_foto_path,
        blank=True,
        null=True,
        verbose_name="Foto de Perfil",
        validators=[validate_image_size]
    )

    def save(self, *args, **kwargs):
        # Deleta a foto antiga se for diferente
        if self.pk:
            old = Perfil.objects.filter(pk=self.pk).first()
            if old and old.foto != self.foto and old.foto and os.path.isfile(old.foto.path):
                os.remove(old.foto.path)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Perfil de {self.usuario.username}"

    class Meta:
        db_table = 'tb_perfil'
