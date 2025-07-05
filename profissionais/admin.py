from django.contrib import admin
from .models import Medico  

@admin.register(Medico)
class MedicoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'telefone', 'crm','especialidade','email')
    search_fields = ('nome', 'email')
