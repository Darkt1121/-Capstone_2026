"""Lectores de cartolas: CSV, Excel (.xlsx) y PDF de BancoEstado y MACHBANK (con o sin clave).

El archivo se lee en memoria: no se guarda, y la clave del PDF solo se usa para abrirlo.
"""

from .comun import ErrorCartola, PideClave, parse_amount, parse_date
from .csv_excel import excel_a_texto, parse_statement
from .pdf import parse_pdf_statement, texto_de_pdf

__all__ = ['ErrorCartola', 'PideClave', 'leer_cartola', 'parse_amount', 'parse_date', 'parse_statement', 'parse_pdf_statement']


def leer_cartola(nombre, datos, clave=''):
    """Lee el archivo subido según su extensión. Devuelve {'rows', 'check'} y, en los PDF, 'bank'."""
    nombre = (nombre or '').lower()
    if nombre.endswith('.pdf'):
        return parse_pdf_statement(texto_de_pdf(datos, clave))
    if nombre.endswith('.xlsx'):
        return parse_statement(excel_a_texto(datos))
    if nombre.endswith('.xls'):
        raise ErrorCartola('Este Excel es del formato antiguo (.xls). Ábrelo y guárdalo como .xlsx, o sube el CSV.')
    return parse_statement(datos.decode('utf-8', errors='replace'))
