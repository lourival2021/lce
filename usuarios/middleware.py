from django.urls import reverse
import logging
from django.http import HttpResponseRedirect
import logging
from django.shortcuts import redirect
from django.http import HttpResponseRedirect
from .models import Perfil, Subscription  # Ajuste conforme o caminho do modelo

logger = logging.getLogger(__name__)


class AccessControlMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.excluded_urls = [
            '/admin/',
            '/admin/login/',
            '/accounts/login/',
            '/accounts/signup/',
            '/accounts/confirm-email/',
            '/accounts/logout/',
            '/accounts/password/reset/',
            '/accounts/password/change/',
            '/subscription/create/',
            '/planos/',
            '/edit-perfil-comum/',
        ]

    def __call__(self, request):
        if not request.user.is_authenticated or any(request.path.startswith(url) for url in self.excluded_urls):
            request.tenant_perfil = None
            return self.get_response(request)

        if request.user.is_superuser:
            request.tenant_perfil = None
            return self.get_response(request)

        try:
            perfil = Perfil.objects.get(usuario=request.user)
            request.tenant_perfil = perfil
            logger.debug(f"Usuário {request.user.id} - is_profile_complete: {perfil.is_profile_complete}")

            if not perfil.is_profile_complete:
                logger.info(f"Usuário {request.user.id} com perfil incompleto. Redirecionando para edit_perfil_comum.")
                return redirect('edit_perfil_comum')

            active_subscription = Subscription.objects.filter(user=request.user, status='active').first()
            if not active_subscription:
                logger.info(f"Usuário {request.user.id} não possui plano ativo. Redirecionando para /planos/")
                return HttpResponseRedirect(reverse('planos'))

        except Perfil.DoesNotExist:
            logger.info(f"Usuário {request.user.id} sem perfil. Redirecionando para edit_perfil_comum.")
            return redirect('edit_perfil_comum')
        except Exception as e:
            logger.error(f"Erro no middleware AccessControl: {e}")
            return self.get_response(request)

        return self.get_response(request)