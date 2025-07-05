from django.contrib import admin
from .models import Empresa  

@admin.register(Empresa)
class EmpresaAdmin(admin.ModelAdmin):
    list_display = ('usuario','razao_social','cnpj','telefone', 'cidade', 'estado','email')
    search_fields = ('razao_social','email')
