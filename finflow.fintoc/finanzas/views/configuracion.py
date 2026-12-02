"""Configuración inicial: paso 1 (bienvenida y consentimiento) y paso 2 (agregar cuentas)."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from integraciones import externos

from .. import lectores
from ..forms import BANCOS, BienvenidaForm, CartolaForm
from ..models import Ajustes
from ..navegacion import AVISO_DEMO, POLITICA, es_demo, modo_de, pantalla_inicial
from ..servicios.importar import LimiteCuentas, MAX_CUENTAS, importar_cartola

GUIAS = {
    'BancoEstado CuentaRUT': ['Entra a la web de BancoEstado con tu RUT.', 'Abre CuentaRUT › Movimientos o Cartola.', 'Elige el período y descarga en PDF, Excel o CSV.'],
    'Mercado Pago': ['Entra a Mercado Pago desde el computador.', 'Ve a Actividad › Descargar reportes.', 'Elige el período y descarga en Excel o CSV.'],
    'Banco de Chile': ['Entra a tu banco en línea.', 'Busca Cuentas › Movimientos o Cartola.', 'Descarga en Excel o CSV.'],
    'Santander': ['Entra a tu banco en línea.', 'Busca Cuentas › Movimientos o Cartola.', 'Descarga en Excel o CSV.'],
    'MACH': ['MACHBANK te manda la cartola de cada mes en PDF a tu correo.', 'Descarga ese PDF.', 'Si tiene clave, te la pedimos al subirlo.'],
    'Otro banco': ['Descarga tus movimientos en Excel o CSV.', 'Necesitamos al menos fecha, descripción y monto.'],
}


@login_required
def bienvenida(request):
    """Paso 1: enfoque del panel, titular de las cartolas y consentimiento."""
    if es_demo(request.user):
        return redirect('inicio')
    a, _ = Ajustes.objects.get_or_create(usuario=request.user, defaults={'titular': request.user.nombre})
    form = BienvenidaForm(request.POST or None, initial={'modo': a.modo, 'titular': a.titular,
                                                         'consentimiento': a.consentimiento and a.politica_version == POLITICA})
    if request.method == 'POST' and form.is_valid():
        if not (a.consentimiento and a.politica_version == POLITICA and a.consentimiento_fecha):
            a.consentimiento_fecha = timezone.now()   # la prueba de cuándo aceptó esta versión
        a.titular = form.cleaned_data['titular'].strip()
        a.modo = form.cleaned_data['modo']
        a.consentimiento, a.politica_version = True, POLITICA
        a.save()
        return redirect('inicio' if request.user.cuentas.exists() else 'agregar_cuenta')
    return render(request, 'finanzas/bienvenida.html', {'form': form})


@login_required
def agregar_cuenta(request):
    """Paso 2: conectar el banco con Fintoc o subir una cartola (CSV, Excel o PDF, también con clave)."""
    if es_demo(request.user):
        messages.info(request, AVISO_DEMO)
        return redirect('inicio')
    if pantalla_inicial(request.user) == 'bienvenida':
        return redirect('bienvenida')
    banco = request.POST.get('banco') or request.GET.get('banco')
    banco = banco if banco in BANCOS else 'BancoEstado CuentaRUT'
    form = CartolaForm(request.POST or None, request.FILES or None, initial={'banco': banco})
    pide_clave = False
    if request.method == 'POST' and form.is_valid():
        archivo = form.cleaned_data['archivo']
        try:
            leida = lectores.leer_cartola(archivo.name, archivo.read(), form.cleaned_data['clave'])
            messages.success(request, importar_cartola(request.user, form.cleaned_data['banco'], leida))
            return redirect(reverse('agregar_cuenta') + '?banco=' + form.cleaned_data['banco'])
        except lectores.PideClave as e:
            # El PDF tiene clave: se pide (o se vuelve a pedir si estaba mala). El archivo no se guarda.
            pide_clave = True
            if str(e):
                form.add_error('clave', str(e))
        except (lectores.ErrorCartola, LimiteCuentas) as e:
            form.add_error(None, str(e))
    cuentas = [{'nombre': c.nombre, 'cantidad': c.movimientos.count(), 'hasta': c.movimientos.order_by('-fecha').values_list('fecha', flat=True).first()}
               for c in request.user.cuentas.order_by('id')]
    return render(request, 'finanzas/agregar_cuenta.html', {
        'form': form, 'banco': banco, 'bancos': BANCOS, 'guia': GUIAS[banco], 'pide_clave': pide_clave,
        'pdf': banco in ('BancoEstado CuentaRUT', 'MACH'), 'cuentas': cuentas, 'llena': len(cuentas) >= MAX_CUENTAS,
        'fintoc': externos.fintoc_activo(), 'modo': modo_de(request)})
