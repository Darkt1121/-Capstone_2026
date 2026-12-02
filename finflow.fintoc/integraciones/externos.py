# Servicios externos: Fintoc (banco) y Groq (asistente).
#
# Se usan con requests. Las llaves salen de la configuración del servidor.

import json
import re

import requests
from django.conf import settings

_PATRON_SECRETO = re.compile(r'\b(?:sk|pk|gsk|link)_[A-Za-z0-9_.-]+|\bBearer\s+[A-Za-z0-9_.-]+', re.IGNORECASE)
# Llaves de Fintoc: empiezan con sk_ / pk_ (como en la versión del 26/11). Pueden traer "_" o "-" en el resto;
# lo que no se acepta es la plantilla del .env.example ("sk_test_...").
_LLAVE_SK_VALIDA = re.compile(r'sk_[A-Za-z0-9_-]{20,}')
_LLAVE_PK_VALIDA = re.compile(r'pk_[A-Za-z0-9_-]{20,}')


# Evita filtrar llaves, tokens o detalles sensibles devueltos por un proveedor externo.
def _mensaje_seguro(texto, respaldo):
    if not isinstance(texto, str) or not texto.strip():
        return respaldo
    limpio = _PATRON_SECRETO.sub('[oculto]', texto).strip()
    if 'invalid api key' in limpio.lower() or 'unauthorized' in limpio.lower():
        return respaldo
    return limpio[:240]


# Un servicio externo respondió con error; el mensaje se le muestra al usuario.
class ErrorExterno(Exception):

    # Guarda el código HTTP de la respuesta.
    def __init__(self, status, mensaje):
        super().__init__(mensaje)
        self.status = status


# Devuelve (código HTTP, JSON de la respuesta o None). Los errores de red los lanza requests.
def _pedir(metodo, url, headers=None, body=None, query=None, timeout=30):
    r = requests.request(metodo, url, headers={'User-Agent': 'FinFlow/1.0', **(headers or {})}, json=body, params=query,
                         timeout=timeout)
    try:
        return r.status_code, (r.json() if r.content else None)
    except ValueError:
        return r.status_code, None


# ---------- Fintoc ----------

# True si hay llaves de Fintoc válidas en el .env.
def fintoc_activo():
    sk = (settings.FINTOC_SECRET_KEY or '').strip()
    pk = (settings.FINTOC_PUBLIC_KEY or '').strip()
    return bool(_LLAVE_SK_VALIDA.fullmatch(sk) and _LLAVE_PK_VALIDA.fullmatch(pk))


# Llamada a la API de Fintoc.
def fintoc(metodo, ruta, query=None, body=None):
    try:
        status, j = _pedir(metodo, settings.FINTOC_API + ruta, headers={'Authorization': settings.FINTOC_SECRET_KEY, 'Accept': 'application/json'},
                           body=body, query=query)
    except requests.RequestException:
        raise ErrorExterno(503, 'No pudimos conectar con Fintoc. Inténtalo de nuevo.')
    if status in (401, 403):
        raise ErrorExterno(503, 'La conexión directa con Fintoc no tiene llaves válidas configuradas en el servidor.')
    if status >= 400:
        mensaje = ((j or {}).get('error') or {}).get('message') if isinstance(j, dict) else None
        raise ErrorExterno(status, _mensaje_seguro(mensaje, f'Fintoc respondió con código {status}.'))
    return j


# Todos los movimientos de una cuenta de Fintoc desde una fecha (página por página).
def todos_los_movimientos(cuenta_id, link_token, desde):
    out = []
    for pagina in range(1, 31):
        lote = fintoc('GET', f'/accounts/{cuenta_id}/movements', query={'link_token': link_token, 'since': desde, 'per_page': 300, 'page': pagina})
        out.extend(lote)
        if len(lote) < 300:
            break
    # Fintoc entrega lo más nuevo primero; FinFlow espera orden cronológico estable.
    out.reverse()
    out.sort(key=lambda m: str(m.get('post_date')))
    return out


# Movimiento de Fintoc -> fila de FinFlow: fecha, descripción, monto (+ abono / - cargo).
def a_fila(m, i):
    return {'date': str(m.get('post_date'))[:10],
            'description': ' '.join(str(m.get('description') or m.get('comment') or 'Movimiento').split()),
            'amount': round(float(m.get('amount') or 0)), 'balance': None, '_line': i}


# ---------- Groq (asistente) ----------

SISTEMA_NEGOCIO = (
    'Eres Fin, el copiloto financiero de FinFlow para trabajadores independientes y pymes en Chile. '
    'Responde en español claro, preciso y ejecutivo siguiendo esta estructura breve:\n'
    '1) Primera línea: responde directo a la pregunta destacando la cifra principal en **negrita**.\n'
    '2) Cuando ayude a desglosar (comparaciones, categorías, cuentas, cobros o SII 15,25 %), agrega de 2 a 3 viñetas cortas iniciadas con "- ".\n'
    '3) Si el usuario pide simular un escenario, crear un presupuesto/meta o cambiar su mínimo, calcula el impacto exacto e indícale que puede aplicarlo con el botón de confirmación bajo tu mensaje.\n'
    'Reglas estrictas: usa únicamente los datos del JSON recibido; si un dato no aparece ahí, indícalo sin inventar. '
    'Escribe todos los montos en pesos chilenos con signo $ y punto de miles (por ejemplo $788.028). '
    'No recomiendes inversiones, instrumentos financieros ni créditos.'
)

SISTEMA_PERSONAL = (
    'Eres Fin, el copiloto de finanzas personales de FinFlow en Chile. '
    'El usuario usa FinFlow exclusivamente para sus cuentas personales: NO menciones negocios, clientes, utilidad operativa ni impuestos SII salvo que él lo pregunte explícitamente.\n'
    'Responde en español cercano, claro y ejecutivo siguiendo esta estructura breve:\n'
    '1) Primera línea: responde directo a la pregunta destacando la cifra principal en **negrita**.\n'
    '2) Cuando ayude a desglosar (categorías, presupuestos, cuentas o cobros fijos), agrega de 2 a 3 viñetas cortas iniciadas con "- ".\n'
    '3) Si el usuario pide simular un ingreso/gasto, crear un presupuesto/meta o ajustar su saldo mínimo, calcula el efecto en su margen libre e indícale que puede aplicarlo con el botón bajo tu mensaje.\n'
    'Reglas estrictas: usa únicamente los datos del JSON recibido; si un dato no aparece ahí, indícalo sin inventar. '
    'Escribe todos los montos en pesos chilenos con signo $ y punto de miles (por ejemplo $788.028). '
    'No recomiendes inversiones, instrumentos financieros ni créditos.'
)


# Le pregunta al asistente (Groq) con el resumen de los números del usuario.
def preguntar_groq(pregunta, resumen, historia):
    modo = resumen.get('modo_activo') if isinstance(resumen, dict) else 'negocio'
    sistema = SISTEMA_PERSONAL if modo == 'personal' else SISTEMA_NEGOCIO
    mensajes = [{'role': 'system', 'content': sistema}, *historia,
                {'role': 'user', 'content': 'Datos del usuario (JSON):\n' + json.dumps(resumen, ensure_ascii=False) + '\n\nPregunta: ' + pregunta}]
    cuerpo_base = {'model': settings.GROQ_MODEL, 'temperature': 0.2, 'max_completion_tokens': 1100, 'messages': mensajes}
    # En modelos de razonamiento (ej. openai/gpt-oss-*), reasoning_effort="low" acelera la respuesta y evita agotar tokens.
    cuerpo = {**cuerpo_base, 'reasoning_effort': 'low'} if 'gpt-oss' in settings.GROQ_MODEL else cuerpo_base
    try:
        status, j = _pedir('POST', 'https://api.groq.com/openai/v1/chat/completions',
                           headers={'Authorization': 'Bearer ' + settings.GROQ_API_KEY},
                           body=cuerpo, timeout=60)
        if status == 400 and 'reasoning_effort' in cuerpo:
            status, j = _pedir('POST', 'https://api.groq.com/openai/v1/chat/completions',
                               headers={'Authorization': 'Bearer ' + settings.GROQ_API_KEY},
                               body=cuerpo_base, timeout=60)
    except requests.RequestException:
        raise ErrorExterno(503, 'No pudimos conectar con el asistente. Revisa tu conexión e inténtalo de nuevo.')
    if status == 429:
        raise ErrorExterno(429, 'El asistente llegó a su límite gratuito. Prueba en un rato.')
    try:
        respuesta = j['choices'][0]['message']['content']
    except (TypeError, KeyError, IndexError):
        respuesta = None
    if status in (401, 403):
        raise ErrorExterno(503, 'La llave del asistente en el servidor no es válida.')
    if status >= 400 or not respuesta:
        raw_err = ((j or {}).get('error') or {}).get('message') if isinstance(j, dict) else None
        raise ErrorExterno(502, _mensaje_seguro(raw_err, 'El asistente no respondió.'))
    return respuesta.strip()
