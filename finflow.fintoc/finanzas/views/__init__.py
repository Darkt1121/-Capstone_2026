"""Pantallas de FinFlow. Cada archivo agrupa las vistas de una sección; los cambios se hacen con formularios
(POST + redirect) y los filtros van en la dirección (GET). urls.py las usa como views.<nombre>."""

from .boletas import quitar_boleta, subir_boleta, ver_boleta
from .configuracion import agregar_cuenta, bienvenida
from .inicio import inicio, sii_retencion
from .movimientos import movimiento, movimientos, repetido
from .notificaciones import borrar_notificacion, borrar_notificaciones, notificaciones
from .perfil import perfil, quitar_cuenta
from .plan import BorrarPropio, aportar_meta, guardar_meta, guardar_presupuesto, guardar_regla, plan
from .portada import cambiar_modo, ejemplo, perfil_de_uso, politica, portada
from .proyeccion import guardar_minimo, proyeccion
from .reportes import calendario, reporte
