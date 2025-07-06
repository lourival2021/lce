from django.contrib import admin

from .models import Especialidade,CategoriaMedica,Convenio,CategoriaConvenio

# Registra o modelo Paciente no admin
admin.site.register(Convenio)

@admin.register(Especialidade)
class EspecialidadeAdmin(admin.ModelAdmin):
    list_display = ('codigo','nome','categoria','descricao')
    search_fields = ('codigo','nome','categoria','descricao')

@admin.register(CategoriaMedica)
class CategoriaMedicaAdmin(admin.ModelAdmin):
    list_display = ['nome']  # Changed to a list
    search_fields = ['nome']  # Changed to a list

@admin.register(CategoriaConvenio)
class CategoriaConvenioAdmin(admin.ModelAdmin):
    list_display = ['nome']  # Changed to a list
    search_fields = ['nome']  # Changed to a list