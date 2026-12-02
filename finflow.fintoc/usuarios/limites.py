"""Límites de intentos por dirección IP: protegen lo que se puede usar sin cuenta (crear cuentas, entrar,
recuperar la contraseña) de que lo abusen con un script."""

from django.core.cache import cache
from django_ratelimit.core import is_ratelimited

MAX_INTENTOS = 5          # contraseñas malas seguidas para un mismo correo y dirección
BLOQUEO = 15 * 60         # segundos que dura el bloqueo


class Limite(Exception):
    """Se pasó el límite; el mensaje se le muestra al usuario."""


def direccion(request):
    return request.META.get('REMOTE_ADDR') or ''


def limitar(request, accion, maximo, segundos, mensaje):
    """Cuenta cuántas veces se usó una acción desde la misma dirección (django-ratelimit) y corta al pasar el máximo."""
    if is_ratelimited(request, group=accion, key='ip', rate=f'{maximo}/{segundos}s', increment=True):
        raise Limite(mensaje)


# Contraseñas malas al entrar: se cuentan solo los fallos y el contador se borra al entrar bien.
def bloqueado(llave):
    return cache.get(llave, 0) >= MAX_INTENTOS


def fallo(llave):
    cache.set(llave, cache.get(llave, 0) + 1, BLOQUEO)


def limpiar(llave):
    cache.delete(llave)
