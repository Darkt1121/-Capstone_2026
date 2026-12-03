# Lectores de cartolas: dan lo mismo que la página original con CSV y texto de PDF, y además leen
# Excel (.xlsx) y PDF de verdad en el servidor.

import io
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase

from finanzas.lectores import ErrorCartola, PideClave, leer_cartola, parse_amount, parse_date, parse_pdf_statement, parse_statement
from finanzas.lectores.pdf import texto_de_pdf

from .oraculo import normal, oraculo

FIXTURES = Path(__file__).resolve().parent.parent / 'fixtures'


# Los lectores dan lo mismo que la página.
class IgualQueLaPaginaTest(SimpleTestCase):
    # Compara cada caso con su resultado esperado.
    def revisar(self, funcion, casos):
        for nombre, caso in casos:
            with self.subTest(caso=nombre):
                if 'ok' in caso:
                    self.assertEqual(normal(funcion(caso['entrada'])), normal(caso['ok']))
                else:
                    with self.assertRaises(ErrorCartola) as e:
                        funcion(caso['entrada'])
                    self.assertEqual(str(e.exception), caso['error'])
                    self.assertEqual(e.exception.code, caso['code'])

    # Prueba la lectura de montos.
    def test_montos(self):
        self.revisar(parse_amount, [(c['entrada'], c) for c in oraculo()['lectores']['montos']])

    # Prueba la lectura de fechas.
    def test_fechas(self):
        self.revisar(parse_date, [(c['entrada'], c) for c in oraculo()['lectores']['fechas']])

    # Prueba la lectura de cartolas CSV.
    def test_csv(self):
        lect = oraculo()['lectores']
        self.revisar(parse_statement, list(lect['csv'].items()) + list(lect['csv_malos'].items()))

    # Prueba la lectura de texto de PDF.
    def test_texto_de_pdf(self):
        self.revisar(parse_pdf_statement, list(oraculo()['lectores']['pdf'].items()))


# Un PDF mínimo con una línea de texto por elemento (de arriba hacia abajo); las páginas van separadas por None.
def pdf_simple(lineas):
    paginas, actual = [], []
    for l in lineas + [None]:
        if l is None:
            paginas.append(actual)
            actual = []
        else:
            actual.append(l)
    objetos = ['<</Type/Catalog/Pages 2 0 R>>', None, '<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>']
    hijos = []
    for pagina in paginas:
        texto = ''.join(f'BT /F1 10 Tf 40 {760 - 14 * i} Td ({l}) Tj ET\n' for i, l in enumerate(pagina))
        objetos.append(f'<</Length {len(texto)}>>stream\n{texto}endstream')
        objetos.append(f'<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Resources<</Font<</F1 3 0 R>>>>/Contents {len(objetos)} 0 R>>')
        hijos.append(f'{len(objetos)} 0 R')
    objetos[1] = f'<</Type/Pages/Kids[{" ".join(hijos)}]/Count {len(hijos)}>>'
    salida, posiciones = io.BytesIO(), []
    salida.write(b'%PDF-1.4\n')
    for i, o in enumerate(objetos, 1):
        posiciones.append(salida.tell())
        salida.write(f'{i} 0 obj\n{o}\nendobj\n'.encode('latin-1'))
    xref = salida.tell()
    salida.write(f'xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n'.encode())
    for p in posiciones:
        salida.write(f'{p:010d} 00000 n \n'.encode())
    salida.write(f'trailer\n<</Size {len(objetos) + 1}/Root 1 0 R>>\nstartxref\n{xref}\n%%EOF'.encode())
    return salida.getvalue()


# Pruebas con archivos reales.
class ArchivosTest(SimpleTestCase):
    # Lee el CSV de ejemplo.
    def test_csv_de_ejemplo(self):
        r = leer_cartola('cartola.csv', (FIXTURES / 'ejemplo-cuentarut.csv').read_bytes())
        self.assertEqual(normal(r), normal(oraculo()['lectores']['csv']['rut']['ok']))
        self.assertTrue(r['check']['ok'])

    # Lee una cartola en Excel.
    def test_excel(self):
        from datetime import datetime

        from openpyxl import Workbook

        libro = Workbook()
        hoja = libro.active
        hoja.append(['Fecha', 'Descripción', 'Cargos', 'Abonos', 'Saldo'])
        hoja.append([datetime(2026, 9, 1), 'PAGO JUMBO; LAS CONDES', 10000, None, 90000])
        hoja.append(['02/09/2026', 'TRANSF DE CLIENTE SPA', None, 50000.0, 140000])
        datos = io.BytesIO()
        libro.save(datos)
        r = leer_cartola('Cartola.XLSX', datos.getvalue())
        self.assertEqual([(f['date'], f['description'], f['amount'], f['balance']) for f in r['rows']],
                         [('2026-09-01', 'PAGO JUMBO; LAS CONDES', -10000, 90000), ('2026-09-02', 'TRANSF DE CLIENTE SPA', 50000, 140000)])
        self.assertTrue(r['check']['ok'])

    # Excel dañado o en formato antiguo.
    def test_excel_danado_y_formato_antiguo(self):
        with self.assertRaisesMessage(ErrorCartola, 'No pudimos leer el Excel.'):
            leer_cartola('a.xlsx', b'no es un excel')
        with self.assertRaisesMessage(ErrorCartola, '.xls'):
            leer_cartola('a.xls', b'')

    # Lee un PDF de BancoEstado.
    def test_pdf_bancoestado(self):
        pdf = pdf_simple(['BancoEstado CuentaRUT', 'Fecha Inicio 01/11/2025', 'Saldo Anterior $ 100.000',
                          '05/Nov 8047148 TEF DE JUAN PEREZ $20.000 $120.000', '20/Dic 8047149 COMPRA LIDER $15.000 $105.000',
                          None, '03/Ene 8047150 PAGO NETFLIX $9.490 $95.510', 'Subtotales', 'Saldo Final $ 95.510'])
        self.assertIn('\f', texto_de_pdf(pdf))
        r = leer_cartola('cartola.pdf', pdf)
        self.assertEqual(r['bank'], 'BancoEstado CuentaRUT')
        self.assertEqual([(f['date'], f['description'], f['amount']) for f in r['rows']],
                         [('2025-11-05', 'TEF DE JUAN PEREZ', 20000), ('2025-12-20', 'COMPRA LIDER', -15000),
                          ('2026-01-03', 'PAGO NETFLIX', -9490)])
        self.assertTrue(r['check']['ok'])

    # Archivo que no es un PDF.
    def test_pdf_que_no_es_pdf(self):
        with self.assertRaisesMessage(ErrorCartola, 'No pudimos leer el PDF.'):
            leer_cartola('x.pdf', b'hola')

    # PDF protegido con clave.
    def test_pdf_con_clave(self):
        # Error falso de clave incorrecta.
        class PDFPasswordIncorrect(Exception):
            pass

        # Simula un PDF que no abre.
        def abrir(*a, **k):
            try:
                raise PDFPasswordIncorrect()
            except PDFPasswordIncorrect as e:
                raise RuntimeError('pdfminer') from e

        with mock.patch('pdfplumber.open', abrir):
            with self.assertRaises(PideClave) as sin:
                leer_cartola('x.pdf', b'%PDF')
            with self.assertRaises(PideClave) as mala:
                leer_cartola('x.pdf', b'%PDF', clave='1234')
        self.assertEqual(str(sin.exception), '')
        self.assertEqual(str(mala.exception), 'Esa clave no abre el archivo. Inténtalo de nuevo.')
