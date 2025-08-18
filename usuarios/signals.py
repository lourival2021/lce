# usuarios/signals.py
from django.contrib.auth.models import Group
from allauth.account.signals import user_signed_up
from django.dispatch import receiver
from django.utils import timezone
from datetime import timedelta
from .models import Subscription, Perfil
import logging

logger = logging.getLogger(__name__)


from allauth.account.signals import email_confirmed
from django.dispatch import receiver
from django.contrib import messages
from django.shortcuts import redirect

@receiver(email_confirmed)
def email_confirmed_handler(request, email_address, **kwargs):
    if request:
        messages.success(request, "Seu e-mail foi verificado com sucesso! ✅")
        # garante que vai cair no login
        request.session['email_verified'] = True


@receiver(user_signed_up)
def add_user_to_admin_group(request, user, **kwargs):
    """
    Adiciona o usuário ao grupo 'Administradores' após o cadastro.

    Args:
        request: Requisição HTTP.
        user: Instância do usuário recém-cadastrado.
    """
    try:
        administradores_group, created = Group.objects.get_or_create(name='Administradores')
        user.groups.add(administradores_group)
        logger.info(f"Usuário {user.id} adicionado ao grupo Administradores.")
    except Exception as e:
        logger.error(f"Erro ao adicionar usuário {user.id} ao grupo Administradores: {str(e)}")

@receiver(user_signed_up)
def create_free_subscription(sender, request, user, **kwargs):
    """
    Cria uma assinatura gratuita para o usuário após o cadastro e inicializa o perfil.

    Args:
        sender: Origem do sinal.
        request: Requisição HTTP.
        user: Instância do usuário recém-cadastrado.
    """
    try:
        perfil, created = Perfil.objects.get_or_create(usuario=user)
        if created:
            logger.info(f"Perfil criado para o usuário {user.id}.")

        if not Subscription.objects.filter(user=user, plan_type='free', status='active').exists():
            subscription = Subscription(
                user=user,
                perfil=perfil,
                plan_type='free',
                status='active',
                expiry_date=timezone.now() + timedelta(days=7),
                trial_active=True
            )
            subscription.save()
            logger.info(f"Assinatura free criada para o usuário {user.id}.")
        else:
            logger.info(f"Usuário {user.id} já possui uma assinatura free ativa.")
    except Exception as e:
        logger.error(f"Erro ao criar assinatura/perfil para o usuário {user.id}: {str(e)}")