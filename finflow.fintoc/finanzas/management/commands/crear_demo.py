# python manage.py crear_demo: crea (o deja como nuevo) el usuario de ejemplo con las cartolas ficticias.

from django.core.management.base import BaseCommand

from finanzas import demo


# Comando "python manage.py crear_demo".
class Command(BaseCommand):
    help = 'Crea el usuario de ejemplo ("Probar con datos de ejemplo") con las cartolas de finanzas/fixtures.'

    # Crea o actualiza el usuario de ejemplo.
    def handle(self, *args, **options):
        u = demo.crear()
        self.stdout.write(self.style.SUCCESS(f'Usuario de ejemplo listo: {u.email} ({u.cuentas.count()} cuentas).'))
