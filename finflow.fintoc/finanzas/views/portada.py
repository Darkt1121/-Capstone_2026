# Antes de entrar: portada, elección Negocio/Personal, política de privacidad y datos de ejemplo.

from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .. import demo
from ..models import Ajustes
from ..navegacion import MODOS, POLITICA, es_demo, modo_elegido, pantalla_inicial
from ..servicios import graficos
from .comun import volver


# Portada pública. Si ya entró, lo manda a su panel.
def portada(request):
    if request.user.is_authenticated:
        return redirect('inicio' if es_demo(request.user) else pantalla_inicial(request.user))
    if request.GET.get('modo') in MODOS:
        request.session['modo'] = request.GET['modo']
    d = demo.datos_de_ejemplo()
    return render(request, 'finanzas/portada.html', {'d': d, 'modo': modo_elegido(request), 'frase': graficos.frase(d['proj']),
                                                     'grafico': graficos.proyeccion(d, 640, 220)})


# Elección Negocio o Personal antes de crear la cuenta (o para cambiarla en la configuración inicial).
def perfil_de_uso(request):
    if request.method == 'POST':
        modo = request.POST.get('modo')
        if modo in MODOS:
            request.session['modo'] = modo
            if request.user.is_authenticated and not es_demo(request.user):
                Ajustes.objects.update_or_create(usuario=request.user, defaults={'modo': modo})
                return redirect(pantalla_inicial(request.user))
        return redirect('registro')
    return render(request, 'finanzas/perfil_de_uso.html', {'modo': modo_elegido(request)})


# Política de privacidad.
def politica(request):
    return render(request, 'finanzas/politica.html', {'version': '/'.join(reversed(POLITICA.split('-'))),
                                                      'contacto': settings.CONTACT_EMAIL})


# "Probar con datos de ejemplo": entra como el usuario de ejemplo (solo para mirar).
@require_POST
def ejemplo(request):
    modo = request.POST.get('modo') if request.POST.get('modo') in MODOS else 'negocio'
    login(request, demo.usuario(), backend='django.contrib.auth.backends.ModelBackend')
    request.session['modo'] = modo   # después del login, que renueva la sesión
    return redirect('inicio')


# Cambia entre modo Negocio y Personal.
@require_POST
@login_required
def cambiar_modo(request):
    modo = request.POST.get('modo')
    if modo in MODOS:
        if es_demo(request.user):
            request.session['modo'] = modo
        else:
            Ajustes.objects.update_or_create(usuario=request.user, defaults={'modo': modo})
    return volver(request)
