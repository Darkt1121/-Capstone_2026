/* Pantalla de portada (antes de entrar) y pantalla puerta de elección Negocio vs. Personal. */
import { I, fmt, esc, S, SAMPLE, brand, BADGE, getModo } from '../app/estado.js';
import { chart, phrase } from '../graficos/proyeccion.js';
import { FF } from '../logica/index.js';

// Pantalla dedicada justo antes de entrar al Panel: elección clara entre Negocio y Personal.
export function viewModo() {
  const actual = getModo();
  const bIcon = I.briefcase || I.chart;
  return `
  <div class="auth-shell py-4 py-md-5">
    <div class="container" style="max-width:880px">
      <div class="d-flex justify-content-between align-items-center mb-4">
        <button class="btn btn-outline-secondary btn-sm touch-btn" data-act="go-landing">← Volver al inicio</button>
        ${brand()}
      </div>
      <div class="text-center mb-4 fade-up">
        <span class="eyebrow-pill mb-2"><span class="pulse-dot" aria-hidden="true"></span><span>Paso 1 · Personaliza tu cuenta</span></span>
        <h1 class="h2 fw-bold mb-2">¿Cómo quieres usar FinFlow?</h1>
        <p class="text-body-secondary mx-auto mb-0" style="max-width:54ch">Elige tu perfil para activar exactamente las herramientas que necesitas, sin mezclar funciones que no aplican a ti.</p>
      </div>
      <div class="row g-3 g-md-4 fade-up delay-1">
        <div class="col-md-6">
          <div class="card mode-choice-card mode-negocio h-100 ${actual === 'negocio' ? 'selected' : ''}" role="button" tabindex="0" data-act="pick-modo" data-modo="negocio">
            <div class="card-body p-4 d-flex flex-column justify-content-between gap-3">
              <div>
                <div class="d-flex justify-content-between align-items-center mb-3">
                  <span class="mode-choice-icon mode-icon-negocio" aria-hidden="true">${bIcon}</span>
                  <span class="badge ${BADGE.negocio}">Independientes y Pymes</span>
                </div>
                <h2 class="h4 fw-bold mb-2">Negocio</h2>
                <p class="small text-body-secondary mb-3">Emito boletas o cobro a clientes en mi cuenta bancaria y necesito separar mi operación de mis gastos personales.</p>
                <ul class="small text-body-secondary ps-3 mb-0 d-flex flex-column gap-1">
                  <li>Separa cobros de clientes, costos de trabajo y gastos de casa</li>
                  <li>Bolsillo SII Chile 2026 (15,25 %) y utilidad libre real</li>
                  <li>Proyección de caja a 4 semanas, simulador y respaldo de boletas</li>
                </ul>
              </div>
              <span class="btn btn-primary w-100 py-2 mt-2">Continuar con perfil Negocio →</span>
            </div>
          </div>
        </div>

        <div class="col-md-6">
          <div class="card mode-choice-card mode-personal h-100 ${actual === 'personal' ? 'selected' : ''}" role="button" tabindex="0" data-act="pick-modo" data-modo="personal">
            <div class="card-body p-4 d-flex flex-column justify-content-between gap-3">
              <div>
                <div class="d-flex justify-content-between align-items-center mb-3">
                  <span class="mode-choice-icon mode-icon-personal" aria-hidden="true">${I.user}</span>
                  <span class="badge ${BADGE.personal}">Cuentas personales</span>
                </div>
                <h2 class="h4 fw-bold mb-2">Personal</h2>
                <p class="small text-body-secondary mb-3">Quiero organizar mis finanzas personales, controlar mis gastos del mes y proteger mi saldo mínimo.</p>
                <ul class="small text-body-secondary ps-3 mb-0 d-flex flex-column gap-1">
                  <li>Cuánto puedes gastar por día sin tocar tu reserva mínima</li>
                  <li>Presupuestos mensuales, cobros fijos y metas de ahorro</li>
                  <li>Interfaz 100 % personal: sin impuestos SII ni métricas de negocio</li>
                </ul>
              </div>
              <span class="btn btn-info text-dark fw-semibold w-100 py-2 mt-2">Continuar con perfil Personal →</span>
            </div>
          </div>
        </div>
      </div>
      <p class="small text-body-secondary text-center mt-4 mb-0">¿Ya tienes una cuenta creada? <a href="#" data-act="go-auth" data-modo="entrar">Inicia sesión aquí</a>.</p>
    </div>
  </div>`;
}

export function viewLanding() {
  const d = SAMPLE; const a = d.proj.alert;
  const modo = getModo();
  const esPer = modo === 'personal';
  const bIcon = I.briefcase || I.chart;
  return `
  <nav class="navbar navbar-expand glass-bar border-bottom sticky-top">
    <div class="container py-1">
      <span class="navbar-brand mb-0">${brand()}</span>
      <div class="navbar-nav ms-auto align-items-center gap-2 gap-md-3">
        <a class="nav-link small fw-medium d-none d-sm-block" href="#como">Cómo funciona</a>
        <a class="nav-link small fw-medium d-none d-sm-block" href="#privacidad">Privacidad</a>
        <button class="btn btn-outline-secondary btn-sm touch-btn" data-act="go-auth" data-modo="entrar">Iniciar sesión</button>
        <button class="btn btn-primary btn-sm touch-btn d-none d-md-inline-flex align-items-center gap-1" data-act="elegir-perfil">Comenzar gratis</button>
      </div>
    </div>
  </nav>

  <main>
    <div class="landing-hero-wrap border-bottom">
      <header class="container py-4 py-lg-5">
        <div class="row align-items-center g-4 g-lg-5 py-lg-3">
          <div class="col-lg-6 fade-up">
            <div class="eyebrow-pill mb-3">
              <span class="pulse-dot" aria-hidden="true"></span>
              <span>${esPer ? 'Gestión de Finanzas Personales · Chile' : 'Gestión Financiera para Independientes · Chile'}</span>
            </div>
            <h1 class="hero-title mb-3">${esPer ? 'Tu plata personal clara, día a día.' : 'Tu negocio y tu plata, separados.'}</h1>
            <p class="hero-lead text-body-secondary mb-3">${esPer
              ? 'Conecta tu banco en lectura segura o sube tu cartola. FinFlow calcula cuánto puedes gastar por día, controla tus presupuestos y te alerta antes de bajar de tu mínimo.'
              : 'Conecta tu banco en lectura segura o sube tu cartola. FinFlow separa cobros de clientes y gastos personales, calcula tu reserva SII y proyecta tu caja a 4 semanas.'}</p>

            <div class="mb-4">
              <div class="small fw-semibold text-body-secondary mb-2">Elige tu perfil para comenzar:</div>
              <div class="row g-2" role="group" aria-label="Elegir enfoque Negocio o Personal">
                <div class="col-sm-6">
                  <button type="button" class="landing-mode-pill pill-negocio w-100 text-start ${!esPer ? 'active' : ''}" data-act="landing-modo" data-modo="negocio" aria-pressed="${!esPer}">
                    <span class="icon" aria-hidden="true">${bIcon}</span>
                    <span>
                      <strong class="d-block">Negocio / Independiente</strong>
                      <small class="text-body-secondary">Clientes, costos y SII 15,25 %</small>
                    </span>
                  </button>
                </div>
                <div class="col-sm-6">
                  <button type="button" class="landing-mode-pill pill-personal w-100 text-start ${esPer ? 'active' : ''}" data-act="landing-modo" data-modo="personal" aria-pressed="${esPer}">
                    <span class="icon" aria-hidden="true">${I.user}</span>
                    <span>
                      <strong class="d-block">Personal</strong>
                      <small class="text-body-secondary">Gastos del mes, metas y margen</small>
                    </span>
                  </button>
                </div>
              </div>
            </div>

            <div class="d-grid gap-2 d-sm-flex mb-4">
              <button class="btn btn-primary btn-lg px-4" data-act="elegir-perfil">Comenzar ahora →</button>
              <button class="btn btn-outline-secondary btn-lg px-4" data-act="go-auth" data-modo="entrar">Iniciar sesión</button>
            </div>
            <div class="d-flex flex-wrap gap-3 pt-1 small text-body-secondary">
              <span class="d-inline-flex align-items-center gap-2"><span class="icon text-primary-emphasis" aria-hidden="true">${I.lock}</span>Sin pedir tu clave bancaria</span>
              <span class="d-inline-flex align-items-center gap-2"><span class="icon text-primary-emphasis" aria-hidden="true">${I.shield}</span>Exportas o borras todo en 1 clic</span>
            </div>
          </div>

          <div class="col-lg-6 fade-up delay-1">
            <div class="demo-window">
              <div class="demo-topbar d-flex flex-wrap justify-content-between align-items-center gap-2">
                <div class="d-flex align-items-center gap-2">
                  <span class="win-dots" aria-hidden="true"><i></i><i></i><i></i></span>
                  <span class="small text-body-secondary fw-medium ms-1">${esPer ? 'Panel Personal · Proyección activa' : 'Panel Negocio · Liquidez consolidada'}</span>
                </div>
                <span class="badge ${esPer ? BADGE.personal : BADGE.negocio}">${esPer ? 'Perfil Personal' : 'Perfil Negocio'}</span>
              </div>
              <div class="p-3 p-sm-4">
                <div class="d-flex flex-wrap justify-content-between align-items-end gap-2 mb-3">
                  <div>
                    <div class="small text-body-secondary">Saldo consolidado en ${d.bals.length} cuentas</div>
                    <div class="display-6 fw-bold num mb-0">${fmt(d.total)}</div>
                  </div>
                  <div class="d-flex flex-wrap gap-1">
                    ${d.bals.map((b) => `<span class="badge badge-internal num fw-medium">${esc(b.name)} · ${fmt(b.balance)}</span>`).join('')}
                  </div>
                </div>
                <div class="chart-wrap landing-chart">${chart(d, { w: 640, h: 220, noDrag: true })}</div>
                <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mt-3 pt-2 border-top small text-body-secondary">
                  <div class="legend d-flex flex-wrap gap-3">
                    <span class="d-inline-flex align-items-center gap-1"><i style="background:var(--accent)"></i>Saldo probable</span>
                    <span class="d-inline-flex align-items-center gap-1"><i style="background:var(--accent);opacity:.35;height:8px"></i>Rango</span>
                    <span class="d-inline-flex align-items-center gap-1"><i style="background:var(--danger)"></i>Tu mínimo</span>
                  </div>
                  <span class="faint">Toca o pasa el cursor por cada semana</span>
                </div>
                <p class="small text-body-secondary mt-2 mb-0">${esc(phrase(d.proj))}</p>
              </div>
              ${a ? `<div class="card-footer small nota nota-warning rounded-0 border-0 border-top"><strong>Alerta temprana · Semana del ${FF.shortDate(a.start)}:</strong> podrías bajar de tu mínimo y llegar a <strong class="num">${fmt(a.amount)}</strong> (${a.daysCovered} días de gastos personales).</div>` : ''}
            </div>
          </div>
        </div>
      </header>
    </div>

    <section class="bg-body-tertiary border-bottom py-section" id="como">
      <div class="container">
        <div class="row justify-content-between align-items-end mb-4 g-3 fade-up">
          <div class="col-lg-7">
            <div class="step-num mb-1">Flujo simple</div>
            <h2 class="h1 fw-bold mb-2">Cómo funciona</h2>
            <p class="text-body-secondary mb-0">Lo configuras en un par de minutos desde el computador y luego consultas tu margen diario desde el celular.</p>
          </div>
        </div>
        <div class="row g-4">
          <div class="col-md-4 fade-up delay-1">
            <div class="card card-lift h-100">
              <div class="card-body p-4 d-flex flex-column gap-3">
                <div class="d-flex justify-content-between align-items-center">
                  <span class="step-badge" aria-hidden="true">${I.upload}</span>
                  <span class="step-num">Paso 01</span>
                </div>
                <div>
                  <h3 class="h5 fw-bold mb-2">Subes tu cartola o conectas</h3>
                  <p class="text-body-secondary mb-0">Importa el archivo Excel, CSV o PDF desde tu banco, o conéctalo con Fintoc en modo solo lectura sin compartir tu clave.</p>
                </div>
              </div>
            </div>
          </div>
          <div class="col-md-4 fade-up delay-2">
            <div class="card card-lift h-100">
              <div class="card-body p-4 d-flex flex-column gap-3">
                <div class="d-flex justify-content-between align-items-center">
                  <span class="step-badge" aria-hidden="true">${I.list}</span>
                  <span class="step-num">Paso 02</span>
                </div>
                <div>
                  <h3 class="h5 fw-bold mb-2">Separa negocio y personal</h3>
                  <p class="text-body-secondary mb-0">Cada movimiento explica por qué se clasificó así. Si corriges uno con un toque, FinFlow aprende la regla para ese comercio.</p>
                </div>
              </div>
            </div>
          </div>
          <div class="col-md-4 fade-up delay-3">
            <div class="card card-lift h-100">
              <div class="card-body p-4 d-flex flex-column gap-3">
                <div class="d-flex justify-content-between align-items-center">
                  <span class="step-badge" aria-hidden="true">${I.chart}</span>
                  <span class="step-num">Paso 03</span>
                </div>
                <div>
                  <h3 class="h5 fw-bold mb-2">Proyecta 4 semanas y te avisa</h3>
                  <p class="text-body-secondary mb-0">Calcula el rango probable de tu caja frente a tu saldo mínimo y te alerta con anticipación, en pesos y en días cubiertos.</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="container py-section">
      <div class="row align-items-center g-4 g-lg-5">
        <div class="col-lg-5 fade-up">
          <div class="step-num mb-1">Claridad contable</div>
          <h2 class="h1 fw-bold mb-3">Cuánto ganaste de verdad</h2>
          <p class="text-body-secondary mb-3">Mover plata desde tu cuenta del negocio a tu CuentaRUT no es una venta nueva. FinFlow detecta los traspasos entre tus propias cuentas por tu nombre y los excluye automáticamente.</p>
          <div class="subtile d-flex align-items-center justify-content-between gap-3 small">
            <div>
              <span class="badge badge-internal mb-1">Entre tus cuentas</span>
              <div class="text-body-secondary">Traspaso propio detectado → no infla tus ingresos</div>
            </div>
            <span class="num fw-semibold text-decoration-line-through text-body-secondary text-nowrap">${fmt(d.month.internal)}</span>
          </div>
        </div>
        <div class="col-lg-7 fade-up delay-1">
          <div class="card card-lift">
            <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">
              <span>Cierre mensual · ${FF.monthName(d.ym)}</span>
              <span class="small text-body-secondary fw-normal">Conciliación automática</span>
            </div>
            <div class="card-body p-4">
              <div class="row g-3">
                <div class="col-12 col-sm-6">
                  <div class="subtile subtile-negocio h-100">
                    <span class="badge ${BADGE.negocio}">Negocio</span>
                    <div class="fs-2 fw-bold num mt-2">${fmt(d.month.utilidad)}</div>
                    <div class="small text-body-secondary">Utilidad neta del mes</div>
                    <div class="small text-body-secondary num mt-2 pt-2 border-top">+${fmt(d.month.ingreso_negocio)} ingresos · −${fmt(d.month.gasto_operacional)} costos</div>
                  </div>
                </div>
                <div class="col-12 col-sm-6">
                  <div class="subtile subtile-personal h-100">
                    <span class="badge ${BADGE.personal}">Personal</span>
                    <div class="fs-2 fw-bold num mt-2">${fmt(d.month.gasto_personal)}</div>
                    <div class="small text-body-secondary">Gastos de vida del mes</div>
                    <div class="small text-body-secondary num mt-2 pt-2 border-top">Separados al 100 % de tu operación</div>
                  </div>
                </div>
              </div>
              <div class="alert alert-info small mt-3 mb-0 py-2 px-3">
                <strong class="num">${fmt(d.month.internal)}</strong> movidos entre sus propias cuentas quedaron fuera del cálculo para no distorsionar la utilidad.
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="container pb-5" id="privacidad">
      <div class="card p-4 p-lg-5 fade-up">
        <div class="row align-items-center justify-content-between mb-4 g-2">
          <div class="col-lg-8">
            <div class="step-num mb-1">Seguridad y transparencia</div>
            <h2 class="h2 fw-bold mb-1">Tus datos financieros son tuyos</h2>
            <p class="text-body-secondary mb-0">Diseñado bajo los estándares de la ley chilena de protección de datos personales (Ley N° 21.719).</p>
          </div>
          <div class="col-lg-auto">
            <button class="btn btn-outline-secondary btn-sm touch-btn" data-act="politica">Leer política completa</button>
          </div>
        </div>
        <div class="row g-3">
          <div class="col-md-4">
            <div class="subtile h-100">
              <div class="d-flex align-items-center gap-2 fw-semibold mb-2"><span class="icon text-primary-emphasis" aria-hidden="true">${I.lock}</span>Cero claves bancarias</div>
              <p class="small text-body-secondary mb-0">Nunca pedimos ni vemos tu clave del banco. Subes tu cartola directo en el navegador o usas Fintoc en modo solo lectura.</p>
            </div>
          </div>
          <div class="col-md-4">
            <div class="subtile h-100">
              <div class="d-flex align-items-center gap-2 fw-semibold mb-2"><span class="icon text-primary-emphasis" aria-hidden="true">${I.shield}</span>Consentimiento expreso</div>
              <p class="small text-body-secondary mb-0">No vendemos tus datos ni mostramos publicidad. Si usas el asistente opcional, solo recibe totales anónimos sin RUT ni nombres.</p>
            </div>
          </div>
          <div class="col-md-4">
            <div class="subtile h-100">
              <div class="d-flex align-items-center gap-2 fw-semibold mb-2"><span class="icon text-primary-emphasis" aria-hidden="true">${I.trash}</span>Control y borrado inmediato</div>
              <p class="small text-body-secondary mb-0">Desde tu Perfil puedes descargar todos tus movimientos clasificados en CSV o eliminar tu cuenta y su historial al instante.</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="container pb-5">
      <div class="cta-banner card-lift p-4 p-md-5 text-center fade-up">
        <h2 class="h2 fw-bold mb-2">Toma el control de tus finanzas hoy mismo</h2>
        <p class="text-body-secondary mx-auto mb-4" style="max-width:52ch">Elige tu perfil Personal o Negocio, sincroniza o sube tu cartola bancaria en un par de minutos y proyecta tu saldo con anticipación.</p>
        <div class="d-grid gap-2 d-sm-inline-flex justify-content-center">
          <button class="btn btn-primary btn-lg px-4" data-act="elegir-perfil">Crear mi cuenta gratis →</button>
          <button class="btn btn-outline-secondary btn-lg px-4" data-act="go-auth" data-modo="entrar">Iniciar sesión</button>
        </div>
      </div>
    </section>
  </main>

  <footer class="border-top py-4 bg-body-tertiary">
    <div class="container d-flex flex-wrap justify-content-between align-items-center gap-2 small text-body-secondary">
      <div class="d-flex align-items-center gap-2">${brand()}<span class="ms-1">· Gestión y proyección financiera en Chile</span></div>
      <span>© 2026 FinFlow · <a href="#" data-act="politica">Política de privacidad</a></span>
    </div>
  </footer>`;
}
