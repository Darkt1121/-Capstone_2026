"""Junta todo lo que necesitan las pantallas: movimientos clasificados, saldos, proyección, resumen del mes,
salud, SII, presupuestos, metas y avisos. Equivale a derive() de la página."""

from datetime import date

from django.db.models import Prefetch

from . import avisos
from .movimientos import build_transactions
from .plan import balances, budget_status, daily_plan, goal_status, month_summary
from .proyeccion import project
from .salud import calc_salud, calc_sii
from .util import month_key, prev_month

MINIMO_INICIAL = 400000


def derivar(accounts, holder, rules, reglas, minimum):
    """Los datos calculados a partir de las cuentas (None si no hay cuentas)."""
    if not accounts:
        return None
    txs = build_transactions(accounts, holder, rules, reglas)
    bals = balances(accounts)
    total = sum(b['balance'] for b in bals)
    today = '0000'
    for b in bals:
        if b['lastDate'] and b['lastDate'] > today:
            today = b['lastDate']
    proj = project(txs, total, today, minimum)
    ym = prev_month(month_key(today))
    por_tag = {}
    for t in txs:
        if not t['internal'] and t['amount'] < 0:
            k = t.get('tag') or 'otros'
            por_tag[k] = por_tag.get(k, 0) - t['amount']
    cats = sorted((k for k in por_tag if k != 'otros'), key=lambda k: -por_tag[k])[:5]
    return {'txs': txs, 'bals': bals, 'total': total, 'today': today, 'proj': proj, 'ym': ym, 'cats': cats,
            'month': month_summary(txs, ym)}


def estado(usuario):
    """Lo que el usuario tiene guardado, con la misma forma que usaba la página."""
    from finanzas.models import Ajustes, Cuenta, Movimiento

    a = Ajustes.objects.filter(usuario=usuario).first()
    cuentas = []
    movs = Prefetch('movimientos', queryset=Movimiento.objects.order_by('orden'))
    for c in Cuenta.objects.filter(usuario=usuario).order_by('id').prefetch_related(movs):
        filas = [{'date': m.fecha.isoformat(), 'description': m.descripcion, 'amount': m.monto, 'balance': m.saldo, '_line': m.linea}
                 for m in c.movimientos.all()]
        if filas:
            cuentas.append({'id': c.clave, 'name': c.nombre, 'bank': c.banco, 'source': c.origen, 'rows': filas})
    return {
        'accounts': cuentas,
        'holder': a.titular if a else '',
        'rules': (a.correcciones if a else None) or {},
        'minimum': a.saldo_minimo if a else MINIMO_INICIAL,
        'modo': a.modo if a else 'negocio',
        'reglas': list(usuario.reglas.order_by('id').values('texto', 'categoria', 'ambito')),
        'presupuestos': list(usuario.presupuestos.order_by('categoria').values('categoria', 'monto')),
        'metas': [{'id': m.id, 'nombre': m.nombre, 'monto': m.monto, 'fecha': m.fecha.isoformat(), 'aporte': m.aporte,
                   'ahorrado': m.ahorrado} for m in usuario.metas.order_by('id')],
    }


def situacion(usuario, sii_retenido=False, ejemplo=False, hoy_real=None, modo=None):
    """Todo lo que muestran las pantallas. "hoy_real" es la fecha
    de hoy (por defecto, la del servidor). "modo" reemplaza el guardado (lo usa el usuario de ejemplo, que
    elige el modo en su sesión). Si el usuario no tiene cuentas, "d" es None."""
    e = estado(usuario)
    if modo:
        e['modo'] = modo
    return armar(e, usuario, sii_retenido, ejemplo, hoy_real)


def armar(e, usuario, sii_retenido=False, ejemplo=False, hoy_real=None):
    """Lo mismo que situacion(), a partir de un estado ya leído (sirve para probar sin base de datos)."""
    d = derivar(e['accounts'], e['holder'], e['rules'], e['reglas'], e['minimum'])
    out = {'estado': e, 'modo': e['modo'], 'd': d}
    if not d:
        return out
    ym = month_key(d['today'])
    out.update(
        plan_diario=daily_plan(d),
        salud=calc_salud(d, e['presupuestos'], e['modo']),
        sii=calc_sii(d, sii_retenido),
        presupuestos=budget_status(e['presupuestos'], d['txs'], ym),
        metas=[{**m, 'estado': goal_status(m, d['txs'], d['today'], d['proj'])} for m in e['metas']],
        avisos=avisos.calcular(d, usuario, ejemplo, e['presupuestos'], hoy_real or date.today().isoformat()),
    )
    return out
