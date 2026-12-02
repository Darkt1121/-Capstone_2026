from django.urls import path

from . import views

urlpatterns = [
    path('entrar/', views.entrar, name='entrar'),
    path('registro/', views.registro, name='registro'),
    path('salir/', views.salir, name='salir'),
    path('clave/olvide/', views.olvide_clave, name='olvide_clave'),
    path('clave/nueva/<uidb64>/<token>/', views.nueva_clave, name='nueva_clave'),
    path('confirmar/', views.confirmar_correo, name='confirmar_correo'),   # el link que llega en el correo
    path('correo/reenviar/', views.reenviar_correo, name='reenviar_correo'),
    path('cuenta/borrar/', views.borrar_usuario, name='borrar_usuario'),
]
