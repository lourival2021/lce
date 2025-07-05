from django.contrib import admin
from .models import Paciente  

@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'nome','telefone', 'data_nascimento', 'email')
    search_fields = ('nome', 'email')