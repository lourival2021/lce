from django.urls import path
from . import views

urlpatterns = [
    path('pacientes/', views.paciente_list, name='paciente_list'),
    path('pacientes/novo/', views.paciente_create, name='paciente_create'),
    path('pacientes/editar/<uuid:paciente_id>/', views.paciente_edit, name='paciente_edit'),
    path('pacientes/excluir/<uuid:paciente_id>/', views.paciente_delete, name='paciente_delete'),
]