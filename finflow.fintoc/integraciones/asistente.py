# Asistente de FinFlow (con Groq): el resumen de los números que recibe la IA y las acciones que se pueden
# aplicar con un botón (mínimo, presupuesto, meta o simulación). Todas las funciones reciben "sit", lo que
# entrega finanzas.servicios.situacion.situacion().

import re

from finanzas.servicios.clasificacion import CATEGORIAS, clave_contraparte
from finanzas.servicios.plan import plan_por_dia, resumen_mes, gasto_por_etiqueta
from finanzas.servicios.util import sumar_dias, capitalizar, formato_pesos, redondear_js, clave_mes, nombre_mes, mes_anterior, fecha_corta, normalizar, tipo_titulo

A, I = re.A, re.I


# Lo que recibe la IA: solo totales ya calculados, adaptados al modo activo y sin nombres ni RUT.
def resumen_para_ia(sit, pestana='inicio'):
    d, e, modo = sit['d'], sit['estado'], sit['modo']
    p = d['proj']
    tag_of = {clave_contraparte(t['description']): t['tag'] for t in d['txs'] if t.get('tag')}

    # Resumen de un mes para el asistente.
    def mes(ym):
        s = resumen_mes(d['txs'], ym)
        return {'mes': nombre_mes(ym), 'ingresos_negocio': s['ingreso_negocio'], 'gastos_negocio': s['gasto_operacional'],
                'utilidad_negocio': s['utilidad'], 'ingresos_personales': s['ingreso_personal'], 'gastos_personales': s['gasto_personal'],
                'traspasos_propios_excluidos': s['internal'], 'cantidad_traspasos_propios': s['internalCount'],
                'gastos_por_categoria': [{'categoria': t['name'], 'total': t['total']} for t in gasto_por_etiqueta(d['txs'], ym)]}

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
        'puede_gastar_por_dia': plan_por_dia(d)['perDay'],
        'gasto_personal_promedio_por_dia': p['dailyPersonal'],
        'mes_en_curso': mes(clave_mes(d['today'])),
        'meses_anteriores': [mes(d['ym']), mes(mes_anterior(d['ym']))],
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
            {'fecha': u['date'], 'que': tipo_titulo(u['name']) if tag_of.get(clave_contraparte(u['name']))
             else ('ingreso recurrente' if u['amount'] > 0 else 'pago fijo'), 'monto': u['amount']} for u in p['upcoming']],
        'proyeccion_4_semanas': [{'semana': q['week'], 'desde': q['start'], 'hasta': q['end'], 'saldo_probable': redondear_js(q['p50']),
                                  'rango': [redondear_js(q['p10']), redondear_js(q['p90'])]} for q in p['points']],
        'alerta': (f"podría bajar del mínimo la semana del {fecha_corta(p['alert']['start'])}, llegando a {formato_pesos(p['alert']['amount'])}"
                   if p['alert'] else 'sin alerta'),
        'presupuestos_del_mes': [{'categoria': b['categoria'], 'tope': b['monto'], 'gastado': b['spent'], 'porcentaje': b['pct']}
                                 for b in sit['presupuestos']],
        'metas_de_ahorro': [{'meta': f'meta {i + 1}', 'monto': m['monto'], 'fecha': m['fecha'], 'ahorrado': m['ahorrado'],
                             'porcentaje_avance': m['estado']['pct'], 'estado': m['estado']['state'],
                             'necesita_al_mes': m['estado']['needed'], 'evaluacion': m['estado']['text']}
                            for i, m in enumerate(sit['metas'])],
    }


# Monto en pesos que viene en el texto: "$250.000", "250 mil", "1,5 millones".
def extraer_monto_clp(texto):
    s = str(texto or '').strip()
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*millon(?:es)?', s, I | A)
    if m:
        return redondear_js(float(m.group(1).replace(',', '.', 1)) * 1000000)
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:mil|\bk\b)', s, I | A)
    if m:
        return redondear_js(float(m.group(1).replace(',', '.', 1)) * 1000)
    m = re.search(r'\$?\s*(\d{3,9})\b', s.replace('.', ''), A)
    return int(m.group(1)) if m else 0


# La categoría más larga que aparece en la pregunta (sin contar "otros").
def _categoria_mencionada(q, categorias):
    vistas = [c for c in dict.fromkeys(categorias) if c and c != 'otros' and normalizar(c) in q]
    return sorted(vistas, key=lambda c: -len(c))[0] if vistas else None


# Si la pregunta pide un cambio (mínimo, presupuesto, meta o simulación), la acción que se puede aplicar.
def detectar_propuesta_accion(pregunta, sit):
    d = sit['d']
    if not d:
        return None
    q = normalizar(pregunta)
    monto = extraer_monto_clp(pregunta)
    e = sit['estado']

    if re.search(r'(?:CAMBIA|AJUSTA|SUBE|BAJA|DEJA|PON|FIJA).*MINIMO|MINIMO\s+(?:EN|A|DE)', q) and monto >= 10000:
        return {'tipo': 'minimo', 'monto': monto, 'titulo': 'Ajustar reserva mínima',
                'detalle': f"Cambiar de {formato_pesos(e['minimum'])} a {formato_pesos(monto)}", 'btn': f'Aplicar mínimo {formato_pesos(monto)}'}

    if (re.search(r'(?:CREA|PON|PONME|DEFINE|FIJA|AGREGA|AJUSTA|CAMBIA).*(?:PRESUPUESTO|TOPE)', q)
            or re.search(r'^(?:PRESUPUESTO|TOPE)\s+(?:DE|PARA|EN)', q)) and monto >= 5000:
        cat = _categoria_mencionada(q, CATEGORIAS + [b['categoria'] for b in e['presupuestos']] + [t['tag'] for t in d['txs'] if t.get('tag')])
        if not cat:
            m = re.search(r'(?:en|para)\s+([a-záéíóúñ ]{3,28})$', str(pregunta), I)
            cat = m.group(1).strip().lower() if m else 'supermercado'
        return {'tipo': 'presupuesto', 'categoria': cat.lower()[:40], 'monto': monto, 'titulo': f'Presupuesto mensual · {capitalizar(cat)}',
                'detalle': f'Tope mensual de {formato_pesos(monto)}', 'btn': f'Guardar tope de {formato_pesos(monto)}'}

    if re.search(r'(?:CREA|NUEVA|AGREGA|DEFINE|PON|PONME)\s+(?:UNA?\s+)?META', q) and monto >= 20000:
        m = re.search(r'(?:para|llamada)\s+([a-záéíóúñ0-9 ]{3,35})', str(pregunta), I)
        nombre = capitalizar(re.sub(r'\bpor\b.*$', '', m.group(1), flags=I | A).strip())[:50] if m else 'Fondo de ahorro'
        aporte = max(10000, redondear_js(monto / 10 / 1000) * 1000)
        return {'tipo': 'meta', 'nombre': nombre, 'monto': monto, 'aporte': aporte, 'fecha': sumar_dias(d['today'], 300),
                'titulo': f'Nueva meta · {nombre}', 'detalle': f'Objetivo {formato_pesos(monto)} · sugerido {formato_pesos(aporte)}/mes',
                'btn': f'Crear meta ({formato_pesos(monto)})'}

    if re.search(r'SIMULA|QUE PASA SI|SI COBRO|SI GANO|SI RECIBO|SI COMPRO|SI GASTO|SI AHORRO', q) and monto >= 500:
        inc = exp = day = 0
        if re.search(r'AHORR|REDUZCO|BAJO.*GASTO|AL DIA|/DIA|DIARIO', q):
            day = -min(20000, monto)
        elif re.search(r'COMPRO|GASTO|PAGO|EQUIPO|IMPREVISTO', q):
            exp = monto
        else:
            inc = monto
        desc = f'Ingreso puntual +{formato_pesos(inc)}' if inc else f'Gasto hoy −{formato_pesos(exp)}' if exp else f'Ahorro diario {formato_pesos(-day)}/día'
        return {'tipo': 'simular', 'inc': inc, 'exp': exp, 'day': day, 'titulo': 'Simulador interactivo', 'detalle': desc,
                'btn': '⚡ Aplicar en el gráfico en vivo'}
    return None
