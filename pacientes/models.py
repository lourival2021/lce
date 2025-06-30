from django.db import models
from core.models import Pessoa
from django.contrib.auth.models import User
import uuid
import re
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User, Group
from django.core.mail import send_mail
import secrets
import string

def generate_temp_password(length=12):
    """Gera uma senha temporária segura com o comprimento especificado."""
    characters = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(characters) for _ in range(length))

def validate_cpf(value):
    """Valida o formato e os dígitos verificadores do CPF."""
    # Verifica o formato xxx.xxx.xxx-xx
    pattern = r'^\d{3}\.\d{3}\.\d{3}-\d{2}$'
    if not re.match(pattern, value):
        raise ValidationError('CPF deve estar no formato xxx.xxx.xxx-xx.')

    # Remove pontos e traços para validação
    cpf = re.sub(r'[.-]', '', value)

    # Verifica se todos os dígitos são iguais (ex.: 111.111.111-11 é inválido)
    if cpf == cpf[0] * 11:
        raise ValidationError('CPF inválido.')

    # Validação dos dígitos verificadores
    def calcular_digito(cpf, peso):
        soma = sum(int(cpf[i]) * peso[i] for i in range(len(peso)))
        resto = soma % 11
        return 0 if resto < 2 else 11 - resto

    pesos_primeiro = [10, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos_segundo = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2]

    primeiro_digito = calcular_digito(cpf, pesos_primeiro)
    segundo_digito = calcular_digito(cpf, pesos_segundo)

    if not (int(cpf[9]) == primeiro_digito and int(cpf[10]) == segundo_digito):
        raise ValidationError('CPF inválido.')

    return value


# Paciente (com dados clínicos e pessoais)
class Paciente(Pessoa):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    #cpf = models.CharField(max_length=14, unique=True)
    cpf = models.CharField(max_length=14, unique=True, validators=[validate_cpf])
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
        if not self.usuario:
            username = re.sub(r'[.-]', '', self.cpf)
            temp_password = generate_temp_password()  # Função definida anteriormente
            user = User.objects.create_user(
                username=username,
                email=self.email,
                password=temp_password,
            )
            paciente_group, _ = Group.objects.get_or_create(name='Pacientes')
            user.groups.add(paciente_group)
            self.usuario = user
            # Enviar e-mail com senha temporária
            send_mail(
                'Bem-vindo ao Sistema',
                f'Sua senha temporária: {temp_password}',
                'seu-email@dominio.com',
                [self.email],
                fail_silently=False,
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} - {self.cpf}"
    
    class Meta:
        db_table = 'tb_paciente'  # Nome no banco
        indexes = [models.Index(fields=['cpf'])]