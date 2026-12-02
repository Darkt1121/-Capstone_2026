# Perfil: datos de la cuenta, cuentas bancarias, exportar movimientos y consentimiento.

from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from integraciones import externos

from ..models import Ajustes, Boleta, Cuenta
from ..navegacion import con_datos, sin_demo, sit_de
from ..servicios.importar import MAX_CUENTAS
from ..servicios.plan import a_csv


# Perfil: cuenta, cuentas bancarias, exportar y borrar datos.
@con_datos
def perfil(request):
    sit = sit_de(request)
    a = Ajustes.objects.filter(usuario=request.user).first()
    origenes = dict(Cuenta.objects.filter(usuario=request.user).values_list('clave', 'origen'))
    return render(request, 'finanzas/perfil.html', {
        'sit': sit, 'ajustes': a, 'cuentas': sit['d']['bals'], 'llena': len(sit['d']['bals']) >= MAX_CUENTAS,
        'fintoc_conectado': externos.fintoc_activo() and 'fintoc' in origenes.values(),
        'csv': a_csv(sit['d']['txs']) if request.GET.get('exportar') == '1' else None, 'confirmar_borrar': request.GET.get('borrar') == '1',
        'fecha_consentimiento': timezone.localtime(a.consentimiento_fecha).strftime('%d/%m/%Y') if a and a.consentimiento_fecha else None})


# Quita una cuenta bancaria con sus movimientos y boletas.
@require_POST
@sin_demo
def quitar_cuenta(request, clave):
    Cuenta.objects.filter(usuario=request.user, clave=clave).delete()
    # Las boletas de esa cuenta se van con ella (su identificador parte con la clave de la cuenta).
    Boleta.objects.filter(usuario=request.user, movimiento__startswith=clave + ':').delete()
    return redirect('perfil' if request.user.cuentas.exists() else 'agregar_cuenta')
