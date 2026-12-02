# Datos financieros de cada usuario: ajustes, cuentas, movimientos, reglas, presupuestos, metas,
# boletas, notificaciones y la conexión con el banco.

import uuid

from django.conf import settings
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver

USUARIO = settings.AUTH_USER_MODEL


# Lo que el usuario configura una vez. "correcciones" guarda las categorías que corrigió a mano.
class Ajustes(models.Model):

    MODOS = [('negocio', 'Negocio'), ('personal', 'Personal')]

    usuario = models.OneToOneField(USUARIO, on_delete=models.CASCADE, primary_key=True)
    titular = models.CharField(max_length=120, default='')          # nombre como sale en sus cartolas
    consentimiento = models.BooleanField(default=False)
    politica_version = models.CharField(max_length=20, null=True)   # qué versión de la política aceptó
    consentimiento_fecha = models.DateTimeField(null=True)          # y cuándo
    saldo_minimo = models.IntegerField(default=400000)
    correcciones = models.JSONField(default=dict)
    modo = models.CharField(max_length=10, choices=MODOS, default='negocio')   # qué mira: negocio o personal

    class Meta:
        db_table = 'ajustes'


# Una cuenta bancaria del usuario (máximo 3), subida por cartola o conectada con Fintoc.
class Cuenta(models.Model):

    usuario = models.ForeignKey(USUARIO, on_delete=models.CASCADE, related_name='cuentas')
    clave = models.CharField(max_length=100)                         # identificador que usa la página
    nombre = models.CharField(max_length=80)
    banco = models.CharField(max_length=80, default='')
    origen = models.CharField(max_length=10, choices=[('cartola', 'Cartola'), ('fintoc', 'Fintoc')], default='cartola')

    class Meta:
        db_table = 'cuentas'
        constraints = [models.UniqueConstraint(fields=['usuario', 'clave'], name='cuenta_unica_por_usuario')]


# Un movimiento de una cuenta. "linea" lo identifica dentro de la cuenta; "orden" es el orden original.
class Movimiento(models.Model):

    cuenta = models.ForeignKey(Cuenta, on_delete=models.CASCADE, related_name='movimientos')
    orden = models.IntegerField()
    linea = models.IntegerField()
    fecha = models.DateField()
    descripcion = models.CharField(max_length=300)
    monto = models.IntegerField()                 # pesos; positivo es abono, negativo es cargo
    saldo = models.IntegerField(null=True)         # saldo después del movimiento, si la cartola lo trae

    class Meta:
        db_table = 'movimientos'
        constraints = [models.UniqueConstraint(fields=['cuenta', 'linea'], name='movimiento_unico_por_cuenta')]


# Conexión con el banco a través de Fintoc. El link_token nunca sale del servidor.
class ConexionBancaria(models.Model):

    usuario = models.OneToOneField(USUARIO, on_delete=models.CASCADE, primary_key=True)
    link_token = models.CharField(max_length=200)
    institucion = models.CharField(max_length=120)
    creado = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'conexiones_bancarias'


# Regla del usuario: si la descripción contiene "texto", va a esa categoría y ámbito.
class Regla(models.Model):

    usuario = models.ForeignKey(USUARIO, on_delete=models.CASCADE, related_name='reglas')
    texto = models.CharField(max_length=60)          # en mayúsculas y sin tildes, ej. 'JUMBO'
    categoria = models.CharField(max_length=40)
    ambito = models.CharField(max_length=10, choices=[('negocio', 'Negocio'), ('personal', 'Personal')])

    class Meta:
        db_table = 'reglas'
        constraints = [models.UniqueConstraint(fields=['usuario', 'texto'], name='regla_unica_por_usuario')]


# Tope de gasto mensual por categoría. La página avisa al 80 % y al 100 %.
class Presupuesto(models.Model):

    usuario = models.ForeignKey(USUARIO, on_delete=models.CASCADE, related_name='presupuestos')
    categoria = models.CharField(max_length=40)
    monto = models.IntegerField()

    class Meta:
        db_table = 'presupuestos'
        constraints = [
            models.UniqueConstraint(fields=['usuario', 'categoria'], name='presupuesto_unico_por_categoria'),
            models.CheckConstraint(condition=models.Q(monto__gt=0), name='presupuesto_monto_positivo'),
        ]


# Meta de ahorro. Se cruza con la proyección para decir si el usuario llega a la fecha.
class MetaAhorro(models.Model):

    usuario = models.ForeignKey(USUARIO, on_delete=models.CASCADE, related_name='metas')
    nombre = models.CharField(max_length=60)
    monto = models.IntegerField()
    fecha = models.DateField()                # para cuándo la quiere
    aporte = models.IntegerField(default=0)   # cuánto piensa guardar al mes
    ahorrado = models.IntegerField(default=0)

    class Meta:
        db_table = 'metas'
        verbose_name = 'meta'
        constraints = [
            models.CheckConstraint(condition=models.Q(monto__gt=0), name='meta_monto_positivo'),
            models.CheckConstraint(condition=models.Q(aporte__gte=0, ahorrado__gte=0), name='meta_sin_negativos'),
        ]


# boletas/<id del usuario>/<código al azar>.<extensión>: el nombre real no se usa en el disco.
def ruta_boleta(boleta, nombre):
    extension = {'application/pdf': 'pdf', 'image/jpeg': 'jpg', 'image/png': 'png'}.get(boleta.tipo, 'bin')
    return f'boletas/{boleta.usuario_id}/{uuid.uuid4().hex}.{extension}'


# Boleta adjunta a un movimiento (PDF, JPG o PNG de hasta 2 MB). "movimiento" es el id de la página.
class Boleta(models.Model):

    usuario = models.ForeignKey(USUARIO, on_delete=models.CASCADE, related_name='boletas')
    movimiento = models.CharField(max_length=200)
    nombre = models.CharField(max_length=80)
    tipo = models.CharField(max_length=20, choices=[('application/pdf', 'PDF'), ('image/jpeg', 'JPG'), ('image/png', 'PNG')])
    archivo = models.FileField(upload_to=ruta_boleta)   # queda en MEDIA_ROOT; se sirve solo a su dueño
    creado = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'boletas'
        constraints = [models.UniqueConstraint(fields=['usuario', 'movimiento'], name='boleta_unica_por_movimiento')]


# Aviso que la página le mostró al usuario. "clave" evita repetirlo; las borradas no vuelven.
class Notificacion(models.Model):

    usuario = models.ForeignKey(USUARIO, on_delete=models.CASCADE, related_name='notificaciones')
    clave = models.CharField(max_length=200)
    nivel = models.CharField(max_length=10, choices=[('info', 'Dato'), ('warning', 'Atención'), ('danger', 'Importante')])
    titulo = models.CharField(max_length=200)
    texto = models.CharField(max_length=500)
    creada = models.DateTimeField(auto_now_add=True)
    leida = models.BooleanField(default=False)
    borrada = models.BooleanField(default=False)

    class Meta:
        db_table = 'notificaciones'
        constraints = [models.UniqueConstraint(fields=['usuario', 'clave'], name='notificacion_unica_por_usuario')]


# Al borrar una boleta (o la cuenta o el usuario), también se borra su archivo.
@receiver(post_delete, sender=Boleta)
def borrar_archivo_de_boleta(sender, instance, **kwargs):
    instance.archivo.delete(save=False)
