# Historial de notificaciones (los avisos del panel que se fueron guardando).

from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from ..models import Notificacion
from ..navegacion import con_datos, es_demo, sin_demo, sit_de
from ..servicios import avisos
from .comun import guardar_avisos

NIVELES = {'info': ('text-bg-info', 'Dato'), 'warning': ('text-bg-warning', 'Atención'), 'danger': ('text-bg-danger', 'Importante')}


# Historial de avisos; al abrirlo quedan como leídos.
@con_datos
def notificaciones(request):
    if es_demo(request.user):
        sit = sit_de(request)
        lista = [{**n, 'id': None, 'leida': True} for n in sit.get('avisos', [])]
    else:
        guardar_avisos(request, sit_de(request))
        lista = list(request.user.notificaciones.filter(borrada=False).order_by('-creada', '-id')
                     .values('id', 'clave', 'nivel', 'titulo', 'texto', 'creada', 'leida')[:avisos.MAXIMO])
        request.user.notificaciones.filter(leida=False).update(leida=True)
    for n in lista:
        n['badge'] = NIVELES.get(n['nivel'], NIVELES['info'])
        tipo, tab, texto = avisos.accion(n['clave'])[:3]
        n['accion'] = {'tab': tab, 'texto': texto, 'tipo': tipo}
    return render(request, 'finanzas/notificaciones.html', {'lista': lista})


# Borra una notificación.
@require_POST
@sin_demo
def borrar_notificacion(request, notificacion_id):
    Notificacion.objects.filter(usuario=request.user, id=notificacion_id).update(borrada=True)
    return redirect('notificaciones')


# Borra todas las notificaciones.
@require_POST
@sin_demo
def borrar_notificaciones(request):
    Notificacion.objects.filter(usuario=request.user).update(borrada=True)
    return redirect('notificaciones')
