# Salud financiera (0-100) y días de autonomía, bolsillo SII (15,25 % de las boletas de honorarios 2026)
# y el simulador "¿Qué pasa si…?" sobre la proyección.

import math

from .plan import estado_presupuestos, resumen_mes
from .proyeccion import alerta, peor_semana, proyectar
from .util import sumar_dias, dias_entre, formato_pesos, redondear_js, clave_mes, nombre_mes, fecha_corta

TASA_SII_2026 = 0.1525   # retención de honorarios en Chile 2026 (Ley 21.133)
SIN_SIMULACION = {'extraIncome': 0, 'extraExpense': 0, 'dailyDelta': 0}


# Puntaje de salud financiera (0-100), días de autonomía y la acción recomendada.
# "presupuestos" son los topes del usuario y "modo" es 'negocio' o 'personal'.
def calcular_salud(d, presupuestos, modo):
    p, m = d['proj'], d['month']
    desde90 = sumar_dias(d['today'], -90)
    hist = [t for t in d['txs'] if not t['internal'] and not t.get('dup') and t['date'] <= d['today']]
    primera = hist[0]['date'] if hist else d['today']
    ventana = max(15, min(90, dias_entre(primera, d['today']) or 30))
    salidas90 = sum(-t['amount'] for t in hist if t['amount'] < 0 and t['date'] > desde90)
    quema_diaria = max(1, redondear_js(salidas90 / ventana))
    dias_total = max(0, math.floor(d['total'] / quema_diaria))
    dias_sobre_minimo = max(0, math.floor(max(0, d['total'] - p['minimum']) / quema_diaria))

    # Pilar 1: liquidez y proyección (0-40)
    p_liquidez = 34
    if not p['alert'] and d['total'] >= p['minimum'] * 1.5:
        p_liquidez = 40
    elif p['alert']:
        p_liquidez = 21 if p['alert']['amount'] >= p['minimum'] * 0.85 and p['alert']['belowOf20'] <= 8 else 11

    # Pilar 2: control de presupuestos del mes (0-25)
    pres = estado_presupuestos(presupuestos, d['txs'], clave_mes(d['today']))
    p_pres = 19
    if pres:
        p_pres = 25
        for b in pres:
            p_pres -= 8 if b['level'] == 'pasado' else 4 if b['level'] == 'cerca' else 0
        p_pres = max(5, p_pres)

    # Pilar 3: resultado del negocio o balance mensual personal (0-20)
    p_neg = 12
    if modo == 'personal':
        ing = m['ingreso_negocio'] + m['ingreso_personal']
        gas = m['gasto_operacional'] + m['gasto_personal']
        if ing > gas:
            p_neg = 20 if ing >= gas * 1.15 else 16
        elif ing > 0 or gas > 0:
            p_neg = 8
    elif m['utilidad'] > 0:
        p_neg = 20 if m['utilidad'] >= m['gasto_personal'] * 0.7 else 15
    elif m['ingreso_negocio'] > 0 or m['gasto_operacional'] > 0:
        p_neg = 5

    # Pilar 4: orden contable, sin movimientos dudosos (0-15)
    por_revisar = sum(1 for t in d['txs'] if not t['internal'] and t['review'])
    p_orden = max(4, 15 - por_revisar * 2)

    score = min(100, max(0, p_liquidez + p_pres + p_neg + p_orden))
    if score >= 76:
        nivel = {'label': 'Salud sólida', 'cls': 'badge-negocio', 'stroke': 'var(--s1)'}
    elif score >= 52:
        nivel = {'label': 'Atención preventiva', 'cls': 'badge-review', 'stroke': 'var(--warn)'}
    else:
        nivel = {'label': 'Caja exigida', 'cls': 'text-bg-danger', 'stroke': 'var(--danger)'}

    # Acción prioritaria recomendada
    pasados = [b for b in pres if b['level'] == 'pasado']
    accion = {'texto': 'Tu caja está equilibrada. Puedes definir una nueva meta de ahorro.', 'act': 'tab', 'tab': 'plan', 'btn': 'Ver metas →'}
    if p['alert']:
        falta = max(1000, math.ceil((p['minimum'] - p['alert']['amount']) / 28 / 500) * 500)
        accion = {'texto': f"Riesgo semana del {fecha_corta(p['alert']['start'])}: prueba ahorrar ~{formato_pesos(falta)}/día en el simulador.",
                  'act': 'open-sim', 'tab': '', 'btn': 'Simular solución ↓'}
    elif pasados:
        accion = {'texto': f"Superaste el presupuesto de {pasados[0]['categoria']} este mes.", 'act': 'tab', 'tab': 'plan', 'btn': 'Ajustar tope →'}
    elif por_revisar > 0:
        accion = {'texto': f"Tienes {por_revisar} {'movimiento dudoso' if por_revisar == 1 else 'movimientos dudosos'} por confirmar.",
                  'act': 'ver-revisar', 'tab': '', 'btn': 'Confirmar →'}

    return {'score': score, **nivel, 'diasTotal': dias_total, 'diasSobreMinimo': dias_sobre_minimo,
            'quemaDiaria': quema_diaria, 'porRevisar': por_revisar, 'accion': accion}


# Bolsillo SII. Si el mes en curso aún no tiene cobros del negocio, usa el último mes cerrado.
# "retenido": la empresa ya retuvo el 15,25 % (si no, hay que apartarlo para pagarlo en el F29).
def calcular_sii(d, retenido):
    ym_hoy = clave_mes(d['today'])
    actual = resumen_mes(d['txs'], ym_hoy)
    usar_actual = actual['ingreso_negocio'] > 0
    ref = actual if usar_actual else d['month']
    ym_ref = ym_hoy if usar_actual else d['ym']
    ingreso = ref['ingreso_negocio']
    comun = {'ym': ym_ref, 'mesNombre': nombre_mes(ym_ref), 'retenido': bool(retenido), 'ingresoBanco': ingreso,
             'gastoOperacional': ref['gasto_operacional'], 'utilidadBruta': ref['utilidad']}
    if retenido:
        bruto = redondear_js(ingreso / (1 - TASA_SII_2026)) if ingreso else 0
        return {**comun, 'brutoEstimado': bruto, 'montoSII': bruto - ingreso, 'utilidadLiquida': ref['utilidad']}
    reserva = redondear_js(ingreso * TASA_SII_2026)
    return {**comun, 'brutoEstimado': ingreso, 'montoSII': reserva, 'utilidadLiquida': ref['utilidad'] - reserva}


# True si el simulador tiene algún valor distinto de 0.
def hay_simulacion(sim):
    return bool(sim) and any(sim.get(k, 0) != 0 for k in SIN_SIMULACION)


# Escenario "¿Qué pasa si…?": un ingreso extra, un gasto hoy y un cambio en el gasto diario.
# "sim" tiene extraIncome, extraExpense y dailyDelta. Devuelve los datos con la proyección simulada.
def simular_escenario(d, sim, minimum):
    if not hay_simulacion(sim):
        return d
    inc, exp, day = sim.get('extraIncome', 0), sim.get('extraExpense', 0), sim.get('dailyDelta', 0)
    start_sim = d['total'] - exp
    base = proyectar(d['txs'], start_sim, d['today'], minimum)
    points = []
    for idx, pt in enumerate(base['points']):
        delta = inc + (idx + 1) * 7 * day
        p10, p50, p90 = pt['p10'] + delta, pt['p50'] + delta, pt['p90'] + delta
        below20 = 0
        if p50 < minimum:
            span = max(1, p90 - p50)
            below20 = min(20, max(10, redondear_js(10 + (minimum - p50) / span * 8)))
        elif p10 < minimum:
            span = max(1, p50 - p10)
            below20 = max(1, min(9, redondear_js((minimum - p10) / span * 8)))
        points.append({**pt, 'p10': p10, 'p50': p50, 'p90': p90, 'below': below20 / 20, 'belowOf20': below20})
    proj = {**base, 'startBalance': start_sim, 'points': points,
            'alert': alerta(base['enough'], peor_semana(points), minimum, base['dailyPersonal'])}
    return {**d, 'total': d['total'] - exp + inc + 28 * day, 'proj': proj}
