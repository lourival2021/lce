# lce/apps.py
from django.apps import AppConfig
from django.contrib import admin

class LceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'lce'

    def ready(self):
        admin.site.site_header = "Administração do LCE"
        admin.site.site_title = "Administração do LCE"
        admin.site.index_title = "Painel de Administração do LCE"