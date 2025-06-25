from django.contrib import admin
from django.urls import path
from .views import Dashboard
from . import views

urlpatterns = [
    path('dashboard/', Dashboard.as_view(), name='dashboard'), 

    path('convenios/', views.convenio_list, name='convenio_list'),
    path('convenios/novo/', views.convenio_create, name='convenio_create'),
    path('convenios/editar/<uuid:convenio_id>/', views.convenio_edit, name='convenio_edit'),
    path('convenios/excluir/<uuid:convenio_id>/', views.convenio_delete, name='convenio_delete'),

    path('especialidades/cadastrar', views.especialidade_form, name='especialidade_form'),
    path('especialidades/', views.especialidade_list, name='especialidade_list'),
    path('especialidades/excluir/<uuid:especialidade_id>/', views.especialidade_delete, name='especialidade_delete'),
    path('especialidades/editar/<uuid:id>/', views.especialidade_edit, name='especialidade_edit'),

]
