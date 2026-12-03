# Asistente de FinFlow: el resumen que recibe la IA, las acciones que se pueden aplicar con un botón
# (mínimo, presupuesto, meta, simulación) y las respuestas locales cuando no hay IA.
#
# Todas las funciones reciben "sit", lo que entrega finanzas.servicios.situacion.situacion().

import math
import re

from finanzas.servicios.clasificacion import CATEGORIAS, counterparty_key
from finanzas.servicios.plan import daily_plan, goal_status, month_summary, spend_by_tag
from finanzas.servicios.salud import simulate_data
from finanzas.servicios.util import add_days, cap, fmt, js_round, month_key, month_name, prev_month, short_date, strip, title_case

A, I = re.A, re.I


# Lo que recibe la IA: solo totales ya calculados, adaptados al modo activo y sin nombres ni RUT.
def resumen_para_ia(sit, pestana='inicio'):
    d, e, modo = sit['d'], sit['estado'], sit['modo']
    p = d['proj']
    tag_of = {counterparty_key(t['description']): t['tag'] for t in d['txs'] if t.get('tag')}

    # Resumen de un mes para la IA.
    def mes(ym):
        s = month_summary(d['txs'], ym)
        return {'mes': month_name(ym), 'ingresos_negocio': s['ingreso_negocio'], 'gastos_negocio': s['gasto_operacional'],
                'utilidad_negocio': s['utilidad'], 'ingresos_personales': s['ingreso_personal'], 'gastos_personales': s['gasto_personal'],
                'traspasos_propios_excluidos': s['internal'], 'cantidad_traspasos_propios': s['internalCount'],
                'gastos_por_categoria': [{'categoria': t['name'], 'total': t['total']} for t in spend_by_tag(d['txs'], ym)]}

    internas = [t for t in d['txs'] if t['internal']]
    salud, sii = sit['salud'], sit['sii']
    return {
        'modo_activo': modo,
        'pestana_actual': pestana,
        'fecha_de_los_datos': d['today'],
        'saldo_total': d['total'],
        'cuentas': [{'cuenta': b['name'], 'saldo': b['balance']} for b in d['bals']],
        'salud_financiera': {'puntaje_0_a_100': salud['score'], 'estado': salud['label'],
                             'dias_autonomia_total_sin_ingresos': salud['diasTotal'], 'dias_sobre_el_minimo': salud['diasSobreMinimo'],
                             'gasto_diario_total_promedio': salud['quemaDiaria']},
        'impuestos_sii_chile_2026': None if modo == 'personal' else {
            'tasa_retencion_honorarios': '15,25 % (Ley 21.133)', 'mes_referencia': sii['mesNombre'],
            'modalidad': 'empresa retuvo el 15,25 %' if sii['retenido'] else 'pago directo F29 (debe reservar 15,25 %)',
            'monto_reserva_o_retencion': sii['montoSII'], 'utilidad_liquida_post_sii': sii['utilidadLiquida']},
        'minimo_que_quiere_mantener': p['minimum'],
        'puede_gastar_por_dia': daily_plan(d)['perDay'],
        'gasto_personal_promedio_por_dia': p['dailyPersonal'],
        'mes_en_curso': mes(month_key(d['today'])),
        'meses_anteriores': [mes(d['ym']), mes(prev_month(d['ym']))],
        'traspasos_entre_cuentas_propias_historial': {
            'monto_total_excluido': sum(t['amount'] for t in internas if t['amount'] > 0),
            'movimientos_detectados': len(internas),
            'explicacion': 'Excluidos automáticamente de ingresos y gastos por coincidir con el titular'},
        'calidad_clasificacion': {
            'movimientos_totales': len(d['txs']),
            'clasificados_con_reglas_propias': sum(1 for t in d['txs'] if t['source'] == 'regla'),
            'pendientes_por_revisar': sum(1 for t in d['txs'] if not t['internal'] and t['review']),
            'posibles_duplicados': sum(1 for t in d['txs'] if t.get('dupOf'))},
        'fijos_proximas_4_semanas': [
            {'fecha': u['date'], 'que': title_case(u['name']) if tag_of.get(counterparty_key(u['name']))
             else ('ingreso recurrente' if u['amount'] > 0 else 'pago fijo'), 'monto': u['amount']} for u in p['upcoming']],
        'proyeccion_4_semanas': [{'semana': q['week'], 'desde': q['start'], 'hasta': q['end'], 'saldo_probable': js_round(q['p50']),
                                  'rango': [js_round(q['p10']), js_round(q['p90'])]} for q in p['points']],
        'alerta': (f"podría bajar del mínimo la semana del {short_date(p['alert']['start'])}, llegando a {fmt(p['alert']['amount'])}"
                   if p['alert'] else 'sin alerta'),
        'presupuestos_del_mes': [{'categoria': b['categoria'], 'tope': b['monto'], 'gastado': b['spent'], 'porcentaje': b['pct']}
                                 for b in sit['presupuestos']],
        'metas_de_ahorro': [{'meta': f'meta {i + 1}', 'monto': m['monto'], 'fecha': m['fecha'], 'ahorrado': m['ahorrado'],
                             'porcentaje_avance': m['estado']['pct'], 'estado': m['estado']['state'],
                             'necesita_al_mes': m['estado']['needed'], 'evaluacion': m['estado']['text']}
                            for i, m in enumerate(sit['metas'])],
    }


# Diagnóstico del día que se muestra al abrir el asistente.
def insight_del_dia(sit):
    d = sit['d']
    if not d:
        return None
    p, h = d['proj'], sit['salud']
    ym = month_key(d['today'])
    pres = sorted(sit['presupuestos'], key=lambda b: -b['pct'])
    por_revisar = sum(1 for t in d['txs'] if not t['internal'] and t['review'])
    if p['alert']:
        return {'tono': 'warn', 'etiqueta': f"Radar preventivo · {short_date(p['alert']['start'])}",
                'texto': f"Tu saldo proyectado llega a {fmt(p['alert']['amount'])}, bajo tu mínimo de {fmt(p['minimum'])}.",
                'q': 'Simula ahorrar $3.000 al día', 'btn': '⚡ Simular ahorro en 1 clic'}
    if pres and pres[0]['pct'] >= 80:
        b = pres[0]
        return {'tono': 'danger' if b['pct'] >= 100 else 'warn', 'etiqueta': f"Presupuesto de {b['categoria']}",
                'texto': f"Vas en {b['pct']} % ({fmt(b['spent'])} de {fmt(b['monto'])}) durante {month_name(ym)}.",
                'q': '¿Cómo voy con mis presupuestos de este mes?', 'btn': 'Analizar presupuestos →'}
    if por_revisar > 0:
        return {'tono': 'info', 'etiqueta': 'Orden inteligente',
                'texto': f"Detecté {por_revisar} {'movimiento dudoso' if por_revisar == 1 else 'movimientos dudosos'} que conviene revisar.",
                'q': '¿Qué movimientos están pendientes por revisar?', 'btn': 'Ver resumen →'}
    return {'tono': 'ok', 'etiqueta': f"Salud financiera · {h['score']}/100",
            'texto': f"Cuentas con {h['diasTotal']} días de autonomía y {fmt(daily_plan(d)['perDay'])}/día disponibles sobre tu mínimo.",
            'q': 'Simula qué pasa si gano $250.000 extra', 'btn': '⚡ Probar simulación'}


# Preguntas sugeridas según el modo (negocio o personal) y la pestaña activa.
def sugerencias(sit, pestana='inicio'):
    d = sit['d']
    if not d:
        return ['¿Cuánto saldo tengo?', '¿Cuánto puedo gastar por día?']
    p = d['proj']
    en_alerta = any(b['level'] != 'ok' for b in sit['presupuestos'])
    es_per = sit['modo'] == 'personal'
    metas = sit['estado']['metas']
    por_que = f"¿Por qué podría bajar de mi mínimo la semana del {short_date(p['alert']['start'])}?" if p['alert'] else None
    if pestana == 'movimientos':
        return ['¿Qué movimientos están pendientes por revisar?',
                '¿Cuántos traspasos entre mis cuentas se excluyeron?' if es_per else '¿Cuánto gané de verdad en mi negocio sin traspasos propios?',
                '¿Cuánto gasté en supermercado el mes pasado?', 'Pon un presupuesto de $100.000 en supermercado']
    if pestana == 'proyeccion':
        return [por_que or '¿Cómo viene mi proyección para las próximas 4 semanas?', 'Simula ahorrar $3.000 al día',
                f"Cambia mi saldo mínimo a {fmt(max(100000, p['minimum'] + 50000))}", '¿Qué pagos fijos vienen en las próximas semanas?']
    if pestana == 'plan':
        return ['¿Cómo voy con mis presupuestos de este mes?', 'Pon un presupuesto de $100.000 en supermercado',
                '¿Llego a mi meta de ahorro y me alcanza para el arriendo?' if metas else 'Crea una meta de $1.000.000 para vacaciones',
                '¿Cuánto puedo gastar por día sin tocar mi mínimo?']
    return [
        por_que or '¿Cómo viene mi proyección para las próximas 4 semanas?',
        '¿Cuánto puedo gastar por día sin tocar mi mínimo?' if es_per else '¿Cuánto gané de verdad en mi negocio sin traspasos propios?',
        '¿Cómo voy con mis presupuestos de este mes?' if en_alerta
        else ('Pon un presupuesto de $100.000 en supermercado' if es_per else '¿Cuánto debo apartar para el SII este mes?'),
        ('Simula qué pasa si gano $250.000 extra' if es_per else '¿Llego a mi meta de ahorro y me alcanza para el arriendo?') if metas
        else 'Simula qué pasa si gano $250.000 extra',
    ]


# Monto en pesos que viene en el texto: "$250.000", "250 mil", "1,5 millones".
def extraer_monto_clp(texto):
    s = str(texto or '').strip()
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*millon(?:es)?', s, I | A)
    if m:
        return js_round(float(m.group(1).replace(',', '.', 1)) * 1000000)
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:mil|\bk\b)', s, I | A)
    if m:
        return js_round(float(m.group(1).replace(',', '.', 1)) * 1000)
    m = re.search(r'\$?\s*(\d{3,9})\b', s.replace('.', ''), A)
    return int(m.group(1)) if m else 0


# La categoría más larga que aparece en la pregunta (sin contar "otros").
def _categoria_mencionada(q, categorias):
    vistas = [c for c in dict.fromkeys(categorias) if c and c != 'otros' and strip(c) in q]
    return sorted(vistas, key=lambda c: -len(c))[0] if vistas else None


# Si la pregunta pide un cambio (mínimo, presupuesto, meta o simulación), la acción que se puede aplicar.
def detectar_propuesta_accion(pregunta, sit):
    d = sit['d']
    if not d:
        return None
    q = strip(pregunta)
    monto = extraer_monto_clp(pregunta)
    e = sit['estado']

    if re.search(r'(?:CAMBIA|AJUSTA|SUBE|BAJA|DEJA|PON|FIJA).*MINIMO|MINIMO\s+(?:EN|A|DE)', q) and monto >= 10000:
        return {'tipo': 'minimo', 'monto': monto, 'titulo': 'Ajustar reserva mínima',
                'detalle': f"Cambiar de {fmt(e['minimum'])} a {fmt(monto)}", 'btn': f'Aplicar mínimo {fmt(monto)}'}

    if (re.search(r'(?:CREA|PON|PONME|DEFINE|FIJA|AGREGA|AJUSTA|CAMBIA).*(?:PRESUPUESTO|TOPE)', q)
            or re.search(r'^(?:PRESUPUESTO|TOPE)\s+(?:DE|PARA|EN)', q)) and monto >= 5000:
        cat = _categoria_mencionada(q, CATEGORIAS + [b['categoria'] for b in e['presupuestos']] + [t['tag'] for t in d['txs'] if t.get('tag')])
        if not cat:
            m = re.search(r'(?:en|para)\s+([a-záéíóúñ ]{3,28})$', str(pregunta), I)
            cat = m.group(1).strip().lower() if m else 'supermercado'
        return {'tipo': 'presupuesto', 'categoria': cat.lower()[:40], 'monto': monto, 'titulo': f'Presupuesto mensual · {cap(cat)}',
                'detalle': f'Tope mensual de {fmt(monto)}', 'btn': f'Guardar tope de {fmt(monto)}'}

    if re.search(r'(?:CREA|NUEVA|AGREGA|DEFINE|PON|PONME)\s+(?:UNA?\s+)?META', q) and monto >= 20000:
        m = re.search(r'(?:para|llamada)\s+([a-záéíóúñ0-9 ]{3,35})', str(pregunta), I)
        nombre = cap(re.sub(r'\bpor\b.*$', '', m.group(1), flags=I | A).strip())[:50] if m else 'Fondo de ahorro'
        aporte = max(10000, js_round(monto / 10 / 1000) * 1000)
        return {'tipo': 'meta', 'nombre': nombre, 'monto': monto, 'aporte': aporte, 'fecha': add_days(d['today'], 300),
                'titulo': f'Nueva meta · {nombre}', 'detalle': f'Objetivo {fmt(monto)} · sugerido {fmt(aporte)}/mes',
                'btn': f'Crear meta ({fmt(monto)})'}

    if re.search(r'SIMULA|QUE PASA SI|SI COBRO|SI GANO|SI RECIBO|SI COMPRO|SI GASTO|SI AHORRO', q) and monto >= 500:
        inc = exp = day = 0
        if re.search(r'AHORR|REDUZCO|BAJO.*GASTO|AL DIA|/DIA|DIARIO', q):
            day = -min(20000, monto)
        elif re.search(r'COMPRO|GASTO|PAGO|EQUIPO|IMPREVISTO', q):
            exp = monto
        else:
            inc = monto
        desc = f'Ingreso puntual +{fmt(inc)}' if inc else f'Gasto hoy −{fmt(exp)}' if exp else f'Ahorro diario {fmt(-day)}/día'
        return {'tipo': 'simular', 'inc': inc, 'exp': exp, 'day': day, 'titulo': 'Simulador interactivo', 'detalle': desc,
                'btn': '⚡ Aplicar en el gráfico en vivo'}
    return None


# Indica si un nombre parece arriendo.
def _es_arriendo(nombre):
    return re.search(r'ARRIENDO|RENTA', strip(nombre)) is not None


# Respuesta sin IA (o si la IA falla). "r" es resumen_para_ia(sit).
def respuesta_local(pregunta, r, sit):
    d, e = sit['d'], sit['estado']
    p, plan = d['proj'], daily_plan(d)
    q = strip(pregunta)
    es_per = sit['modo'] == 'personal'
    ym_hoy, ym_pasado = month_key(d['today']), d['ym']
    pide_pasado = re.search(r'MES PASADO|ANTERIOR|ULTIMO MES', q) is not None or strip(month_name(ym_pasado)) in q
    ym_obj = ym_pasado if pide_pasado else ym_hoy
    nombre_mes_obj = month_name(ym_obj)

    # Gasto de una categoría en un mes.
    def gasto_en(categoria, ym):
        return sum(-t['amount'] for t in d['txs'] if not t['internal'] and t['amount'] < 0 and month_key(t['date']) == ym
                   and strip(t.get('tag') or '') == strip(categoria))

    # 0. Acciones que se pueden aplicar (simular, presupuesto, mínimo, meta)
    prop = detectar_propuesta_accion(pregunta, sit)
    if prop:
        if prop['tipo'] == 'simular':
            sim_d = simulate_data(d, {'extraIncome': prop['inc'], 'extraExpense': prop['exp'], 'dailyDelta': prop['day']}, p['minimum'])
            s4 = sim_d['proj']['points'][3]['p50']
            alerta = sim_d['proj']['alert']
            estado = f"atención semana del {short_date(alerta['start'])}" if alerta else 'sin alerta de liquidez'
            return (f"Con **{prop['detalle'].lower()}**, tu saldo probable en 4 semanas pasaría a **{fmt(s4)}**.\n"
                    f"- Margen diario resultante: **{fmt(daily_plan(sim_d)['perDay'])}/día** (actual {fmt(plan['perDay'])}/día).\n"
                    f"- Estado frente a tu mínimo ({fmt(p['minimum'])}): **{estado}**.\n"
                    'Pulsa el botón de abajo para verlo trazado en vivo sobre tu gráfico.')
        if prop['tipo'] == 'presupuesto':
            gastado = gasto_en(prop['categoria'], ym_hoy)
            pct = js_round(gastado / prop['monto'] * 100)
            return (f"Preparé tu presupuesto mensual de **{fmt(prop['monto'])}** para **{cap(prop['categoria'])}**.\n"
                    f'- Gasto acumulado en {month_name(ym_hoy)}: **{fmt(gastado)}** ({pct} % del nuevo tope).\n'
                    'Confírmalo en 1 clic aquí abajo para activarlo y recibir alertas si te acercas al 80 %.')
        if prop['tipo'] == 'minimo':
            libre = d['total'] + plan['income'] - plan['fixed'] - prop['monto']
            por_dia = max(0, math.floor(libre / 28 / 100) * 100)
            return (f"Si ajustas tu saldo mínimo protegido a **{fmt(prop['monto'])}**, tu margen diario seguro quedará en **{fmt(por_dia)}/día**.\n"
                    f"- Saldo actual en cuentas: **{fmt(d['total'])}**.\n"
                    'Confirma abajo para actualizar tu línea roja de reserva.')
        if prop['tipo'] == 'meta':
            return (f"Listo para crear tu meta **{prop['nombre']}** por **{fmt(prop['monto'])}**.\n"
                    f"- Aporte mensual sugerido (10 meses): **{fmt(prop['aporte'])}**.\n"
                    f"- Margen diario actual disponible: **{fmt(plan['perDay'])}/día**.\n"
                    'Pulsa el botón inferior para agregarla a tu Plan.')

    calidad = r['calidad_clasificacion']
    # 1. Pendientes por revisar / duplicados
    if re.search(r'PENDIENTE|REVISAR|DUDOSO|DUPLICADO', q):
        rev, dups = calidad['pendientes_por_revisar'], calidad['posibles_duplicados']
        if rev:
            return (f"Tienes **{rev} {'movimiento pendiente' if rev == 1 else 'movimientos pendientes'}** por confirmar"
                    f"{f' (incluyendo **{dups}** posible duplicado)' if dups else ''}.\n"
                    f"- Movimientos clasificados con tus reglas: **{calidad['clasificados_con_reglas_propias']}** de {calidad['movimientos_totales']}.\n"
                    '- Confirmarlos mejora la precisión de tus reportes y presupuestos.')
        return f"Todo está al día: tienes **0 movimientos dudosos** pendientes de revisión sobre **{calidad['movimientos_totales']}** registros."

    # 1b. Impuestos SII / salud financiera
    if re.search(r'\bSII\b|IMPUESTO|HONORARIO|RETENCION|F29|RENTA', q, A):
        sii = sit['sii']
        if sii['retenido']:
            return (f"En {sii['mesNombre']} tus clientes empresa ya cubrieron aproximadamente **{fmt(sii['montoSII'])}** de retención SII (15,25 % Ley 21.133).\n"
                    f"- Ingreso líquido recibido en banco: **{fmt(sii['ingresoBanco'])}** (~{fmt(sii['brutoEstimado'])} brutos).\n"
                    f"- Utilidad líquida disponible de tu negocio: **{fmt(sii['utilidadLiquida'])}**.")
        return (f"Sobre tus ingresos de negocio de {sii['mesNombre']} ({fmt(sii['ingresoBanco'])}), conviene apartar **{fmt(sii['montoSII'])}** para el SII (15,25 % honorarios 2026).\n"
                f"- Utilidad neta antes de impuestos: **{fmt(d['month']['utilidad'])}**.\n"
                f"- Liquidez real post-SII para ti: **{fmt(sii['utilidadLiquida'])}**.")
    if re.search(r'AUTONOMIA|RUNWAY|SALUD|PUNTAJE|DIAS DE RESPALDO|DEJO DE FACTURAR', q):
        h = sit['salud']
        return (f"Tu puntaje de salud financiera es **{h['score']}/100 ({h['label']})** y cuentas con **{h['diasTotal']} días** de autonomía total.\n"
                f"- Ritmo de salida diario promedio: **{fmt(h['quemaDiaria'])}** al día.\n"
                f"- Colchón antes de tocar tu mínimo ({fmt(p['minimum'])}): **{h['diasSobreMinimo']} días**.")

    # Categoría específica
    cat = _categoria_mencionada(q, CATEGORIAS + [x['categoria'] for x in e['reglas']] + [x['categoria'] for x in e['presupuestos']]
                                + [t['tag'] for t in d['txs'] if t.get('tag')])
    if cat and 'PRESUPUESTO' not in q:
        gastado = gasto_en(cat, ym_obj)
        otro_ym = ym_hoy if pide_pasado else ym_pasado
        otro = gasto_en(cat, otro_ym)
        pre = next((b for b in r['presupuestos_del_mes'] if strip(b['categoria']) == strip(cat)), None)
        if not gastado and not otro:
            return f'No registras gastos en **{cat}** durante {nombre_mes_obj} ni en {month_name(otro_ym)}.'
        bullets = []
        if otro:
            bullets.append(f"- Comparación: en {month_name(otro_ym)} {'llevas' if pide_pasado else 'fueron'} **{fmt(otro)}**.")
        if pre:
            bullets.append(f"- Presupuesto mensual: **{fmt(pre['gastado'])}** usados de **{fmt(pre['tope'])}** ({pre['porcentaje']} %).")
        return (f"En {nombre_mes_obj} {'gastaste' if pide_pasado else 'llevas'} **{fmt(gastado)}** en {cat}."
                + ('\n' + '\n'.join(bullets) if bullets else ''))

    # 2. Utilidad / negocio vs. personal / traspasos propios
    if re.search(r'NEGOCIO|UTILIDAD|GANANCIA|GANE|TRASPASO', q) and not re.search(r'ARRIENDO|META', q):
        mp = r['meses_anteriores'][0]
        if es_per and 'TRASPASO' in q:
            tot = r['traspasos_entre_cuentas_propias_historial']
            return (f"FinFlow detectó y excluyó **{fmt(tot['monto_total_excluido'])}** en **{tot['movimientos_detectados']} traspasos** entre tus propias cuentas.\n"
                    '- Así mover dinero entre tus cuentas no se duplica como ingreso ni como gasto.')
        items = [f"- Ingresos del negocio: **{fmt(mp['ingresos_negocio'])}** · Gastos operacionales: **{fmt(mp['gastos_negocio'])}**.",
                 f"- Gastos personales separados: **{fmt(mp['gastos_personales'])}**."]
        if mp['traspasos_propios_excluidos']:
            n = mp['cantidad_traspasos_propios']
            items.append(f"- Traspasos propios excluidos: **{fmt(mp['traspasos_propios_excluidos'])}** ({n} {'movimiento' if n == 1 else 'movimientos'} entre tus cuentas que no inflan ingresos).")
        return f"En {mp['mes']}, la utilidad real de tu negocio fue **{fmt(mp['utilidad_negocio'])}**.\n" + '\n'.join(items)

    # 3. Metas de ahorro
    if re.search(r'META|AHORR', q):
        if not e['metas']:
            return 'Todavía no tienes metas de ahorro creadas. Dime por ejemplo *"Crea una meta de $1.000.000 para vacaciones"* y la configuro en 1 clic.'
        m0 = e['metas'][0]
        g0 = goal_status(m0, d['txs'], d['today'], p)
        items = [f"- Necesitas guardar **{fmt(g0['needed'])}** al mes hasta el {'/'.join(reversed(m0['fecha'].split('-')))}."]
        if 'ARRIENDO' in q:
            arr = next((u for u in p['upcoming'] if u['amount'] < 0 and _es_arriendo(u['name'])), None)
            if arr:
                items.append(f"- Tu arriendo de **{fmt(abs(arr['amount']))}** ya está contemplado en los pagos fijos de tu proyección.")
        if p['alert']:
            items.append(f"- Ojo con la semana del {short_date(p['alert']['start'])}: podrías acercarte a **{fmt(p['alert']['amount'])}** (bajo tu mínimo de {fmt(p['minimum'])}).")
        return f"En tu meta **{m0['nombre']}** llevas **{fmt(m0['ahorrado'])}** de **{fmt(m0['monto'])}** ({g0['pct']} %).\n" + '\n'.join(items)

    # 4. "¿Me alcanza para pagar el arriendo / $X?"
    if re.search(r'ALCANZA|PUEDO PAGAR|PUEDO COMPRAR|PUEDO GASTAR EN|ARRIENDO', q):
        fijo_arriendo = (next((u for u in p['upcoming'] if u['amount'] < 0 and _es_arriendo(u['name'])), None)
                         or next((u for u in p['recurring'] if u['sign'] < 0 and _es_arriendo(u['name'])), None))
        monto = extraer_monto_clp(pregunta)
        if 'ARRIENDO' in q and fijo_arriendo:
            monto_arr = abs(fijo_arriendo.get('amount') or fijo_arriendo.get('last') or 0)
            cuida = (f"Cuida tus gastos variables: la semana del {short_date(p['alert']['start'])} podrías bajar a **{fmt(p['alert']['amount'])}** (tu mínimo es {fmt(p['minimum'])})."
                     if p['alert'] else f"Mantienes un margen diario seguro de **{fmt(plan['perDay'])}** sobre tu mínimo.")
            return (f"Sí te alcanza para cubrir tu arriendo estimado de **{fmt(monto_arr)}** con tu saldo actual de **{fmt(d['total'])}**.\n"
                    '- Ese cobro ya está descontado dentro de los pagos fijos de las próximas 4 semanas.\n'
                    f'- {cuida}')
        if monto >= 1000:
            libre_post = plan['free'] - monto
            if libre_post >= 0:
                return (f"Sí te alcanza para **{fmt(monto)}** manteniendo protegido tu mínimo de {fmt(p['minimum'])}.\n"
                        f"- Saldo disponible hoy: **{fmt(d['total'])}**.\n"
                        f'- Margen libre restante para 4 semanas: **{fmt(libre_post)}**.')
            if d['total'] >= monto:
                return (f"Tienes saldo hoy (**{fmt(d['total'])}**) para pagar **{fmt(monto)}**, pero comprometerías tu reserva mínima de "
                        f"**{fmt(p['minimum'])}** frente a los próximos pagos fijos.")
            return f"Hoy no te alcanza: **{fmt(monto)}** supera tu saldo total disponible de **{fmt(d['total'])}**."

    # 5. Presupuestos
    if re.search(r'PRESUPUESTO|TOPE', q):
        if not r['presupuestos_del_mes']:
            return 'Aún no tienes presupuestos este mes. Escríbeme *"Pon un presupuesto de $100.000 en supermercado"* para crearlo directo desde acá.'
        orden = sorted(r['presupuestos_del_mes'], key=lambda b: -b['porcentaje'])
        pasados = [b for b in orden if b['porcentaje'] >= 100]
        items = [f"- {cap(b['categoria'])}: **{fmt(b['gastado'])}** de {fmt(b['tope'])} ({b['porcentaje']} %)." for b in orden[:3]]
        cabeza = (f"Superaste el tope en **{len(pasados)} {'categoría' if len(pasados) == 1 else 'categorías'}**" if pasados
                  else f'Tienes **{len(orden)} presupuestos** bajo control')
        return f"{cabeza} en {r['mes_en_curso']['mes']}.\n" + '\n'.join(items)

    # 6. Proyección / alerta
    if re.search(r'PROYECCION|SEMANA|MINIMO|CORTO|ALERTA|RANGO|POR QUE', q):
        s4 = r['proyeccion_4_semanas'][3]
        cargos = sorted((u for u in p['upcoming'] if u['amount'] < 0), key=lambda u: u['amount'])
        top = ' y '.join(f"{title_case(u['name'])} ({fmt(abs(u['amount']))} el {short_date(u['date'])})" for u in cargos[:2])
        if p['alert']:
            return (f"La semana del {short_date(p['alert']['start'])} tu saldo podría llegar a **{fmt(p['alert']['amount'])}**, bajo tu mínimo de **{fmt(p['minimum'])}**.\n"
                    f"- Pagos fijos que presionan la caja: {top or 'cargos recurrentes del mes'}.\n"
                    f"- Para evitarlo, mantén tus gastos diarios cerca o bajo **{fmt(plan['perDay'])}** (hoy promedias {fmt(p['dailyPersonal'])}/día).")
        return (f"Tu proyección se mantiene sobre tu mínimo de **{fmt(p['minimum'])}** durante las próximas 4 semanas.\n"
                f"- Saldo probable en semana 4: **{fmt(s4['saldo_probable'])}** (rango {fmt(s4['rango'][0])} a {fmt(s4['rango'][1])}).\n"
                f"- Margen diario seguro: **{fmt(plan['perDay'])}**.")

    # 7. Pagos fijos próximos
    if re.search(r'FIJO|COBRO|CUENTAS POR PAGAR|VIENE|VENCE', q):
        cargos = [u for u in p['upcoming'] if u['amount'] < 0]
        if not cargos:
            return 'No se detectan pagos fijos pendientes para las próximas 4 semanas.'
        total = sum(abs(u['amount']) for u in cargos)
        items = [f"- {short_date(u['date'])}: {title_case(u['name'])} por **{fmt(abs(u['amount']))}**." for u in cargos[:3]]
        return f'En las próximas 4 semanas vienen **{len(cargos)} pagos fijos** por **{fmt(total)}**.\n' + '\n'.join(items)

    # 8. Margen diario / saldo y cuentas
    if re.search(r'POR DIA|DIARIO|HOY|MARGEN|SALDO|PLATA|TENGO|CUENTA', q):
        items = [f"- {c['cuenta']}: **{fmt(c['saldo'])}**." for c in r['cuentas']]
        items.append(f"- Margen diario seguro (protegiendo tu mínimo de {fmt(p['minimum'])}): **{fmt(plan['perDay'])}** / día.")
        return f"Tu saldo total consolidado es **{fmt(r['saldo_total'])}** al {short_date(r['fecha_de_los_datos'])}.\n" + '\n'.join(items)

    # 9. Resumen por defecto (según el modo)
    mp = r['meses_anteriores'][0]
    if es_per:
        return (f"Hoy cuentas con **{fmt(r['saldo_total'])}** de saldo total y puedes gastar **{fmt(r['puede_gastar_por_dia'])}** al día con tranquilidad.\n"
                f"- Gastos personales en {mp['mes']}: **{fmt(mp['gastos_personales'])}**.\n"
                f"- Reserva mínima protegida: **{fmt(r['minimo_que_quiere_mantener'])}** ({r['alerta']}).")
    return (f"Hoy cuentas con **{fmt(r['saldo_total'])}** de saldo total y un margen seguro de **{fmt(r['puede_gastar_por_dia'])}** por día.\n"
            f"- Utilidad neta del negocio en {mp['mes']}: **{fmt(mp['utilidad_negocio'])}**.\n"
            f"- Reserva mínima protegida: **{fmt(r['minimo_que_quiere_mantener'])}** ({r['alerta']}).")
