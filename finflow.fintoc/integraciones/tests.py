# El asistente responde lo mismo que la página original (marco.js): resumen para la IA, diagnóstico del
# día, sugerencias, acciones que propone y respuestas locales.

from django.test import SimpleTestCase, override_settings

from finanzas.tests.oraculo import normal, oraculo, situacion_de
from integraciones import asistente, externos


# Fintoc se activa con llaves que empiezan con sk_ / pk_, aunque traigan "_" en el resto
# (antes una revisión demasiado estricta escondía el botón "Conectar mi banco").
class LlavesFintocTest(SimpleTestCase):

    # Acepta llaves con guion bajo.
    @override_settings(FINTOC_SECRET_KEY='sk_test_Abc123_def456-GHI789jkl012', FINTOC_PUBLIC_KEY='pk_test_Xyz987_wvu654-TSR321qpo000')
    def test_llaves_con_guion_bajo(self):
        self.assertTrue(externos.fintoc_activo())

    # No activa con llaves de plantilla.
    @override_settings(FINTOC_SECRET_KEY='sk_test_...', FINTOC_PUBLIC_KEY='pk_test_...')
    def test_plantilla_no_activa(self):
        self.assertFalse(externos.fintoc_activo())

    # No activa sin llave secreta.
    @override_settings(FINTOC_SECRET_KEY='', FINTOC_PUBLIC_KEY='pk_test_Xyz987_wvu654-TSR321qpo000')
    def test_sin_llave_secreta(self):
        self.assertFalse(externos.fintoc_activo())


# Pruebas del asistente.
class AsistenteTest(SimpleTestCase):
    # El resumen es igual al de la página.
    def test_igual_que_la_pagina(self):
        for esc in oraculo()['escenarios']:
            with self.subTest(escenario=esc['nombre']):
                sit = situacion_de(esc)
                r = asistente.resumen_para_ia(sit, esc['entrada']['tab'])
                self.assertEqual(normal(r), normal(esc['resumen']))
                self.assertEqual(normal(asistente.insight_del_dia(sit)), normal(esc['insight']))
                for tab, esperadas in esc['sugerencias'].items():
                    self.assertEqual(asistente.sugerencias(sit, tab), esperadas, tab)
                for p in esc['preguntas']:
                    with self.subTest(pregunta=p['q']):
                        self.assertEqual(normal(asistente.detectar_propuesta_accion(p['q'], sit)), normal(p.get('propuesta')))
                        self.assertEqual(asistente.respuesta_local(p['q'], r, sit), p['respuesta'])

    # Lee montos escritos en texto.
    def test_montos_en_texto(self):
        for texto, esperado in oraculo()['lectores']['montos_clp']:
            self.assertEqual(asistente.extraer_monto_clp(texto), esperado, texto)
