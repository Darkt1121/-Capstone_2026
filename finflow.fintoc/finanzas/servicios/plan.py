# Resumen del mes, saldos, presupuestos, metas de ahorro, recordatorios, reporte, exportar a CSV
# y lo que se puede gastar por día.

import math
import re

from .util import sumar_dias, dias_entre, formato_pesos, redondear_js, clave_mes, mes_anterior, fecha_corta, ultimo_dia


# Ingresos y gastos de negocio y personales de un mes.
def resumen_mes(txs, ym):
    s = {'ym': ym, 'ingreso_negocio': 0, 'gasto_operacional': 0, 'ingreso_personal': 0, 'gasto_personal': 0,
         'internal': 0, 'internalCount': 0}
    for t in txs:
        if clave_mes(t['date']) != ym:
            continue
        if t['internal']:
            if t['amount'] > 0 and not t.get('dup'):
                s['internal'] += t['amount']
                s['internalCount'] += 1
            continue
        s[t['category']] += abs(t['amount'])
    s['utilidad'] = s['ingreso_negocio'] - s['gasto_operacional']
    return s


# Último saldo conocido de cada cuenta.
def saldos_por_cuenta(accounts):
    out = []
    for a in accounts:
        rows = a['rows']
        last = rows[-1] if rows else None
        opening = rows[0]['balance'] - rows[0]['amount'] if rows[0].get('balance') is not None else 0
        bal = last['balance'] if last and last.get('balance') is not None else opening + sum(r['amount'] for r in rows)
        out.append({'id': a['id'], 'name': a['name'], 'balance': bal, 'lastDate': last['date'] if last else None})
    return out


# Presupuestos: cuánto va gastado en el mes en cada categoría con tope. Aviso al 80 % y al 100 %.
def estado_presupuestos(budgets, txs, ym):
    out = []
    for b in budgets or []:
        spent = sum(-t['amount'] for t in txs if not t['internal'] and t['amount'] < 0 and clave_mes(t['date']) == ym
                    and (t.get('tag') or 'otros') == b['categoria'])
        pct = redondear_js(spent / b['monto'] * 100)
        out.append({**b, 'spent': spent, 'pct': pct, 'level': 'pasado' if pct >= 100 else 'cerca' if pct >= 80 else 'ok'})
    return out


# Cuánto sobró en promedio al mes (lo que entró menos lo que salió), en los últimos meses completos.
def excedente_mensual(txs, today, n=3):
    ym, vals = clave_mes(today), []
    for _ in range(n):
        ym = mes_anterior(ym)
        ms = [t for t in txs if not t['internal'] and clave_mes(t['date']) == ym]
        if ms:
            vals.append(sum(t['amount'] for t in ms))
    return redondear_js(sum(vals) / len(vals)) if vals else None


# Meta de ahorro: cuánto hay que guardar al mes, si el aporte alcanza y si lo que sobra cada mes
# y la proyección de saldo lo permiten.
def estado_meta(goal, txs, today, projection):
    ahorrado, aporte = goal.get('ahorrado') or 0, goal.get('aporte') or 0
    left = max(0, goal['monto'] - ahorrado)
    days = dias_entre(today, goal['fecha'])
    # Meses de calendario que quedan: del 15 de octubre al 15 de febrero son 4.
    y1, m1, d1 = map(int, today.split('-'))
    y2, m2, d2 = map(int, goal['fecha'].split('-'))
    months = max(1, (y2 - y1) * 12 + (m2 - m1) - (1 if d2 < d1 else 0))
    needed = math.ceil(left / months / 100) * 100
    surplus = excedente_mensual(txs, today)
    with_plan = aporte * months
    pct = min(100, redondear_js(ahorrado / goal['monto'] * 100))
    base = {'left': left, 'months': months, 'surplus': surplus, 'pct': pct}
    if left == 0:
        return {**base, 'needed': 0, 'state': 'ok', 'text': 'Ya juntaste lo que necesitabas.'}
    if days < 0:
        return {**base, 'needed': needed, 'state': 'mal', 'text': f'La fecha ya pasó y te faltan {formato_pesos(left)}.'}
    parts = [f"Te faltan {formato_pesos(left)}: son {formato_pesos(needed)} al mes por {months} {'mes' if months == 1 else 'meses'}."]
    if aporte:
        parts.append(f'Con tu aporte de {formato_pesos(aporte)} al mes llegas a tiempo.' if with_plan >= left
                     else f'Con {formato_pesos(aporte)} al mes juntarías {formato_pesos(with_plan)}; te faltarían {formato_pesos(left - with_plan)}.')
    if surplus is None:
        parts.append('Aún no tenemos un mes completo para saber cuánto te sobra.')
    elif surplus >= needed:
        parts.append(f'En los últimos meses te sobraron en promedio {formato_pesos(surplus)} al mes, así que te alcanza.')
    elif surplus > 0:
        parts.append(f'En los últimos meses te sobraron en promedio {formato_pesos(surplus)} al mes, menos de lo que necesitas.')
    else:
        parts.append('En los últimos meses salió más plata de la que entró, así que hoy no te sobra para esta meta.')
    alerta = projection and projection.get('alert')
    if alerta:
        parts.append(f"Ojo: tu proyección muestra que podrías bajar de tu mínimo la semana del {fecha_corta(alerta['start'])}.")
    ok = (not aporte or with_plan >= left) and surplus is not None and surplus >= needed and not alerta
    state = 'ok' if ok else 'justo' if surplus is not None and surplus > 0 else 'mal'
    return {**base, 'needed': needed, 'state': state, 'text': ' '.join(parts)}


# Recordatorios: los pagos fijos que se cobran en los próximos días ("en 3 días se cobra X").
def proximos_cargos(rec, from_iso, days=7):
    out = []
    for r in rec:
        if r['sign'] > 0:
            continue
        for d in range(days + 1):
            fecha = sumar_dias(from_iso, d)
            if int(fecha[8:10]) == min(r['day'], ultimo_dia(int(fecha[:4]), int(fecha[5:7]))):
                out.append({'date': fecha, 'inDays': d, 'name': r['name'], 'amount': r['amount'], 'change': r['change']})
                break
    return sorted(out, key=lambda c: c['inDays'])


# Reporte negocio vs. personal: un resumen por mes y los gastos del negocio por categoría.
def reporte_negocio(txs):
    months = sorted({clave_mes(t['date']) for t in txs}, reverse=True)
    rows = [resumen_mes(txs, ym) for ym in months]
    total = {k: sum(r[k] for r in rows) for k in ['ingreso_negocio', 'gasto_operacional', 'utilidad', 'ingreso_personal', 'gasto_personal']}
    by = {}
    for t in txs:
        if not t['internal'] and t['scope'] == 'negocio' and t['amount'] < 0:
            k = t.get('tag') or 'otros'
            by[k] = by.get(k, 0) - t['amount']
    gastos = sorted(({'name': k, 'total': v} for k, v in by.items()), key=lambda x: -x['total'])
    return {'rows': rows, 'total': total, 'businessByTag': gastos}


# Los movimientos en CSV, para exportar.
def a_csv(txs):
    # Pone comillas si el valor lo necesita.
    def esc(v):
        v = str(v)
        return '"' + v.replace('"', '""') + '"' if re.search(r'[",\n]', v) else v

    filas = ['fecha,cuenta,descripcion,monto,ambito,categoria,transferencia_interna']
    for t in txs:
        filas.append(','.join(esc(v) for v in [t['date'], t['accountName'], t['description'], t['amount'], t['scope'],
                                               t['category'], 1 if t['internal'] else 0]))
    return '\n'.join(filas)


# Cuánto se puede gastar por día en las próximas 4 semanas sin bajar del mínimo.
def plan_por_dia(d):
    up = d['proj']['upcoming']
    income = sum(u['amount'] for u in up if u['amount'] > 0)
    fixed = sum(-u['amount'] for u in up if u['amount'] < 0)
    free = d['total'] + income - fixed - d['proj']['minimum']
    return {'income': income, 'fixed': fixed, 'free': free, 'perDay': max(0, math.floor(free / 28 / 100) * 100)}


# Gastos del mes por categoría. Deja las 6 más grandes y junta el resto en "otros".
def gasto_por_etiqueta(txs, ym):
    by = {}
    for t in txs:
        if t['internal'] or t['amount'] >= 0 or clave_mes(t['date']) != ym:
            continue
        k = t.get('tag') or 'otros'
        e = by.setdefault(k, {'name': k, 'total': 0, 'negocio': 0})
        e['total'] -= t['amount']
        if t['scope'] == 'negocio':
            e['negocio'] -= t['amount']
    otros = by.pop('otros', None)
    lista = sorted(by.values(), key=lambda x: -x['total'])
    resto = lista[6:] + ([otros] if otros else [])
    lista = lista[:6]
    if resto:
        lista.append({'name': 'otros', 'total': sum(r['total'] for r in resto), 'negocio': sum(r['negocio'] for r in resto)})
    return lista
