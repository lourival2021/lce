from django.contrib import admin

from .models import Especialidade,Convenio

# Registra o modelo Paciente no admin
admin.site.register(Especialidade)
admin.site.register(Convenio)