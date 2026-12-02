# Traspasos entre cuentas propias y posibles movimientos repetidos.

import re

from .util import dias_entre, normalizar

TRASPASO = re.compile(r'TRASP|TRANSF|TEF')
PROPIA = re.compile(r'\bMI CUENTA\b|CUENTA PROPIA|ENTRE MIS CUENTAS', re.A)


# Palabras del nombre del titular (de 3 letras o más).
def palabras_titular(name):
    return [t for t in re.split(r'\s+', normalizar(name)) if len(t) >= 3]


# ¿La glosa tiene esa palabra completa? (no basta con que sea parte de otra).
def palabra(g, w):
    return re.search('(^|[^A-Z])' + re.escape(w) + '([^A-Z]|$)', g) is not None


# Los movimientos agrupados por monto, en su mismo orden. Un traspaso o un repetido siempre tiene el mismo
# monto, así que basta buscar en su grupo: con miles de movimientos, comparar cada uno con todos tardaba minutos.
def _por_monto(lista):
    grupos = {}
    for t in lista:
        grupos.setdefault(t['amount'], []).append(t)
    return grupos


# ¿Las fechas están a 1 día o menos?
def _cerca(a, b):
    return abs(dias_entre(a['date'], b['date'])) <= 1


# Marca los traspasos entre cuentas propias. La glosa nombra al titular si tiene su nombre de pila y
# al menos otra palabra de su nombre: con solo los apellidos no basta (un familiar puede tenerlos).
def marcar_internos(txs, holder_name):
    holder = palabras_titular(holder_name)

    # True si la glosa nombra al titular (al menos 2 de sus palabras).
    def nombra_titular(g):
        return (len(holder) > 0 and palabra(g, holder[0])
                and sum(1 for h in holder if palabra(g, h)) >= min(2, len(holder)))

    # True si la glosa dice "cuenta propia" o alguna palabra del titular.
    def algo_del_titular(g):
        return PROPIA.search(g) is not None or any(palabra(g, h) for h in holder)

    for t in txs:
        if 'manualInternal' in t:
            t['internal'] = t['manualInternal']
            continue
        t['internal'] = False
        g = normalizar(t['description'])
        if TRASPASO.search(g) and PROPIA.search(g):
            t['internal'] = True
            t['internalReason'] = 'dice que es una cuenta tuya'
        elif TRASPASO.search(g) and nombra_titular(g):
            t['internal'] = True
            t['internalReason'] = 'el titular eres tú'
    # Entre cuentas: mismo monto (signo opuesto), cuentas distintas, ±1 día. Las dos glosas tienen que
    # mencionar algo tuyo; si una nombra solo a otra persona, es plata de esa persona, no un traspaso.
    abiertos = [t for t in txs if not t['internal'] and 'manualInternal' not in t
                and TRASPASO.search(normalizar(t['description'])) and algo_del_titular(normalizar(t['description']))]
    por_monto = _por_monto(abiertos)
    for a in abiertos:
        if a['internal'] or a['amount'] >= 0:
            continue
        b = next((x for x in por_monto.get(-a['amount'], []) if not x['internal'] and x is not a and x['account'] != a['account']
                  and _cerca(a, x)), None)
        if b:
            a['internal'] = b['internal'] = True
            a['internalReason'] = b['internalReason'] = 'el mismo monto llegó a tu otra cuenta'
    return txs


# Posibles duplicados: mismo monto y signo, ±1 día y en otra cuenta (por ejemplo, el mismo banco subido
# por cartola y conectado con Fintoc). Si el usuario elige "juntar", el segundo deja de contar.
def marcar_repetidos(txs, decisions):
    libres = [t for t in txs if not t['internal'] and abs(t['amount']) >= 1000]
    por_monto = _por_monto(libres)
    usados = set()
    for a in libres:
        if a['id'] in usados:
            continue
        b = next((x for x in por_monto[a['amount']] if x is not a and x['id'] not in usados and x['account'] != a['account']
                  and _cerca(a, x)), None)
        if not b:
            continue
        usados.add(a['id'])
        usados.add(b['id'])
        d = decisions.get(b['id'])
        if d == 'mantener':
            continue
        if d == 'juntar':
            b.update(internal=True, dup='juntado', dupName=a['accountName'], internalReason='repetido: ya está en ' + a['accountName'])
            continue
        b.update(dupOf=a['id'], dupName=a['accountName'], dupDate=a['date'])
    return txs
