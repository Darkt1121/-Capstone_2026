# Guardar movimientos nuevos: de una cartola subida o del banco conectado con Fintoc.
# Traducido de importFile() y syncFintoc() de la página.

import time
from datetime import date

from django.db import transaction

from .movimientos import unir_filas

MAX_CUENTAS = 3
NOMBRE_CORTO = {'BancoEstado CuentaRUT': 'CuentaRUT', 'Otro banco': 'Otra cuenta'}


# Se intentó agregar más cuentas de las permitidas.
class LimiteCuentas(Exception):
    pass


# Los movimientos guardados de una cuenta, en el formato de los cálculos.
def filas_de(cuenta):
    return [{'date': m.fecha.isoformat(), 'description': m.descripcion, 'amount': m.monto, 'balance': m.saldo, '_line': m.linea}
            for m in cuenta.movimientos.order_by('orden')]


# Reemplaza los movimientos de la cuenta por las filas nuevas.
def _guardar_filas(cuenta, filas):
    from finanzas.models import Movimiento

    cuenta.movimientos.all().delete()
    Movimiento.objects.bulk_create(Movimiento(cuenta=cuenta, orden=i + 1, linea=f['_line'], fecha=date.fromisoformat(f['date']),
                                              descripcion=f['description'][:300], monto=f['amount'], saldo=f['balance'])
                                   for i, f in enumerate(filas))


# Agrega una cartola ya leída a la cuenta de ese banco (o crea la cuenta). Devuelve el mensaje para el usuario.
@transaction.atomic
def importar_cartola(usuario, banco, leida):
    from finanzas.models import Cuenta

    banco = leida.get('bank') or banco   # el PDF dice de qué banco es
    nombre = NOMBRE_CORTO.get(banco, banco)
    cuenta = Cuenta.objects.filter(usuario=usuario, banco=banco).first()
    if cuenta:
        m = unir_filas(filas_de(cuenta), leida['rows'])
        _guardar_filas(cuenta, m['rows'])
        nuevos, repetidos = m['added'], m['duplicates']
    else:
        if Cuenta.objects.filter(usuario=usuario).count() >= MAX_CUENTAS:
            raise LimiteCuentas('Ya tienes 3 cuentas. Quita una desde tu perfil para agregar otra.')
        cuenta = Cuenta.objects.create(usuario=usuario, clave=f'a{int(time.time() * 1000)}', nombre=nombre, banco=banco)
        _guardar_filas(cuenta, leida['rows'])
        nuevos, repetidos = len(leida['rows']), 0
    check = leida.get('check')
    cuadra = (' · saldo verificado' if check['ok'] else ' · ojo: el saldo no cuadra, puede faltar una página') if check else ''
    return f"{nombre}: {nuevos} movimientos nuevos{f', {repetidos} repetidos ignorados' if repetidos else ''}{cuadra}."


# Agrega los movimientos traídos de Fintoc (una lista de {'id', 'name', 'bank', 'balance', 'rows'}).
@transaction.atomic
def importar_fintoc(usuario, cuentas_banco):
    from finanzas.models import Cuenta

    usables = [a for a in cuentas_banco if a['rows']]
    if not usables:
        raise ValueError('Tu banco no devolvió movimientos en los últimos 90 días.')
    nuevos = repetidos = 0
    for fa in usables:
        cuenta = Cuenta.objects.filter(usuario=usuario, clave=fa['id']).first()
        if cuenta:
            m = unir_filas(filas_de(cuenta), fa['rows'])
            filas = m['rows']
            nuevos += m['added']
            repetidos += m['duplicates']
        else:
            if Cuenta.objects.filter(usuario=usuario).count() >= MAX_CUENTAS:
                break
            cuenta = Cuenta.objects.create(usuario=usuario, clave=fa['id'], nombre=fa['name'][:80], banco=fa['bank'][:80], origen='fintoc')
            filas = list(fa['rows'])
            nuevos += len(filas)
        # El saldo real del banco ancla el saldo de la última fila.
        if fa.get('balance') is not None and filas:
            filas[-1] = {**filas[-1], 'balance': round(fa['balance'])}
        _guardar_filas(cuenta, filas)
    return f"Banco conectado: {nuevos} movimientos nuevos{f', {repetidos} repetidos ignorados' if repetidos else ''}."
