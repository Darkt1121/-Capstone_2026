# Proyección del saldo, el simulador "¿Qué pasa si…?" y el saldo mínimo.

from django.contrib import messages
from django.shortcuts import render
from django.views.decorators.http import require_POST

from ..forms import MinimoForm
from ..models import Ajustes
from ..navegacion import con_datos, modo_de, simulacion, sin_demo, sit_de
from ..servicios import graficos
from ..servicios.plan import plan_por_dia
from ..servicios.salud import simular_escenario
from .comun import guardar_avisos, volver


# El escenario del gráfico de proyección: real o simulado con ?ing=&gas=&dia=.
def simulador(request, d, sim, minimo, compacto):
    sim = sim or {'extraIncome': 0, 'extraExpense': 0, 'dailyDelta': 0}
    hay = any(sim.values())
    objetivo = simular_escenario(d, sim, minimo) if hay else d
    p, base = objetivo['proj'], d['proj']['alert']
    a = p['alert']
    return {
        'sim': sim, 'hay': hay, 'p': p, 'a': a, 'alerta_base': base,
        'evitada': hay and base and not a, 'nueva': hay and not base and a,
        'por_dia': plan_por_dia(objetivo)['perDay'], 'por_dia_real': plan_por_dia(d)['perDay'],
        'grafico': graficos.proyeccion(objetivo, 760, 200 if compacto else 300, compacto),
        'frase': graficos.frase(p), 'compacto': compacto, 'personal': modo_de(request) == 'personal',
        'presets': [{'ing': 250000}, {'gas': 180000}, {'dia': -3000}],
    }


# Proyección a 4 semanas con el simulador abierto.
@con_datos
def proyeccion(request):
    sim = simulacion(request)
    sit = sit_de(request)
    guardar_avisos(request, sit)
    d = sit['d']
    return render(request, 'finanzas/proyeccion.html', {
        'sit': sit, 'd': d, 'p': d['proj'], 'simulador': simulador(request, d, sim, sit['estado']['minimum'], compacto=False),
        'form': MinimoForm(initial={'minimo': sit['estado']['minimum']})})


# Guarda el saldo mínimo.
@require_POST
@sin_demo
def guardar_minimo(request):
    form = MinimoForm(request.POST)
    if form.is_valid():
        Ajustes.objects.update_or_create(usuario=request.user, defaults={'saldo_minimo': form.cleaned_data['minimo']})
        messages.success(request, 'Guardamos tu mínimo.')
    else:
        messages.error(request, 'Escribe un monto válido.')
    return volver(request, 'proyeccion')
