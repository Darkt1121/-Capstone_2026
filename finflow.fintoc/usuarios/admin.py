# Panel de administración de Django (/admin): usuarios.

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


# Usuarios en el panel de administración (entran con su correo).
@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    ordering = ('email',)
    list_display = ('email', 'nombre', 'is_staff', 'date_joined')
    search_fields = ('email', 'nombre')
    fieldsets = ((None, {'fields': ('email', 'nombre', 'password', 'correo_confirmado')}),
                 ('Permisos', {'fields': ('is_active', 'is_staff', 'is_superuser')}),
                 ('Fechas', {'fields': ('last_login', 'date_joined')}))
    add_fieldsets = ((None, {'classes': ('wide',), 'fields': ('email', 'nombre', 'password1', 'password2')}),)
