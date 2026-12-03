# Pantallas: cada página abre, cada usuario ve solo lo suyo, subir una cartola funciona, las correcciones se
# guardan y el usuario de ejemplo solo puede mirar.

from pathlib import Path

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings

from finanzas import demo
from finanzas.models import Ajustes, Boleta, Cuenta, MetaAhorro, Notificacion, Presupuesto, Regla
from finanzas.navegacion import POLITICA
from usuarios.models import Usuario

FIXTURES = Path(__file__).resolve().parent.parent / 'fixtures'
PANTALLAS = ['/inicio/', '/inicio/?lente=negocio', '/inicio/?lente=personal', '/inicio/?periodo=30&ing=250000&dia=-3000',
             '/movimientos/', '/movimientos/?f=revisar&q=jumbo', '/movimientos/?f=internas', '/proyeccion/', '/proyeccion/?gas=180000',
             '/plan/', '/reporte/', '/calendario/', '/calendario/?mes=2026-09&dia=2026-09-10', '/perfil/', '/perfil/?exportar=1&borrar=1',
             '/notificaciones/']


# Archivo de cartola de ejemplo para subir.
def cartola(nombre='ejemplo-cuentarut.csv'):
    return SimpleUploadedFile(nombre, (FIXTURES / nombre).read_bytes(), content_type='text/csv')


# Pruebas de las pantallas.
@override_settings(GROQ_API_KEY='')   # el asistente responde con el motor local (no sale a internet)
class VistasTest(TestCase):
    # Usuario con sesión y ajustes listos.
    def setUp(self):
        cache.clear()
        self.u = Usuario.objects.create_user('ana@example.com', 'clave-segura-123', nombre='Ana')
        Ajustes.objects.create(usuario=self.u, titular='Valentina Rojas Fuentes', consentimiento=True, politica_version=POLITICA)
        self.c = Client()
        self.c.force_login(self.u)

    # Sube una cartola de ejemplo.
    def subir(self, nombre='ejemplo-cuentarut.csv', banco='BancoEstado CuentaRUT'):
        return self.c.post('/cuentas/agregar/', {'banco': banco, 'archivo': cartola(nombre)}, follow=True)

    # Páginas públicas responden sin sesión.
    def test_portada_y_paginas_publicas(self):
        anonimo = Client()
        for url in ['/', '/?modo=personal', '/perfil-de-uso/', '/politica/', '/entrar/', '/registro/', '/clave/olvide/']:
            self.assertEqual(anonimo.get(url).status_code, 200, url)

    # Sin cuentas pide agregar una.
    def test_sin_cuentas_va_a_agregar_cuenta(self):
        self.assertRedirects(self.c.get('/inicio/'), '/cuentas/agregar/')

    # Sin consentimiento pide la bienvenida.
    def test_sin_consentimiento_va_a_bienvenida(self):
        Ajustes.objects.filter(usuario=self.u).update(consentimiento=False)
        self.assertRedirects(self.c.get('/inicio/'), '/bienvenida/')
        r = self.c.post('/bienvenida/', {'modo': 'personal', 'titular': 'Ana Pérez', 'consentimiento': 'on'})
        self.assertRedirects(r, '/cuentas/agregar/')
        a = Ajustes.objects.get(usuario=self.u)
        self.assertEqual((a.consentimiento, a.politica_version, a.modo), (True, POLITICA, 'personal'))
        self.assertIsNotNone(a.consentimiento_fecha)

    # Sube cartola y abre todas las pantallas.
    def test_subir_cartola_y_ver_todas_las_pantallas(self):
        r = self.subir()
        self.assertContains(r, 'CuentaRUT: 114 movimientos nuevos · saldo verificado.')
        self.assertEqual(Cuenta.objects.get(usuario=self.u).movimientos.count(), 114)
        for modo in ('negocio', 'personal'):
            Ajustes.objects.filter(usuario=self.u).update(modo=modo)
            for url in PANTALLAS:
                with self.subTest(modo=modo, url=url):
                    self.assertEqual(self.c.get(url).status_code, 200)
        # Volver a subir la misma cartola no repite movimientos.
        self.assertContains(self.subir(), 'CuentaRUT: 0 movimientos nuevos, 114 repetidos ignorados')

    # Rechaza un archivo que no es cartola.
    def test_archivo_que_no_es_cartola(self):
        r = self.c.post('/cuentas/agregar/', {'banco': 'Otro banco', 'archivo': SimpleUploadedFile('x.csv', b'hola;chao\n1;2')})
        self.assertContains(r, 'No reconocemos las columnas de esta cartola.')
        self.assertFalse(Cuenta.objects.filter(usuario=self.u).exists())

    # Permite como máximo 3 cuentas.
    def test_hasta_3_cuentas(self):
        for banco in ['BancoEstado CuentaRUT', 'Mercado Pago', 'Santander']:
            self.subir(banco=banco)
        self.assertContains(self.subir(banco='Banco de Chile'), 'Ya tienes 3 cuentas.')

    # Cada usuario ve solo lo suyo.
    def test_cada_usuario_ve_solo_lo_suyo(self):
        self.subir()
        tx = self.c.get('/movimientos/').context['dias'][0]['filas'][0]['id']
        beto = Usuario.objects.create_user('beto@example.com', 'clave-segura-123', nombre='Beto')
        otro = Client()
        otro.force_login(beto)
        self.assertRedirects(otro.get('/inicio/'), '/bienvenida/')
        Ajustes.objects.update_or_create(usuario=beto, defaults={'consentimiento': True, 'politica_version': POLITICA})
        self.assertRedirects(otro.get('/movimientos/'), '/cuentas/agregar/')
        clave = Cuenta.objects.get(usuario=self.u).clave
        otro.post(f'/cuentas/{clave}/quitar/')
        self.assertTrue(Cuenta.objects.filter(usuario=self.u).exists())   # no pudo borrar la de Ana
        otro.post('/cuentas/agregar/', {'banco': 'Mercado Pago', 'archivo': cartola('ejemplo-mercadopago.csv')})
        self.assertEqual(otro.get(f'/movimientos/{tx}/').status_code, 404)

    # Corregir un movimiento crea una regla.
    def test_corregir_un_movimiento_crea_la_regla(self):
        self.subir()
        tx = next(t for d in self.c.get('/movimientos/?q=lider').context['dias'] for t in d['filas'])
        r = self.c.post(f"/movimientos/{tx['id']}/", {'scope': 'negocio', 'categoria': 'Insumos', 'a_todos': 'on'})
        self.assertRedirects(r, '/movimientos/')
        self.assertTrue(Regla.objects.filter(usuario=self.u, texto='LIDER', categoria='insumos', ambito='negocio').exists())
        detalle = self.c.get(f"/movimientos/{tx['id']}/").context['t']
        self.assertEqual((detalle['scope'], detalle['tag']), ('negocio', 'insumos'))

    # Prueba presupuestos, metas y reglas.
    def test_plan_presupuestos_metas_y_reglas(self):
        self.subir()
        self.c.post('/plan/presupuestos/', {'categoria': 'Supermercado', 'monto': '80000'})
        self.c.post('/plan/metas/', {'nombre': 'Viaje', 'monto': '500000', 'fecha': '2027-12-31', 'aporte': '50000'})
        self.c.post('/plan/reglas/', {'texto': 'ferretería', 'categoria': 'Materiales', 'ambito': 'negocio'})
        self.assertEqual(Presupuesto.objects.get(usuario=self.u).categoria, 'supermercado')
        meta = MetaAhorro.objects.get(usuario=self.u)
        self.c.post(f'/plan/metas/{meta.id}/aportar/')
        meta.refresh_from_db()
        self.assertEqual(meta.ahorrado, 50000)
        self.assertTrue(Regla.objects.filter(usuario=self.u, texto='FERRETERIA').exists())
        self.assertContains(self.c.post('/plan/presupuestos/', {'categoria': 'x', 'monto': '0'}), 'El tope debe ser mayor que cero.')

    # Prueba mínimo, modo y SII.
    def test_minimo_modo_y_sii(self):
        self.subir()
        self.c.post('/proyeccion/minimo/', {'minimo': '250000'})
        self.c.post('/modo/', {'modo': 'personal'})
        self.c.post('/sii/', {'retenido': '1'})
        a = Ajustes.objects.get(usuario=self.u)
        self.assertEqual((a.saldo_minimo, a.modo), (250000, 'personal'))
        self.assertTrue(self.c.session['sii_retenido'])

    # Prueba subir, ver y quitar boletas.
    def test_boletas(self):
        self.subir()
        tx = self.c.get('/movimientos/').context['dias'][0]['filas'][0]['id']
        self.c.post(f'/movimientos/{tx}/boleta/', {'archivo': SimpleUploadedFile('b.pdf', b'%PDF-1.4 hola')})
        b = Boleta.objects.get(usuario=self.u)
        self.assertEqual((b.movimiento, b.tipo), (tx, 'application/pdf'))
        self.assertEqual(self.c.get(f'/boletas/{b.id}/').content, b'%PDF-1.4 hola')
        self.c.post(f'/movimientos/{tx}/boleta/', {'archivo': SimpleUploadedFile('b.exe', b'MZ...')})
        self.assertEqual(Boleta.objects.filter(usuario=self.u).count(), 1)   # solo PDF, JPG o PNG

    # Los avisos quedan en notificaciones.
    def test_avisos_quedan_en_notificaciones(self):
        self.subir()
        self.c.get('/inicio/')
        self.assertTrue(Notificacion.objects.filter(usuario=self.u, clave__startswith='antiguedad:').exists())
        self.c.get('/notificaciones/')
        self.assertFalse(Notificacion.objects.filter(usuario=self.u, leida=False).exists())

    # El asistente responde y aplica acciones.
    def test_asistente_responde_y_aplica_la_accion(self):
        self.subir()
        self.assertNotContains(self.c.get('/plan/'), 'id="chat"')   # el panel parte cerrado
        r = self.c.post('/asistente/preguntar/', {'pregunta': 'Pon un presupuesto de $100.000 en supermercado', 'next': '/plan/'})
        self.assertRedirects(r, '/plan/')   # sigue en la misma pantalla, con el panel al costado
        msgs = self.c.session['asistente']
        self.assertEqual(msgs[-1]['accion']['tipo'], 'presupuesto')
        self.assertContains(self.c.get('/plan/'), 'Guardar tope de $100.000')
        self.c.post('/asistente/aplicar/1/')
        self.assertEqual(Presupuesto.objects.get(usuario=self.u).monto, 100000)
        self.assertTrue(self.c.session['asistente'][1]['accion']['aplicada'])
        self.c.post('/asistente/panel/', {'next': '/plan/'})   # cerrar el panel
        self.assertNotContains(self.c.get('/plan/'), 'id="chat"')

    # Ignora un next externo o peligroso.
    def test_next_externo_no_se_usa(self):
        self.subir()
        tx = self.c.get('/movimientos/').context['dias'][0]['filas'][0]['id']
        r = self.c.get(f'/movimientos/{tx}/?next=javascript:alert(1)')
        self.assertNotContains(r, 'href="javascript:')


# Pruebas del usuario de ejemplo.
class EjemploTest(TestCase):
    # El ejemplo puede mirar pero no cambiar.
    def test_entra_mira_y_no_cambia_nada(self):
        c = Client()
        self.assertRedirects(c.post('/ejemplo/', {'modo': 'negocio'}), '/inicio/')
        u = Usuario.objects.get(email='demo@finflow.local')
        r = c.get('/inicio/')
        self.assertContains(r, 'Estás viendo datos de ejemplo')
        self.assertEqual(r.context['modo'], 'negocio')
        c.post('/plan/presupuestos/', {'categoria': 'nueva', 'monto': '1000'})
        c.post('/modo/', {'modo': 'personal'})   # el modo del ejemplo vive en la sesión, no en la base de datos
        self.assertFalse(Presupuesto.objects.filter(usuario=u, categoria='nueva').exists())
        self.assertEqual(Ajustes.objects.get(usuario=u).modo, 'negocio')
        self.assertEqual(c.get('/inicio/').context['modo'], 'personal')
        self.assertFalse(Notificacion.objects.filter(usuario=u).exists())

    # Crear el ejemplo deja sus datos.
    def test_crear_demo_deja_los_datos_de_ejemplo(self):
        u = demo.crear()
        self.assertEqual(u.cuentas.count(), 2)
        self.assertFalse(u.has_usable_password())
        self.assertEqual(demo.crear().cuentas.count(), 2)   # se puede volver a crear
