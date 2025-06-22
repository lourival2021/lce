# project_name/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    # URLs do django-allauth (para confirmação de e-mail e autenticação social)
    path('accounts/', include('allauth.urls')),
    path('', include('core.urls')),
    path('', include('laudos.urls')),
    path('', include('pacientes.urls')),
    path('', include('profissionais.urls')),
    path('', include('usuarios.urls')),
]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

