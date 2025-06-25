from django.db import models
from core.models import Pessoa
from django.contrib.auth.models import User
import uuid


# Paciente (com dados clínicos e pessoais)
class Paciente(Pessoa):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cpf = models.CharField(max_length=14, unique=True)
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

    def __str__(self):
        return f"{self.nome} - {self.cpf}"

    
    class Meta:
        db_table = 'tb_paciente'  # Nome no banco