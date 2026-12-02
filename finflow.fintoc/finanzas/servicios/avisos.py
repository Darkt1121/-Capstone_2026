"""Notificaciones: los avisos de ahora y el historial del usuario.

calcular() arma los avisos que corresponden con los datos de hoy; cada uno tiene una "clave" para no
repetirlo. guardar_nuevos() los compara con el historial y guarda solo los que el usuario no ha visto
ni borrado.
"""

from .plan import budget_status, next_charges
from .util import diff_days, fmt, month_key, month_name, short_date, title_case

# Qué ofrece cada aviso según su tipo (la parte de la clave antes de ":"): acción, pestaña y texto del botón.
ACCIONES = {
    'correo': ('reenviar-correo', '', 'Reenviar correo'),
    'antiguedad': ('add-account', '', 'Subir cartola'),
    'proyeccion': ('tab', 'proyeccion', 'Ver proyección'),
    'presupuesto': ('tab', 'plan', 'Ver presupuestos'),
    'precio': ('tab', 'proyeccion', 'Ver pagos fijos'),
    'cobro': ('tab', 'proyeccion', 'Ver pagos fijos'),
    'repetidos': ('ver-revisar', '', 'Revisar'),
}
MAXIMO = 300   # se guardan las 300 más recientes


def calcular(d, usuario, ejemplo, presupuestos, hoy_real):
    """Avisos de ahora. "d" son los datos de situacion.derivar(); "usuario" puede ser None;
    "ejemplo" indica que se están mirando los datos de ejemplo; "hoy_real" es la fecha de hoy ('AAAA-MM-DD')."""
    if not d:
        return []
    out = []
    if usuario and not ejemplo and usuario.correo_confirmado is False:
        out.append({'clave': 'correo:' + usuario.email, 'nivel': 'warning', 'titulo': 'Confirma tu correo',
                    'texto': f'Te enviamos un link a {usuario.email}. Ábrelo para confirmar tu cuenta (revisa también spam).'})
    if not ejemplo and diff_days(d['today'], hoy_real) > 7:
        out.append({'clave': 'antiguedad:' + d['today'], 'nivel': 'info', 'titulo': f"Tus cartolas llegan hasta el {short_date(d['today'])}",
                    'texto': 'El saldo y lo que puedes gastar son de esa fecha, no de hoy. Sube una cartola más nueva.'})
    p = d['proj']
    a = p['alert']
    if a:
        texto = (f"Tu saldo podría llegar a {fmt(a['amount'])} (tu mínimo es {fmt(p['minimum'])})." if a['amount'] < p['minimum']
                 else f"En {a['belowOf20']} de 20 escenarios tu saldo baja de tu mínimo ({fmt(p['minimum'])}).")
        out.append({'clave': 'proyeccion:' + a['start'], 'nivel': 'warning',
                    'titulo': f"Semana del {short_date(a['start'])}: podrías bajar de tu mínimo", 'texto': texto})
    ym = month_key(d['today'])
    for b in budget_status(presupuestos, d['txs'], ym):
        llevas = f"Llevas {fmt(b['spent'])} de {fmt(b['monto'])} en {month_name(ym)}."
        if b['level'] == 'pasado':
            out.append({'clave': f"presupuesto:{b['categoria']}:{ym}:pasado", 'nivel': 'danger',
                        'titulo': f"Te pasaste del presupuesto de {b['categoria']}", 'texto': llevas})
        elif b['level'] == 'cerca':
            out.append({'clave': f"presupuesto:{b['categoria']}:{ym}:cerca", 'nivel': 'warning',
                        'titulo': f"Vas en el 80 % del presupuesto de {b['categoria']}", 'texto': llevas})
    for r in p['recurring']:
        if r['change'] and r['sign'] < 0:
            c = r['change']
            out.append({'clave': f"precio:{r['name']}:{c['last']}", 'nivel': 'info',
                        'titulo': f"{title_case(r['name'])} {'subió' if c['pct'] > 0 else 'bajó'} {abs(c['pct'])} %",
                        'texto': f"Antes pagabas {fmt(c['prev'])} y el último cobro fue {fmt(c['last'])}."})
    desde = d['today'] if ejemplo or d['today'] > hoy_real else hoy_real
    for c in next_charges(p['recurring'], desde, 3):
        out.append({'clave': f"cobro:{c['name']}:{c['date']}", 'nivel': 'info',
                    'titulo': f"{title_case(c['name'])} se cobra el {short_date(c['date'])}",
                    'texto': f"Son {fmt(c['amount'])}. Revisa que tengas saldo en esa cuenta."})
    dups = [t for t in d['txs'] if t.get('dupOf')]
    if dups:
        out.append({'clave': f"repetidos:{len(dups)}:{dups[0]['id']}", 'nivel': 'warning',
                    'titulo': 'Hay un posible movimiento repetido' if len(dups) == 1 else f'Hay {len(dups)} posibles movimientos repetidos',
                    'texto': 'Mismo monto, en otra cuenta y en la misma fecha. Revisa si cuentan una vez.'})
    return out


def accion(clave):
    """Acción del botón de un aviso (por su tipo). Si el tipo no se conoce, lleva al inicio."""
    return ACCIONES.get(clave.split(':')[0], ('tab', 'inicio', 'Ver'))


def guardar_nuevos(usuario, avisos):
    """Guarda los avisos que el usuario no ha visto ni borrado (las borradas quedan marcadas y no vuelven)
    y deja solo las 300 más recientes. Devuelve las notificaciones creadas."""
    from finanzas.models import Notificacion

    conocidas = set(usuario.notificaciones.values_list('clave', flat=True))
    nuevas = [Notificacion(usuario=usuario, clave=a['clave'][:200], nivel=a['nivel'], titulo=a['titulo'][:200], texto=a['texto'][:500])
              for a in avisos if a['clave'] not in conocidas]
    if nuevas:
        Notificacion.objects.bulk_create(nuevas, ignore_conflicts=True)
        viejas = list(usuario.notificaciones.order_by('-creada', '-id').values_list('id', flat=True)[MAXIMO:])
        if viejas:
            Notificacion.objects.filter(id__in=viejas).delete()
    return nuevas
