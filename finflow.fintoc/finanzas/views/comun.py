# Ayudas que comparten varias pantallas.

from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

from ..models import Boleta
from ..navegacion import es_demo
from ..servicios import avisos
from ..servicios.clasificacion import CATEGORIAS


# Vuelve a la página anterior (solo si es de este mismo sitio).
def volver(request, defecto='inicio'):
    destino = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if destino and url_has_allowed_host_and_scheme(destino, {request.get_host()}, request.is_secure()):
        return redirect(destino)
    return redirect(defecto)


# Los avisos de ahora quedan en el historial de notificaciones (el usuario de ejemplo no guarda nada).
def guardar_avisos(request, sit):
    if sit.get('avisos') and not es_demo(request.user):
        avisos.guardar_nuevos(request.user, sit['avisos'])


# Identificadores de los movimientos que tienen boleta adjunta.
def con_boleta(usuario):
    return set(Boleta.objects.filter(usuario=usuario).values_list('movimiento', flat=True))


# Agrega a cada presupuesto cuánto se pasó del tope.
def con_exceso(presupuestos):
    return [{**b, 'exceso': b['spent'] - b['monto']} for b in presupuestos]


# Todas las categorías conocidas, para sugerir en los formularios.
def categorias(sit):
    e = sit['estado']
    tags = [t['tag'] for t in sit['d']['txs'] if t.get('tag')] if sit['d'] else []
    return sorted(set(CATEGORIAS + [r['categoria'] for r in e['reglas']] + [p['categoria'] for p in e['presupuestos']] + tags + ['otros']))
