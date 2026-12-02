# Datos que usan todas las plantillas del panel: modo, menú, usuario de ejemplo y notificaciones sin leer.

from django.urls import resolve, Resolver404

from .navegacion import es_demo, modo_de

MENU = [('inicio', 'Inicio', 'home'), ('movimientos', 'Movimientos', 'list'), ('proyeccion', 'Proyección', 'chart'),
        ('plan', 'Plan', 'target'), ('calendario', 'Calendario', 'cal'), ('perfil', 'Perfil', 'user')]
TITULOS = {'inicio': 'Panel', 'movimientos': 'Movimientos', 'movimiento': 'Movimientos', 'proyeccion': 'Proyección', 'plan': 'Plan',
           'reporte': 'Reporte', 'calendario': 'Calendario', 'perfil': 'Perfil', 'notificaciones': 'Notificaciones'}


# Datos que todas las pantallas del panel necesitan: menú, título, modo y notificaciones sin leer.
def panel(request):
    if not request.user.is_authenticated:
        return {}
    try:
        actual = resolve(request.path_info).url_name
    except Resolver404:
        actual = None
    demo = es_demo(request.user)
    nombre = request.user.nombre or ''
    return {
        'modo': modo_de(request),
        'es_demo': demo,
        'menu': MENU,
        'pantalla': actual,
        'titulo_pantalla': TITULOS.get(actual, ''),
        'iniciales': ''.join(p[0].upper() for p in nombre.split()[:2]) or 'FF',
        'sin_leer': 0 if demo else request.user.notificaciones.filter(leida=False, borrada=False).count(),
    }
