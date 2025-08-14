from django.db import models
from core.models import Pessoa
from django.contrib.auth.models import User
import uuid

class TenantQuerySet(models.QuerySet):
    def for_tenant(self, perfil):
        """Filtra objetos pelo perfil (tenant)."""
        return self.filter(perfil=perfil)

class Paciente(Pessoa):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(max_length=254, unique=True, null=True, blank=True)
    data_nascimento = models.DateField()
    sexo = models.CharField(
        max_length=1,
        choices=[('M', 'Masculino'), ('F', 'Feminino'), ('O', 'Outro')],
    )
    historico_medico = models.TextField('Histórico do Paciente', blank=True)
    endereco = models.OneToOneField(
        'core.Endereco',
        on_delete=models.SET_NULL,
        null=True,
        blank=True  # <- permite que fique vazio no formulário
    )
    perfil = models.ForeignKey(
        'usuarios.Perfil',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pacientes',
        verbose_name="Perfil/Clínica"
    )
    objects = TenantQuerySet.as_manager()
    ativo = models.BooleanField(default=True) 

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

    def __str__(self):
        status = "Ativo" if self.ativo else "Inativo"
        return f"{self.nome} - {self.cpf} ({status})"
    
    class Meta:
        db_table = 'tb_paciente'  # Nome no banco
        indexes = [
            models.Index(fields=['cpf']),
            models.Index(fields=['perfil']),
            models.Index(fields=['email']),
            models.Index(fields=['ativo']),
        ]