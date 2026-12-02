"""Correcciones que el usuario hace a un movimiento (traducido de saveTx() y de la decisión sobre
repetidos de la página). Se guardan en Ajustes.correcciones y en las reglas del usuario."""

from django.db import transaction

from .clasificacion import clave_contraparte, datos_comercio, clave_persona


@transaction.atomic
def guardar_movimiento(usuario, txs, t, interno, a_todos, scope, categoria):
    """t: el movimiento (de situacion); txs: todos. interno: es traspaso propio; a_todos: aplicar a los demás
    de esa contraparte; scope: 'negocio' o 'personal'; categoria: texto (vacío = no cambiar)."""
    from finanzas.models import Ajustes, Regla

    a, _ = Ajustes.objects.get_or_create(usuario=usuario)
    reglas = dict(a.correcciones or {})
    reglas.setdefault('__tx', {})
    reglas.setdefault('__internal', {})
    # Con "aplicar a todos": se aplica si cambió la casilla, o si está marcada como traspaso y otros
    # movimientos de la misma persona todavía no lo están (por ejemplo, uno marcado antes solo).
    clave = clave_persona(t['description'])
    cambio = interno != t['internal']
    faltan = interno and any(clave_persona(x['description']) == clave and not x['internal'] for x in txs)
    if a_todos and (cambio or faltan):
        reglas.setdefault('__internalKey', {})[clave] = interno
        for x in txs:
            if clave_persona(x['description']) == clave:
                reglas['__internal'].pop(x['id'], None)
    elif cambio:
        reglas['__internal'][t['id']] = interno
    if not interno and scope != t['scope']:
        if a_todos:
            reglas[clave_contraparte(t['description'])] = scope
        else:
            reglas['__tx'][t['id']] = scope
    a.correcciones = reglas
    a.save(update_fields=['correcciones'])
    categoria = (categoria or '').strip().lower()[:40]
    if not interno and categoria and categoria != (t.get('tag') or ''):
        texto = datos_comercio(t['description'])['key'][:60]
        Regla.objects.update_or_create(usuario=usuario, texto=texto, defaults={'categoria': categoria, 'ambito': scope})


def decidir_repetido(usuario, tx_id, decision):
    """'juntar' (cuenta una vez), 'mantener' (son distintos) o '' (deshacer)."""
    from finanzas.models import Ajustes

    a, _ = Ajustes.objects.get_or_create(usuario=usuario)
    reglas = dict(a.correcciones or {})
    dup = dict(reglas.get('__dup') or {})
    if decision in ('juntar', 'mantener'):
        dup[tx_id] = decision
    else:
        dup.pop(tx_id, None)
    reglas['__dup'] = dup
    a.correcciones = reglas
    a.save(update_fields=['correcciones'])
