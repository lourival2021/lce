from django.urls import path
from . import views

urlpatterns = [
    path('ecg/cadastrar', views.ecg_form, name='ecg_form'),
    path('ecg/detalhe/<int:pk>/', views.ecg_detail, name='ecg_detail'),
    path('ecg/', views.ecg_list, name='ecg_list'),
    path('ecg/excluir/<int:exame_id>/', views.ecg_delete, name='ecg_delete'),
    path('ecg/editar/<int:pk>/', views.ecg_edit, name='ecg_edit'),
    path('ecg/impresso/<int:pk>/', views.ecg_impresso, name='ecg_impresso'),

    path('ecgautomatico/cadastrar', views.ecgautomatico_form, name='ecgautomatico_form'),
    path('ecgautomatico/', views.ecgautomatico_list, name='ecgautomatico_list'),
    path('ecgautomatico/excluir/<int:laudo_id>/', views.ecgautomatico_delete, name='ecgautomatico_delete'),
    path('ecgautomatico/editar/<int:pk>/', views.ecgautomatico_edit, name='ecgautomatico_edit'),
]