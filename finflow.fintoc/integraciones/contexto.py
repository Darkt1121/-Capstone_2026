# Asistente en las pantallas del panel: el botón aparece si hay llave de Groq, y el panel al costado si el
# usuario lo dejó abierto.

from django.conf import settings
from django.urls import Resolver404, resolve

from finanzas.navegacion import es_demo, pantalla_inicial, sit_de

# Pantallas que muestran el panel, y la pestaña que se le cuenta a la IA para dar contexto.
PANTALLAS = {'inicio': 'inicio', 'movimientos': 'movimientos', 'movimiento': 'movimientos', 'proyeccion': 'proyeccion',
             'plan': 'plan', 'reporte': 'reporte', 'calendario': 'calendario', 'perfil': 'perfil', 'notificaciones': 'inicio'}


# Datos del panel del asistente para todas las pantallas (si hay llave de Groq).
def asistente(request):
    from .views import PANEL, datos_panel

    if not request.user.is_authenticated or not settings.GROQ_API_KEY:
        return {}
    if not request.session.get(PANEL):
        return {'ia_activa': True}
    try:
        pantalla = PANTALLAS.get(resolve(request.path_info).url_name)
    except Resolver404:
        pantalla = None
    if not pantalla or (not es_demo(request.user) and pantalla_inicial(request.user) != 'inicio'):
        return {'ia_activa': True}
    return {'ia_activa': True, 'chat': datos_panel(request, sit_de(request)), 'chat_desde': pantalla}
