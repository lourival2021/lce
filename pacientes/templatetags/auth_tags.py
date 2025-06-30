# your_app/templatetags/auth_tags.py
from django import template

register = template.Library()

#FILTRO MENU DASHBOARD PACIENTES
@register.filter
def is_in_group(user, group_name):
    return user.groups.filter(name=group_name).exists()