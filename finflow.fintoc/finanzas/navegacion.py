"""Piezas comunes de las vistas: a qué pantalla va cada usuario, el modo Negocio/Personal, el usuario de
ejemplo (solo para mirar) y la situación calculada de la petición actual."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

from .servicios.situacion import situacion

POLITICA = '2026-11-12'   # versión de la política de privacidad; si cambia, todos deben aceptarla de nuevo
DEMO_EMAIL = 'demo@finflow.local'
MODOS = ('negocio', 'personal')
AVISO_DEMO = 'Estás viendo datos de ejemplo, solo para mirar. Crea una cuenta para usar los tuyos.'


def es_demo(usuario):
    return getattr(usuario, 'email', None) == DEMO_EMAIL


def consintio(usuario):
    from .models import Ajustes

    a = Ajustes.objects.filter(usuario=usuario).first()
    return bool(a and a.consentimiento and a.politica_version == POLITICA)


def pantalla_inicial(usuario):
    """Si ya aceptó la política y tiene cuentas con movimientos, al panel; si no, a la configuración inicial."""
    if not consintio(usuario):
        return 'bienvenida'
    return 'inicio' if usuario.cuentas.filter(movimientos__isnull=False).exists() else 'agregar_cuenta'


def modo_elegido(request):
    """Modo elegido antes de tener cuenta (o por el usuario de ejemplo): se guarda en la sesión."""
    m = request.session.get('modo')
    return m if m in MODOS else 'negocio'


def modo_de(request):
    if es_demo(request.user):
        return modo_elegido(request)
    from .models import Ajustes

    a = Ajustes.objects.filter(usuario=request.user).first()
    return a.modo if a else 'negocio'


def simulacion(request):
    """Escenario del simulador "¿Qué pasa si…?" desde la dirección (?ing=&gas=&dia=), con los mismos topes que los controles."""
    def numero(nombre, lo, hi):
        try:
            return max(lo, min(hi, int(request.GET.get(nombre, 0))))
        except (TypeError, ValueError):
            return 0
    sim = {'extraIncome': numero('ing', 0, 1000000), 'extraExpense': numero('gas', 0, 800000), 'dailyDelta': numero('dia', -20000, 10000)}
    return sim if any(sim.values()) else None


def sit_de(request):
    """La situación del usuario. Se calcula una sola vez por petición (la pueden pedir varias partes de una misma vista)."""
    if not getattr(request, '_sit', None):
        demo = es_demo(request.user)
        request._sit = situacion(request.user, sii_retenido=request.session.get('sii_retenido', False), ejemplo=demo,
                                 modo=modo_elegido(request) if demo else None)
    return request._sit


def con_datos(vista):
    """Pantallas del panel: piden sesión, la política aceptada y al menos una cuenta."""
    @login_required
    @wraps(vista)
    def interna(request, *args, **kwargs):
        if not es_demo(request.user):
            destino = pantalla_inicial(request.user)
            if destino != 'inicio':
                return redirect(destino)
        return vista(request, *args, **kwargs)
    return interna


def sin_demo(vista):
    """Acciones que cambian datos: el usuario de ejemplo solo puede mirar."""
    @login_required
    @wraps(vista)
    def interna(request, *args, **kwargs):
        if es_demo(request.user):
            messages.info(request, AVISO_DEMO)
            anterior = request.META.get('HTTP_REFERER')
            if anterior and url_has_allowed_host_and_scheme(anterior, {request.get_host()}, request.is_secure()):
                return redirect(anterior)
            return redirect('inicio')
        return vista(request, *args, **kwargs)
    return interna
