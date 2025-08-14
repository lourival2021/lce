from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from core.forms import EnderecoForm
from django.contrib import messages
from django.contrib.auth.models import User
from .forms import PerfilForm
from .models import Perfil
from .models import Subscription
import mercadopago
from django.conf import settings
from django.shortcuts import render
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
import uuid
import logging
from django.core.mail import send_mail
from allauth.account.views import ConfirmEmailView

logger = logging.getLogger(__name__)


@login_required
def edit_perfil_comum(request, username=None):
    if username and not request.user.is_superuser:
        logger.warning(f"Usuário {request.user.id} tentou acessar perfil de outro usuário: {username}")
        return redirect('edit_perfil_comum')

    user = get_object_or_404(User, username=username) if username else request.user

    try:
        perfil = user.perfil
    except Perfil.DoesNotExist:
        perfil = Perfil(usuario=user)

    perfil_form = PerfilForm(request.POST or None, request.FILES or None, instance=perfil)
    endereco_form = EnderecoForm(request.POST or None, instance=perfil.endereco if perfil.endereco else None)

    if request.method == 'POST':
        if perfil_form.is_valid():
            try:
                perfil = perfil_form.save(commit=False)
                perfil.usuario = user
                perfil.save()

                email = perfil_form.cleaned_data['email']
                if user.email != email:
                    user.email = email
                    user.save()

                if endereco_form.is_valid():
                    endereco_data = endereco_form.cleaned_data
                    if any(endereco_data.get(key) for key in ['rua', 'numero', 'cidade', 'estado', 'cep']):
                        endereco = endereco_form.save(commit=False)
                        endereco.usuario = user
                        endereco.save()
                        perfil.endereco = endereco
                        perfil.save()
                    else:
                        if perfil.endereco:
                            perfil.endereco.delete()
                            perfil.endereco = None
                            perfil.save()
                else:
                    logger.warning(f"Endereço inválido para usuário {user.id}: {endereco_form.errors}")

                request.session.modified = True

                messages.success(request, 'Perfil atualizado com sucesso!')
                logger.info(f"Perfil do usuário {user.id} atualizado com sucesso. is_profile_complete: {perfil.is_profile_complete}")
                return redirect('dashboard')

            except Exception as e:
                logger.error(f"Erro ao salvar perfil do usuário {user.id}: {e}")
                messages.error(request, f'Erro ao salvar perfil: {e}')

        else:
            messages.error(request, 'Por favor, corrija os erros no formulário.')
            logger.debug(f"Erros no formulário - Perfil: {perfil_form.errors}, Endereço: {endereco_form.errors}")

    return render(request, 'usuarios/edit_perfil_comum.html', {
        'perfil_form': perfil_form,
        'endereco_form': endereco_form,
        'user': user,
        'perfil': perfil
    })

######################################################

# Função para enviar e-mail de boas-vindas
def send_welcome_email(user):
    subject = "Bem-vindo ao LCE - Teste Grátis de 7 Dias"
    expiry_date = timezone.now() + timedelta(days=7)
    message = f"""
    Olá {user.username},

    Bem-vindo ao LCE! Sua conta foi ativada com o plano Free, que oferece acesso completo por 7 dias.
    Você pode criar, editar e visualizar laudos cardiológicos até {expiry_date:%d/%m/%Y}.
    Após esse período, faça um upgrade para continuar usando todas as funcionalidades.

    Acesse agora: {settings.SITE_URL}
    Faça upgrade: {settings.SITE_URL}/subscription/create/

    Atenciosamente,
    Equipe LCE
    """
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )

# Outras funções de e-mail (já definidas no código original, mas incluídas para completude)
def send_trial_expiry_email(subscription):
    subject = "Seu Período de Teste Está Expirando"
    message = f"""
    Olá {subscription.user.username},

    Seu período de teste gratuito de 7 dias do LCE expira em {subscription.expiry_date:%d/%m/%Y}.
    Faça um upgrade para um plano pago para continuar acessando todas as funcionalidades: {settings.SITE_URL}/subscription/create/

    Atenciosamente,
    Equipe LCE
    """
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [subscription.user.email],
        fail_silently=False,
    )

def send_expiry_email(subscription):
    subject = "Sua Assinatura Expirou"
    message = f"""
    Olá {subscription.user.username},

    Sua assinatura {subscription.plan_type} do LCE expirou em {subscription.expiry_date:%d/%m/%Y}.
    Renove agora para continuar acessando todas as funcionalidades: {settings.SITE_URL}/subscription/create/

    Atenciosamente,
    Equipe LCE
    """
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [subscription.user.email],
        fail_silently=False,
    )

def send_subscription_activated_email(subscription):
    subject = "Assinatura Ativada com Sucesso"
    message = f"""
    Olá {subscription.user.username},

    Sua assinatura {subscription.plan_type} foi ativada com sucesso! Você agora tem acesso completo ao LCE.
    Validade até: {subscription.expiry_date:%d/%m/%Y}.

    Acesse agora: {settings.SITE_URL}

    Atenciosamente,
    Equipe LCE
    """
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [subscription.user.email],
        fail_silently=False,
    )

########################MERCADO PAGO###################################################

if not hasattr(settings, "MERCADO_PAGO_ACCESS_TOKEN") or not settings.MERCADO_PAGO_ACCESS_TOKEN:
    raise ValueError("MERCADO_PAGO_ACCESS_TOKEN não está configurado em settings.py")

sdk = mercadopago.SDK(settings.MERCADO_PAGO_ACCESS_TOKEN)

@login_required
def create_subscription(request):
    if request.method == 'POST':
        plan_type = request.POST.get('plan_type')
        user = request.user

        plan_config = {
            'monthly': {
                'amount': 49.99,
                'frequency': 1,
                'frequency_type': 'months',
                'description': 'Assinatura Mensal',
                'expiry_days': 30
            },
            'annual': {
                'amount': 499.99,
                'frequency': 12,
                'frequency_type': 'months',
                'description': 'Assinatura Anual',
                'expiry_days': 365
            }
        }

        # Verificar se o plano é válido (excluímos 'free')
        if plan_type not in plan_config:
            if plan_type == 'free':
                logger.info(f"Usuário {user.id} tentou criar uma assinatura free manualmente (provavelmente erro no frontend).")
                return JsonResponse({
                    'message': 'O plano free é ativado automaticamente no registro. Você já possui uma assinatura free ativa.',
                    'redirect_url': reverse('dashboard')
                }, status=200)
            return JsonResponse({'error': 'Tipo de plano inválido.'}, status=400)

        try:
            # Deletar assinaturas não ativas
            Subscription.objects.filter(user=user).exclude(status='active').delete()

            config = plan_config[plan_type]
            payer_email = user.email if user.email else f"test_user_{user.id}@testuser.com"
            preference_data = {
                "items": [{
                    "title": config['description'],
                    "quantity": 1,
                    "unit_price": float(config['amount']),
                    "currency_id": "BRL"
                }],
                "back_urls": {
                    "success": f"{settings.SITE_URL}/subscription/success/",
                    "pending": f"{settings.SITE_URL}/subscription/pending/",
                    "failure": f"{settings.SITE_URL}/subscription/failure/"
                },
                "auto_return": "approved",
                "payer": {
                    "email": payer_email
                },
                "external_reference": f"{user.id}_{uuid.uuid4()}",
                "payment_methods": {
                    "installments": 12,
                    "default_installments": 1,
                    "installments_rate": "with_interest"
                }
            }

            logger.info(f"Requisição ao Mercado Pago (Checkout Pro): {preference_data}")
            response = sdk.preference().create(preference_data)
            logger.info(f"Resposta bruta do Mercado Pago: {response}")

            if response.get("status") != 201 or "response" not in response:
                error_msg = response.get("message") or response.get("response", {}).get("message", "Erro desconhecido")
                logger.error(f"Erro detectado: {error_msg}")
                return JsonResponse({'error': f"Erro do Mercado Pago: {error_msg}"}, status=400)

            preference_id = response['response'].get('id')
            init_point = response['response'].get('init_point')

            if not preference_id or not init_point:
                logger.warning(f"Resposta inválida: {response}")
                return JsonResponse({'error': 'Falha ao obter link de pagamento da assinatura.'}, status=400)

            # Verificar duplicação de preference_id
            if Subscription.objects.filter(mercado_pago_subscription_id=preference_id).exists():
                logger.warning(f"Preferência {preference_id} já existe.")
                return JsonResponse({'error': 'Assinatura já existe para este ID do Mercado Pago.'}, status=400)

            expiry_date = timezone.now() + timezone.timedelta(days=config['expiry_days'])
            subscription = Subscription(
                user=user,
                plan_type=plan_type,
                mercado_pago_subscription_id=preference_id,
                status='pending',
                expiry_date=expiry_date,
                trial_active=False
            )
            logger.info(f"Salvando assinatura com status {subscription.status} e expiry_date {subscription.expiry_date}")
            subscription.save()
            logger.info(f"Preferência criada: {preference_id}, redirecionando para: {init_point}")
            return JsonResponse({'redirect_url': init_point})

        except Exception as e:
            response_context = locals().get('response', 'Não disponível')
            logger.exception(f"Exceção capturada: {str(e)}")
            logger.debug(f"Resposta do Mercado Pago na exceção: {response_context}")
            logger.debug(f"Requisição enviada: {locals().get('preference_data', 'Não disponível')}")
            return JsonResponse({'error': 'Erro interno ao processar assinatura.'}, status=500)

    # Para requisições GET, retorna uma mensagem informativa e redireciona
    logger.info(f"Requisição GET recebida em create_subscription para usuário {request.user.id}")
    return JsonResponse({
        'message': 'O formulário de assinatura não está mais disponível. Selecione um plano em /planos/.',
        'redirect_url': reverse('planos')
    }, status=200)


# View para confirmação de e-mail
class CustomConfirmEmailView(ConfirmEmailView):
    def get_redirect_url(self):
        user = self.request.user
        if user.is_authenticated:
            if not Subscription.objects.filter(user=user).exists():
                subscription = Subscription.objects.create(
                    user=user,
                    plan_type='free',
                    status='active',
                    expiry_date=timezone.now() + timedelta(days=7),
                    trial_active=True
                )
                send_welcome_email(user)
        return reverse('dashboard')  # Redireciona para a página inicial após confirmação


def subscription_success(request):
    logger.info(f"Requisição de sucesso recebida: {request.GET}")
    if not all(k in request.GET for k in ['preference_id', 'payment_id', 'status']):
        logger.warning("Parâmetros insuficientes.")
        return render(request, 'usuarios/success.html', {'error': 'Requisição inválida.'})
    if request.GET.get('status') != 'approved':
        logger.warning(f"Status não aprovado: {request.GET.get('status')}")
        return render(request, 'usuarios/success.html', {'error': 'Pagamento não aprovado.'})

    preference_id = request.GET.get('preference_id') or request.GET.get('collection_id')
    payment_id = request.GET.get('payment_id')
    subscription = None
    try:
        subscription = Subscription.objects.get(mercado_pago_subscription_id=preference_id)
        if subscription.status == 'active':
            logger.info(f"Assinatura {subscription.id} já está ativa.")
            return render(request, 'usuarios/success.html', {'subscription': subscription})
        if payment_id:
            payment_info = sdk.payment().get(payment_id)
            if payment_info['status'] == 200 and payment_info['response'].get('status') == 'approved':
                subscription.status = 'active'
                subscription.expiry_date = timezone.now() + timezone.timedelta(days=365) if subscription.plan_type == 'annual' else timezone.now() + timedelta(days=30)
                subscription.save()
                logger.info(f"Assinatura ativada: {subscription.id}")
            else:
                logger.warning(f"Pagamento não aprovado: {payment_info['response'].get('status')}")
    except Subscription.DoesNotExist:
        logger.error(f"Assinatura não encontrada para preference_id: {preference_id}")
    except Exception as e:
        logger.error(f"Erro ao consultar Mercado Pago: {str(e)}")
    return render(request, 'usuarios/success.html', {'subscription': subscription})


@login_required
def support_view(request):
    return render(request, 'usuarios/support.html', {'message': 'Página de suporte em construção.'})


@login_required
def planos_view(request):
    subscription = None
    if request.user.is_authenticated:
        subscription = Subscription.objects.filter(user=request.user).first()
    return render(request, 'usuarios/planos.html', {
        'subscription': subscription,
        'message': 'Seu plano free expirou. Assine um plano pago para continuar.' if subscription and subscription.status == 'inactive' else None
    })


