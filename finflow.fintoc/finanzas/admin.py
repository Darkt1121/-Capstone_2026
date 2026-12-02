# Panel de administración de Django (/admin): cuentas y notificaciones.

from django.contrib import admin

from .models import Cuenta, Notificacion


# Cuentas bancarias en el panel de administración.
@admin.register(Cuenta)
class CuentaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'banco', 'origen', 'usuario')


# Notificaciones en el panel de administración.
@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'nivel', 'leida', 'borrada', 'usuario', 'creada')
