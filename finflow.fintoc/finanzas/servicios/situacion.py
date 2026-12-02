"""Junta todo lo que necesitan las pantallas: movimientos clasificados, saldos, proyección, resumen del mes,
salud, SII, presupuestos, metas y avisos. Equivale a derive() de la página."""

import hashlib
import json
from datetime import date

from django.core.cache import caches
from django.db.models import Count, Max, Prefetch

from . import avisos
from .movimientos import armar_movimientos
from .plan import saldos_por_cuenta, estado_presupuestos, plan_por_dia, estado_meta, resumen_mes
from .proyeccion import proyectar
from .salud import calcular_salud, calcular_sii
from .util import clave_mes, mes_anterior

MINIMO_INICIAL = 400000


def derivar(accounts, holder, rules, reglas, minimum):
    """Los datos calculados a partir de las cuentas (None si no hay cuentas)."""
    if not accounts:
        return None
    txs = armar_movimientos(accounts, holder, rules, reglas)
    bals = saldos_por_cuenta(accounts)
    total = sum(b['balance'] for b in bals)
    today = '0000'
    for b in bals:
        if b['lastDate'] and b['lastDate'] > today:
            today = b['lastDate']
    proj = proyectar(txs, total, today, minimum)
    ym = mes_anterior(clave_mes(today))
    por_tag = {}
    for t in txs:
        if not t['internal'] and t['amount'] < 0:
            k = t.get('tag') or 'otros'
            por_tag[k] = por_tag.get(k, 0) - t['amount']
    cats = sorted((k for k in por_tag if k != 'otros'), key=lambda k: -por_tag[k])[:5]
    return {'txs': txs, 'bals': bals, 'total': total, 'today': today, 'proj': proj, 'ym': ym, 'cats': cats,
            'month': resumen_mes(txs, ym)}


def cuentas_de(usuario):
    """Las cuentas del usuario con sus movimientos, con la misma forma que usaba la página (solo las que tienen movimientos)."""
    from finanzas.models import Cuenta, Movimiento

    cuentas = []
    movs = Prefetch('movimientos', queryset=Movimiento.objects.order_by('orden'))
    for c in Cuenta.objects.filter(usuario=usuario).order_by('id').prefetch_related(movs):
        filas = [{'date': m.fecha.isoformat(), 'description': m.descripcion, 'amount': m.monto, 'balance': m.saldo, '_line': m.linea}
                 for m in c.movimientos.all()]
        if filas:
            cuentas.append({'id': c.clave, 'name': c.nombre, 'bank': c.banco, 'source': c.origen, 'rows': filas})
    return cuentas


def estado(usuario, con_cuentas=True):
    """Lo que el usuario tiene guardado, con la misma forma que usaba la página."""
    from finanzas.models import Ajustes

    a = Ajustes.objects.filter(usuario=usuario).first()
    return {
        'accounts': cuentas_de(usuario) if con_cuentas else None,
        'holder': a.titular if a else '',
        'rules': (a.correcciones if a else None) or {},
        'minimum': a.saldo_minimo if a else MINIMO_INICIAL,
        'modo': a.modo if a else 'negocio',
        'reglas': list(usuario.reglas.order_by('id').values('texto', 'categoria', 'ambito')),
        'presupuestos': list(usuario.presupuestos.order_by('categoria').values('categoria', 'monto')),
        'metas': [{'id': m.id, 'nombre': m.nombre, 'monto': m.monto, 'fecha': m.fecha.isoformat(), 'aporte': m.aporte,
                   'ahorrado': m.ahorrado} for m in usuario.metas.order_by('id')],
    }


def huella(usuario, e):
    """Llave del cálculo guardado: cambia apenas cambia algo que lo afecta (movimientos, cuentas, titular,
    correcciones, reglas o mínimo). Los movimientos nuevos siempre traen ids nuevos, así que con la cantidad y
    el id más alto basta para saber si cambiaron."""
    from finanzas.models import Cuenta, Movimiento

    movs = Movimiento.objects.filter(cuenta__usuario=usuario).aggregate(n=Count('id'), ultimo=Max('id'))
    cuentas = list(Cuenta.objects.filter(usuario=usuario).order_by('id').values_list('id', 'clave', 'nombre', 'banco', 'origen'))
    datos = json.dumps([movs, cuentas, e['holder'], e['rules'], e['reglas'], e['minimum']], sort_keys=True, default=str)
    return f'situacion:{usuario.pk}:' + hashlib.sha256(datos.encode()).hexdigest()


def situacion(usuario, sii_retenido=False, ejemplo=False, hoy_real=None, modo=None):
    """Todo lo que muestran las pantallas. "hoy_real" es la fecha de hoy (por defecto, la del servidor).
    "modo" reemplaza el guardado (lo usa el usuario de ejemplo, que elige el modo en su sesión). Si el usuario
    no tiene cuentas, "d" es None.

    Clasificar los movimientos y proyectar el saldo es lo que más cuesta (segundos con miles de movimientos), así
    que se guarda en la caché "calculos" con la huella de los datos y se reusa mientras no cambien."""
    e = estado(usuario, con_cuentas=False)
    if modo:
        e['modo'] = modo
    clave = huella(usuario, e)
    calculo = caches['calculos'].get(clave)
    if calculo is None:
        accounts = cuentas_de(usuario)
        calculo = {'accounts': accounts, 'd': derivar(accounts, e['holder'], e['rules'], e['reglas'], e['minimum'])}
        caches['calculos'].set(clave, calculo)
    e['accounts'] = calculo['accounts']
    return armar(e, usuario, sii_retenido, ejemplo, hoy_real, d=calculo['d'])


def armar(e, usuario, sii_retenido=False, ejemplo=False, hoy_real=None, d=None):
    """Lo mismo que situacion(), a partir de un estado ya leído (sirve para probar sin base de datos)."""
    if d is None:
        d = derivar(e['accounts'], e['holder'], e['rules'], e['reglas'], e['minimum'])
    out = {'estado': e, 'modo': e['modo'], 'd': d}
    if not d:
        return out
    ym = clave_mes(d['today'])
    out.update(
        plan_diario=plan_por_dia(d),
        salud=calcular_salud(d, e['presupuestos'], e['modo']),
        sii=calcular_sii(d, sii_retenido),
        presupuestos=estado_presupuestos(e['presupuestos'], d['txs'], ym),
        metas=[{**m, 'estado': estado_meta(m, d['txs'], d['today'], d['proj'])} for m in e['metas']],
        avisos=avisos.calcular(d, usuario, ejemplo, e['presupuestos'], hoy_real or date.today().isoformat()),
    )
    return out
