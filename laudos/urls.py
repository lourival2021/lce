from django.urls import path
from . import views

urlpatterns = [
    path('ecg/cadastrar', views.ecg_form, name='ecg_form'),
    path('ecg/detalhe/<uuid:id>/', views.ecg_detail, name='ecg_detail'),
    path('ecg/', views.ecg_list, name='ecg_list'),
    path('ecg/excluir/<uuid:exame_id>/', views.ecg_delete, name='ecg_delete'),
    path('ecg/editar/<uuid:id>/', views.ecg_edit, name='ecg_edit'),
    path('ecg/impresso/<uuid:id>/', views.ecg_impresso, name='ecg_impresso'),

    path('ecgautomatico/cadastrar', views.ecgautomatico_form, name='ecgautomatico_form'),
    path('ecgautomatico/', views.ecgautomatico_list, name='ecgautomatico_list'),
    path('ecgautomatico/excluir/<uuid:laudo_id>/', views.ecgautomatico_delete, name='ecgautomatico_delete'),
    path('ecgautomatico/editar/<uuid:id>/', views.ecgautomatico_edit, name='ecgautomatico_edit'),

    path('portal/laudos/', views.portal_paciente, name='portal_paciente'),
    path('portal/laudos/impresso/<uuid:id>/', views.portal_paciente_impresso, name='portal_paciente_impresso'),

]