"""Filtros de las plantillas: montos en pesos, fechas cortas, nombres de meses e íconos."""

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

from finanzas.iconos import ICONOS
from finanzas.servicios import util

register = template.Library()


@register.filter
def pesos(n):
    """1234567 -> "$1.234.567" (sin signo)."""
    return util.formato_pesos(n or 0)


@register.filter
def con_signo(n):
    """+$1.000, −$1.000 o $0."""
    n = n or 0
    return ('+' if n > 0 else '−' if n < 0 else '') + util.formato_pesos(n)


@register.filter
def sin_mas(n):
    """Como con_signo, pero sin el "+" (los negativos siguen con "−")."""
    return con_signo(n).lstrip('+')


@register.filter
def monto_corto(n):
    """Monto abreviado: "$350 mil" o "$1,2 M"."""
    return util.formato_corto(n or 0)


@register.filter
def fecha_corta(iso):
    return util.fecha_corta(iso) if iso else ''


@register.filter
def fecha_dmy(iso):
    return '/'.join(reversed(str(iso).split('-'))) if iso else ''


@register.filter
def mes(ym):
    return util.nombre_mes(ym) if ym else ''


@register.filter
def cap(s):
    return util.capitalizar(s or '')


@register.filter
def titulo(s):
    return util.tipo_titulo(s or '')


@register.filter
def menor_100(n):
    return min(100, n or 0)


@register.filter
def absoluto(n):
    return abs(n or 0)


@register.filter
def get(d, k):
    return d.get(k) if hasattr(d, 'get') else None


@register.simple_tag
def icono(nombre, clase=''):
    svg = ICONOS.get(nombre, '')
    if clase:
        svg = svg.replace('<svg ', f'<svg class="{escape(clase)}" ', 1)
    return mark_safe(svg)


@register.simple_tag(takes_context=True)
def con_parametros(context, **cambios):
    """La dirección actual con algunos parámetros GET cambiados (para filtros y botones que no usan JavaScript).
    Un valor None quita el parámetro."""
    params = context['request'].GET.copy()
    for k, v in cambios.items():
        if v is None or v == '':
            params.pop(k, None)
        else:
            params[k] = v
    texto = params.urlencode()
    return '?' + texto if texto else '?'
