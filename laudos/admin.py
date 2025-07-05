from django.contrib import admin
from .models import ECG

@admin.register(ECG)
class ECGAdmin(admin.ModelAdmin):
    list_display = ('paciente', 'medico','data_exame')
    search_fields = ('paciente', 'medico')
