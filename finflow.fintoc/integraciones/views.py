# Asistente (página con formulario; la conversación queda en la sesión) y conexión con el banco por Fintoc.
#
# Las llaves de Fintoc y de Groq y el link_token del banco nunca salen del servidor.

import re
from datetime import date, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.html import escape
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_POST

from finanzas.models import Ajustes, ConexionBancaria, MetaAhorro, Presupuesto
from finanzas.navegacion import AVISO_DEMO, con_datos, es_demo, sin_demo, sit_de
from finanzas.servicios.importar import importar_fintoc
from finanzas.servicios.util import fmt, strip
from finanzas.views import volver
from usuarios import limites

from . import asistente as fin
from . import externos

HISTORIA = 'asistente'   # llave de la conversación en la sesión
MAX_MENSAJES = 16


# ---------- asistente ----------

# Resalta negritas y montos en una línea.
def _linea_rica(s):
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    return re.sub(r'([+−-]?\$\d+(?:\.\d{3})*(?:,\d+)?(?:\s*(?:mil|M))?|\b\d+(?:[.,]\d+)?\s*%)', r'<span class="num">\1</span>', s)


# Respuesta del asistente en HTML seguro: escapa todo, aplica **negritas** y arma listas con las líneas "- ".
def formato(texto):
    html, en_lista = '', False
    for ln in (l.strip() for l in re.split(r'\n+', escape(str(texto or '').strip()))):
        if not ln:
            continue
        item = re.match(r'^[-•*]\s+(.*)$', ln)
        if item:
            if not en_lista:
                html += '<ul class="chat-list mb-2">'
                en_lista = True
            html += f'<li>{_linea_rica(item.group(1))}</li>'
        else:
            if en_lista:
                html += '</ul>'
                en_lista = False
            html += f'<p class="mb-2">{_linea_rica(ln)}</p>'
    return mark_safe(html + ('</ul>' if en_lista else ''))


# Accesos a otras pantallas al pie de cada respuesta (hasta 2).
def _atajos(pregunta, respuesta, modo):
    txt = strip(f'{pregunta} {respuesta}')
    out = []

    # Agrega un atajo si no está repetido.
    def agregar(destino, texto, filtro=''):
        if len(out) < 2 and not any(a['destino'] == destino and a['filtro'] == filtro for a in out):
            out.append({'destino': destino, 'texto': texto, 'filtro': filtro})

    if re.search(r'PROYECCION|MINIMO|SEMANA|ALERTA|RANGO|ARRIENDO', txt):
        agregar('proyeccion', 'Ver Proyección →')
    if re.search(r'PRESUPUESTO|TOPE|META|AHORR|REGLA', txt):
        agregar('plan', 'Ir a Plan →')
    if modo != 'personal' and re.search(r'NEGOCIO|UTILIDAD|OPERACIONAL|TRASPASO|SII', txt):
        agregar('reporte', 'Abrir Reporte →')
    if re.search(r'REVISAR|DUPLICADO|REPETIDO', txt):
        agregar('movimientos', 'Revisar movimientos →', 'revisar')
    if re.search(r'SUPERMERCADO|CATEGORIA|GASTE|COBRO|TRASPASO', txt):
        agregar('movimientos', 'Ver Movimientos →')
    return out


PANEL = 'asistente_abierto'   # si el panel del asistente está abierto (se recuerda en la sesión)


# Lo que muestra el panel del asistente al costado de cada pantalla.
def datos_panel(request, sit, pantalla):
    msgs = request.session.get(HISTORIA, [])
    vistas = {strip(m['texto']) for m in msgs if m['rol'] == 'usuario'}
    ideas = fin.sugerencias(sit, pantalla)
    for i, m in enumerate(msgs):
        if m['rol'] == 'asistente':
            anterior = msgs[i - 1]['texto'] if i and msgs[i - 1]['rol'] == 'usuario' else ''
            m['html'] = formato(m['texto'])
            m['atajos'] = _atajos(anterior, m['texto'], sit['modo'])
            m['idx'] = i
    return {'msgs': msgs, 'ideas': ideas, 'restantes': [q for q in ideas if strip(q) not in vistas],
            'insight': None if msgs else fin.insight_del_dia(sit), 'ia': bool(settings.GROQ_API_KEY),
            'nombre': (sit['estado']['holder'] or request.user.nombre or 'hola').split(' ')[0]}


# Abre el panel del asistente (queda al costado de la pantalla en la que estás).
@login_required
def asistente(request):
    request.session[PANEL] = True
    return redirect('inicio')


# Abre o cierra el panel del asistente.
@require_POST
@login_required
def panel(request):
    request.session[PANEL] = not request.session.get(PANEL, False)
    return volver(request)


# Recibe una pregunta y guarda la respuesta.
@require_POST
@con_datos
def preguntar(request):
    request.session[PANEL] = True
    pregunta = str(request.POST.get('pregunta') or '').strip()[:300]
    if not pregunta:
        return volver(request)
    try:
        # Tiene tope para que no gasten el cupo del asistente.
        limites.limitar(request, 'asistente', 30, 60 * 60, 'Hiciste muchas preguntas seguidas. Prueba de nuevo en un rato.')
    except limites.Limite as e:
        messages.error(request, str(e))
        return volver(request)
    sit = sit_de(request)
    msgs = request.session.get(HISTORIA, [])
    historia = [{'role': 'assistant' if m['rol'] == 'asistente' else 'user', 'content': m['texto'][:1500]} for m in msgs[-6:]]
    resumen = fin.resumen_para_ia(sit, request.POST.get('desde', 'inicio'))
    accion = fin.detectar_propuesta_accion(pregunta, sit)
    respuesta, en_vivo = None, False
    if settings.GROQ_API_KEY:
        try:
            respuesta, en_vivo = externos.preguntar_groq(pregunta, resumen, historia), True
        except externos.ErrorExterno:
            respuesta = None   # si la IA falla, responde el motor local
    if respuesta is None:
        respuesta = fin.respuesta_local(pregunta, resumen, sit)
    msgs = msgs + [{'rol': 'usuario', 'texto': pregunta},
                   {'rol': 'asistente', 'texto': respuesta, 'en_vivo': en_vivo, **({'accion': accion} if accion else {})}]
    request.session[HISTORIA] = msgs[-MAX_MENSAJES:]
    return volver(request)


# Aplica la acción que propuso el asistente (mínimo, presupuesto, meta o simulación).
@require_POST
@login_required
def aplicar(request, idx):
    msgs = request.session.get(HISTORIA, [])
    if not 0 <= idx < len(msgs) or not msgs[idx].get('accion') or msgs[idx]['accion'].get('aplicada'):
        return volver(request)
    a = msgs[idx]['accion']
    if a['tipo'] == 'simular':
        params = '&'.join(f'{k}={v}' for k, v in (('ing', a['inc']), ('gas', a['exp']), ('dia', a['day'])) if v)
        return redirect(f"{reverse('inicio')}?{params}#simulador")
    if es_demo(request.user):
        messages.info(request, AVISO_DEMO)
        return volver(request)
    u = request.user
    if a['tipo'] == 'minimo':
        Ajustes.objects.update_or_create(usuario=u, defaults={'saldo_minimo': a['monto']})
        messages.success(request, f"Tu saldo mínimo protegido quedó en {fmt(a['monto'])}.")
    elif a['tipo'] == 'presupuesto':
        Presupuesto.objects.update_or_create(usuario=u, categoria=a['categoria'], defaults={'monto': a['monto']})
        messages.success(request, f"Tope mensual de {fmt(a['monto'])} activado para {a['categoria']}.")
    elif a['tipo'] == 'meta':
        if MetaAhorro.objects.filter(usuario=u).count() < 20:
            MetaAhorro.objects.create(usuario=u, nombre=a['nombre'], monto=a['monto'], fecha=date.fromisoformat(a['fecha']), aporte=a['aporte'], ahorrado=0)
        messages.success(request, f"Se agregó \"{a['nombre']}\" ({fmt(a['monto'])}) a tu Plan.")
    a['aplicada'] = True
    request.session[HISTORIA] = msgs
    return volver(request)


# Borra la conversación del asistente.
@require_POST
@login_required
def limpiar(request):
    request.session.pop(HISTORIA, None)
    return volver(request)


# ---------- Fintoc ----------

# Avisa si faltan las llaves de Fintoc.
def _sin_fintoc(request):
    if not externos.fintoc_activo():
        messages.error(request, 'El servidor no tiene llaves de Fintoc configuradas (.env).')
        return True
    return False


# 1) Crea el Link Intent y abre la página que muestra el widget de Fintoc (fintoc.js). Solo llegan al
# navegador el widget_token y la llave pública.
@require_POST
@sin_demo
def fintoc_conectar(request):
    if _sin_fintoc(request):
        return redirect('agregar_cuenta')
    try:
        li = externos.fintoc('POST', '/link_intents', body={'country': 'cl', 'holder_type': 'individual', 'product': 'movements'})
    except externos.ErrorExterno as e:
        messages.error(request, str(e))
        return redirect('agregar_cuenta')
    return render(request, 'integraciones/fintoc.html', {'widget_token': li['widget_token'], 'llave_publica': settings.FINTOC_PUBLIC_KEY})


# 2) El widget terminó: se cambia el exchange_token por el link_token (queda en el servidor) y se traen los movimientos.
@require_POST
@sin_demo
def fintoc_listo(request):
    if _sin_fintoc(request):
        return redirect('agregar_cuenta')
    token = str(request.POST.get('exchange_token') or '')
    if not token:
        messages.info(request, 'Cancelaste la conexión con tu banco.')
        return redirect('agregar_cuenta')
    try:
        link = externos.fintoc('GET', '/links/exchange', query={'exchange_token': token})
        ConexionBancaria.objects.update_or_create(usuario=request.user, defaults={
            'link_token': link['link_token'], 'institucion': (link.get('institution') or {}).get('name') or 'Banco'})
        messages.success(request, _sincronizar(request.user))
    except (externos.ErrorExterno, ValueError) as e:
        messages.error(request, str(e))
    return redirect('agregar_cuenta')


# 3) Vuelve a traer los movimientos del banco ya conectado.
@require_POST
@sin_demo
def fintoc_actualizar(request):
    if _sin_fintoc(request):
        return redirect('perfil')
    try:
        messages.success(request, _sincronizar(request.user))
    except (externos.ErrorExterno, ValueError) as e:
        messages.error(request, str(e))
    return redirect('perfil')


# Desvincula: borra el link_token guardado en el servidor.
@require_POST
@sin_demo
def fintoc_desvincular(request):
    ConexionBancaria.objects.filter(usuario=request.user).delete()
    messages.success(request, 'Desconectamos tu banco.')
    return redirect('perfil')


# Trae cuentas y movimientos del último año (solo cuentas en pesos) y los guarda.
def _sincronizar(usuario):
    con = ConexionBancaria.objects.filter(usuario=usuario).first()
    if not con:
        raise ValueError('Aún no has conectado tu banco.')
    desde = (date.today() - timedelta(days=365)).isoformat()
    cuentas = []
    for a in externos.fintoc('GET', '/accounts', query={'link_token': con.link_token}):
        if str(a.get('currency')).upper() != 'CLP':
            continue
        movs = externos.todos_los_movimientos(a['id'], con.link_token, desde)
        saldo = (a.get('balance') or {}).get('current')
        cuentas.append({'id': 'fintoc_' + a['id'], 'name': a.get('name') or a.get('official_name') or 'Cuenta', 'bank': con.institucion,
                        'balance': saldo if isinstance(saldo, (int, float)) else None,
                        'rows': [externos.a_fila(m, i) for i, m in enumerate(movs)]})
    return importar_fintoc(usuario, cuentas)
