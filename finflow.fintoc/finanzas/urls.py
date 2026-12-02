from django.urls import path

from . import views
from .models import MetaAhorro, Presupuesto, Regla

urlpatterns = [
    path('', views.portada, name='portada'),
    path('perfil-de-uso/', views.perfil_de_uso, name='perfil_de_uso'),
    path('politica/', views.politica, name='politica'),
    path('ejemplo/', views.ejemplo, name='ejemplo'),
    path('modo/', views.cambiar_modo, name='cambiar_modo'),
    path('sii/', views.sii_retencion, name='sii_retencion'),

    path('bienvenida/', views.bienvenida, name='bienvenida'),
    path('cuentas/agregar/', views.agregar_cuenta, name='agregar_cuenta'),
    path('cuentas/<str:clave>/quitar/', views.quitar_cuenta, name='quitar_cuenta'),

    path('inicio/', views.inicio, name='inicio'),
    path('movimientos/', views.movimientos, name='movimientos'),
    path('movimientos/<path:tx_id>/repetido/', views.repetido, name='repetido'),
    path('movimientos/<path:tx_id>/boleta/', views.subir_boleta, name='subir_boleta'),
    path('movimientos/<path:tx_id>/', views.movimiento, name='movimiento'),
    path('boletas/<int:boleta_id>/', views.ver_boleta, name='ver_boleta'),
    path('boletas/<int:boleta_id>/quitar/', views.quitar_boleta, name='quitar_boleta'),

    path('proyeccion/', views.proyeccion, name='proyeccion'),
    path('proyeccion/minimo/', views.guardar_minimo, name='guardar_minimo'),

    path('plan/', views.plan, name='plan'),
    path('plan/presupuestos/', views.guardar_presupuesto, name='guardar_presupuesto'),
    path('plan/presupuestos/<int:pk>/quitar/', views.BorrarPropio.as_view(model=Presupuesto), name='quitar_presupuesto'),
    path('plan/metas/', views.guardar_meta, name='guardar_meta'),
    path('plan/metas/<int:pk>/quitar/', views.BorrarPropio.as_view(model=MetaAhorro), name='quitar_meta'),
    path('plan/metas/<int:meta_id>/aportar/', views.aportar_meta, name='aportar_meta'),
    path('plan/reglas/', views.guardar_regla, name='guardar_regla'),
    path('plan/reglas/<int:pk>/quitar/', views.BorrarPropio.as_view(model=Regla), name='quitar_regla'),

    path('reporte/', views.reporte, name='reporte'),
    path('calendario/', views.calendario, name='calendario'),
    path('perfil/', views.perfil, name='perfil'),
    path('notificaciones/', views.notificaciones, name='notificaciones'),
    path('notificaciones/borrar/', views.borrar_notificaciones, name='borrar_notificaciones'),
    path('notificaciones/<int:notificacion_id>/borrar/', views.borrar_notificacion, name='borrar_notificacion'),
]
