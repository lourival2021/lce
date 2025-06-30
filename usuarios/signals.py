# usuarios/signals.py
from django.contrib.auth.models import Group
from allauth.account.signals import user_signed_up
from django.dispatch import receiver

#SINAL CRIADO PARA ADICIONAR USUARIO NOVO AO GRUPO ADMINISTRADORES
#ARQUIVOS TRABALHADOS __init__.py | sinals.py | apps.py

@receiver(user_signed_up)
def add_user_to_admin_group(request, user, **kwargs):
    administradores_group, created = Group.objects.get_or_create(name='Administradores')
    user.groups.add(administradores_group)