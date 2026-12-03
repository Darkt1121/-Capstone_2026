# Límites de intentos por dirección IP: protegen lo que se puede usar sin cuenta (crear cuentas, entrar,
# recuperar la contraseña) de que lo abusen con un script.

from django.core.cache import cache

MAX_INTENTOS = 5          # contraseñas malas seguidas para un mismo correo y dirección
BLOQUEO = 15 * 60         # segundos que dura el bloqueo


# Se pasó el límite; el mensaje se le muestra al usuario.
class Limite(Exception):
    pass


# Dirección IP de quien pide.
def direccion(request):
    return request.META.get('REMOTE_ADDR') or ''


# Cuenta cuántas veces se usó una acción desde la misma dirección y corta al pasar el máximo.
def limitar(request, accion, maximo, segundos, mensaje):
    llave = f'limite:{accion}:{direccion(request)}'
    usos = cache.get(llave, 0)
    if usos >= maximo:
        raise Limite(mensaje)
    cache.set(llave, usos + 1, segundos)


# Indica si se pasó de intentos.
def bloqueado(llave):
    return cache.get(llave, 0) >= MAX_INTENTOS


# Suma un intento fallido.
def fallo(llave):
    cache.set(llave, cache.get(llave, 0) + 1, BLOQUEO)


# Borra los intentos fallidos.
def limpiar(llave):
    cache.delete(llave)
