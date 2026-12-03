# Resultados de referencia: lo que calculaba la página original (public/js) con los mismos datos.
#
# datos/oraculo.json se generó corriendo el JavaScript original en Node con dos escenarios (los datos de
# ejemplo y una variante con correcciones, reglas, repetidos, presupuestos, metas, modo personal, retención
# SII y un mínimo alto), ~40 preguntas al asistente y casos de los lectores de cartolas. Las pruebas exigen
# que Python dé exactamente lo mismo.

import json
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from finanzas.servicios.situacion import armar


# Carga los resultados esperados de la página.
@lru_cache(maxsize=None)
def oraculo():
    return json.loads((Path(__file__).parent / 'datos' / 'oraculo.json').read_text(encoding='utf-8'))


# Deja Python y JavaScript comparables: sin valores vacíos (null/None/undefined), los conjuntos
# como listas ordenadas y 5.0 como 5.
def normal(x):
    if isinstance(x, dict):
        return {k: normal(v) for k, v in x.items() if v is not None}
    if isinstance(x, (list, tuple)):
        return [normal(v) for v in x]
    if isinstance(x, set):
        return sorted(x)
    if isinstance(x, float) and x.is_integer():
        return int(x)
    return x


# Estado de entrada de un escenario.
def estado_de(entrada):
    return {'accounts': entrada['accounts'], 'holder': entrada['holder'], 'rules': entrada['rules'],
            'minimum': entrada['minimum'], 'modo': entrada['modo'], 'reglas': entrada['reglas'],
            'presupuestos': entrada['presupuestos'], 'metas': entrada['metas']}


# La situación de Python para un escenario del oráculo (sin base de datos).
def situacion_de(esc):
    entrada = esc['entrada']
    usuario = SimpleNamespace(email='ana@example.com', correo_confirmado=entrada['confirmado'])
    return armar(estado_de(entrada), usuario, sii_retenido=entrada['siiRetenido'], hoy_real=entrada['hoy'])
