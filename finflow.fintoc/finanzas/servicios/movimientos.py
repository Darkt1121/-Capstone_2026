# Arma la lista de movimientos de todas las cuentas y une cartolas sin repetir.

from .clasificacion import categoria_de, clasificar, datos_comercio, clave_persona
from .traspasos import marcar_repetidos, marcar_internos
from .util import normalizar


# Orden de los movimientos: por fecha y luego por línea de la cartola.
def _orden(t):
    return (t['date'], t['_line'])


# Junta las cuentas en una sola lista de movimientos clasificados.
def armar_movimientos(accounts, holder_name, user_rules, custom_rules):
    user_rules = user_rules or {}
    txs = []
    for acc in accounts:
        for r in acc['rows']:
            txs.append({'id': f"{acc['id']}:{r['date']}:{r['_line']}", 'account': acc['id'], 'accountName': acc['name'], **r})
    txs.sort(key=_orden)
    manual = user_rules.get('__internal') or {}
    por_persona = user_rules.get('__internalKey') or {}
    for t in txs:
        if t['id'] in manual:
            t['manualInternal'] = manual[t['id']]
        elif clave_persona(t['description']) in por_persona:
            t['manualInternal'] = por_persona[clave_persona(t['description'])]
    marcar_internos(txs, holder_name)
    marcar_repetidos(txs, user_rules.get('__dup') or {})
    una = user_rules.get('__tx') or {}
    for t in txs:
        t.update(clasificar(t, user_rules, custom_rules))
        t['comercio'] = datos_comercio(t['description'])['name']
        if una.get(t['id']):
            t.update(scope=una[t['id']], reason='corregido por ti', source='user', review=False)
        if t.get('dupOf'):
            t['review'] = True
        if t['internal']:
            t['review'] = False
        t['category'] = categoria_de(t['scope'], t['amount'])
    return txs


# Une filas nuevas a una cuenta, sin duplicados (misma fecha, glosa, monto y orden en el día).
def unir_filas(existing, incoming):
    # Clave para reconocer la misma fila en dos cartolas.
    def base(r):
        return f"{r['date']}|{normalizar(r['description'])}|{r['amount']}"

    cuenta, llaves = {}, set()
    for r in existing:
        b = base(r)
        cuenta[b] = cuenta.get(b, 0) + 1
        llaves.add(f'{b}|{cuenta[b]}')
    vistos, added = {}, []
    max_line = max([-1] + [r['_line'] for r in existing])
    for r in incoming:
        b = base(r)
        vistos[b] = vistos.get(b, 0) + 1
        if f'{b}|{vistos[b]}' not in llaves:
            max_line += 1
            added.append({**r, '_line': max_line})
    rows = sorted(existing + added, key=_orden)
    return {'rows': rows, 'added': len(added), 'duplicates': len(incoming) - len(added)}
