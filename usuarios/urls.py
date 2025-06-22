# core/urls.py or usuarios/urls.py
from django.urls import path
from . import views


urlpatterns = [
    path('empresa/detail/', views.empresa_detail, name='empresa_detail'),
    path('empresa/edit/', views.empresa_edit, name='empresa_edit'),
    path('empresa/setup/', views.empresa_setup, name='empresa_setup'),
]