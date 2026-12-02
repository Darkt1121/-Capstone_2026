# FinFlow

Página para trabajadores independientes: junta los movimientos de tus cuentas, separa lo del
negocio de lo personal y proyecta tu saldo a 4 semanas para avisarte antes de quedar corto.

Los movimientos entran de dos formas:
- subiendo la cartola del banco (Excel `.xlsx`, CSV o el PDF de BancoEstado o MACHBANK, aunque tenga clave), o
- conectando el banco con Fintoc en modo solo lectura (nunca se pide la clave del banco); se traen los últimos 90 días.

## Cómo correrlo
Necesitas Docker Desktop.

1. Copia `.env.example` como `.env`. Inventa una contraseña para la base de datos
   (`POSTGRES_PASSWORD`) y una clave secreta larga para Django (`DJANGO_SECRET_KEY`).
2. `docker compose up -d --build` enciende la base de datos y la página. Al partir, Django crea
   o actualiza las tablas solo (`python manage.py migrate`). En Windows también sirve
   `iniciar.bat` (doble clic).
3. Abre http://localhost:3000.

Para revisar los datos existe el panel de administración de Django en http://localhost:3000/admin
(se crea un usuario administrador con `docker compose exec web python manage.py createsuperuser`).

Opcional, en el `.env`:
- **Conectar un banco**: llaves de **modo prueba** de https://app.fintoc.com (`sk_test_...` y
  `pk_test_...`). Sin llaves la página funciona igual, solo con cartolas.
- **Correos** (confirmación de cuenta y recuperar contraseña): datos SMTP de Brevo en `EMAIL_HOST`,
  `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` y `EMAIL_FROM`. Sin ellos, los correos se ven en el registro del servidor.
- **Asistente**: `GROQ_API_KEY` de https://console.groq.com. Sin llave, el asistente no aparece.
- **Contacto de la política de privacidad**: `CONTACT_EMAIL`.

Para verla rápido sin crear cuenta, usa "Probar con datos de ejemplo" en la portada (solo para mirar).
El usuario de ejemplo se crea solo la primera vez; para dejarlo como nuevo:
`docker compose exec web python manage.py crear_demo`.

## Qué tiene
- **Inicio**: saldo total, cuánto puedes gastar por día, alerta si vas a bajar de tu mínimo,
  resumen del mes, negocio vs. personal y gastos por categoría.
- **Movimientos**: lista con buscador y filtros. Cada movimiento dice por qué se clasificó así
  y se puede corregir; la corrección se aplica a los demás movimientos del mismo comercio.
- **Proyección**: saldo probable de las próximas 4 semanas, pagos fijos que vienen y tu mínimo.
- **Calendario**: cuánto gastaste cada día del mes.
- **Perfil**: cuentas conectadas, exportar los datos en CSV y borrar todo.
- **Asistente** (opcional, panel al costado): preguntas en español sobre tus números, respondidas por la
  IA de Groq; puede crear presupuestos y metas, cambiar el mínimo o simular escenarios con un botón.
  Solo recibe un resumen ya calculado, sin nombres de personas ni RUT.
- **Privacidad**: política de privacidad y consentimiento expreso, con la versión aceptada y la
  fecha guardadas. Límite de intentos de contraseña.
- **Plan**: presupuestos por categoría con aviso al 80 % y al 100 %, metas de ahorro que se
  comparan con lo que sobra cada mes y con la proyección, y reglas propias de categorías.
- **Reporte negocio vs. personal** por mes, listo para imprimir o guardar en PDF.
- **Próximos cobros**: recordatorio de los pagos fijos de los próximos 7 días, con aviso si un
  cobro fijo cambió de precio.
- **Comercio y boletas**: cada movimiento muestra el comercio ("PAGO JUMBO LAS CONDES 123" es
  "Jumbo") y se le puede adjuntar la boleta (PDF, JPG o PNG).
- **Posibles repetidos**: mismo monto, ±1 día y otra cuenta; el usuario decide si juntarlos.
- Modo claro y oscuro.

## Cómo está hecho
Es un proyecto Django 5.2 completo (modelo, vista y plantilla): cada pantalla es una vista con su
plantilla, los cambios se hacen con formularios (POST y redirect) y los filtros van en la dirección.
No hay rutas `/api` ni HTML armado con JavaScript.

- `config/`: la configuración y las direcciones.
- `usuarios/`: el usuario (entra con su correo), registro, entrar, salir, confirmación del correo,
  recuperar la contraseña y el límite de intentos.
- `finanzas/`: los modelos (`ajustes`, `cuentas`, `movimientos`, `reglas`, `presupuestos`, `metas`,
  `boletas`, `notificaciones`, `conexiones_bancarias`), las vistas de cada pantalla y:
  - `servicios/`: los cálculos en Python, un archivo por tema (`clasificacion`, `traspasos`,
    `movimientos`, `proyeccion`, `plan`, `salud`, `avisos`, `graficos`); `situacion.py` junta todo lo
    que muestran las pantallas.
  - `lectores/`: lectura de cartolas en el servidor (CSV, Excel `.xlsx` con openpyxl y PDF con clave
    con pdfplumber). El archivo se lee en memoria y no se guarda; la clave del PDF solo se usa para abrirlo.
  - `fixtures/`: las cartolas ficticias de ejemplo.
- `integraciones/`: Fintoc (conectar el banco en solo lectura) y el asistente (Groq), que se abre como
  panel al costado de cada pantalla.
- `templates/` y `static/`: las plantillas y los estilos (`css/finflow.css` sobre Bootstrap 5.3). El
  único JavaScript es el botón de modo claro/oscuro y `fintoc.js`, que abre el widget de Fintoc.
- Los gráficos son SVG en la plantilla, con los puntos calculados en Python.
- La clasificación y la proyección se guardan ya calculadas (caché) y se reusan mientras los datos no
  cambien: con 21 mil movimientos, una página tarda 0,04 s en vez de 1 s.
- Las boletas son archivos (`FileField`) en el volumen `boletas`; solo las ve su dueño.
- Los límites de intentos usan django-ratelimit.

```
Navegador --(widget de Fintoc)--> Fintoc
   | exchange_token (formulario)
   v
Django --(llave secreta + link_token)--> api.fintoc.com
   | movimientos {fecha, descripción, monto}
   v
PostgreSQL -> finanzas/servicios -> plantillas (resumen, proyección, calendario...)
```

La llave secreta de Fintoc, la de Groq y el `link_token` se quedan en el servidor.

## Pruebas
`docker compose run --rm web python manage.py test`

Además de las pantallas, las cuentas y la seguridad, las pruebas comparan los cálculos con los de la
versión anterior de la página: `finanzas/tests/datos/oraculo.json` tiene los resultados que daba el
JavaScript original con los mismos datos, y Python tiene que dar exactamente lo mismo.

## Pendiente
- Llaves `live` de Fintoc (requiere aprobación) y HTTPS.
- Para publicarla: un servidor de producción (gunicorn) en vez del de desarrollo de Django, servir los
  estilos con whitenoise o un servidor web, y una caché compartida (Redis o la de base de datos).

