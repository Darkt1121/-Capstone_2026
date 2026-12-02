"""situacion() lee los datos del usuario desde la base de datos, y guardar_nuevos() guarda los avisos."""

from datetime import date
from pathlib import Path
from unittest import mock

from django.test import TestCase

from finanzas.lectores import leer_tabla
from finanzas.models import Ajustes, Cuenta, Movimiento, Notificacion, Regla
from finanzas.servicios import avisos
from finanzas.servicios.situacion import derivar, situacion
from usuarios.models import Usuario

from .oraculo import normal, oraculo

FIXTURES = Path(__file__).resolve().parent.parent / 'fixtures'


def cargar(usuario, clave, nombre, archivo):
    cuenta = Cuenta.objects.create(usuario=usuario, clave=clave, nombre=nombre)
    filas = leer_tabla((FIXTURES / archivo).read_text(encoding='utf-8'))['rows']
    Movimiento.objects.bulk_create(Movimiento(cuenta=cuenta, orden=i + 1, linea=f['_line'], fecha=date.fromisoformat(f['date']),
                                              descripcion=f['description'], monto=f['amount'], saldo=f['balance'])
                                   for i, f in enumerate(filas))


class SituacionTest(TestCase):
    def setUp(self):
        self.u = Usuario.objects.create_user('ana@example.com', 'clave-segura-123', nombre='Ana')

    def test_sin_cuentas(self):
        sit = situacion(self.u)
        self.assertIsNone(sit['d'])
        self.assertEqual(sit['modo'], 'negocio')

    def test_datos_de_ejemplo_igual_que_la_pagina(self):
        Ajustes.objects.create(usuario=self.u, titular='Valentina Rojas Fuentes')
        cargar(self.u, 'rut', 'CuentaRUT', 'ejemplo-cuentarut.csv')
        cargar(self.u, 'mp', 'Mercado Pago', 'ejemplo-mercadopago.csv')
        esc = oraculo()['escenarios'][0]
        sit = situacion(self.u, hoy_real=esc['entrada']['hoy'])
        self.assertEqual(normal(sit['d']), normal(esc['derivado']))
        self.assertEqual(normal(sit['salud']), normal(esc['salud']))

    def test_el_calculo_se_reusa_y_se_actualiza_al_cambiar_los_datos(self):
        Ajustes.objects.create(usuario=self.u, titular='Valentina Rojas Fuentes')
        cargar(self.u, 'rut', 'CuentaRUT', 'ejemplo-cuentarut.csv')
        with mock.patch('finanzas.servicios.situacion.derivar', wraps=derivar) as calculo:
            situacion(self.u)
            situacion(self.u)
            self.assertEqual(calculo.call_count, 1)   # mismos datos: no se recalcula
            Regla.objects.create(usuario=self.u, texto='LIDER', categoria='mercado', ambito='negocio')
            self.assertIn('mercado', {t.get('tag') for t in situacion(self.u)['d']['txs']})
            cargar(self.u, 'mp', 'Mercado Pago', 'ejemplo-mercadopago.csv')
            self.assertEqual(len(situacion(self.u)['d']['bals']), 2)   # cuenta nueva
            self.assertEqual(calculo.call_count, 3)   # se recalculó solo cuando cambiaron los datos

    def test_solo_ve_sus_cuentas(self):
        otro = Usuario.objects.create_user('beto@example.com', 'clave-segura-123', nombre='Beto')
        cargar(otro, 'rut', 'CuentaRUT', 'ejemplo-cuentarut.csv')
        self.assertIsNone(situacion(self.u)['d'])
        self.assertEqual(len(situacion(otro)['estado']['accounts']), 1)


class GuardarAvisosTest(TestCase):
    def setUp(self):
        self.u = Usuario.objects.create_user('ana@example.com', 'clave-segura-123', nombre='Ana')

    def aviso(self, clave):
        return {'clave': clave, 'nivel': 'info', 'titulo': 't ' + clave, 'texto': 'x'}

    def test_no_repite_ni_revive_las_borradas(self):
        self.assertEqual(len(avisos.guardar_nuevos(self.u, [self.aviso('a'), self.aviso('b')])), 2)
        Notificacion.objects.filter(clave='b').update(borrada=True)
        nuevas = avisos.guardar_nuevos(self.u, [self.aviso('a'), self.aviso('b'), self.aviso('c')])
        self.assertEqual([n.clave for n in nuevas], ['c'])
        self.assertEqual(self.u.notificaciones.count(), 3)

    def test_guarda_hasta_300(self):
        avisos.guardar_nuevos(self.u, [self.aviso(str(i)) for i in range(305)])
        self.assertEqual(self.u.notificaciones.count(), 300)

    def test_accion_de_cada_aviso(self):
        self.assertEqual(avisos.accion('presupuesto:comida:2026-10:cerca'), ('tab', 'plan', 'Ver presupuestos'))
        self.assertEqual(avisos.accion('otro:x'), ('tab', 'inicio', 'Ver'))
