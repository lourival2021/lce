from django.db import models
from django.contrib.auth.models import User
import os
from uuid import uuid4
from django.utils.text import slugify
import uuid
from django.core.exceptions import ValidationError
import re
from django.utils import timezone
from django.conf import settings
from core.models import Pessoa
import logging

logger = logging.getLogger(__name__)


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


def validate_cnpj(value):
    """
    Valida se o CNPJ é válido de acordo com os dígitos verificadores.
    """
    # Remove tudo que não for número
    cnpj = re.sub(r'[^0-9]', '', value)

    if len(cnpj) != 14:
        raise ValidationError('CNPJ deve conter exatamente 14 dígitos numéricos.')

    # Verifica se todos os dígitos são iguais (ex: 11111111111111)
    if cnpj == cnpj[0] * 14:
        raise ValidationError('CNPJ inválido.')

    def calcular_digito(cnpj_parcial, pesos):
        soma = sum(int(digito) * peso for digito, peso in zip(cnpj_parcial, pesos))
        resto = soma % 11
        return '0' if resto < 2 else str(11 - resto)

    # Pesos fixos para cálculo dos dígitos
    primeiro_pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    segundo_pesos  = [6] + primeiro_pesos

    primeiro_digito = calcular_digito(cnpj[:12], primeiro_pesos)
    segundo_digito  = calcular_digito(cnpj[:12] + primeiro_digito, segundo_pesos)

    if cnpj[-2:] != primeiro_digito + segundo_digito:
        raise ValidationError('CNPJ inválido.')


def get_logo_path(instance, filename):
    ext = filename.split('.')[-1]
    nome_perfil = slugify(instance.nome or 'perfil')  # Usa 'perfil' se nome estiver vazio

    # Se ainda não tiver ID, gera nome aleatório
    if not instance.pk:  # Alterado de instance.id para instance.pk
        filename = f"logo_{nome_perfil}_{uuid4().hex[:8]}.{ext}"
    else:
        filename = f"logo_{nome_perfil}_{instance.pk}.{ext}"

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
    

class TenantQuerySet(models.QuerySet):
    def for_tenant(self, perfil):
        """
        Filtra objetos com base no perfil (tenant) fornecido.

        Args:
            perfil: Instância de Perfil usada para filtrar os objetos.

        Returns:
            QuerySet filtrado contendo apenas objetos associados ao perfil.
        """
        return self.filter(perfil=perfil)
#######################################################################

class Perfil(Pessoa):  # Certifique-se de que Pessoa esteja definido
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    crm = models.CharField(max_length=20, unique=True)
    is_profile_complete = models.BooleanField(default=False)
    especialidade = models.ForeignKey(
        'core.Especialidade',
        on_delete=models.SET_NULL,
        default=1,
        null=True,
        blank=True,
        verbose_name="Especialidade Médica"
    )
    foto = models.ImageField(
        upload_to=get_foto_path,
        blank=True,
        null=True,
        verbose_name="Foto de Perfil",
        validators=[validate_image_size],
        help_text='Dica: A imagem deve ter no máximo 50 KB e ser redimensionada aproximadamente 150x150 pixels. Use ferramentas como Paint, GIMP ou sites como TinyPNG para ajustar, se necessário.'
    )
    logo = models.ImageField(
        upload_to=get_logo_path,
        blank=True,
        null=True,
        verbose_name="Logo de Perfil",
        validators=[validate_image_size],
        help_text='Dica: A imagem deve ter no máximo 50 KB e ser redimensionada aproximadamente 150x150 pixels. Use ferramentas como Paint, GIMP ou sites como TinyPNG para ajustar, se necessário.'
    )
    endereco = models.OneToOneField(
        'core.Endereco',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    def is_complete(self):
        """
        Verifica se o perfil está completo com base nos campos obrigatórios.

        Returns:
            bool: True se todos os campos obrigatórios estiverem preenchidos, False caso contrário.
        """
        required_fields = ['nome', 'cpf', 'crm', 'telefone']
        email_filled = bool(self.usuario.email)
        fields_filled = all(getattr(self, field) for field in required_fields)
        logger.debug(f"Perfil {self.pk} - Campos obrigatórios: {fields_filled}, E-mail: {email_filled}")
        return fields_filled and email_filled

    def save(self, *args, **kwargs):
        """
        Sobrescreve o método save para deletar a foto e a logo antigas, se necessário,
        e atualizar is_profile_complete.
        """
        if self.pk:
            try:
                old = Perfil.objects.filter(pk=self.pk).first()
                # Excluir foto antiga, se necessário
                if old and old.foto and old.foto != self.foto and old.foto.name:
                    if os.path.isfile(old.foto.path):
                        os.remove(old.foto.path)
                # Excluir logo antiga, se necessário
                if old and old.logo and old.logo != self.logo and old.logo.name:
                    if os.path.isfile(old.logo.path):
                        os.remove(old.logo.path)
            except Exception as e:
                logger.error(f"Erro ao deletar arquivos antigos do perfil {self.pk}: {e}")

        self.is_profile_complete = self.is_complete()
        logger.debug(f"Perfil {self.pk} salvo - is_profile_complete: {self.is_profile_complete}")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Perfil de {self.usuario.username} ({self.nome})"

    class Meta:
        db_table = 'tb_perfil'


class Subscription(models.Model):
    PLAN_CHOICES = [
        ('free', 'Free'),
        ('monthly', 'Mensal'),
        ('annual', 'Anual'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('active', 'Ativa'),
        ('cancelled', 'Cancelada'),
        ('expired', 'Expirada'),
    ]

    perfil = models.ForeignKey('usuarios.Perfil', on_delete=models.CASCADE, null=True, blank=True, related_name='subscriptions',
                               help_text="Perfil associado à assinatura (opcional, reservado para assinaturas organizacionais).")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='subscriptions',
        help_text="Usuário dono da assinatura."
    )
    plan_type = models.CharField(
        max_length=15,
        choices=PLAN_CHOICES
    )
    mercado_pago_subscription_id = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )
    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default='pending'
    )
    expiry_date = models.DateTimeField(
        null=True,
        blank=True
    )
    trial_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def is_active(self):
        """
        Verifica se a assinatura está ativa.

        Returns:
            bool: True se a assinatura estiver ativa (ou for 'free' com trial ativo),
                  False caso contrário.
        """
        if not self.expiry_date or self.expiry_date <= timezone.now():
            return False
        return self.status == 'active' or (self.plan_type == 'free' and self.trial_active)

    def days_left(self):
        """
        Calcula quantos dias faltam para a assinatura expirar.

        Returns:
            int: Número de dias restantes, ou 0 se já expirou ou não há data de expiração.
        """
        if not self.expiry_date:
            return 0
        delta = self.expiry_date - timezone.now()
        return max(delta.days, 0)

    def __str__(self):
        return f"{self.user.email} - {self.plan_type} ({self.status})"

    class Meta:
        db_table = 'tb_subscription'
        ordering = ['-created_at']
        verbose_name = 'Assinatura'
        verbose_name_plural = 'Assinaturas'
        indexes = [
            models.Index(fields=['user', 'status']),
        ]

    def clean(self):
        """
        Validação personalizada para garantir consistência dos dados.

        Raises:
            ValidationError: Se a assinatura ativa não tiver data de expiração futura
                             ou se uma assinatura 'free' ativa não tiver trial_active.
        """
        if self.status == 'active':
            if not self.expiry_date or self.expiry_date <= timezone.now():
                raise ValidationError("Uma assinatura ativa deve ter uma data de expiração futura.")
            if self.plan_type == 'free' and not self.trial_active:
                raise ValidationError("Uma assinatura Free ativa requer trial_active como True.")

    def save(self, *args, **kwargs):
        """
        Sobrescreve o método save para garantir validações antes de salvar.
        """
        self.clean()
        super().save(*args, **kwargs)
        logger.debug(f"Assinatura {self.id} salva - status: {self.status}, trial_active: {self.trial_active}")