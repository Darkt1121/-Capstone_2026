# Pagos fijos (con cambio de precio) y proyección del saldo a 4 semanas.

import math

from .clasificacion import counterparty_key
from .util import add_days, diff_days, js_round, month_key, mulberry32

NAN = float('nan')


# División que da NaN si divide por cero.
def _dividir(a, b):
    return a / b if b else NAN   # en JavaScript, 0/0 da NaN y cualquier comparación con NaN es falsa


# Desviación estándar de una lista.
def _desviacion(valores, media):
    return math.sqrt(sum((v - media) ** 2 for v in valores) / len(valores))


# Movimientos que se repiten cada mes (≥3 meses, monto parecido, día parecido).
def recurring(txs):
    groups = {}
    all_months = len({month_key(t['date']) for t in txs})
    for t in txs:
        if t['internal']:
            continue
        k = counterparty_key(t['description']) + ('+' if t['amount'] > 0 else '-')
        groups.setdefault(k, []).append(t)
    out = []
    for k, lista in groups.items():
        months = {month_key(t['date']) for t in lista}
        if len(months) < 3 or len(months) < all_months * 0.75 or len(lista) > len(months) + 1:
            continue
        amts = [abs(t['amount']) for t in lista]
        mean = sum(amts) / len(amts)
        if _dividir(_desviacion(amts, mean), mean) > 0.25:
            continue
        days = sorted(int(t['date'][8:10]) for t in lista)
        day = days[len(days) // 2]
        # Solo para cobros de precio fijo (los anteriores casi iguales), como una suscripción.
        # Una cuenta de luz cambia todos los meses y no cuenta como "subió".
        prev = amts[:-1]
        prev_mean = sum(prev) / len(prev)
        prev_sd = _desviacion(prev, prev_mean)
        last = amts[-1]
        diff = last - prev_mean
        change = None
        if _dividir(prev_sd, prev_mean) <= 0.02 and abs(diff) >= 500 and _dividir(abs(diff), prev_mean) >= 0.05:
            change = {'prev': js_round(prev_mean), 'last': last, 'pct': js_round(diff / prev_mean * 100)}
        out.append({'key': k, 'name': counterparty_key(lista[0]['description']), 'sign': 1 if lista[0]['amount'] > 0 else -1,
                    'amount': last if change else js_round(mean), 'day': day, 'change': change, 'scope': lista[0]['scope'],
                    'months': len(months), 'ids': {t['id'] for t in lista}})
    return out


# Percentil de una lista ya ordenada.
def quantile(ordenados, q):
    pos = (len(ordenados) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return js_round(ordenados[lo] + (ordenados[hi] - ordenados[lo]) * (pos - lo))


# Semana con más escenarios bajo el mínimo.
def peor_semana(points):
    peor = points[0]
    for p in points:
        if p['belowOf20'] > peor['belowOf20'] or (p['belowOf20'] == peor['belowOf20'] and p['p50'] < peor['p50']):
            peor = p
    return peor


# Alerta si el saldo puede bajar del mínimo.
def alerta(enough, peor, minimum, daily_personal):
    if not (enough and (peor['p50'] < minimum or peor['belowOf20'] >= 3)):
        return None
    return {'week': peor['week'], 'start': peor['start'], 'end': peor['end'], 'amount': peor['p50'],
            'belowOf20': max(1, peor['belowOf20']), 'daysCovered': max(0, math.floor(peor['p50'] / daily_personal))}


# Proyección a 4 semanas: saldo de hoy + movimientos fijos en su fecha + el resto proyectado por semana.
# Para el rango se repite el cálculo 200 veces con la variación real de la historia.
def project(txs, start_balance, today, minimum, seed=None):
    weeks = 4
    hist = [t for t in txs if not t['internal'] and t['date'] <= today]
    first = hist[0]['date'] if hist else today
    history_days = diff_days(first, today)
    rec = recurring(hist)
    rec_ids = set().union(*(r['ids'] for r in rec)) if rec else set()

    # Flujo semanal no recurrente, semanas completas hacia atrás desde hoy.
    n_weeks = max(1, history_days // 7)
    weekly = [0] * n_weeks
    for t in hist:
        if t['id'] in rec_ids:
            continue
        w = diff_days(t['date'], today) // 7
        if w < n_weeks:
            weekly[n_weeks - 1 - w] += t['amount']
    # Holt: nivel + tendencia (alpha 0.3, beta 0.05).
    a, b = 0.3, 0.05
    level, trend, errors = weekly[0], 0, []
    for i in range(1, len(weekly)):
        errors.append(weekly[i] - (level + trend))
        prev = level
        level = a * weekly[i] + (1 - a) * (level + trend)
        trend = b * (level - prev) + (1 - b) * trend

    # Recurrentes que caen en las próximas 4 semanas.
    upcoming = []
    for d in range(1, weeks * 7 + 1):
        fecha = add_days(today, d)
        dom = int(fecha[8:10])
        for r in rec:
            if r['day'] == dom:
                upcoming.append({'date': fecha, 'name': r['name'], 'amount': r['sign'] * r['amount'], 'scope': r['scope'],
                                 'week': math.ceil(d / 7), 'change': r['change']})
    rec_by_week = [0, 0, 0, 0]
    for u in upcoming:
        rec_by_week[u['week'] - 1] += u['amount']

    enough = history_days >= 84   # ~3 meses (regla del proyecto)
    rand = mulberry32(seed or 2026)
    sims = 200
    paths = []
    for _ in range(sims):
        bal, p = start_balance, []
        for w in range(weeks):
            base = level + trend * (w + 1) if enough else 0
            noise = errors[math.floor(rand() * len(errors))] if enough and errors else 0
            bal += rec_by_week[w] + base + noise
            p.append(bal)
        paths.append(p)
    points = []
    for w in range(weeks):
        vals = sorted(p[w] for p in paths)
        below = sum(1 for v in vals if v < minimum) / sims
        points.append({'week': w + 1, 'end': add_days(today, (w + 1) * 7), 'start': add_days(today, w * 7 + 1),
                       'p10': quantile(vals, 0.1), 'p50': quantile(vals, 0.5), 'p90': quantile(vals, 0.9),
                       'below': below, 'belowOf20': js_round(below * 20)})
    # Gasto personal diario promedio (últimos 90 días) para expresar "días cubiertos".
    since = add_days(today, -90)
    personal_spend = sum(-t['amount'] for t in hist if t['date'] > since and t['scope'] == 'personal' and t['amount'] < 0)
    daily_personal = max(1, js_round(personal_spend / 90))
    return {'today': today, 'startBalance': start_balance, 'minimum': minimum, 'enough': enough, 'historyDays': history_days,
            'points': points, 'upcoming': upcoming, 'recurring': rec, 'dailyPersonal': daily_personal,
            'alert': alerta(enough, peor_semana(points), minimum, daily_personal)}
