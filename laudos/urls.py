from django.contrib import admin
from django.urls import path
from . import views


urlpatterns = [
    path('ecg/cadastrar/<uuid:id>/', views.ecg_form, name='ecg_form'),
    path('ecg/detalhe/<uuid:id>/', views.ecg_detail, name='ecg_detail'),
    path('ecg/inativar/<uuid:exame_id>/', views.ecg_inativar, name='ecg_inativar'),
    path('ecg/editar/<uuid:id>/', views.ecg_edit, name='ecg_edit'),
    path('ecg/impresso/<uuid:id>/', views.ecg_impresso, name='ecg_impresso'),

    path('ecgautomatico/cadastrar', views.ecgautomatico_form, name='ecgautomatico_form'),
    path('ecgautomatico/', views.ecgautomatico_list, name='ecgautomatico_list'),
    path('ecgautomatico/excluir/<uuid:laudo_id>/', views.ecgautomatico_delete, name='ecgautomatico_delete'),
    path('ecgautomatico/editar/<uuid:id>/', views.ecgautomatico_edit, name='ecgautomatico_edit'),

    path('laudos/<uuid:id>/', views.laudo_list, name='laudo_list'),

    path('medicao/inativar/<int:medicao_id>/', views.inativar_medicao, name='inativar_medicao'),

    path('medpa/cadastrar/<uuid:id>/', views.medpa_form, name='medpa_form'),

    path('ecg/preview-laudo/', views.ecg_preview_laudo, name='ecg_preview_laudo'),

]