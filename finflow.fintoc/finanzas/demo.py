# Datos de ejemplo: las cartolas ficticias de Valentina Rojas Fuentes (finanzas/fixtures).
#
# Se usan en la portada y en el usuario de ejemplo ("Probar con datos de ejemplo"), que solo sirve para mirar.

from datetime import date
from functools import lru_cache
from pathlib import Path

from django.db import transaction

from .lectores import parse_statement
from .navegacion import DEMO_EMAIL, POLITICA
from .servicios.situacion import derivar

FIXTURES = Path(__file__).resolve().parent / 'fixtures'
TITULAR = 'Valentina Rojas Fuentes'
CUENTAS = [('rut', 'CuentaRUT', 'BancoEstado CuentaRUT', 'ejemplo-cuentarut.csv'),
           ('mp', 'Mercado Pago', 'Mercado Pago', 'ejemplo-mercadopago.csv')]
PRESUPUESTOS = [('supermercado', 80000), ('herramienta de trabajo', 20000), ('transporte', 25000)]
META = {'nombre': 'Fondo de emergencia', 'monto': 1500000, 'fecha': date(2027, 6, 30), 'aporte': 150000, 'ahorrado': 300000}


# Cuentas de ejemplo leídas desde las cartolas de muestra.
def cuentas():
    return [{'id': clave, 'name': nombre, 'bank': banco, 'rows': parse_statement((FIXTURES / archivo).read_text(encoding='utf-8'))['rows']}
            for clave, nombre, banco, archivo in CUENTAS]


# Lo que muestra la portada (calculado una sola vez).
@lru_cache(maxsize=1)
def datos_de_ejemplo():
    return derivar(cuentas(), TITULAR, {}, [], 400000)


# Crea (o deja como nuevo) el usuario de ejemplo con sus cartolas, presupuestos y una meta.
@transaction.atomic
def crear():
    from finanzas.models import Ajustes, Cuenta, MetaAhorro, Movimiento, Presupuesto
    from usuarios.models import Usuario

    u = Usuario.objects.filter(email=DEMO_EMAIL).first()
    if u:
        u.delete()
    u = Usuario.objects.create_user(DEMO_EMAIL, None, nombre=TITULAR.split()[0], correo_confirmado=True)
    u.set_unusable_password()   # nadie puede entrar con contraseña: solo con el botón de ejemplo
    u.save(update_fields=['password'])
    Ajustes.objects.create(usuario=u, titular=TITULAR, consentimiento=True, politica_version=POLITICA, saldo_minimo=400000)
    for c in cuentas():
        cuenta = Cuenta.objects.create(usuario=u, clave=c['id'], nombre=c['name'], banco=c['bank'])
        Movimiento.objects.bulk_create(Movimiento(cuenta=cuenta, orden=i + 1, linea=f['_line'], fecha=date.fromisoformat(f['date']),
                                                  descripcion=f['description'], monto=f['amount'], saldo=f['balance'])
                                       for i, f in enumerate(c['rows']))
    Presupuesto.objects.bulk_create(Presupuesto(usuario=u, categoria=cat, monto=monto) for cat, monto in PRESUPUESTOS)
    MetaAhorro.objects.create(usuario=u, **META)
    return u


# Devuelve el usuario de ejemplo, creándolo si falta.
def usuario():
    from usuarios.models import Usuario

    return Usuario.objects.filter(email=DEMO_EMAIL).first() or crear()
