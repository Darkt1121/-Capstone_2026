from django.urls import path

from . import views

urlpatterns = [
    path('asistente/', views.asistente, name='asistente'),
    path('asistente/panel/', views.panel, name='panel_asistente'),
    path('asistente/preguntar/', views.preguntar, name='preguntar'),
    path('asistente/aplicar/<int:idx>/', views.aplicar, name='aplicar_accion'),
    path('asistente/limpiar/', views.limpiar, name='limpiar_asistente'),
    path('fintoc/conectar/', views.fintoc_conectar, name='fintoc_conectar'),
    path('fintoc/listo/', views.fintoc_listo, name='fintoc_listo'),
    path('fintoc/actualizar/', views.fintoc_actualizar, name='fintoc_actualizar'),
    path('fintoc/desvincular/', views.fintoc_desvincular, name='fintoc_desvincular'),
]
