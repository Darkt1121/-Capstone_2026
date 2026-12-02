# Datos de los gráficos (traducidos de public/js/graficos). Python calcula los puntos y las plantillas
# dibujan el SVG; no hay JavaScript.

import math

from .util import sumar_dias, capitalizar, dias_entre, formato_pesos, formato_corto, clave_mes, fecha_corta, ultimo_dia


# Separación "redonda" de las líneas de la grilla (1, 2, 2,5, 5 o 10 por potencia de 10).
def _paso(lo, hi):
    raw = (hi - lo) / 3
    mag = 10 ** math.floor(math.log10(raw or 1)) if raw > 0 else 1
    return next(k * mag for k in (1, 2, 2.5, 5, 10) if k * mag >= raw)


# Líneas guía horizontales del gráfico, con su monto.
def _grilla(lo, hi, y):
    paso = _paso(lo, hi)
    out, v = [], math.ceil(lo / paso) * paso
    while v <= hi:
        out.append({'y': round(y(v), 1), 'y_texto': round(y(v) + 4, 1), 'texto': formato_corto(v)})
        v += paso
    return out


# Frase que resume la proyección.
def frase(p):
    if not p['enough']:
        return 'Con menos de 3 meses de historia mostramos solo tus gastos e ingresos fijos.'
    if p['alert']:
        return f"En {p['alert']['belowOf20']} de cada 20 escenarios tu saldo baja de tu mínimo la semana del {fecha_corta(p['alert']['start'])}."
    return 'En los 20 de cada 20 escenarios tu saldo se mantiene sobre tu mínimo.'


# Gráfico de la proyección a 4 semanas: banda de rango, línea del saldo probable y tu mínimo.
def proyeccion(d, w=640, h=260, compact=False):
    p = d['proj']
    pad_l, pad_r, pad_t, pad_b = (8, 16, 18, 30) if compact else (64, 28, 18, 30)
    xs = [pad_l + i * (w - pad_l - pad_r) / 4 for i in range(5)]
    todos = [p['startBalance'], p['minimum']] + [v for q in p['points'] for v in (q['p10'], q['p90'])]
    lo, hi = min(todos), max(todos)
    span = hi - lo or 1
    lo, hi = lo - span * 0.08, hi + span * 0.08

    # Monto -> posición vertical en el gráfico.
    def y(v):
        return pad_t + (hi - v) / (hi - lo) * (h - pad_t - pad_b)

    med = [p['startBalance']] + [q['p50'] for q in p['points']]
    up = [p['startBalance']] + [q['p90'] for q in p['points']]
    dn = [p['startBalance']] + [q['p10'] for q in p['points']]
    banda = ' '.join(f'{xs[i]:.1f},{y(v):.1f}' for i, v in enumerate(up)) + ' ' + ' '.join(
        f'{xs[i]:.1f},{y(v):.1f}' for i, v in reversed(list(enumerate(dn))))
    puntos = [{'x': round(xs[i], 1), 'y': round(y(v), 1), 'v': v} for i, v in enumerate(med)]
    a = p['alert']
    etiquetas = ['Hoy'] + [f"S{q['week']}" if compact else f"Sem {q['week']}" for q in p['points']]
    semanas = [{'titulo': 'Hoy', 'detalle': f"{formato_pesos(p['startBalance'])} · saldo actual"}] + [
        {'titulo': f"Semana {q['week']} · {fecha_corta(q['start'])} al {fecha_corta(q['end'])}",
         'detalle': f"Más probable {formato_pesos(q['p50'])} · rango {formato_pesos(q['p10'])} a {formato_pesos(q['p90'])} · {q['belowOf20']} de 20 escenarios bajo tu mínimo"}
        for q in p['points']]
    return {
        'w': w, 'h': h, 'compact': compact, 'pad_l': pad_l, 'x_texto': pad_l - 8, 'x_fin': w - pad_r, 'y_etiqueta': h - 8,
        'banda': banda, 'linea': ' '.join(f"{q['x']},{q['y']}" for q in puntos), 'puntos': puntos,
        'y_minimo': round(y(p['minimum']), 1), 'y_minimo_texto': round(y(p['minimum']) - 6, 1), 'minimo': p['minimum'],
        'grilla': [] if compact else _grilla(lo, hi, y),
        'etiquetas': [{'x': round(xs[i], 1), 'texto': t, 'ancla': 'start' if i == 0 else 'end' if i == 4 else 'middle', 'titulo': semanas[i]}
                      for i, t in enumerate(etiquetas)],
        'tam_letra': 14 if compact else 11,
        'alerta': puntos[a['week']] if a else None,
        'fin': puntos[4] if not a or a['week'] != 4 else None,
        'aria': f"Proyección de saldo a 4 semanas: hoy {formato_pesos(p['startBalance'])}; "
                + ', '.join(f"semana {q['week']} {formato_pesos(q['p50'])}" for q in p['points']) + '.',
    }


# Gráfico de líneas. series: [{'name', 'color', 'dash', 'vals': [número o None]}];
# etiquetas: función i -> texto del eje X.
def lineas(series, n, etiquetas, aria, w=460, h=220, zero=False, area=False):
    pad_l, pad_r, pad_t, pad_b = 54, 14, 14, 26
    vals = [v for s in series for v in s['vals'] if v is not None] or [0]
    lo, hi = min(vals), max(vals)
    if zero:
        lo = 0
    span = hi - lo or max(1, hi)
    if not zero:
        lo -= span * 0.08
    hi += span * 0.08

    # Índice -> posición horizontal en el gráfico.
    def x(i):
        return pad_l + (0 if n <= 1 else i * (w - pad_l - pad_r) / (n - 1))

    # Monto -> posición vertical en el gráfico.
    def y(v):
        return pad_t + (hi - v) / (hi - lo) * (h - pad_t - pad_b)

    salida = []
    for k, s in enumerate(series):
        tramo = [(i, v) for i, v in enumerate(s['vals']) if v is not None]
        if not tramo:
            continue
        d = ''.join(('L' if j else 'M') + f'{x(i):.1f},{y(v):.1f}' for j, (i, v) in enumerate(tramo))
        ult = tramo[-1][0]
        relleno = f'{d}L{x(ult):.1f},{y(lo):.1f}L{x(0):.1f},{y(lo):.1f}Z' if area and k == 0 else None
        salida.append({**s, 'd': d, 'relleno': relleno, 'fin': {'x': round(x(ult), 1), 'y': round(y(tramo[-1][1]), 1)} if k == 0 else None})
    marcas = sorted({0, (n - 1) // 2, n - 1})
    return {
        'w': w, 'h': h, 'pad_l': pad_l, 'x_texto': pad_l - 8, 'x_fin': w - pad_r, 'y_etiqueta': h - 7, 'aria': aria, 'series': salida,
        'color': series[0]['color'] if series else 'var(--s1)', 'grilla': _grilla(lo, hi, y),
        'etiquetas': [{'x': round(x(i), 1), 'texto': etiquetas(i), 'ancla': 'start' if k == 0 else 'end' if i == n - 1 else 'middle'}
                      for k, i in enumerate(marcas)],
    }


# Dona de gastos por categoría.
def dona(items, total):
    r = 70
    c = 2 * math.pi * r
    off, segs = 0, []
    for it in items:
        largo = it['total'] / total * c
        segs.append({**it, 'largo': f'{max(0.5, largo - 2):.2f}', 'offset': f'{-off:.2f}',
                     'pct': f"{round(it['total'] / total * 100)} %"})
        off += largo
    return {'segmentos': segs, 'circunferencia': f'{c:.2f}', 'total': total}


# Gastos del período por categoría. Las 5 principales tienen color propio; el resto va a "Otros".
def gastos_por_categoria(txs, desde, hasta, cats, scope=None):
    by_raw = {}
    for t in txs:
        if t['internal'] or t['amount'] >= 0 or t['date'] < desde or t['date'] > hasta:
            continue
        if scope and t['scope'] != scope:
            continue
        tag = t.get('tag') or 'otros'
        by_raw[tag] = by_raw.get(tag, 0) - t['amount']
    top = (sorted((k for k in by_raw if k != 'otros'), key=lambda k: -by_raw[k])[:5] if scope else cats)
    by = {}
    for tag, monto in by_raw.items():
        k = tag if tag in top else 'otros'
        by[k] = by.get(k, 0) + monto
    lista = [{'tag': tag, 'name': capitalizar(tag) if tag in top else 'Otros', 'total': total,
              'color': f'var(--s{top.index(tag) + 1})' if tag in top else 'var(--s-otros)'} for tag, total in by.items()]
    return sorted(lista, key=lambda g: (g['tag'] == 'otros', -g['total']))


# Saldo total de cada día del período (sumando todas las cuentas).
def serie_saldo(accounts, desde, hasta):
    dias = dias_entre(desde, hasta) + 1
    total = [0] * dias
    for a in accounts:
        rows = a['rows']
        if not rows:
            continue
        inicial = rows[0]['balance'] - rows[0]['amount'] if rows[0]['balance'] is not None else 0
        bal, por_dia = inicial, {}
        for r in rows:
            bal = r['balance'] if r['balance'] is not None else bal + r['amount']
            por_dia[r['date']] = bal
        cur = inicial
        for r in rows:
            if r['date'] >= desde:
                break
            cur = por_dia[r['date']]
        for i in range(dias):
            cur = por_dia.get(sumar_dias(desde, i), cur)
            total[i] += cur
    return total


# Gasto acumulado de un mes, día a día (sin traspasos propios). Hasta "hasta_dia" si el mes va en curso.
def gasto_acumulado(txs, ym, hasta_dia=None, scope=None):
    dias = ultimo_dia(int(ym[:4]), int(ym[5:7]))
    por_dia = [0] * dias
    for t in txs:
        if not t['internal'] and t['amount'] < 0 and (not scope or t['scope'] == scope) and clave_mes(t['date']) == ym:
            por_dia[int(t['date'][8:10]) - 1] -= t['amount']
    s, out = 0, []
    for i, v in enumerate(por_dia):
        s += v
        out.append(None if hasta_dia and i + 1 > hasta_dia else s)
    return out


# Gasto acumulado del mes en curso vs. el mes anterior, para el gráfico "Ritmo del mes".
def ritmo(txs, today, scope=None):
    from .util import nombre_mes, mes_anterior

    ym = clave_mes(today)
    ym_antes = mes_anterior(ym)
    dia = int(today[8:10])
    acum = gasto_acumulado(txs, ym, dia, scope)
    antes = gasto_acumulado(txs, ym_antes, None, scope)
    gasto_hoy = acum[dia - 1] or 0
    antes_misma = antes[min(dia, len(antes)) - 1] or 0
    n = max(len(acum), len(antes))
    grafico = lineas(
        [{'name': capitalizar(nombre_mes(ym)), 'color': 'var(--personal)', 'vals': acum + [None] * (n - len(acum))},
         {'name': capitalizar(nombre_mes(ym_antes)), 'color': 'var(--s-otros)', 'dash': True, 'vals': antes + [None] * (n - len(antes))}],
        n, lambda i: str(i + 1), f'Ritmo de gasto de {nombre_mes(ym)}', h=175, zero=True)
    return {'ym': ym, 'ym_antes': ym_antes, 'dia': dia, 'gasto_hoy': gasto_hoy, 'antes': antes_misma,
            'dif': gasto_hoy - antes_misma, 'grafico': grafico}


# Calendario de gastos del mes: cada día con su gasto y su intensidad (0 a 4).
def calendario(txs, ym, today, dia_sel=None):
    import datetime

    y, m = int(ym[:4]), int(ym[5:7])
    dias = ultimo_dia(y, m)
    blancos = datetime.date(y, m, 1).weekday()   # la semana parte el lunes
    gastado, total = {}, 0
    for t in txs:
        if t['amount'] < 0 and not t['internal'] and clave_mes(t['date']) == ym:
            gastado[t['date']] = gastado.get(t['date'], 0) - t['amount']
            total -= t['amount']
    maximo = max([0] + list(gastado.values()))
    top = next((k for k in gastado if gastado[k] == maximo), None)
    celdas = []
    for dd in range(1, dias + 1):
        fecha = f'{ym}-{dd:02d}'
        g = gastado.get(fecha, 0)
        celdas.append({'dia': dd, 'fecha': fecha, 'gasto': g, 'nivel': math.ceil(g * 4 / maximo) if maximo else 0,
                       'hoy': fecha == today, 'sel': fecha == dia_sel})
    return {'ym': ym, 'anio': y, 'blancos': range(blancos), 'celdas': celdas, 'total': total, 'top': top,
            'gastado': gastado}
