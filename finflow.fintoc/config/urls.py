"""Direcciones de FinFlow: las pantallas (finanzas), las cuentas de usuario, el asistente y Fintoc
(integraciones) y el panel de administración."""

from django.contrib import admin
from django.contrib.staticfiles.views import serve as serve_estatico
from django.urls import include, path, re_path

from usuarios.views import entrar_admin

urlpatterns = [
    path('', include('finanzas.urls')),
    path('', include('usuarios.urls')),
    path('', include('integraciones.urls')),
    path('admin/login/', entrar_admin),   # el login del panel, con límite de intentos
    path('admin/', admin.site.urls),
    # Estilos y scripts (static/ y los del panel de administración), también con DJANGO_DEBUG=0.
    re_path(r'^static/(?P<path>.+)$', serve_estatico, {'insecure': True}),
]
