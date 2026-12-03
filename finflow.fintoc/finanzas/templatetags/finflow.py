# Filtros de las plantillas: montos en pesos, fechas cortas, nombres de meses e íconos.

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

from finanzas.iconos import ICONOS
from finanzas.servicios import util

register = template.Library()


# 1234567 -> "$1.234.567" (sin signo).
@register.filter
def pesos(n):
    return util.fmt(n or 0)


# +$1.000, −$1.000 o $0.
@register.filter
def con_signo(n):
    n = n or 0
    return ('+' if n > 0 else '−' if n < 0 else '') + util.fmt(n)


# Como con_signo, pero sin el "+" (los negativos siguen con "−").
@register.filter
def sin_mas(n):
    return con_signo(n).lstrip('+')


# Monto abreviado: "$350 mil" o "$1,2 M".
@register.filter
def kfmt(n):
    return util.kfmt(n or 0)


# Filtro: fecha corta.
@register.filter
def fecha_corta(iso):
    return util.short_date(iso) if iso else ''


# Filtro: fecha en formato día/mes/año.
@register.filter
def fecha_dmy(iso):
    return '/'.join(reversed(str(iso).split('-'))) if iso else ''


# Filtro: nombre del mes.
@register.filter
def mes(ym):
    return util.month_name(ym) if ym else ''


# Filtro: primera letra en mayúscula.
@register.filter
def cap(s):
    return util.cap(s or '')


# Filtro: nombre propio con mayúsculas.
@register.filter
def titulo(s):
    return util.title_case(s or '')


# Filtro: limita un porcentaje a 100.
@register.filter
def menor_100(n):
    return min(100, n or 0)


# Filtro: valor absoluto.
@register.filter
def absoluto(n):
    return abs(n or 0)


# Filtro: lee una clave de un diccionario.
@register.filter
def get(d, k):
    return d.get(k) if hasattr(d, 'get') else None


# Etiqueta: dibuja un ícono SVG.
@register.simple_tag
def icono(nombre, clase=''):
    svg = ICONOS.get(nombre, '')
    if clase:
        svg = svg.replace('<svg ', f'<svg class="{escape(clase)}" ', 1)
    return mark_safe(svg)


# La dirección actual con algunos parámetros GET cambiados (para filtros y botones que no usan JavaScript).
# Un valor None quita el parámetro.
@register.simple_tag(takes_context=True)
def con_parametros(context, **cambios):
    params = context['request'].GET.copy()
    for k, v in cambios.items():
        if v is None or v == '':
            params.pop(k, None)
        else:
            params[k] = v
    texto = params.urlencode()
    return '?' + texto if texto else '?'
