# Cartolas en CSV y Excel (por columnas). El Excel se pasa a texto separado por ";" y se lee igual que un CSV.

import io
import re
from datetime import date, datetime

from finanzas.servicios.util import strip

from .comun import ErrorCartola, parse_amount, parse_date

COLS = {
    'date': re.compile(r'^(FECHA|FECHA OPERACION|FECHA MOVIMIENTO|DATE)$'),
    'desc': re.compile(r'^(DESCRIPCION|DETALLE|GLOSA|CONCEPTO|DESCRIPCION MOVIMIENTO|DETALLE DE TRANSACCION)$'),
    'debit': re.compile(r'^(CARGO|CARGOS|DEBITO|DEBITOS|MONTO CARGOS)$'),
    'credit': re.compile(r'^(ABONO|ABONOS|DEPOSITO|DEPOSITOS|CREDITO|CREDITOS|MONTO ABONOS)$'),
    'amount': re.compile(r'^(MONTO|IMPORTE|AMOUNT)$'),
    'balance': re.compile(r'^(SALDO|SALDO DISPONIBLE|BALANCE)$'),
}


# Separa una línea por el separador, respetando lo que va entre comillas.
def split_line(line, delim):
    out, cur, comillas = [], '', False
    for c in line:
        if c == '"':
            comillas = not comillas
            continue
        if c == delim and not comillas:
            out.append(cur)
            cur = ''
            continue
        cur += c
    out.append(cur)
    return [x.strip() for x in out]


# Celda en la posición i, o None si no existe.
def _col(celdas, i):
    return celdas[i] if 0 <= i < len(celdas) else None


# Lee una cartola CSV. Devuelve las filas en orden cronológico y si el saldo cuadra.
def parse_statement(text):
    lines = [l for l in re.split(r'\r?\n', re.sub('^﻿', '', str(text))) if l.strip()]
    if len(lines) < 2:
        raise ErrorCartola('El archivo no tiene movimientos.')
    delim = ';' if len(lines[0].split(';')) >= len(lines[0].split(',')) else ','
    header = [strip(h) for h in split_line(lines[0], delim)]
    idx = {k: next((i for i, h in enumerate(header) if rx.search(h)), -1) for k, rx in COLS.items()}
    if idx['date'] < 0 or idx['desc'] < 0 or (idx['amount'] < 0 and idx['debit'] < 0 and idx['credit'] < 0):
        raise ErrorCartola('No reconocemos las columnas de esta cartola. Necesitamos fecha, descripción y monto.', 'unknown_format')
    rows = []
    for i, line in enumerate(lines[1:]):
        c = split_line(line, delim)
        if idx['amount'] >= 0:
            amount = parse_amount(_col(c, idx['amount']))
        else:
            amount = parse_amount(_col(c, idx['credit'])) - abs(parse_amount(_col(c, idx['debit'])))
        saldo = _col(c, idx['balance'])
        rows.append({'date': parse_date(_col(c, idx['date'])),
                     'description': re.sub(r'\s+', ' ', _col(c, idx['desc']) or '').strip(),
                     'amount': amount,
                     'balance': parse_amount(saldo) if idx['balance'] >= 0 and saldo else None,
                     '_line': i})
    # Orden cronológico estable (algunos bancos exportan del más nuevo al más antiguo).
    if len(rows) > 1 and rows[0]['date'] > rows[-1]['date']:
        rows.reverse()
    check = None
    if rows[0]['balance'] is not None and rows[-1]['balance'] is not None:
        opening = rows[0]['balance'] - rows[0]['amount']
        computed = opening + sum(r['amount'] for r in rows)
        check = {'opening': opening, 'closing': rows[-1]['balance'], 'ok': computed == rows[-1]['balance']}
    return {'rows': rows, 'check': check, 'delimiter': delim}


# Pasa una celda de Excel a texto.
def _celda(v):
    if v is None:
        return ''
    if isinstance(v, (datetime, date)):
        return v.strftime('%d/%m/%Y')
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v)
    return '"' + s.replace('"', '""') + '"' if re.search(r'[;"\n]', s) else s


# Primera hoja del Excel (.xlsx) como texto separado por ";".
def excel_a_texto(datos):
    from openpyxl import load_workbook

    try:
        libro = load_workbook(io.BytesIO(datos), read_only=True, data_only=True)
        hoja = libro.worksheets[0]
        return '\n'.join(';'.join(_celda(v) for v in fila) for fila in hoja.iter_rows(values_only=True))
    except Exception:
        raise ErrorCartola('No pudimos leer el Excel.')
