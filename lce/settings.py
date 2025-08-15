from pathlib import Path
import os
from decouple import config
from urllib.parse import urlparse
from dotenv import load_dotenv
import os
import socket
from dotenv import load_dotenv

load_dotenv()  # ← isso carrega as variáveis do .env

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('SECRET_KEY')
DEBUG = os.environ.get('DEBUG', 'False') == 'True'
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '').split(',')

#CONTROLE POR AGENDAMENTO DE EXEPIRAÇÃO DE PLANO
CRONJOBS = [
    ('* * * * *', 'usuarios.cron.check_expired_subscriptions')
]

# Defina o SITE_URL
#SITE_URL = os.environ.get('SITE_URL', 'https://25fdeaf1fd72.ngrok-free.app','http://191.252.177.45/' )  # Use o domínio real em produção

# Se já tiver no .env, usa o valor
import os
import socket
from dotenv import load_dotenv

load_dotenv()

# Se já existir no .env, usa
SITE_URL = os.environ.get('SITE_URL')

if not SITE_URL:
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)

    if local_ip.startswith("127.") or local_ip.startswith("192.168."):
        SITE_URL = "https://25fdeaf1fd72.ngrok-free.app"  # Local/ngrok
    else:
        SITE_URL = "http://191.252.177.45"  # Produção

# Remover barra final para evitar erro de URL
SITE_URL = SITE_URL.rstrip('/')



MERCADO_PAGO_ACCESS_TOKEN = os.environ.get('MERCADO_PAGO_ACCESS_TOKEN')  # Adicione esta linha

# Application definition
INSTALLED_APPS = [
    #CONTROLE POR AGENDAMENTO DE EXEPIRAÇÃO DE PLANO
    'django_crontab',
    
    'django.contrib.sites',  # Necessário para django-allauth
    'allauth',
    'allauth.account',
    'allauth.socialaccount',  # Opcional, incluído para futuras integrações

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    #'django_extensions',
  
    'core.apps.CoreConfig',
    'usuarios.apps.UsuariosConfig',
    'pacientes.apps.PacientesConfig',
    'laudos.apps.LaudosConfig',

    #INSTALL REQUIRED CRISPY
    'crispy_forms',
    'crispy_bootstrap4',

    'lce',
]

# logger para DEBUGAR o código (Utilizado no ECG)
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        '': {
            'handlers': ['console'],
            'level': 'DEBUG' if DEBUG else 'INFO',
        },
    },
}

#INSTALL REQUIRED CRISPY
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap4"
CRISPY_TEMPLATE_PACK = 'bootstrap4'

#INSTALL REQUIRED ALLAUTH
SITE_ID = 1

ACCOUNT_AUTHENTICATION_METHOD = "username_email"
ACCOUNT_USERNAME_REQUIRED = True
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_LOGOUT_ON_GET = True
ACCOUNT_EMAIL_CONFIRMATION_EXPIRE_DAYS = 3

########################################################

# Envio de email - usando SMTP
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
DEFAULT_FROM_EMAIL = 'suporte.plagos@gmail.com'

EMAIL_HOST = config('EMAIL_HOST')
EMAIL_PORT = config('EMAIL_PORT', cast=int)
EMAIL_HOST_USER = config('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD')
EMAIL_USE_TLS = config('EMAIL_USE_TLS', cast=bool)

#########################################################################

MIDDLEWARE = [

    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',  # Adicionando o middleware do allauth

    #EXPIRAÇÃO PLANO
    #'usuarios.middleware.SubscriptionCheckMiddleware',
    'usuarios.middleware.AccessControlMiddleware',  # Use a classe correta
]

ROOT_URLCONF = 'lce.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        #'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',

                'core.context_processors.perfil_global',  # Retorna a Foto do Perfil
            ],
        },
    },
]

WSGI_APPLICATION = 'lce.wsgi.application'

# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

# Configuração do banco de dados

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST'),
        'PORT': config('DB_PORT'),
    }
}

# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'pt-br'

TIME_ZONE = 'America/Sao_Paulo'

USE_I18N = True

USE_TZ = True

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/
STATIC_URL = '/static/'

STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]

STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

#Configuração de autenticação
LOGIN_REDIRECT_URL = '/dashboard/'  # Após login, verifica o perfil
LOGIN_URL = '/accounts/login/'
LOGOUT_REDIRECT_URL = '/accounts/login/'