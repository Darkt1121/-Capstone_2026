"""Lectores de cartolas: CSV, Excel (.xlsx) y PDF de BancoEstado y MACHBANK (con o sin clave).

El archivo se lee en memoria: no se guarda, y la clave del PDF solo se usa para abrirlo.
"""

from .comun import ErrorCartola, PideClave, leer_monto, leer_fecha
from .csv_excel import excel_a_texto, leer_tabla
from .pdf import leer_pdf_cartola, texto_de_pdf

__all__ = ['ErrorCartola', 'PideClave', 'leer_cartola', 'leer_monto', 'leer_fecha', 'leer_tabla', 'leer_pdf_cartola']


def leer_cartola(nombre, datos, clave=''):
    """Lee el archivo subido según su extensión. Devuelve {'rows', 'check'} y, en los PDF, 'bank'."""
    nombre = (nombre or '').lower()
    if nombre.endswith('.pdf'):
        return leer_pdf_cartola(texto_de_pdf(datos, clave))
    if nombre.endswith('.xlsx'):
        return leer_tabla(excel_a_texto(datos))
    if nombre.endswith('.xls'):
        raise ErrorCartola('Este Excel es del formato antiguo (.xls). Ábrelo y guárdalo como .xlsx, o sube el CSV.')
    return leer_tabla(datos.decode('utf-8', errors='replace'))
