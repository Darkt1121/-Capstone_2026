# Boletas adjuntas a un movimiento: subir, ver (solo su dueño) y quitar.

import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from ..forms import BoletaForm
from ..models import Boleta
from ..navegacion import sin_demo

MAX_BOLETAS = 300


# El tipo se decide por los primeros bytes del archivo, no por su nombre.
def _tipo_de_archivo(b):
    if b[:5] == b'%PDF-':
        return 'application/pdf'
    if b[:3] == b'\xff\xd8\xff':
        return 'image/jpeg'
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    return None


# Adjunta una boleta (PDF, JPG o PNG) a un movimiento.
@require_POST
@sin_demo
def subir_boleta(request, tx_id):
    form = BoletaForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, ' '.join(e for errs in form.errors.values() for e in errs))
        return redirect('movimiento', tx_id=tx_id)
    datos = form.cleaned_data['archivo'].read()
    tipo = _tipo_de_archivo(datos)
    if not tipo:
        messages.error(request, 'La boleta debe ser un PDF, JPG o PNG.')
    elif Boleta.objects.filter(usuario=request.user).exclude(movimiento=tx_id).count() >= MAX_BOLETAS:
        messages.error(request, f'Llegaste al máximo de {MAX_BOLETAS} boletas.')
    else:
        nombre = re.sub(r'[^\w.\- áéíóúñÁÉÍÓÚÑ]', '', form.cleaned_data['archivo'].name)[:80] or 'boleta'
        anterior = Boleta.objects.filter(usuario=request.user, movimiento=tx_id[:200]).first()
        if anterior:
            anterior.delete()   # una boleta por movimiento: la nueva reemplaza a la anterior (y su archivo)
        boleta = Boleta(usuario=request.user, movimiento=tx_id[:200], nombre=nombre, tipo=tipo)
        boleta.archivo.save('boleta', ContentFile(datos), save=True)
        messages.success(request, 'Adjuntamos la boleta.')
    return redirect('movimiento', tx_id=tx_id)


# Muestra la boleta, solo a su dueño.
@login_required
def ver_boleta(request, boleta_id):
    b = get_object_or_404(Boleta, usuario=request.user, id=boleta_id)
    r = FileResponse(b.archivo.open('rb'), content_type=b.tipo)
    r['Cache-Control'] = 'private, no-store'
    r['X-Content-Type-Options'] = 'nosniff'
    r['Content-Disposition'] = 'inline; filename="' + re.sub(r'[^\w.\-]', '_', b.nombre) + '"'
    return r


# Borra la boleta y su archivo.
@require_POST
@sin_demo
def quitar_boleta(request, boleta_id):
    b = get_object_or_404(Boleta, usuario=request.user, id=boleta_id)
    b.delete()
    return redirect('movimiento', tx_id=b.movimiento)
