from django.urls import path
from . import views

urlpatterns = [
    path('medicos/', views.medico_list, name='medico_list'),
    path('medicos/novo/', views.medico_create, name='medico_create'),
    path('medicos/editar/<int:medico_id>/', views.medico_edit, name='medico_edit'),
    path('medicos/excluir/<int:medico_id>/', views.medico_delete, name='medico_delete'),
]