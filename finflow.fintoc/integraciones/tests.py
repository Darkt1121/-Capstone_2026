"""Conexión con Fintoc: cuándo se activa según las llaves del servidor."""

from django.test import SimpleTestCase, override_settings

from integraciones import externos


class LlavesFintocTest(SimpleTestCase):
    """Fintoc se activa con llaves que empiezan con sk_ / pk_, aunque traigan "_" en el resto
    (antes una revisión demasiado estricta escondía el botón "Conectar mi banco")."""

    @override_settings(FINTOC_SECRET_KEY='sk_test_Abc123_def456-GHI789jkl012', FINTOC_PUBLIC_KEY='pk_test_Xyz987_wvu654-TSR321qpo000')
    def test_llaves_con_guion_bajo(self):
        self.assertTrue(externos.fintoc_activo())

    @override_settings(FINTOC_SECRET_KEY='sk_test_...', FINTOC_PUBLIC_KEY='pk_test_...')
    def test_plantilla_no_activa(self):
        self.assertFalse(externos.fintoc_activo())

    @override_settings(FINTOC_SECRET_KEY='', FINTOC_PUBLIC_KEY='pk_test_Xyz987_wvu654-TSR321qpo000')
    def test_sin_llave_secreta(self):
        self.assertFalse(externos.fintoc_activo())



class AsistenteTest(SimpleTestCase):
    """El resumen que recibe la IA y las acciones que propone dan lo mismo que la página original (marco.js)."""

    def test_igual_que_la_pagina(self):
        from finanzas.tests.oraculo import normal, oraculo, situacion_de
        from integraciones import asistente

        for esc in oraculo()['escenarios']:
            with self.subTest(escenario=esc['nombre']):
                sit = situacion_de(esc)
                self.assertEqual(normal(asistente.resumen_para_ia(sit, esc['entrada']['tab'])), normal(esc['resumen']))
                for p in esc['preguntas']:
                    with self.subTest(pregunta=p['q']):
                        self.assertEqual(normal(asistente.detectar_propuesta_accion(p['q'], sit)), normal(p.get('propuesta')))

    def test_montos_en_texto(self):
        from finanzas.tests.oraculo import oraculo
        from integraciones import asistente

        for texto, esperado in oraculo()['lectores']['montos_clp']:
            self.assertEqual(asistente.extraer_monto_clp(texto), esperado, texto)
