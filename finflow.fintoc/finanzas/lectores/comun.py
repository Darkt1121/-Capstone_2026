"""Piezas que usan todos los lectores: errores, montos y fechas."""

import re
from datetime import date

from finanzas.servicios.util import redondear_js

A = re.A


class ErrorCartola(Exception):
    """El archivo no se pudo leer. El mensaje se le muestra al usuario."""

    def __init__(self, mensaje, code=None):
        super().__init__(mensaje)
        self.code = code


class PideClave(ErrorCartola):
    """El PDF tiene clave: hay que pedirla, o volver a pedirla si la que se dio no lo abre."""

    def __init__(self, clave_dada):
        super().__init__('Esa clave no abre el archivo. Inténtalo de nuevo.' if clave_dada else '')
        self.clave_dada = bool(clave_dada)


_NUMERO = re.compile(r'[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?', A)


def _numero(s):
    """Como Number() de JavaScript para lo que puede venir en una cartola; None si no es un número."""
    if _NUMERO.fullmatch(s):
        return float(s)
    if re.fullmatch(r'0[xX][0-9a-fA-F]+', s):
        return float(int(s, 16))
    return None


def leer_monto(text):
    s = re.sub(r'\s', '', str(text or '').replace('$', ''))
    if not s:
        return 0
    if re.fullmatch(r'-?\d{1,3}(\.\d{3})+(,\d+)?', s, A):
        s = s.replace('.', '').replace(',', '.', 1)
    elif re.fullmatch(r'-?\d+,\d{1,2}', s, A):
        s = s.replace(',', '.', 1)
    n = _numero(s)
    if n is None:
        raise ErrorCartola(f'Monto no reconocido: "{text}"')
    return redondear_js(n)


def _fecha(anio, mes, dia, text):
    try:
        return date(int(anio), int(mes), int(dia)).isoformat()
    except ValueError:
        raise ErrorCartola(f'Fecha no reconocida: "{text}"')


def leer_fecha(text):
    s = str(text or '').strip()
    m = re.fullmatch(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', s, A)
    if m:
        return _fecha(m.group(3), m.group(2), m.group(1), text)
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', s, A)
    if m:
        return _fecha(m.group(1), m.group(2), m.group(3), text)
    raise ErrorCartola(f'Fecha no reconocida: "{text}"')
