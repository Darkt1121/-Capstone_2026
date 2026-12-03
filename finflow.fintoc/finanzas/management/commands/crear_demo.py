# python manage.py crear_demo: crea (o deja como nuevo) el usuario de ejemplo con las cartolas ficticias.

from django.core.management.base import BaseCommand

from finanzas import demo


# Comando para crear el usuario de ejemplo.
class Command(BaseCommand):
    help = 'Crea el usuario de ejemplo ("Probar con datos de ejemplo") con las cartolas de finanzas/fixtures.'

    # Crea el usuario de ejemplo y lo informa.
    def handle(self, *args, **options):
        u = demo.crear()
        self.stdout.write(self.style.SUCCESS(f'Usuario de ejemplo listo: {u.email} ({u.cuentas.count()} cuentas).'))
