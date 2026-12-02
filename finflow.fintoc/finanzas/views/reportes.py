# Reporte del negocio y calendario de movimientos.

import re
from datetime import date

from django.shortcuts import render

from ..navegacion import con_datos, sit_de
from ..servicios import graficos
from ..servicios.plan import reporte_negocio
from ..servicios.util import clave_mes, mes_anterior
from .comun import con_boleta


# Reporte mensual de negocio vs. personal.
@con_datos
def reporte(request):
    sit = sit_de(request)
    r = reporte_negocio(sit['d']['txs'])
    maximo = max([1] + [t['total'] for t in r['businessByTag']])
    return render(request, 'finanzas/reporte.html', {
        'sit': sit, 'r': r, 'por_categoria': [{**t, 'ancho': f"{t['total'] / maximo * 100:.1f}"} for t in r['businessByTag']],
        'hoy': date.today().isoformat()})


# Calendario de gastos del mes y movimientos del día elegido.
@con_datos
def calendario(request):
    sit = sit_de(request)
    d = sit['d']
    ym = request.GET.get('mes', '')
    ym = ym if re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', ym) else clave_mes(d['today'])
    dia = request.GET.get('dia') if re.fullmatch(r'\d{4}-\d{2}-\d{2}', request.GET.get('dia', '')) and request.GET['dia'][:7] == ym else None
    y, m = int(ym[:4]), int(ym[5:7])
    siguiente = f'{y + 1}-01' if m == 12 else f'{y}-{m + 1:02d}'
    cal = graficos.calendario(d['txs'], ym, d['today'], dia)
    boletas = con_boleta(request.user)
    lista = [{**t, 'boleta': t['id'] in boletas} for t in d['txs'] if t['date'] == dia] if dia else []
    return render(request, 'finanzas/calendario.html', {'sit': sit, 'cal': cal, 'anterior': mes_anterior(ym), 'siguiente': siguiente,
                                                        'dia': dia, 'lista': lista, 'dias_semana': ['Lu', 'Ma', 'Mi', 'Ju', 'Vi', 'Sá', 'Do']})
