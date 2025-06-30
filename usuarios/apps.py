from django.apps import AppConfig


class UsuariosConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'usuarios'
#IMPORTANDO SINAL CRIADO PARA ADICIONAR USUARIO NOVO AO GRUPO ADMINITRADORES
#ARQUIVOS TRABALHADOS __init__.py | sinals.py | apps.py
    def ready(self):
        import usuarios.signals  # Importa os sinais
