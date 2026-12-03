# Pantallas de FinFlow: portada, configuración inicial, panel (inicio), movimientos, proyección, plan,
# reporte, calendario, perfil y notificaciones. Cada pantalla es una vista con su plantilla; los cambios
# se hacen con formularios (POST + redirect) y los filtros van en la dirección (GET).

import re
from datetime import date

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from integraciones import externos

from . import demo, lectores
from .forms import BANCOS, BienvenidaForm, BoletaForm, CartolaForm, MetaForm, MinimoForm, MovimientoForm, PresupuestoForm, ReglaForm
from .models import Ajustes, Boleta, Cuenta, MetaAhorro, Notificacion, Presupuesto, Regla
from .navegacion import (AVISO_DEMO, MODOS, POLITICA, con_datos, es_demo, modo_de, modo_elegido, pantalla_inicial,
                         simulacion, sin_demo, sit_de)
from .servicios import avisos, correcciones, graficos
from .servicios.clasificacion import CATEGORIAS, counterparty_key, merchant
from .servicios.importar import LimiteCuentas, MAX_CUENTAS, importar_cartola
from .servicios.plan import business_report, daily_plan, month_summary, next_charges, to_csv
from .servicios.salud import simulate_data
from .servicios.util import add_days, cap, month_key, month_name, prev_month, title_case

GUIAS = {
    'BancoEstado CuentaRUT': ['Entra a la web de BancoEstado con tu RUT.', 'Abre CuentaRUT › Movimientos o Cartola.', 'Elige el período y descarga en PDF, Excel o CSV.'],
    'Mercado Pago': ['Entra a Mercado Pago desde el computador.', 'Ve a Actividad › Descargar reportes.', 'Elige el período y descarga en Excel o CSV.'],
    'Banco de Chile': ['Entra a tu banco en línea.', 'Busca Cuentas › Movimientos o Cartola.', 'Descarga en Excel o CSV.'],
    'Santander': ['Entra a tu banco en línea.', 'Busca Cuentas › Movimientos o Cartola.', 'Descarga en Excel o CSV.'],
    'MACH': ['MACHBANK te manda la cartola de cada mes en PDF a tu correo.', 'Descarga ese PDF.', 'Si tiene clave, te la pedimos al subirlo.'],
    'Otro banco': ['Descarga tus movimientos en Excel o CSV.', 'Necesitamos al menos fecha, descripción y monto.'],
}
PERIODOS = {30: 'últimos 30 días', 90: 'últimos 90 días', 180: 'últimos 6 meses'}
DIAS_SEM = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']


# Vuelve a la página anterior (solo si es de este mismo sitio).
def volver(request, defecto='inicio'):
    destino = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if destino and url_has_allowed_host_and_scheme(destino, {request.get_host()}, request.is_secure()):
        return redirect(destino)
    return redirect(defecto)


# Los avisos de ahora quedan en el historial de notificaciones (el usuario de ejemplo no guarda nada).
def guardar_avisos(request, sit):
    if sit.get('avisos') and not es_demo(request.user):
        avisos.guardar_nuevos(request.user, sit['avisos'])


# Salud financiera con las medidas del anillo del puntaje.
def con_anillo(h):
    c = 2 * 3.141592653589793 * 26
    return {**h, 'anillo': {'c': f'{c:.2f}', 'off': f"{c * (1 - h['score'] / 100):.2f}"}}


# Presupuestos con lo que se pasaron.
def con_exceso(presupuestos):
    return [{**b, 'exceso': b['spent'] - b['monto']} for b in presupuestos]


# Primer nombre del titular o usuario.
def nombre_de(sit, usuario):
    return (sit['estado']['holder'] or usuario.nombre or '').split(' ')[0] or 'hola'


# Todas las categorías disponibles.
def categorias(sit):
    e = sit['estado']
    tags = [t['tag'] for t in sit['d']['txs'] if t.get('tag')] if sit['d'] else []
    return sorted(set(CATEGORIAS + [r['categoria'] for r in e['reglas']] + [p['categoria'] for p in e['presupuestos']] + tags + ['otros']))


# ---------- antes de entrar ----------

# Portada pública con el modo elegido.
def portada(request):
    if request.user.is_authenticated:
        return redirect('inicio' if es_demo(request.user) else pantalla_inicial(request.user))
    if request.GET.get('modo') in MODOS:
        request.session['modo'] = request.GET['modo']
    d = demo.datos_de_ejemplo()
    return render(request, 'finanzas/portada.html', {'d': d, 'modo': modo_elegido(request), 'frase': graficos.frase(d['proj']),
                                                     'grafico': graficos.proyeccion(d, 640, 220)})


# Elección Negocio o Personal antes de crear la cuenta (o para cambiarla en la configuración inicial).
def perfil_de_uso(request):
    if request.method == 'POST':
        modo = request.POST.get('modo')
        if modo in MODOS:
            request.session['modo'] = modo
            if request.user.is_authenticated and not es_demo(request.user):
                Ajustes.objects.update_or_create(usuario=request.user, defaults={'modo': modo})
                return redirect(pantalla_inicial(request.user))
        return redirect('registro')
    return render(request, 'finanzas/perfil_de_uso.html', {'modo': modo_elegido(request)})


# Política de privacidad.
def politica(request):
    return render(request, 'finanzas/politica.html', {'version': '/'.join(reversed(POLITICA.split('-'))),
                                                      'contacto': settings.CONTACT_EMAIL})


# "Probar con datos de ejemplo": entra como el usuario de ejemplo (solo para mirar).
@require_POST
def ejemplo(request):
    request.session['modo'] = request.POST.get('modo') if request.POST.get('modo') in MODOS else 'negocio'
    modo = request.session['modo']
    login(request, demo.usuario(), backend='django.contrib.auth.backends.ModelBackend')
    request.session['modo'] = modo
    return redirect('inicio')


# Cambia entre modo negocio y personal.
@require_POST
@login_required
def cambiar_modo(request):
    modo = request.POST.get('modo')
    if modo in MODOS:
        if es_demo(request.user):
            request.session['modo'] = modo
        else:
            Ajustes.objects.update_or_create(usuario=request.user, defaults={'modo': modo})
    return volver(request)


# ---------- configuración inicial ----------

# Paso 1: enfoque del panel, titular de las cartolas y consentimiento.
@login_required
def bienvenida(request):
    if es_demo(request.user):
        return redirect('inicio')
    a, _ = Ajustes.objects.get_or_create(usuario=request.user, defaults={'titular': request.user.nombre})
    form = BienvenidaForm(request.POST or None, initial={'modo': a.modo, 'titular': a.titular,
                                                         'consentimiento': a.consentimiento and a.politica_version == POLITICA})
    if request.method == 'POST' and form.is_valid():
        if not (a.consentimiento and a.politica_version == POLITICA and a.consentimiento_fecha):
            a.consentimiento_fecha = timezone.now()   # la prueba de cuándo aceptó esta versión
        a.titular = form.cleaned_data['titular'].strip()
        a.modo = form.cleaned_data['modo']
        a.consentimiento, a.politica_version = True, POLITICA
        a.save()
        return redirect('inicio' if request.user.cuentas.exists() else 'agregar_cuenta')
    return render(request, 'finanzas/bienvenida.html', {'form': form})


# Paso 2: conectar el banco con Fintoc o subir una cartola (CSV, Excel o PDF, también con clave).
@login_required
def agregar_cuenta(request):
    if es_demo(request.user):
        messages.info(request, AVISO_DEMO)
        return redirect('inicio')
    if pantalla_inicial(request.user) == 'bienvenida':
        return redirect('bienvenida')
    banco = request.POST.get('banco') or request.GET.get('banco')
    banco = banco if banco in BANCOS else 'BancoEstado CuentaRUT'
    form = CartolaForm(request.POST or None, request.FILES or None, initial={'banco': banco})
    pide_clave = False
    if request.method == 'POST' and form.is_valid():
        archivo = form.cleaned_data['archivo']
        try:
            leida = lectores.leer_cartola(archivo.name, archivo.read(), form.cleaned_data['clave'])
            messages.success(request, importar_cartola(request.user, form.cleaned_data['banco'], leida))
            return redirect(reverse('agregar_cuenta') + '?banco=' + form.cleaned_data['banco'])
        except lectores.PideClave as e:
            # El PDF tiene clave: se pide (o se vuelve a pedir si estaba mala). El archivo no se guarda.
            pide_clave = True
            if str(e):
                form.add_error('clave', str(e))
        except (lectores.ErrorCartola, LimiteCuentas) as e:
            form.add_error(None, str(e))
    cuentas = [{'nombre': c.nombre, 'cantidad': c.movimientos.count(), 'hasta': c.movimientos.order_by('-fecha').values_list('fecha', flat=True).first()}
               for c in request.user.cuentas.order_by('id')]
    return render(request, 'finanzas/agregar_cuenta.html', {
        'form': form, 'banco': banco, 'bancos': BANCOS, 'guia': GUIAS[banco], 'pide_clave': pide_clave,
        'pdf': banco in ('BancoEstado CuentaRUT', 'MACH'), 'cuentas': cuentas, 'llena': len(cuentas) >= MAX_CUENTAS,
        'fintoc': externos.fintoc_activo(), 'modo': modo_de(request)})


# ---------- panel ----------

# Pantalla de inicio del panel.
@con_datos
def inicio(request):
    sim = simulacion(request)
    sit = sit_de(request)
    guardar_avisos(request, sit)
    d, modo = sit['d'], sit['modo']
    dias = int(request.GET.get('periodo')) if request.GET.get('periodo') in ('30', '90', '180') else 90
    desde, hasta = add_days(d['today'], -(dias - 1)), d['today']
    saldo = graficos.serie_saldo(sit['estado']['accounts'], desde, hasta)
    cambio = saldo[-1] - saldo[0]
    lente = request.GET.get('lente') if request.GET.get('lente') in ('resumen', 'negocio', 'personal') else 'resumen'
    if modo == 'personal':
        lente = 'puro'
    color = 'var(--personal)' if lente in ('puro', 'personal') else 'var(--s1)'
    ctx = {
        'sit': sit, 'd': d, 'p': d['proj'], 'plan': sit['plan_diario'], 'salud': con_anillo(sit['salud']), 'sii': sit['sii'],
        'nombre': nombre_de(sit, request.user),
        'lente': lente, 'periodo': dias, 'periodos': [(30, '30 días'), (90, '90 días'), (180, '6 meses')],
        'nombre_periodo': PERIODOS[dias], 'cambio': cambio,
        'cambio_pct': round(cambio / abs(saldo[0]) * 100) if abs(saldo[0]) >= 50000 else None,
        'grafico_saldo': graficos.lineas([{'name': 'Saldo total', 'color': color, 'vals': saldo}], len(saldo),
                                         lambda i: graficos.short_date(add_days(desde, i)), f'Saldo total en los {PERIODOS[dias]}',
                                         h=165, area=True),
        'simulador': simulador(request, d, sim, sit['estado']['minimum'], compacto=True),
        'cobros': proximos_cobros(request, d), 'presupuestos': con_exceso(sorted(sit['presupuestos'], key=lambda b: -b['pct'])),
        'metas': [{**m, 'avance': min(100, round(m['ahorrado'] / (m['monto'] or 1) * 100))} for m in sit['estado']['metas'][:3]],
    }
    scope = {'puro': None, 'personal': 'personal', 'negocio': 'negocio'}.get(lente)
    gastos = graficos.gastos_por_categoria(d['txs'], desde, hasta, d['cats'], scope)
    total = sum(g['total'] for g in gastos)
    ctx.update(gastos=[{**g, 'pct': round(g['total'] / total * 100)} for g in gastos], total_gasto=total,
               dona=graficos.dona(gastos, total) if total else None)
    if lente in ('puro', 'personal'):
        ctx['ritmo'] = graficos.ritmo(d['txs'], d['today'], 'personal' if lente == 'personal' else None)
    if lente == 'resumen':
        m = d['month']
        tot = m['ingreso_negocio'] + m['gasto_operacional'] + m['ingreso_personal'] + m['gasto_personal'] or 1
        ctx['barras'] = [(f"{v / tot * 100:.1f}", c) for v, c in [(m['ingreso_negocio'], ''), (m['gasto_operacional'], 'bg-primary bg-opacity-50'),
                                                                   (m['ingreso_personal'], 'bar-personal-soft'), (m['gasto_personal'], 'bar-personal')]]
    if lente == 'negocio':
        ym = month_key(d['today'])
        meses = [prev_month(prev_month(prev_month(ym))), prev_month(prev_month(ym)), prev_month(ym), ym]
        res = [month_summary(d['txs'], x) for x in meses]
        cobros = sum(t['amount'] for t in d['txs'] if not t['internal'] and t['scope'] == 'negocio' and t['amount'] > 0 and desde <= t['date'] <= hasta)
        con_boleta = set(Boleta.objects.filter(usuario=request.user).values_list('movimiento', flat=True))
        negocio = [t for t in d['txs'] if not t['internal'] and t['scope'] == 'negocio']
        ctx.update(
            neto_negocio=cobros - total,
            margen=round(sit['sii']['utilidadBruta'] / sit['sii']['ingresoBanco'] * 100) if sit['sii']['ingresoBanco'] > 0 else None,
            pulso=graficos.lineas([{'name': 'Cobros clientes', 'color': 'var(--s1)', 'vals': [r['ingreso_negocio'] for r in res]},
                                   {'name': 'Costos operativos', 'color': 'var(--warn)', 'dash': True, 'vals': [r['gasto_operacional'] for r in res]}],
                                  4, lambda i: cap(month_name(meses[i])[:3]), 'Evolución mensual de cobros y costos del negocio', h=190, zero=True, area=True),
            ultimos_negocio=[{**t, 'boleta': t['id'] in con_boleta} for t in list(reversed(negocio))[:5]],
            boletas_negocio=sum(1 for t in negocio if t['id'] in con_boleta))
    return render(request, 'finanzas/inicio.html', ctx)


# El escenario del gráfico de proyección: real o simulado con ?ing=&gas=&dia=.
def simulador(request, d, sim, minimo, compacto):
    sim = sim or {'extraIncome': 0, 'extraExpense': 0, 'dailyDelta': 0}
    hay = any(sim.values())
    objetivo = simulate_data(d, sim, minimo) if hay else d
    p, base = objetivo['proj'], d['proj']['alert']
    a = p['alert']
    return {
        'sim': sim, 'hay': hay, 'p': p, 'a': a, 'alerta_base': base,
        'evitada': hay and base and not a, 'nueva': hay and not base and a,
        'por_dia': daily_plan(objetivo)['perDay'], 'por_dia_real': daily_plan(d)['perDay'],
        'grafico': graficos.proyeccion(objetivo, 760, 200 if compacto else 300, compacto),
        'frase': graficos.frase(p), 'compacto': compacto, 'personal': modo_de(request) == 'personal',
        'presets': [{'ing': 250000}, {'gas': 180000}, {'dia': -3000}],
    }


# Próximos cobros con texto de cuándo.
def proximos_cobros(request, d):
    hoy = date.today().isoformat()
    desde = d['today'] if es_demo(request.user) or d['today'] > hoy else hoy
    cuando = lambda n: 'Hoy' if n == 0 else 'Mañana' if n == 1 else f'En {n} días'
    return [{**c, 'cuando': cuando(c['inDays'])} for c in next_charges(d['proj']['recurring'], desde, 7)]


# Bolsillo SII: "Pago directo F29" o "Empresa retuvo" (se recuerda en la sesión, como antes en la página).
@require_POST
@login_required
def sii_retencion(request):
    request.session['sii_retenido'] = request.POST.get('retenido') == '1'
    return volver(request)


# ---------- movimientos ----------

# Movimientos que pasan el filtro y la búsqueda.
def _visibles(d, filtro, q, cuenta):
    q = q.strip().upper()
    digitos = re.sub(r'\D', '', q)
    out = []
    for t in d['txs']:
        if cuenta != 'todas' and t['account'] != cuenta:
            continue
        if filtro == 'negocio' and (t['internal'] or t['scope'] != 'negocio'):
            continue
        if filtro == 'personal' and (t['internal'] or t['scope'] != 'personal'):
            continue
        if filtro == 'revisar' and (t['internal'] or not t['review']):
            continue
        if filtro == 'internas' and not t['internal']:
            continue
        if q and q not in t['description'].upper() and q not in t['comercio'].upper() and q not in (t.get('tag') or '').upper() \
                and not (digitos and digitos in str(abs(t['amount']))):
            continue
        out.append(t)
    return list(reversed(out))


# Letra o símbolo del avatar del movimiento.
def _inicial(t):
    if t['internal'] or t.get('dup'):
        return '⇄'
    ch = (t.get('comercio') or '?').strip()[:1].upper()
    return ch if re.match(r'[A-ZÁÉÍÓÚÑ0-9]', ch) else '•'


# Lista de movimientos agrupados por día.
@con_datos
def movimientos(request):
    sit = sit_de(request)
    guardar_avisos(request, sit)
    d, personal = sit['d'], sit['modo'] == 'personal'
    filtro = request.GET.get('f', 'todos')
    if filtro not in ('todos', 'negocio', 'personal', 'revisar', 'internas') or (personal and filtro in ('negocio', 'personal')):
        filtro = 'todos'
    q, cuenta = request.GET.get('q', ''), request.GET.get('cuenta', 'todas')
    conteo = {'todos': 0, 'negocio': 0, 'personal': 0, 'revisar': 0, 'internas': 0}
    for t in d['txs']:
        conteo['todos'] += 1
        if t['internal']:
            conteo['internas'] += 1
        else:
            conteo[t['scope']] += 1
            conteo['revisar'] += 1 if t['review'] else 0
    lista = _visibles(d, filtro, q, cuenta)
    entradas = salidas = internas = 0
    neto_dia = {}
    for t in lista:
        if t.get('dup'):
            continue
        if t['internal']:
            internas += t['amount'] if t['amount'] > 0 else 0
            continue
        if t['amount'] > 0:
            entradas += t['amount']
        else:
            salidas -= t['amount']
        neto_dia[t['date']] = neto_dia.get(t['date'], 0) + t['amount']
    con_boleta = set(Boleta.objects.filter(usuario=request.user).values_list('movimiento', flat=True))
    dias, actual = [], None
    for t in lista[:160]:
        if t['date'] != actual:
            actual = t['date']
            dias.append({'fecha': actual, 'dia': DIAS_SEM[date.fromisoformat(actual).weekday()], 'neto': neto_dia.get(actual), 'filas': []})
        dias[-1]['filas'].append({**t, 'inicial': _inicial(t), 'boleta': t['id'] in con_boleta})
    filtros = [('todos', 'Todos'), ('revisar', 'Por revisar'), ('internas', 'Entre tus cuentas')] if personal else \
        [('todos', 'Todos'), ('negocio', 'Negocio'), ('personal', 'Personal'), ('revisar', 'Por revisar'), ('internas', 'Entre tus cuentas')]
    return render(request, 'finanzas/movimientos.html', {
        'sit': sit, 'filtro': filtro, 'q': q, 'cuenta': cuenta, 'conteo': conteo, 'filtros': [(f, l, conteo[f]) for f, l in filtros],
        'lista': lista, 'dias': dias, 'entradas': entradas, 'salidas': salidas, 'neto': entradas - salidas, 'internas': internas,
        'hay_filtro': q.strip() != '' or cuenta != 'todas' or filtro != 'todos', 'cuentas': sit['estado']['accounts'],
    })


# Busca un movimiento del usuario o da 404.
def _buscar_tx(sit, tx_id):
    t = next((x for x in sit['d']['txs'] if x['id'] == tx_id), None)
    if not t:
        raise Http404('No encontramos ese movimiento.')
    return t


# Detalle de un movimiento: glosa original, ámbito, categoría, traspaso propio, repetidos y boleta.
@con_datos
def movimiento(request, tx_id):
    sit = sit_de(request)
    t = _buscar_tx(sit, tx_id)
    siguiente = request.POST.get('next') or request.GET.get('next') or ''
    if not (siguiente.startswith('/') and url_has_allowed_host_and_scheme(siguiente, {request.get_host()}, request.is_secure())):
        siguiente = ''   # solo direcciones de este mismo sitio
    if request.method == 'POST':
        if es_demo(request.user):
            messages.info(request, AVISO_DEMO)
            return redirect('movimiento', tx_id=tx_id)
        form = MovimientoForm(request.POST)
        if form.is_valid():
            datos = form.cleaned_data
            scope = datos['scope'] if datos['scope'] in ('negocio', 'personal') and sit['modo'] != 'personal' else t['scope']
            correcciones.guardar_movimiento(request.user, sit['d']['txs'], t, datos['interno'], datos['a_todos'], scope, datos['categoria'])
            messages.success(request, 'Guardamos tus cambios.')
            return redirect(siguiente or 'movimientos')
    boleta = Boleta.objects.filter(usuario=request.user, movimiento=t['id']).defer('datos').first()
    return render(request, 'finanzas/movimiento.html', {
        'sit': sit, 't': t, 'clave': merchant(t['description'])['key'], 'categorias': categorias(sit), 'boleta': boleta,
        'contraparte': t['comercio'] or title_case(counterparty_key(t['description'])) or 'esta contraparte',
        'next': siguiente})


# Decide si un movimiento está repetido.
@require_POST
@sin_demo
def repetido(request, tx_id):
    correcciones.decidir_repetido(request.user, tx_id, request.POST.get('decision', ''))
    return redirect('movimiento', tx_id=tx_id)


# ---------- boletas ----------

# El tipo se decide por los primeros bytes del archivo, no por su nombre.
def _tipo_de_archivo(b):
    if b[:5] == b'%PDF-':
        return 'application/pdf'
    if b[:3] == b'\xff\xd8\xff':
        return 'image/jpeg'
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    return None


# Adjunta una boleta a un movimiento.
@require_POST
@sin_demo
def subir_boleta(request, tx_id):
    form = BoletaForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, ' '.join(e for errs in form.errors.values() for e in errs))
        return redirect('movimiento', tx_id=tx_id)
    datos = form.cleaned_data['archivo'].read()
    tipo = _tipo_de_archivo(datos)
    if not tipo:
        messages.error(request, 'La boleta debe ser un PDF, JPG o PNG.')
    elif Boleta.objects.filter(usuario=request.user).exclude(movimiento=tx_id).count() >= 300:
        messages.error(request, 'Llegaste al máximo de 300 boletas.')
    else:
        nombre = re.sub(r'[^\w.\- áéíóúñÁÉÍÓÚÑ]', '', form.cleaned_data['archivo'].name)[:80] or 'boleta'
        Boleta.objects.update_or_create(usuario=request.user, movimiento=tx_id[:200], defaults={'nombre': nombre, 'tipo': tipo, 'datos': datos})
        messages.success(request, 'Adjuntamos la boleta.')
    return redirect('movimiento', tx_id=tx_id)


# Muestra una boleta guardada.
@login_required
def ver_boleta(request, boleta_id):
    b = get_object_or_404(Boleta, usuario=request.user, id=boleta_id)
    r = HttpResponse(bytes(b.datos), content_type=b.tipo)
    r['Cache-Control'] = 'private, no-store'
    r['X-Content-Type-Options'] = 'nosniff'
    r['Content-Disposition'] = 'inline; filename="' + re.sub(r'[^\w.\-]', '_', b.nombre) + '"'
    return r


# Borra una boleta.
@require_POST
@sin_demo
def quitar_boleta(request, boleta_id):
    b = get_object_or_404(Boleta, usuario=request.user, id=boleta_id)
    b.delete()
    return redirect('movimiento', tx_id=b.movimiento)


# ---------- proyección ----------

# Pantalla de proyección del saldo.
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


# ---------- plan ----------

ETIQUETA_META = {'ok': ('badge-negocio', 'En ritmo'), 'justo': ('badge-review', 'Ajustado'), 'mal': ('text-bg-danger', 'No alcanza')}
BARRA_META = {'ok': 'bg-success', 'justo': 'bg-warning', 'mal': 'bg-danger'}


# Pantalla del plan: presupuestos, metas y reglas.
@con_datos
def plan(request, form_presupuesto=None, form_meta=None, form_regla=None):
    sit = sit_de(request)
    d = sit['d']
    metas = []
    for m in sit['metas']:
        g = m['estado']
        metas.append({**m, 'g': g, 'etiqueta': ETIQUETA_META[g['state']], 'barra': BARRA_META[g['state']], 'en_plazo': d['today'] <= m['fecha'],
                      'sobra_poco': g['surplus'] is not None and g['surplus'] < g['needed'], 'sobra': max(0, g['surplus'] or 0)})
    reglas = list(Regla.objects.filter(usuario=request.user).order_by('id'))
    return render(request, 'finanzas/plan.html', {
        'sit': sit, 'ym': month_key(d['today']), 'presupuestos': con_exceso(sit['presupuestos']), 'metas': metas, 'reglas': reglas,
        'usan_regla': sum(1 for t in d['txs'] if t['source'] == 'regla'), 'categorias': categorias(sit), 'fecha_min': add_days(d['today'], 1),
        'form_presupuesto': form_presupuesto or PresupuestoForm(), 'form_meta': form_meta or MetaForm(), 'form_regla': form_regla or ReglaForm(),
        'ids_presupuesto': {p.categoria: p.id for p in Presupuesto.objects.filter(usuario=request.user)}})


# Guarda un presupuesto.
@require_POST
@sin_demo
def guardar_presupuesto(request):
    form = PresupuestoForm(request.POST)
    if not form.is_valid():
        return plan(request, form_presupuesto=form)
    Presupuesto.objects.update_or_create(usuario=request.user, categoria=form.cleaned_data['categoria'], defaults={'monto': form.cleaned_data['monto']})
    return redirect('plan')


# Borra un presupuesto.
@require_POST
@sin_demo
def quitar_presupuesto(request, presupuesto_id):
    Presupuesto.objects.filter(usuario=request.user, id=presupuesto_id).delete()
    return redirect('plan')


# Guarda una meta de ahorro.
@require_POST
@sin_demo
def guardar_meta(request):
    form = MetaForm(request.POST)
    if not form.is_valid():
        return plan(request, form_meta=form)
    if MetaAhorro.objects.filter(usuario=request.user).count() >= 20:
        messages.error(request, 'Puedes tener hasta 20 metas.')
    else:
        meta = form.save(commit=False)
        meta.usuario = request.user
        meta.save()
    return redirect('plan')


# Borra una meta de ahorro.
@require_POST
@sin_demo
def quitar_meta(request, meta_id):
    MetaAhorro.objects.filter(usuario=request.user, id=meta_id).delete()
    return redirect('plan')


# Suma el aporte a una meta.
@require_POST
@sin_demo
def aportar_meta(request, meta_id):
    with transaction.atomic():
        m = get_object_or_404(MetaAhorro.objects.select_for_update(), usuario=request.user, id=meta_id)
        if m.aporte:
            m.ahorrado += m.aporte
            m.save(update_fields=['ahorrado'])
    return redirect('plan')


# Guarda una regla de clasificación.
@require_POST
@sin_demo
def guardar_regla(request):
    form = ReglaForm(request.POST)
    if not form.is_valid():
        return plan(request, form_regla=form)
    Regla.objects.update_or_create(usuario=request.user, texto=form.cleaned_data['texto'],
                                   defaults={'categoria': form.cleaned_data['categoria'], 'ambito': form.cleaned_data['ambito']})
    return redirect('plan')


# Borra una regla.
@require_POST
@sin_demo
def quitar_regla(request, regla_id):
    Regla.objects.filter(usuario=request.user, id=regla_id).delete()
    return redirect('plan')


# ---------- reporte y calendario ----------

# Reporte del negocio por categoría.
@con_datos
def reporte(request):
    sit = sit_de(request)
    r = business_report(sit['d']['txs'])
    maximo = max([1] + [t['total'] for t in r['businessByTag']])
    return render(request, 'finanzas/reporte.html', {
        'sit': sit, 'r': r, 'por_categoria': [{**t, 'ancho': f"{t['total'] / maximo * 100:.1f}"} for t in r['businessByTag']],
        'hoy': date.today().isoformat()})


# Calendario de movimientos del mes.
@con_datos
def calendario(request):
    sit = sit_de(request)
    d = sit['d']
    ym = request.GET.get('mes', '')
    ym = ym if re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', ym) else month_key(d['today'])
    dia = request.GET.get('dia') if re.fullmatch(r'\d{4}-\d{2}-\d{2}', request.GET.get('dia', '')) and request.GET['dia'][:7] == ym else None
    y, m = int(ym[:4]), int(ym[5:7])
    siguiente = f'{y + 1}-01' if m == 12 else f'{y}-{m + 1:02d}'
    cal = graficos.calendario(d['txs'], ym, d['today'], dia)
    con_boleta = set(Boleta.objects.filter(usuario=request.user).values_list('movimiento', flat=True))
    lista = [{**t, 'boleta': t['id'] in con_boleta} for t in d['txs'] if t['date'] == dia] if dia else []
    return render(request, 'finanzas/calendario.html', {'sit': sit, 'cal': cal, 'anterior': prev_month(ym), 'siguiente': siguiente,
                                                        'dia': dia, 'lista': lista, 'dias_semana': ['Lu', 'Ma', 'Mi', 'Ju', 'Vi', 'Sá', 'Do']})


# ---------- perfil ----------

# Perfil con ajustes y cuentas.
@con_datos
def perfil(request):
    sit = sit_de(request)
    a = Ajustes.objects.filter(usuario=request.user).first()
    origenes = dict(Cuenta.objects.filter(usuario=request.user).values_list('clave', 'origen'))
    return render(request, 'finanzas/perfil.html', {
        'sit': sit, 'ajustes': a, 'cuentas': sit['d']['bals'], 'llena': len(sit['d']['bals']) >= MAX_CUENTAS,
        'fintoc_conectado': externos.fintoc_activo() and 'fintoc' in origenes.values(),
        'csv': to_csv(sit['d']['txs']) if request.GET.get('exportar') == '1' else None, 'confirmar_borrar': request.GET.get('borrar') == '1',
        'fecha_consentimiento': timezone.localtime(a.consentimiento_fecha).strftime('%d/%m/%Y') if a and a.consentimiento_fecha else None})


# Quita una cuenta y sus boletas.
@require_POST
@sin_demo
def quitar_cuenta(request, clave):
    Cuenta.objects.filter(usuario=request.user, clave=clave).delete()
    # Las boletas de esa cuenta se van con ella (su identificador parte con la clave de la cuenta).
    Boleta.objects.filter(usuario=request.user, movimiento__startswith=clave + ':').delete()
    return redirect('perfil' if request.user.cuentas.exists() else 'agregar_cuenta')


# ---------- notificaciones ----------

# Lista de notificaciones.
@con_datos
def notificaciones(request):
    if es_demo(request.user):
        sit = sit_de(request)
        lista = [{**n, 'id': None, 'leida': True} for n in sit.get('avisos', [])]
    else:
        guardar_avisos(request, sit_de(request))
        lista = list(request.user.notificaciones.filter(borrada=False).order_by('-creada', '-id').values('id', 'clave', 'nivel', 'titulo', 'texto', 'creada', 'leida')[:300])
        request.user.notificaciones.filter(leida=False).update(leida=True)
    nombres = {'info': ('text-bg-info', 'Dato'), 'warning': ('text-bg-warning', 'Atención'), 'danger': ('text-bg-danger', 'Importante')}
    for n in lista:
        n['badge'] = nombres.get(n['nivel'], nombres['info'])
        accion = avisos.accion(n['clave'])
        n['accion'] = {'tab': accion[1], 'texto': accion[2], 'tipo': accion[0]}
    return render(request, 'finanzas/notificaciones.html', {'lista': lista})


# Borra una notificación.
@require_POST
@sin_demo
def borrar_notificacion(request, notificacion_id):
    Notificacion.objects.filter(usuario=request.user, id=notificacion_id).update(borrada=True)
    return redirect('notificaciones')


# Borra todas las notificaciones.
@require_POST
@sin_demo
def borrar_notificaciones(request):
    Notificacion.objects.filter(usuario=request.user).update(borrada=True)
    return redirect('notificaciones')
