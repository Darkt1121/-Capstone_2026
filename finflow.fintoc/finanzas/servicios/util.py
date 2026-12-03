# Utilidades: fechas, montos, nombres de meses y un generador de números al azar con semilla.

import calendar
import math
import re
import unicodedata
from datetime import date, timedelta

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre',
         'noviembre', 'diciembre']


# Redondea como Math.round de JavaScript (los .5 van hacia arriba). round() de Python no sirve:
# redondea 2.5 a 2.
def js_round(x):
    return math.floor(x + 0.5)


# Texto sin tildes, en mayúsculas y sin espacios en los bordes ("Ñuñoa" -> "NUNOA").
def strip(s):
    s = unicodedata.normalize('NFD', str(s or ''))
    return ''.join(c for c in s if not '̀' <= c <= 'ͯ').upper().strip()


# Primera letra en mayúscula.
def cap(s):
    s = str(s)
    return s[:1].upper() + s[1:]


# Suma días a una fecha ISO.
def add_days(iso, n):
    return (date.fromisoformat(iso) + timedelta(days=n)).isoformat()


# Días entre dos fechas ISO.
def diff_days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


# Último día de un mes.
def ultimo_dia(anio, mes):
    return calendar.monthrange(anio, mes)[1]


# Números al azar con semilla, idénticos a los de la página (aritmética de 32 bits).
def mulberry32(seed):
    estado = [seed & 0xFFFFFFFF]

    # Multiplicación de 32 bits como en JavaScript.
    def imul(a, b):
        return (a * b) & 0xFFFFFFFF

    # Siguiente número al azar entre 0 y 1.
    def siguiente():
        s = (estado[0] + 0x6D2B79F5) & 0xFFFFFFFF
        estado[0] = s
        t = imul(s ^ (s >> 15), 1 | s)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & 0xFFFFFFFF) ^ t
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    return siguiente


# Monto en pesos chilenos sin signo: 1234567 -> "$1.234.567".
def fmt(n):
    return '$' + f'{js_round(abs(n)):,}'.replace(',', '.')


# Monto abreviado para gráficos: "$350 mil" o "$1,2 M".
def kfmt(n):
    if abs(n) >= 1e6:
        decimas = js_round(n / 1e5)
        texto = str(decimas // 10) if decimas % 10 == 0 else f'{decimas / 10:.1f}'.replace('.', ',')
        return f'${texto} M'
    return f'${js_round(n / 1000)} mil'


# Nombre del mes de un año-mes.
def month_name(ym):
    return MESES[int(ym[5:7]) - 1]


# Mes anterior a un año-mes.
def prev_month(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return f'{y - 1}-12' if m == 1 else f'{y}-{m - 1:02d}'


# Nombre propio con mayúsculas iniciales.
def title_case(s):
    s = re.sub(r'(^|\s)\S', lambda m: m.group(0).upper(), s.lower())
    return re.sub(r'\b(Spa|Ltda|Eirl)\b', lambda m: m.group(0).upper(), s, flags=re.A)


# Fecha corta, por ejemplo "7 oct".
def short_date(iso):
    d = date.fromisoformat(iso)
    return f'{d.day} {MESES[d.month - 1][:3]}'


# Año-mes de una fecha ISO.
def month_key(iso):
    return iso[:7]
