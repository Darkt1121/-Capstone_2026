# Clasificación: reglas fijas, reglas del usuario, comercio y categorías.

import re

from .traspasos import TRANSFER
from .util import strip, title_case

A = re.A   # \b y \d como en JavaScript (solo letras y números sin tilde)

# (regex sobre la glosa, ámbito, motivo)
RULES = [
    (re.compile(r'ARRIENDO DEPTO|ARRIENDO CASA|DIVIDENDO', A), 'personal', 'arriendo de vivienda'),
    (re.compile(r'LIDER|JUMBO|SANTA ?ISABEL|UNIMARC|TOTTUS|ACUENTA', A), 'personal', 'supermercado'),
    (re.compile(r'ZARA|FALABELLA|RIPLEY|PARIS|SODIMAC|EASY|H&M|MERCADO ?LIBRE', A), 'personal', 'tiendas'),
    (re.compile(r'APPLE.COM|YOUTUBE|PRIME VIDEO', A), 'personal', 'suscripciones digitales'),
    (re.compile(r'FARMACIA|CRUZ VERDE|SALCOBRAND|AHUMADA', A), 'personal', 'farmacia'),
    (re.compile(r'NETFLIX|SPOTIFY|DISNEY|HBO|CINEMARK|CINEPLANET', A), 'personal', 'entretención'),
    (re.compile(r'PEDIDOSYA|RAPPI|UBER EATS|RESTAUR', A), 'personal', 'comida'),
    (re.compile(r'MOVISTAR|ENTEL|CLARO|WOM|ENEL|AGUAS|METROGAS|CGE', A), 'personal', 'servicios del hogar'),
    (re.compile(r'\bUBER\b|DIDI|CABIFY', A), 'personal', 'transporte'),
    (re.compile(r'ADOBE|CANVA|FIGMA|NOTION|HOSTING|DOMINIO', A), 'negocio', 'herramienta de trabajo'),
    (re.compile(r'COWORK', A), 'negocio', 'espacio de trabajo'),
    (re.compile(r'LINK DE PAGO|COBRO|BOLETA|HONORARIO', A), 'negocio', 'cobro a cliente'),
    (re.compile(r'\bSII\b|TESORERIA|IMPOSICION', A), 'negocio', 'impuestos'),
]
COMPANY = re.compile(r'\b(SPA|LTDA|LIMITADA|EIRL|S\.?A\.?)\b', A)


# Clave de contraparte para las reglas personales: glosa sin números ni prefijos.
def counterparty_key(description):
    s = re.sub(r'^(PAGO EN|PAGO|COMPRA|PAC|TRANSF(ERENCIA)?( RECIBIDA| ENVIADA)? (DE|A)|COBRO)\s+', '',
               strip(description), count=1)
    s = re.sub(r'\d+', '', s, flags=A)
    return re.sub(r'\s+', ' ', s).strip()


# Comercio: saca el nombre desde la glosa ("PAGO JUMBO LAS CONDES 123" -> "Jumbo").
# "key" es el pedazo de la glosa que lo identifica; sirve para crear una regla.
COMERCIOS = [(re.compile(r, A), nombre) for r, nombre in [
    (r'PAGO DE TARJETA DE CREDITO|PAGO TARJETA', 'Pago de tarjeta de crédito'), (r'SANTA ?ISABEL', 'Santa Isabel'),
    (r'\bJUMBO\b', 'Jumbo'), (r'\bLIDER\b', 'Líder'), (r'UNIMARC', 'Unimarc'), (r'TOTTUS', 'Tottus'),
    (r'ACUENTA', 'aCuenta'), (r'UBER ?EATS', 'Uber Eats'), (r'\bUBER\b', 'Uber'), (r'\bDIDI\b', 'DiDi'),
    (r'CABIFY', 'Cabify'), (r'NETFLIX', 'Netflix'), (r'SPOTIFY', 'Spotify'), (r'DISNEY', 'Disney+'),
    (r'APPLE\.COM|\bAPPLE\b', 'Apple'), (r'ADOBE', 'Adobe'), (r'ZARA', 'Zara'), (r'SODIMAC', 'Sodimac'),
    (r'FALABELLA', 'Falabella'), (r'RIPLEY', 'Ripley'), (r'MERCADO ?LIBRE', 'Mercado Libre'),
    (r'PEDIDOS ?YA', 'PedidosYa'), (r'RAPPI', 'Rappi'), (r'MC ?DONALD', "McDonald's"), (r'STARBUCKS', 'Starbucks'),
    (r'COPEC', 'Copec'), (r'CRUZ VERDE', 'Cruz Verde'), (r'SALCOBRAND', 'Salcobrand'), (r'AHUMADA', 'Farmacias Ahumada'),
    (r'\bENEL\b', 'Enel'), (r'AGUAS ANDINAS', 'Aguas Andinas'), (r'METROGAS', 'Metrogas'), (r'\bCLARO\b', 'Claro'),
    (r'ENTEL', 'Entel'), (r'MOVISTAR', 'Movistar'), (r'\bWOM\b', 'WOM'), (r'CINEMARK', 'Cinemark'),
    (r'CINEPLANET', 'Cineplanet'),
]]


# Nombre del comercio según la descripción.
def merchant(description):
    g = strip(description)
    for rx, nombre in COMERCIOS:
        m = rx.search(g)
        if m:
            return {'name': nombre, 'key': m.group(0)}
    s = re.sub(r'^(TEF|TRANSF(ERENCIA)?( RECIBIDA| ENVIADA)?|PAGO (ENVIADO|RECIBIDO))\s*(-\s*)?((A|DE|DESDE)\s+)?', '', g, count=1)
    s = re.sub(r'^(COMPRA CON TARJETA (VIRTUAL|FISICA)|COMPRA( EN)?|PAGO( EN| DE)?|PAC|COBRO|CARGO)\s*(-\s*)?', '', s, count=1)
    s = re.sub(r'^(PAYU|MERPAGO|MP|DLO|SUMUP|TUU|GETNET)\s*\*\s*', '', s, count=1)
    s = s.split(' - ')[0]
    s = re.sub(r'\s(PLAZA|MALL|LAS CONDES|PROVIDENCIA|SANTIAGO|STGO|NUNOA|MAIPU|VITACURA|LA FLORIDA|PUENTE ALTO)\b.*$',
               '', s, count=1, flags=A)
    s = re.sub(r'[*#]', ' ', s)
    s = re.sub(r'(\s\d+)+$', '', s, count=1, flags=A)
    s = re.sub(r'\s+', ' ', s).strip()
    if not s:
        s = g
    words = ' '.join(s.split(' ')[:4])
    return {'name': title_case(words), 'key': words if words in g else counterparty_key(description)}


# Clave de la contraparte para las marcas que el usuario aplica "a todos": 3 primeras palabras del nombre.
def person_key(description):
    return ' '.join(strip(merchant(description)['name']).split(' ')[:3])


# Clasifica un movimiento en ámbito y categoría.
def classify(tx, user_rules, custom_rules):
    desc = tx['description']
    key = counterparty_key(desc)
    g = strip(desc)
    propia = next((r for r in custom_rules or [] if r.get('texto') and strip(r['texto']) in g), None)
    if user_rules and isinstance(user_rules.get(key), str):
        r = next((x for x in RULES if x[0].search(g)), None)
        return {'scope': user_rules[key], 'tag': propia['categoria'] if propia else (r[2] if r else None),
                'reason': 'tu corrección anterior', 'source': 'user', 'review': False}
    if propia:
        return {'scope': propia['ambito'], 'tag': propia['categoria'], 'reason': f'tu regla: dice "{propia["texto"]}"',
                'source': 'regla', 'review': False}
    for rx, scope, why in RULES:
        m = rx.search(g)
        if m:
            return {'scope': scope, 'tag': why, 'reason': f'por la glosa: {m.group(0).strip()} ({why})', 'source': 'rule',
                    'review': False}
    amount = tx['amount']
    if amount > 0 and COMPANY.search(g):
        return {'scope': 'negocio', 'tag': None, 'reason': 'te pagó una empresa', 'source': 'rule', 'review': False}
    if amount < 0 and re.search(r'PAGO (DE )?TARJETA', g):
        return {'scope': 'personal', 'tag': 'pago de tarjeta de crédito', 'reason': 'pago de tu tarjeta de crédito',
                'source': 'rule', 'review': False}
    if amount < 0 and (TRANSFER.search(g) or 'PAGO ENVIADO' in g) and not COMPANY.search(g):
        return {'scope': 'personal', 'tag': 'transferencias a personas', 'reason': 'transferencia a una persona',
                'source': 'rule', 'review': True}
    if amount > 0 and 'TRANSF' in g:
        return {'scope': 'personal', 'tag': None, 'reason': 'transferencia de una persona', 'source': 'rule', 'review': True}
    return {'scope': 'personal', 'tag': None, 'reason': 'sin coincidencias: revísalo', 'source': 'rule', 'review': True}


# Categoría según ámbito y signo del monto.
def category(scope, amount):
    if scope == 'negocio':
        return 'ingreso_negocio' if amount >= 0 else 'gasto_operacional'
    return 'ingreso_personal' if amount >= 0 else 'gasto_personal'


CATEGORIAS = list(dict.fromkeys([r[2] for r in RULES] + ['transferencias a personas', 'pago de tarjeta de crédito']))
