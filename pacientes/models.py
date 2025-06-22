from django.db import models
from core.models import Pessoa
from django.contrib.auth.models import User


# Paciente (com dados clínicos e pessoais)
class Paciente(Pessoa):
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
    numero_carteira = models.CharField(max_length=50, blank=True, null=True)
    endereco = models.OneToOneField(
        'core.Endereco',
        on_delete=models.SET_NULL,
        null=True,
        blank=True  # <- permite que fique vazio no formulário
    )
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.nome
    
    class Meta:
        db_table = 'tb_paciente'  # Nome no banco