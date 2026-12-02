"""Usuario de FinFlow: entra con su correo y contraseña (no hay nombre de usuario aparte)."""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UsuarioManager(BaseUserManager):
    """Crea usuarios que entran con su correo (no hay nombre de usuario aparte)."""

    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        usuario = self.model(email=self.normalize_email(email).lower(), **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra)


class Usuario(AbstractUser):
    """Persona que usa FinFlow. Entra con su correo y contraseña."""

    username = None
    first_name = None
    last_name = None
    email = models.EmailField('correo', unique=True)
    nombre = models.CharField(max_length=80)
    correo_confirmado = models.BooleanField(default=False)   # abrió el link del correo de confirmación

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['nombre']
    objects = UsuarioManager()

    class Meta:
        db_table = 'usuarios'
