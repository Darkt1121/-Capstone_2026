# Los cálculos de finanzas/servicios dan lo mismo que la página original (public/js/logica, salud.js,
# notificaciones.js y estado.js).

from django.test import SimpleTestCase

from finanzas.servicios import util
from finanzas.servicios.clasificacion import CATEGORIAS, counterparty_key, merchant, person_key
from finanzas.servicios.movimientos import merge_rows
from finanzas.servicios.plan import business_report, monthly_surplus, next_charges, spend_by_tag, to_csv
from finanzas.servicios.salud import simulate_data

from .oraculo import normal, oraculo, situacion_de


# Cada escenario del oráculo: movimientos, proyección, plan, salud, SII, simulador y avisos.
class EscenariosTest(SimpleTestCase):
    # Compara un resultado con el esperado.
    def comparar(self, nombre, python, js):
        self.assertEqual(normal(python), normal(js), nombre)

    # Prueba todos los escenarios de ejemplo.
    def test_escenarios(self):
        for esc in oraculo()['escenarios']:
            with self.subTest(escenario=esc['nombre']):
                sit = situacion_de(esc)
                d = sit['d']
                for i, (tx_py, tx_js) in enumerate(zip(d['txs'], esc['derivado']['txs'])):
                    self.comparar(f'movimiento {i}', tx_py, tx_js)
                self.comparar('proyección', d['proj'], esc['derivado']['proj'])
                self.comparar('datos derivados', d, esc['derivado'])
                self.comparar('reporte', business_report(d['txs']), esc['reporte'])
                self.comparar('presupuestos', sit['presupuestos'], esc['presupuestos'])
                self.comparar('metas', [m['estado'] for m in sit['metas']], esc['metas'])
                self.comparar('cobros', next_charges(d['proj']['recurring'], d['today'], 7), esc['cobros'])
                self.assertEqual(to_csv(d['txs']), esc['csv'])
                self.comparar('sobrante', monthly_surplus(d['txs'], d['today']), esc['sobrante'])
                self.comparar('plan diario', sit['plan_diario'], esc['plan_diario'])
                for ym, esperado in esc['gasto_por_tag'].items():
                    self.comparar('gasto por categoría ' + ym, spend_by_tag(d['txs'], ym), esperado)
                self.comparar('salud', sit['salud'], esc['salud'])
                self.comparar('SII', sit['sii'], esc['sii'])
                for s in esc['sims']:
                    r = simulate_data(d, s['sim'], esc['entrada']['minimum'])
                    self.comparar(f"simulación {s['sim']}", {'total': r['total'], 'proj': {
                        'startBalance': r['proj']['startBalance'], 'points': r['proj']['points'], 'alert': r['proj']['alert']}},
                        {'total': s['total'], 'proj': s['proj']})
                self.comparar('avisos', sit['avisos'], esc['avisos'])

    # Sin cuentas no hay datos.
    def test_sin_cuentas_no_hay_datos(self):
        esc = oraculo()['escenarios'][0]
        entrada = {**esc['entrada'], 'accounts': []}
        sit = situacion_de({**esc, 'entrada': entrada})
        self.assertIsNone(sit['d'])

    # Sin simulación los datos no cambian.
    def test_sin_simulacion_devuelve_lo_mismo(self):
        d = situacion_de(oraculo()['escenarios'][0])['d']
        self.assertIs(simulate_data(d, {'extraIncome': 0, 'extraExpense': 0, 'dailyDelta': 0}, 400000), d)


# Funciones sueltas: comercio, claves, nombres, números al azar, formato y unir cartolas.
class PiezasTest(SimpleTestCase):
    # Prueba comercios y contrapartes.
    def test_comercio_y_claves(self):
        for caso in oraculo()['lectores']['glosas']:
            with self.subTest(glosa=caso['glosa']):
                self.assertEqual(merchant(caso['glosa']), caso['merchant'])
                self.assertEqual(counterparty_key(caso['glosa']), caso['counterparty'])
                self.assertEqual(person_key(caso['glosa']), caso['person'])

    # Prueba nombres y categorías.
    def test_nombres_y_categorias(self):
        for entrada, esperado in oraculo()['lectores']['title_case']:
            self.assertEqual(util.title_case(entrada), esperado)
        self.assertEqual(CATEGORIAS, oraculo()['lectores']['categorias'])

    # Números al azar iguales a la página.
    def test_numeros_al_azar_iguales_a_la_pagina(self):
        for semilla, esperados in oraculo()['lectores']['aleatorio'].items():
            g = util.mulberry32(int(semilla))
            self.assertEqual([g() for _ in esperados], esperados)

    # Prueba el formato de montos.
    def test_formato_de_montos(self):
        for n, esperado in oraculo()['lectores']['fmt']:
            self.assertEqual(util.fmt(n), esperado)

    # Prueba el redondeo como JavaScript.
    def test_redondeo_como_javascript(self):
        self.assertEqual([util.js_round(x) for x in (2.5, -2.5, 0.49, -0.51)], [3, -2, 0, -1])

    # Prueba unir cartolas sin repetir.
    def test_unir_cartolas_sin_repetir(self):
        for caso in oraculo()['lectores']['merge']:
            r = merge_rows(caso['existing'], caso['incoming'])
            self.assertEqual(normal(r), normal({k: caso[k] for k in ('rows', 'added', 'duplicates')}))

    # Prueba las funciones de fechas.
    def test_fechas(self):
        self.assertEqual(util.add_days('2026-12-30', 3), '2027-01-02')
        self.assertEqual(util.diff_days('2026-03-01', '2026-02-27'), -2)
        self.assertEqual(util.prev_month('2026-01'), '2025-12')
        self.assertEqual(util.short_date('2026-10-07'), '7 oct')
        self.assertEqual(util.strip('  Ñuñoa Pérez '), 'NUNOA PEREZ')
