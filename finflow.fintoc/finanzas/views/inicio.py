# Panel de inicio: saldo, gastos por categoría, simulador, próximos cobros, presupuestos, metas y bolsillo SII.

from datetime import date

from django.shortcuts import render
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

from ..navegacion import con_datos, es_demo, simulacion, sit_de
from ..servicios import graficos
from ..servicios.plan import resumen_mes, proximos_cargos
from ..servicios.util import sumar_dias, capitalizar, clave_mes, nombre_mes, mes_anterior
from .comun import con_boleta, con_exceso, guardar_avisos, volver
from .proyeccion import simulador

PERIODOS = {30: 'últimos 30 días', 90: 'últimos 90 días', 180: 'últimos 6 meses'}


# Salud financiera con las medidas del anillo del puntaje.
def con_anillo(h):
    c = 2 * 3.141592653589793 * 26
    return {**h, 'anillo': {'c': f'{c:.2f}', 'off': f"{c * (1 - h['score'] / 100):.2f}"}}


# Primer nombre del usuario, para el saludo.
def nombre_de(sit, usuario):
    return (sit['estado']['holder'] or usuario.nombre or '').split(' ')[0] or 'hola'


# Cobros fijos de los próximos 7 días, con "Hoy", "Mañana" o "En N días".
def proximos_cobros(request, d):
    hoy = date.today().isoformat()
    desde = d['today'] if es_demo(request.user) or d['today'] > hoy else hoy
    cuando = lambda n: 'Hoy' if n == 0 else 'Mañana' if n == 1 else f'En {n} días'
    return [{**c, 'cuando': cuando(c['inDays'])} for c in proximos_cargos(d['proj']['recurring'], desde, 7)]


# Barra apilada del mes: ingresos y gastos de negocio y personales.
def _barras_resumen(d):
    m = d['month']
    tot = m['ingreso_negocio'] + m['gasto_operacional'] + m['ingreso_personal'] + m['gasto_personal'] or 1
    return [(f"{v / tot * 100:.1f}", c) for v, c in [(m['ingreso_negocio'], ''), (m['gasto_operacional'], 'bg-primary bg-opacity-50'),
                                                      (m['ingreso_personal'], 'bar-personal-soft'), (m['gasto_personal'], 'bar-personal')]]


# Lente "negocio": neto, margen, evolución de 4 meses y últimos movimientos con o sin boleta.
def _datos_negocio(request, sit, desde, hasta, total_gasto):
    d = sit['d']
    ym = clave_mes(d['today'])
    meses = [mes_anterior(mes_anterior(mes_anterior(ym))), mes_anterior(mes_anterior(ym)), mes_anterior(ym), ym]
    res = [resumen_mes(d['txs'], x) for x in meses]
    negocio = [t for t in d['txs'] if not t['internal'] and t['scope'] == 'negocio']
    cobros = sum(t['amount'] for t in negocio if t['amount'] > 0 and desde <= t['date'] <= hasta)
    boletas = con_boleta(request.user)
    return {
        'neto_negocio': cobros - total_gasto,
        'margen': round(sit['sii']['utilidadBruta'] / sit['sii']['ingresoBanco'] * 100) if sit['sii']['ingresoBanco'] > 0 else None,
        'pulso': graficos.lineas([{'name': 'Cobros clientes', 'color': 'var(--s1)', 'vals': [r['ingreso_negocio'] for r in res]},
                                  {'name': 'Costos operativos', 'color': 'var(--warn)', 'dash': True, 'vals': [r['gasto_operacional'] for r in res]}],
                                 4, lambda i: capitalizar(nombre_mes(meses[i])[:3]), 'Evolución mensual de cobros y costos del negocio', h=190, zero=True, area=True),
        'ultimos_negocio': [{**t, 'boleta': t['id'] in boletas} for t in list(reversed(negocio))[:5]],
        'boletas_negocio': sum(1 for t in negocio if t['id'] in boletas),
    }


# Panel de inicio. Lo que muestra depende del modo y del lente elegido.
@con_datos
def inicio(request):
    sim = simulacion(request)
    sit = sit_de(request)
    guardar_avisos(request, sit)
    d, modo = sit['d'], sit['modo']
    dias = int(request.GET.get('periodo')) if request.GET.get('periodo') in ('30', '90', '180') else 90
    desde, hasta = sumar_dias(d['today'], -(dias - 1)), d['today']
    saldo = graficos.serie_saldo(sit['estado']['accounts'], desde, hasta)
    cambio = saldo[-1] - saldo[0]
    lente = request.GET.get('lente') if request.GET.get('lente') in ('resumen', 'negocio', 'personal') else 'resumen'
    if modo == 'personal':
        lente = 'puro'
    color = 'var(--personal)' if lente in ('puro', 'personal') else 'var(--s1)'
    ctx = {
        'sit': sit, 'd': d, 'p': d['proj'], 'plan': sit['plan_diario'], 'salud': con_anillo(sit['salud']), 'sii': sit['sii'],
        'nombre': nombre_de(sit, request.user),
        'lente': lente, 'periodo': dias, 'periodos': [(30, '30 días'), (90, '90 días'), (180, '6 meses')],
        'nombre_periodo': PERIODOS[dias], 'cambio': cambio,
        'cambio_pct': round(cambio / abs(saldo[0]) * 100) if abs(saldo[0]) >= 50000 else None,
        'grafico_saldo': graficos.lineas([{'name': 'Saldo total', 'color': color, 'vals': saldo}], len(saldo),
                                         lambda i: graficos.fecha_corta(sumar_dias(desde, i)), f'Saldo total en los {PERIODOS[dias]}',
                                         h=165, area=True),
        'simulador': simulador(request, d, sim, sit['estado']['minimum'], compacto=True),
        'cobros': proximos_cobros(request, d), 'presupuestos': con_exceso(sorted(sit['presupuestos'], key=lambda b: -b['pct'])),
        'metas': [{**m, 'avance': min(100, round(m['ahorrado'] / (m['monto'] or 1) * 100))} for m in sit['estado']['metas'][:3]],
    }
    scope = {'puro': None, 'personal': 'personal', 'negocio': 'negocio'}.get(lente)
    gastos = graficos.gastos_por_categoria(d['txs'], desde, hasta, d['cats'], scope)
    total = sum(g['total'] for g in gastos)
    ctx.update(gastos=[{**g, 'pct': round(g['total'] / total * 100)} for g in gastos], total_gasto=total,
               dona=graficos.dona(gastos, total) if total else None)
    if lente in ('puro', 'personal'):
        ctx['ritmo'] = graficos.ritmo(d['txs'], d['today'], 'personal' if lente == 'personal' else None)
    elif lente == 'resumen':
        ctx['barras'] = _barras_resumen(d)
    elif lente == 'negocio':
        ctx.update(_datos_negocio(request, sit, desde, hasta, total))
    return render(request, 'finanzas/inicio.html', ctx)


# Bolsillo SII: "Pago directo F29" o "Empresa retuvo" (se recuerda en la sesión).
@require_POST
@login_required
def sii_retencion(request):
    request.session['sii_retenido'] = request.POST.get('retenido') == '1'
    return volver(request)
