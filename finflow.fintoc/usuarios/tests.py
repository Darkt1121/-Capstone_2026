# Cuentas: registro, entrar, límites de intentos, CSRF, confirmación del correo y contraseña nueva.

import re

from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase

from finanzas.models import Ajustes

from .models import Usuario

CLAVE = 'clave-segura-123'


# Base común de las pruebas.
class Base(TestCase):
    # Limpia la caché y crea un cliente.
    def setUp(self):
        cache.clear()   # los límites de intentos se guardan en la caché
        self.c = Client()

    # Registra un usuario de prueba.
    def registrar(self, email='ana@example.com', cliente=None):
        return (cliente or self.c).post('/registro/', {'nombre': 'Ana Pérez', 'email': email, 'clave': CLAVE})

    # Saca el link del correo enviado.
    def link_del_correo(self, correo):
        return re.search(r'http://testserver(/\S+)', correo.body).group(1)


# Pruebas de registro e inicio de sesión.
class CuentasTest(Base):
    # Registrarse crea la cuenta sin confirmar.
    def test_registro_crea_la_cuenta_sin_confirmar(self):
        r = self.registrar()
        self.assertRedirects(r, '/bienvenida/')
        u = Usuario.objects.get(email='ana@example.com')
        self.assertFalse(u.correo_confirmado)
        self.assertTrue(u.password.startswith('scrypt$'))   # la contraseña se guarda solo como hash scrypt
        self.assertNotIn(CLAVE, u.password)

    # Conserva el perfil elegido antes.
    def test_conserva_el_perfil_elegido_antes(self):
        self.c.post('/perfil-de-uso/', {'modo': 'personal'})
        self.registrar()
        self.assertEqual(Ajustes.objects.get(usuario__email='ana@example.com').modo, 'personal')

    # No permite repetir el correo.
    def test_no_se_repite_el_correo(self):
        self.registrar()
        r = self.registrar(cliente=Client())
        self.assertContains(r, 'Ya existe una cuenta con ese correo.')

    # Entrar y contraseña incorrecta.
    def test_entrar_y_clave_mala(self):
        self.registrar()
        self.c.post('/salir/')
        r = self.c.post('/entrar/', {'email': 'ana@example.com', 'clave': 'mala'})
        self.assertContains(r, 'Correo o contraseña incorrectos.')
        r = self.c.post('/entrar/', {'email': 'ANA@example.com', 'clave': CLAVE})
        self.assertRedirects(r, '/bienvenida/', fetch_redirect_response=False)

    # Bloquea tras varios intentos fallidos.
    def test_limite_de_intentos(self):
        self.registrar()
        self.c.post('/salir/')
        for i in range(5):
            self.c.post('/entrar/', {'email': 'ana@example.com', 'clave': f'mala{i}'})
        r = self.c.post('/entrar/', {'email': 'ana@example.com', 'clave': CLAVE})
        self.assertContains(r, 'Demasiados intentos')   # bloqueado: ni la clave buena entra

    # Sin sesión no hay panel.
    def test_sin_sesion_no_hay_panel(self):
        self.assertRedirects(self.c.get('/inicio/'), '/entrar/?next=/inicio/')

    # CSRF protege los cambios.
    def test_csrf_protege_los_cambios(self):
        estricto = Client(enforce_csrf_checks=True)
        r = estricto.post('/registro/', {'nombre': 'X', 'email': 'x@example.com', 'clave': CLAVE})
        self.assertEqual(r.status_code, 403)
        self.assertFalse(Usuario.objects.filter(email='x@example.com').exists())

    # Salir solo funciona con POST.
    def test_salir_solo_con_post(self):
        self.registrar()
        self.assertEqual(self.c.get('/salir/').status_code, 405)


# Pruebas de confirmar el correo.
class ConfirmarCorreoTest(Base):
    # El link del correo confirma la cuenta.
    def test_al_registrarse_llega_el_correo_y_el_link_confirma(self):
        self.registrar()
        self.assertEqual(len(mail.outbox), 1)
        correo = mail.outbox[0]
        self.assertEqual(correo.to, ['ana@example.com'])
        self.assertIn('Confirma tu correo', correo.subject)
        self.assertRedirects(self.c.get(self.link_del_correo(correo)), '/', fetch_redirect_response=False)
        self.assertTrue(Usuario.objects.get(email='ana@example.com').correo_confirmado)

    # Un link alterado no sirve.
    def test_link_alterado_no_sirve(self):
        self.registrar()
        link = self.link_del_correo(mail.outbox[0])
        self.c.get(link[:-3] + 'abc')
        self.assertFalse(Usuario.objects.get(email='ana@example.com').correo_confirmado)

    # Reenviar el correo tiene límite.
    def test_reenviar_tiene_limite(self):
        self.registrar()
        for _ in range(4):
            self.c.post('/correo/reenviar/')
        self.assertEqual(len(mail.outbox), 1 + 3)   # el del registro y 3 reenvíos; el cuarto se corta


# Pruebas de recuperar la contraseña.
class RecuperarClaveTest(Base):
    # Usuario registrado y fuera de sesión.
    def setUp(self):
        super().setUp()
        self.registrar()
        self.c.post('/salir/')
        mail.outbox.clear()

    # Pide el link de recuperación.
    def pedir_link(self, email='ana@example.com'):
        return self.c.post('/clave/olvide/', {'email': email}, follow=True)

    # Responde igual exista o no la cuenta.
    def test_responde_igual_exista_o_no_la_cuenta(self):
        r1, r2 = self.pedir_link('ana@example.com'), self.pedir_link('nadie@example.com')
        self.assertContains(r1, 'Si hay una cuenta con ese correo')
        self.assertContains(r2, 'Si hay una cuenta con ese correo')
        self.assertEqual(len(mail.outbox), 1)   # solo se envió a la cuenta que existe

    # Crea contraseña nueva y entra.
    def test_crear_contrasena_nueva_y_entrar(self):
        self.pedir_link()
        link = self.link_del_correo(mail.outbox[-1])
        r = self.c.post(link, {'clave': 'otra-clave-456', 'clave2': 'otra-clave-456'})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Usuario.objects.get(email='ana@example.com').correo_confirmado)   # demostró que el correo es suyo
        self.c.post('/salir/')
        self.assertContains(self.c.post('/entrar/', {'email': 'ana@example.com', 'clave': CLAVE}), 'incorrectos')
        self.assertEqual(self.c.post('/entrar/', {'email': 'ana@example.com', 'clave': 'otra-clave-456'}).status_code, 302)

    # Las contraseñas deben coincidir.
    def test_las_claves_tienen_que_coincidir(self):
        self.pedir_link()
        r = self.c.post(self.link_del_correo(mail.outbox[-1]), {'clave': 'otra-clave-456', 'clave2': 'distinta-789'})
        self.assertContains(r, 'Las dos contraseñas no son iguales.')

    # El link sirve una sola vez.
    def test_el_link_sirve_una_sola_vez(self):
        self.pedir_link()
        link = self.link_del_correo(mail.outbox[-1])
        self.c.post(link, {'clave': 'otra-clave-456', 'clave2': 'otra-clave-456'})
        r = self.c.post(link, {'clave': 'tercera-clave-789', 'clave2': 'tercera-clave-789'})
        self.assertContains(r, 'Este link ya no sirve')

    # Cambiar la contraseña cierra otras sesiones.
    def test_cambiar_la_clave_cierra_las_otras_sesiones(self):
        otro = Client()
        otro.post('/entrar/', {'email': 'ana@example.com', 'clave': CLAVE})
        self.assertEqual(otro.get('/bienvenida/').status_code, 200)
        self.pedir_link()
        self.c.post(self.link_del_correo(mail.outbox[-1]), {'clave': 'otra-clave-456', 'clave2': 'otra-clave-456'})
        self.assertEqual(otro.get('/bienvenida/').status_code, 302)   # lo manda a entrar de nuevo

    # Borra la cuenta del usuario.
    def test_borrar_la_cuenta(self):
        self.c.post('/entrar/', {'email': 'ana@example.com', 'clave': CLAVE})
        self.c.post('/cuenta/borrar/')
        self.assertFalse(Usuario.objects.filter(email='ana@example.com').exists())
