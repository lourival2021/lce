from django.urls import path
from . import views

urlpatterns = [
    path('medicos/', views.medico_list, name='medico_list'),
    path('medicos/novo/', views.medico_create, name='medico_create'),
    path('medicos/editar/<uuid:medico_id>/', views.medico_edit, name='medico_edit'),
    path('medicos/excluir/<uuid:medico_id>/', views.medico_delete, name='medico_delete'),

    path('compromissos/lista/<uuid:id>/', views.lista_compromissos_medico, name='lista_compromissos_medico'),  # Nova URL
]