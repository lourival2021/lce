from django.contrib import admin
from django.urls import path
from .views import Dashboard
from . import views

urlpatterns = [
    path('dashboard/', Dashboard.as_view(), name='dashboard'),
    path('especialidades/', views.especialidade_list, name='especialidade_list'),
]
