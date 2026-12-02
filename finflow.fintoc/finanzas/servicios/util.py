"""Utilidades: fechas, montos, nombres de meses y un generador de números al azar con semilla."""

import calendar
import math
import re
import unicodedata
from datetime import date, timedelta

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre',
         'noviembre', 'diciembre']


def redondear_js(x):
    """Redondea como Math.round de JavaScript (los .5 van hacia arriba). round() de Python no sirve:
    redondea 2.5 a 2."""
    return math.floor(x + 0.5)


def normalizar(s):
    """Texto sin tildes, en mayúsculas y sin espacios en los bordes ("Ñuñoa" -> "NUNOA")."""
    s = unicodedata.normalize('NFD', str(s or ''))
    return ''.join(c for c in s if not '̀' <= c <= 'ͯ').upper().strip()


def capitalizar(s):
    s = str(s)
    return s[:1].upper() + s[1:]


def sumar_dias(iso, n):
    return (date.fromisoformat(iso) + timedelta(days=n)).isoformat()


def dias_entre(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def ultimo_dia(anio, mes):
    return calendar.monthrange(anio, mes)[1]


def mulberry32(seed):
    """Números al azar con semilla, idénticos a los de la página (aritmética de 32 bits)."""
    estado = [seed & 0xFFFFFFFF]

    def imul(a, b):
        return (a * b) & 0xFFFFFFFF

    def siguiente():
        s = (estado[0] + 0x6D2B79F5) & 0xFFFFFFFF
        estado[0] = s
        t = imul(s ^ (s >> 15), 1 | s)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    return siguiente


def formato_pesos(n):
    """Monto en pesos chilenos sin signo: 1234567 -> "$1.234.567"."""
    return '$' + f'{redondear_js(abs(n)):,}'.replace(',', '.')


def formato_corto(n):
    """Monto abreviado para gráficos: "$350 mil" o "$1,2 M"."""
    if abs(n) >= 1e6:
        decimas = redondear_js(n / 1e5)
        texto = str(decimas // 10) if decimas % 10 == 0 else f'{decimas / 10:.1f}'.replace('.', ',')
        return f'${texto} M'
    return f'${redondear_js(n / 1000)} mil'


def nombre_mes(ym):
    return MESES[int(ym[5:7]) - 1]


def mes_anterior(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return f'{y - 1}-12' if m == 1 else f'{y}-{m - 1:02d}'


def tipo_titulo(s):
    s = re.sub(r'(^|\s)\S', lambda m: m.group(0).upper(), s.lower())
    return re.sub(r'\b(Spa|Ltda|Eirl)\b', lambda m: m.group(0).upper(), s, flags=re.A)


def fecha_corta(iso):
    d = date.fromisoformat(iso)
    return f'{d.day} {MESES[d.month - 1][:3]}'


def clave_mes(iso):
    return iso[:7]
