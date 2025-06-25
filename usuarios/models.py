from django.db import models
from django.contrib.auth.models import User
import os
from uuid import uuid4
from django.utils.text import slugify
import uuid

def get_logo_path(instance, filename):
    ext = filename.split('.')[-1]
    nome_empresa = slugify(instance.nome or "empresa")

    # Se ainda não tiver ID, gera nome aleatório
    if not instance.id:
        filename = f"logo_{nome_empresa}_{uuid4().hex[:8]}.{ext}"
    else:
        filename = f"logo_{nome_empresa}_{instance.id}.{ext}"

    return os.path.join('logos', filename)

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
    razao_social = models.CharField(max_length=100)
    cnpj = models.CharField(max_length=18)
    rua = models.CharField(max_length=100)
    numero = models.CharField(max_length=10)
    bairro = models.CharField(max_length=100)
    cidade = models.CharField(max_length=100)
    estado = models.CharField(max_length=2, choices=ESTADOS_BR)
    cep = models.CharField(max_length=9)
    complemento = models.CharField(max_length=100, blank=True, null=True)
    telefone = models.CharField(max_length=20)
    email = models.EmailField()
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)

    # Campo para a logo da empresa
    logo = models.ImageField(upload_to=get_logo_path, blank=True, null=True)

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
