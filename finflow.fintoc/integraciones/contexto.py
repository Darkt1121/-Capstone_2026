# Panel del asistente al costado de las pantallas del panel (si el usuario lo dejó abierto).

from django.urls import Resolver404, resolve

from finanzas.navegacion import es_demo, pantalla_inicial, sit_de

# Pantallas que muestran el panel, y la pestaña que el asistente usa para sus sugerencias.
PANTALLAS = {'inicio': 'inicio', 'movimientos': 'movimientos', 'movimiento': 'movimientos', 'proyeccion': 'proyeccion',
             'plan': 'plan', 'reporte': 'reporte', 'calendario': 'calendario', 'perfil': 'perfil', 'notificaciones': 'inicio'}


# Datos del panel del asistente para las plantillas.
def asistente(request):
    from .views import PANEL, datos_panel

    if not request.user.is_authenticated or not request.session.get(PANEL):
        return {}
    try:
        pantalla = PANTALLAS.get(resolve(request.path_info).url_name)
    except Resolver404:
        pantalla = None
    if not pantalla or (not es_demo(request.user) and pantalla_inicial(request.user) != 'inicio'):
        return {}
    sit = sit_de(request)
    return {'chat': datos_panel(request, sit, pantalla), 'chat_desde': pantalla}
