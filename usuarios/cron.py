from django.utils import timezone
from .models import Subscription
import logging

logger = logging.getLogger(__name__)


def check_expired_subscriptions():
    now = timezone.now()
    subscriptions = Subscription.objects.filter(status='active', expiry_date__lt=now)
    for subscription in subscriptions:
        logger.info(f"Assinatura {subscription.id} expirou em {subscription.expiry_date}")
        subscription.status = 'inactive'
        subscription.save()
        if subscription.plan_type == 'free' and subscription.trial_active:
            logger.info(f"Plano de teste free do usuário {subscription.user.id} expirou.")
        elif subscription.plan_type in ['monthly', 'annual']:
            logger.info(f"Assinatura paga {subscription.id} expirou. Usuário {subscription.user.id} deve assinar um novo plano.")