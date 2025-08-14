from django.contrib import admin
from .models import Paciente

@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ['nome', 'cpf', 'data_nascimento', 'sexo', 'perfil']
    list_filter = ['perfil', 'sexo']
    search_fields = ['nome', 'cpf']
    readonly_fields = ['id']

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_superuser:
            try:
                perfil = request.user.perfil
                qs = qs.for_tenant(perfil=perfil)
            except AttributeError:
                qs = qs.none()  # No perfil, return empty queryset
        return qs