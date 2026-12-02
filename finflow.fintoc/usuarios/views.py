# Cuentas de usuario: crear cuenta, entrar, salir, confirmar el correo, recuperar la contraseña y borrar todo.

from django.contrib import admin, messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.http import require_POST

from finanzas.models import Ajustes
from finanzas.navegacion import pantalla_inicial, es_demo, modo_elegido

from . import correos, limites
from .forms import EntrarForm, NuevaClaveForm, OlvideForm, RegistroForm
from .models import Usuario

BACKEND = 'django.contrib.auth.backends.ModelBackend'


# Crear cuenta y enviar el correo de confirmación.
def registro(request):
    form = RegistroForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            limites.limitar(request, 'registro', 5, 60 * 60, 'Ya se crearon varias cuentas desde aquí. Prueba de nuevo en una hora.')
        except limites.Limite as e:
            form.add_error(None, str(e))
        else:
            datos = form.cleaned_data
            u = Usuario.objects.create_user(datos['email'], datos['clave'], nombre=datos['nombre'])
            # Se conserva el perfil (Negocio o Personal) elegido antes de crear la cuenta.
            Ajustes.objects.create(usuario=u, titular=u.nombre, modo=modo_elegido(request))
            login(request, u, backend=BACKEND)
            correos.enviar_confirmacion(request, u)   # si falla, la cuenta igual queda creada
            return redirect('bienvenida')
    return render(request, 'usuarios/registro.html', {'form': form, 'modo': modo_elegido(request)})


# Iniciar sesión, con límite de intentos fallidos.
def entrar(request):
    form = EntrarForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        email = form.cleaned_data['email']
        llave = 'intentos:' + email + '|' + limites.direccion(request)
        if limites.bloqueado(llave):
            form.add_error(None, 'Demasiados intentos. Espera unos minutos y vuelve a probar.')
        else:
            u = authenticate(request, email=email, password=form.cleaned_data['clave'][:200])
            if not u:
                limites.fallo(llave)
                form.add_error(None, 'Correo o contraseña incorrectos.')
            else:
                limites.limpiar(llave)
                login(request, u)   # Django crea un identificador de sesión nuevo al entrar
                return redirect(pantalla_inicial(u))
    return render(request, 'usuarios/entrar.html', {'form': form})


# Cerrar sesión.
@require_POST
def salir(request):
    logout(request)
    return redirect('portada')


# Responde siempre lo mismo, exista o no la cuenta, para que nadie pueda averiguar qué correos tienen cuenta.
def olvide_clave(request):
    form = OlvideForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            limites.limitar(request, 'olvide-clave', 5, 60 * 60, 'Pediste varios links seguidos. Revisa tu correo (también spam) o prueba en una hora.')
        except limites.Limite as e:
            form.add_error(None, str(e))
        else:
            u = Usuario.objects.filter(email=form.cleaned_data['email'], is_active=True).first()
            if u and not es_demo(u):
                correos.enviar_recuperacion(request, u)
            messages.success(request, 'Si hay una cuenta con ese correo, te enviamos un link para crear una contraseña nueva. Revisa también spam.')
            return redirect('olvide_clave')
    return render(request, 'usuarios/olvide.html', {'form': form})


# Guarda la contraseña nueva si el link es válido. Al cambiarla, Django cierra las otras sesiones y el link
# deja de servir. La cuenta queda confirmada (el correo es suyo).
def nueva_clave(request, uidb64, token):
    try:
        u = Usuario.objects.filter(pk=int(force_str(urlsafe_base64_decode(uidb64))), is_active=True).first()
    except (ValueError, TypeError, OverflowError):
        u = None
    valido = bool(u) and default_token_generator.check_token(u, token)
    form = NuevaClaveForm(request.POST or None)
    if request.method == 'POST':
        try:
            limites.limitar(request, 'nueva-clave', 10, 60 * 60, 'Demasiados intentos. Prueba de nuevo en un rato.')
        except limites.Limite as e:
            form.add_error(None, str(e))
        else:
            if not valido:
                form.add_error(None, 'Este link ya no sirve. Pide uno nuevo desde "¿Olvidaste tu contraseña?".')
            elif form.is_valid():
                u.set_password(form.cleaned_data['clave'])
                u.correo_confirmado = True
                u.save(update_fields=['password', 'correo_confirmado'])
                login(request, u, backend=BACKEND)
                return redirect(pantalla_inicial(u))
    return render(request, 'usuarios/nueva_clave.html', {'form': form, 'valido': valido})


# El link del correo: si el código es válido, la cuenta queda confirmada.
def confirmar_correo(request):
    datos = correos.leer_token(str(request.GET.get('t') or ''))
    u = Usuario.objects.filter(pk=datos[0], email=datos[1]).first() if datos else None
    if not u:
        messages.warning(request, 'Ese link ya no sirve. Entra a tu cuenta y pide otro desde tu Perfil.')
        return redirect('portada')
    if not u.correo_confirmado:
        u.correo_confirmado = True
        u.save(update_fields=['correo_confirmado'])
    messages.success(request, '¡Listo! Tu cuenta quedó confirmada.')
    return redirect('portada')


# Vuelve a enviar el correo de confirmación (hasta 3 veces por hora).
@require_POST
@login_required
def reenviar_correo(request):
    u = request.user
    if u.correo_confirmado:
        messages.info(request, 'Tu correo ya estaba confirmado.')
    else:
        try:
            limites.limitar(request, 'reenviar-correo', 3, 60 * 60, 'Ya te enviamos varios correos. Revisa tu bandeja de spam o prueba en una hora.')
            if correos.enviar_confirmacion(request, u):
                messages.success(request, f'Te enviamos el link de nuevo a {u.email}.')
            else:
                messages.error(request, 'No pudimos enviar el correo. Inténtalo de nuevo en un rato.')
        except limites.Limite as e:
            messages.error(request, str(e))
    return redirect('perfil')


# Borra al usuario. Sus cuentas, movimientos, ajustes, boletas, etc. se van con él (CASCADE).
@require_POST
@login_required
def borrar_usuario(request):
    u = request.user
    if es_demo(u):
        logout(request)
        return redirect('portada')
    logout(request)
    u.delete()
    messages.success(request, 'Borramos tu cuenta y todos tus datos.')
    return redirect('portada')


# Login del panel de administración con el mismo límite: 5 intentos malos desde la misma dirección bloquean 15 minutos.
def entrar_admin(request):
    llave = 'intentos-admin:' + limites.direccion(request)
    if request.method == 'POST' and limites.bloqueado(llave):
        return HttpResponse('Demasiados intentos. Espera unos minutos y vuelve a probar.', status=429, content_type='text/plain; charset=utf-8')
    respuesta = admin.site.login(request)
    if request.method == 'POST':
        if request.user.is_authenticated and request.user.is_staff:
            limites.limpiar(llave)
        else:
            limites.fallo(llave)
    return respuesta
