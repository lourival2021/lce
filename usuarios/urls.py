# core/urls.py or usuarios/urls.py
from django.urls import path
from . import views

urlpatterns = [

    path('edit-perfil-comum/', views.edit_perfil_comum, name='edit_perfil_comum'),
    path('edit-perfil-comum/<str:username>/', views.edit_perfil_comum, name='edit_perfil_comum'),

    path('subscription/create/', views.create_subscription, name='subscription_create'),
    path('accounts/confirm-email/<str:key>/', views.CustomConfirmEmailView.as_view(), name='account_confirm_email'),
    path('subscription/success/', views.subscription_success, name='subscription_success'),
    path('support/', views.support_view, name='support'),  # Adicione esta linha
    #path('subscription/expired/', views.subscription_expired, name='subscription_expired'),
    #path('subscription/webhook/', views.subscription_webhook, name='subscription_webhook'),
    path('planos/', views.planos_view, name='planos'),
]
