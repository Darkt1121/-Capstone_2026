# Lista de movimientos (con filtros y búsqueda) y detalle de un movimiento.

import re
from datetime import date

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from ..forms import MovimientoForm
from ..models import Boleta
from ..navegacion import AVISO_DEMO, con_datos, es_demo, sin_demo, sit_de
from ..servicios import correcciones
from ..servicios.clasificacion import clave_contraparte, datos_comercio
from ..servicios.util import tipo_titulo
from .comun import categorias, con_boleta, guardar_avisos

DIAS_SEM = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']
FILTROS = ('todos', 'negocio', 'personal', 'revisar', 'internas')


# Movimientos que pasan el filtro, la búsqueda y la cuenta elegida (más nuevos primero).
def _visibles(d, filtro, q, cuenta):
    q = q.strip().upper()
    digitos = re.sub(r'\D', '', q)
    out = []
    for t in d['txs']:
        if cuenta != 'todas' and t['account'] != cuenta:
            continue
        if filtro == 'negocio' and (t['internal'] or t['scope'] != 'negocio'):
            continue
        if filtro == 'personal' and (t['internal'] or t['scope'] != 'personal'):
            continue
        if filtro == 'revisar' and (t['internal'] or not t['review']):
            continue
        if filtro == 'internas' and not t['internal']:
            continue
        if q and q not in t['description'].upper() and q not in t['comercio'].upper() and q not in (t.get('tag') or '').upper() \
                and not (digitos and digitos in str(abs(t['amount']))):
            continue
        out.append(t)
    return list(reversed(out))


# Letra del círculo de cada fila (⇄ para traspasos).
def _inicial(t):
    if t['internal'] or t.get('dup'):
        return '⇄'
    ch = (t.get('comercio') or '?').strip()[:1].upper()
    return ch if re.match(r'[A-ZÁÉÍÓÚÑ0-9]', ch) else '•'


# Cuántos movimientos hay en cada filtro.
def _contar(txs):
    conteo = dict.fromkeys(FILTROS, 0)
    for t in txs:
        conteo['todos'] += 1
        if t['internal']:
            conteo['internas'] += 1
        else:
            conteo[t['scope']] += 1
            conteo['revisar'] += 1 if t['review'] else 0
    return conteo


# Entradas, salidas y traspasos internos de la lista, más el neto de cada día (sin repetidos).
def _totales(lista):
    entradas = salidas = internas = 0
    neto_dia = {}
    for t in lista:
        if t.get('dup'):
            continue
        if t['internal']:
            internas += t['amount'] if t['amount'] > 0 else 0
            continue
        if t['amount'] > 0:
            entradas += t['amount']
        else:
            salidas -= t['amount']
        neto_dia[t['date']] = neto_dia.get(t['date'], 0) + t['amount']
    return entradas, salidas, internas, neto_dia


# Agrupa los primeros 160 movimientos por fecha.
def _por_dia(lista, neto_dia, boletas):
    dias, actual = [], None
    for t in lista[:160]:
        if t['date'] != actual:
            actual = t['date']
            dias.append({'fecha': actual, 'dia': DIAS_SEM[date.fromisoformat(actual).weekday()], 'neto': neto_dia.get(actual), 'filas': []})
        dias[-1]['filas'].append({**t, 'inicial': _inicial(t), 'boleta': t['id'] in boletas})
    return dias


# Lista de movimientos con filtros, búsqueda y totales.
@con_datos
def movimientos(request):
    sit = sit_de(request)
    guardar_avisos(request, sit)
    d, personal = sit['d'], sit['modo'] == 'personal'
    filtro = request.GET.get('f', 'todos')
    if filtro not in FILTROS or (personal and filtro in ('negocio', 'personal')):
        filtro = 'todos'
    q, cuenta = request.GET.get('q', ''), request.GET.get('cuenta', 'todas')
    conteo = _contar(d['txs'])
    lista = _visibles(d, filtro, q, cuenta)
    entradas, salidas, internas, neto_dia = _totales(lista)
    filtros = [('todos', 'Todos'), ('revisar', 'Por revisar'), ('internas', 'Entre tus cuentas')] if personal else \
        [('todos', 'Todos'), ('negocio', 'Negocio'), ('personal', 'Personal'), ('revisar', 'Por revisar'), ('internas', 'Entre tus cuentas')]
    return render(request, 'finanzas/movimientos.html', {
        'sit': sit, 'filtro': filtro, 'q': q, 'cuenta': cuenta, 'conteo': conteo, 'filtros': [(f, l, conteo[f]) for f, l in filtros],
        'lista': lista, 'dias': _por_dia(lista, neto_dia, con_boleta(request.user)),
        'entradas': entradas, 'salidas': salidas, 'neto': entradas - salidas, 'internas': internas,
        'hay_filtro': q.strip() != '' or cuenta != 'todas' or filtro != 'todos', 'cuentas': sit['estado']['accounts'],
    })


# El movimiento con ese id, o 404.
def _buscar_tx(sit, tx_id):
    t = next((x for x in sit['d']['txs'] if x['id'] == tx_id), None)
    if not t:
        raise Http404('No encontramos ese movimiento.')
    return t


# Detalle de un movimiento: glosa original, ámbito, categoría, traspaso propio, repetidos y boleta.
@con_datos
def movimiento(request, tx_id):
    sit = sit_de(request)
    t = _buscar_tx(sit, tx_id)
    siguiente = request.POST.get('next') or request.GET.get('next') or ''
    if not (siguiente.startswith('/') and url_has_allowed_host_and_scheme(siguiente, {request.get_host()}, request.is_secure())):
        siguiente = ''   # solo direcciones de este mismo sitio
    if request.method == 'POST':
        if es_demo(request.user):
            messages.info(request, AVISO_DEMO)
            return redirect('movimiento', tx_id=tx_id)
        form = MovimientoForm(request.POST)
        if form.is_valid():
            datos = form.cleaned_data
            scope = datos['scope'] if datos['scope'] in ('negocio', 'personal') and sit['modo'] != 'personal' else t['scope']
            correcciones.guardar_movimiento(request.user, sit['d']['txs'], t, datos['interno'], datos['a_todos'], scope, datos['categoria'])
            messages.success(request, 'Guardamos tus cambios.')
            return redirect(siguiente or 'movimientos')
    boleta = Boleta.objects.filter(usuario=request.user, movimiento=t['id']).first()
    return render(request, 'finanzas/movimiento.html', {
        'sit': sit, 't': t, 'clave': datos_comercio(t['description'])['key'], 'categorias': categorias(sit), 'boleta': boleta,
        'contraparte': t['comercio'] or tipo_titulo(clave_contraparte(t['description'])) or 'esta contraparte',
        'next': siguiente})


# Decide qué hacer con un posible movimiento repetido.
@require_POST
@sin_demo
def repetido(request, tx_id):
    correcciones.decidir_repetido(request.user, tx_id, request.POST.get('decision', ''))
    return redirect('movimiento', tx_id=tx_id)
