# Cartolas en PDF de BancoEstado y MACHBANK (pueden venir con clave).
#
# El texto del PDF no dice si un monto entra o sale, porque se pierde la columna: se deduce con el saldo
# (si sube es un ingreso y si baja es un gasto).

import io
import re

from .comun import ErrorCartola, PideClave, leer_monto

A, I = re.A, re.I
MESES = ['ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC']


# ¿El PDF no abrió por la clave? pdfplumber envuelve el error de pdfminer, así que se revisa la cadena.
def _es_clave(error):
    while error is not None:
        if type(error).__name__ in ('PDFPasswordIncorrect', 'PDFEncryptionError'):
            return True
        error = error.__cause__ or error.__context__ or (error.args[0] if error.args and isinstance(error.args[0], Exception) else None)
    return False


# Texto del PDF, página por página (separadas por \f). Las líneas se arman de arriba hacia abajo y,
# dentro de cada línea, de izquierda a derecha. La clave solo se usa para abrir el archivo.
def texto_de_pdf(datos, clave=''):
    import pdfplumber

    try:
        pdf = pdfplumber.open(io.BytesIO(datos), password=clave or '')
        paginas = []
        with pdf:
            for pagina in pdf.pages:
                palabras = [p for p in pagina.extract_words(keep_blank_chars=True) if p['text'].strip()]
                palabras.sort(key=lambda p: p['top'])
                lineas = []
                for p in palabras:
                    if lineas and abs(lineas[-1]['y'] - p['top']) <= 3:
                        lineas[-1]['items'].append(p)
                    else:
                        lineas.append({'y': p['top'], 'items': [p]})
                paginas.append('\n'.join(' '.join(p['text'] for p in sorted(l['items'], key=lambda p: p['x0'])) for l in lineas))
        return '\f'.join(paginas)
    except Exception as e:
        if _es_clave(e):
            raise PideClave(clave)
        raise ErrorCartola('No pudimos leer el PDF.')


# Saca los movimientos del texto de una cartola PDF (BancoEstado o MACH).
def leer_pdf_cartola(text):
    paginas = [re.sub(r'\s+', ' ', p) for p in str(text).split('\f')]
    todo = ' '.join(paginas)

    # El primer dato que calce con la expresión, o None.
    def dato(rx, n=1, flags=I | A):
        m = re.search(rx, todo, flags)
        return m.group(n) if m else None

    crudos = []   # cada movimiento: su fecha y el resto del texto (descripción y montos)
    cantidad = None
    if re.search('MACHBANK', todo, I):
        # MACHBANK: "04/09/2026 Transferencia a Johan CLP $30.000 $5.048". El encabezado se repite en cada página.
        bank, sobra, sobra_flags = 'MACH', r'(\s[\d.,]+)?\s[A-Z]{3}\s*(?=\$)', A
        # Los cuatro números que van justo antes de la tabla: saldo inicial, ingresos, egresos y saldo final.
        totales = r'Saldo inicial del.*?\s(-?[\d.]+)\s+[\d.]+\s+[\d.]+\s+(-?[\d.]+)\s+Fecha'
        anterior, final = dato(totales, 1), dato(totales, 2)
        for pagina in paginas:
            partes = re.split(r'Egreso\s+Ingreso\s+Saldo', pagina, flags=I)
            p = re.split(r'Informaci[oó]n general', partes[1] if len(partes) > 1 else '', flags=I)[0]
            p = re.split(r'(\d{2})/(\d{2})/(\d{4})\s', p, flags=A)
            for i in range(1, len(p), 4):
                crudos.append({'date': f'{p[i + 2]}-{p[i + 1]}-{p[i]}', 'resto': p[i + 3]})
    else:
        # BancoEstado: "06/Jul 8047148 TEF DE ... $5.000 $280.000". La fecha viene sin año; sale de "Fecha Inicio".
        bank, sobra, sobra_flags = 'BancoEstado CuentaRUT', r'Fecha N°.*$', I
        inicio = dato(r'Fecha Inicio\s*(\d{2}/\d{2}/\d{4})')
        anterior = dato(r'Saldo Anterior\s*\$?\s*(-?[\d.]+)')
        final = dato(r'Saldo Final\s*\$?\s*(-?[\d.]+)')
        cantidad = dato(r'N° de Movimientos\s*(\d+)')
        anio = int(inicio[6:]) if inicio else 0
        mes_anterior = int(inicio[3:5]) if inicio else 0
        for pagina in paginas if inicio else []:
            p = re.split(r'Subtotales', pagina, flags=I)[0]
            p = re.split(r'(\d{2})/\s*(Ene|Feb|Mar|Abr|May|Jun|Jul|Ago|Sep|Oct|Nov|Dic)\s+(\d{4,12})\s', p, flags=I | A)
            for i in range(1, len(p), 4):
                mes = MESES.index(p[i + 1].upper()) + 1
                if mes < mes_anterior:
                    anio += 1   # la cartola pasó de diciembre a enero
                mes_anterior = mes
                crudos.append({'date': f'{anio}-{mes:02d}-{p[i]}', 'resto': p[i + 3]})
    if not crudos or anterior is None:
        raise ErrorCartola('No reconocemos este PDF. Por ahora leemos las cartolas en PDF de BancoEstado y MACHBANK; '
                           'de otros bancos, sube el Excel o CSV.', 'unknown_format')
    opening = leer_monto(anterior)
    saldo, cuadra, rows = opening, True, []
    for i, c in enumerate(crudos):
        montos = re.findall(r'\$\s*-?[\d.]+', c['resto'], A)
        if len(montos) < 2:
            raise ErrorCartola('No pudimos leer el movimiento del ' + '/'.join(reversed(c['date'].split('-'))) + ' en el PDF.')
        monto, nuevo = leer_monto(montos[0]), leer_monto(montos[-1])
        if abs(nuevo - saldo) != monto:
            cuadra = False
        amount = -monto if nuevo < saldo else monto
        saldo = nuevo
        desc = re.sub(sobra, ' ', c['resto'], count=1, flags=sobra_flags)
        desc = re.sub(r'\$\s*-?[\d.]+', ' ', desc, flags=A)
        rows.append({'date': c['date'], 'description': re.sub(r'\s+', ' ', desc).strip(), 'amount': amount, 'balance': nuevo, '_line': i})
    ok = cuadra and (final is None or leer_monto(final) == saldo) and (cantidad is None or int(cantidad) == len(rows))
    return {'rows': rows, 'check': {'opening': opening, 'closing': saldo, 'ok': ok}, 'bank': bank}
