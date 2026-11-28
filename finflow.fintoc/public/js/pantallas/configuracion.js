/* Configuración inicial: enfoque (Negocio o Personal), titular, consentimiento y primera cartola. */
import { I, esc, FINTOC, S, brand, panel, getModo } from '../app/estado.js';
import { PDF } from '../app/importar.js';
import { FF } from '../logica/index.js';

export const GUIDES = {
  'BancoEstado CuentaRUT': ['Entra a la web de BancoEstado con tu RUT.', 'Abre CuentaRUT › Movimientos o Cartola.', 'Elige el período y descarga en PDF, Excel o CSV.'],
  'Mercado Pago': ['Entra a Mercado Pago desde el computador.', 'Ve a Actividad › Descargar reportes.', 'Elige el período y descarga en Excel o CSV.'],
  'Banco de Chile': ['Entra a tu banco en línea.', 'Busca Cuentas › Movimientos o Cartola.', 'Descarga en Excel o CSV.'],
  'Santander': ['Entra a tu banco en línea.', 'Busca Cuentas › Movimientos o Cartola.', 'Descarga en Excel o CSV.'],
  'MACH': ['MACHBANK te manda la cartola de cada mes en PDF a tu correo.', 'Descarga ese PDF.', 'Si tiene clave, te la pedimos al subirlo.'],
  'Otro banco': ['Descarga tus movimientos en Excel o CSV.', 'Necesitamos al menos fecha, descripción y monto.'],
};
export const stepBar = (n) => `<div class="d-flex justify-content-between align-items-center mb-2"><span class="small text-body-secondary fw-medium">Paso ${n} de 2</span>${brand()}</div><div class="progress mb-4" style="height:7px" role="progressbar" aria-label="Paso ${n} de 2" aria-valuenow="${n}" aria-valuemin="0" aria-valuemax="2"><div class="progress-bar" style="width:${n * 50}%"></div></div>`;

export function viewOnboard() {
  const modo = getModo();
  const bIcon = I.briefcase || I.chart;
  if (S.step === 1) {
    return panel(`<div class="card"><div class="card-body p-4 p-sm-5">
      ${stepBar(1)}
      <h1 class="h3 fw-bold mb-2">Antes de empezar</h1>
      <p class="small text-body-secondary mb-4">Elige cómo quieres usar tu panel y confirma el nombre del titular de tus cartolas.</p>
      <form data-form="holder">
        <div class="mb-3">
          <label class="form-label small">¿Para qué usarás FinFlow?</label>
          <div class="row g-2" role="group" aria-label="Enfoque del panel">
            <div class="col-6">
              <button type="button" class="landing-mode-pill pill-negocio w-100 text-start ${modo === 'negocio' ? 'active' : ''}" data-act="onboard-modo" data-modo="negocio" aria-pressed="${modo === 'negocio'}">
                <span class="icon" aria-hidden="true">${bIcon}</span>
                <span><strong class="d-block">Negocio</strong><small class="text-body-secondary">Independiente / SII</small></span>
              </button>
            </div>
            <div class="col-6">
              <button type="button" class="landing-mode-pill pill-personal w-100 text-start ${modo === 'personal' ? 'active' : ''}" data-act="onboard-modo" data-modo="personal" aria-pressed="${modo === 'personal'}">
                <span class="icon" aria-hidden="true">${I.user}</span>
                <span><strong class="d-block">Personal</strong><small class="text-body-secondary">Gastos y ahorro</small></span>
              </button>
            </div>
          </div>
        </div>
        <div class="mb-3">
          <label class="form-label small" for="holder">Tu nombre tal como aparece en tu cartola</label>
          <input class="form-control" id="holder" required minlength="3" value="${esc(S.holder)}" placeholder="Ej: Valentina Rojas Fuentes" autocomplete="name">
          <div class="form-text">Lo usamos exclusivamente para reconocer transferencias entre tus cuentas.</div>
        </div>
        <div class="subtile mb-4">
          <div class="form-check mb-0">
            <input class="form-check-input" type="checkbox" id="consent" ${S.consent ? 'checked' : ''} required>
            <label class="form-check-label small text-body-secondary" for="consent">Leí la <a href="#" data-act="politica">política de privacidad</a> y autorizo expresamente a FinFlow a guardar y analizar los movimientos de las cartolas que yo suba o del banco que yo conecte (a través de Fintoc, solo lectura), para clasificarlos y proyectar mi saldo. Sé que son datos sobre mi situación económica. FinFlow no ve ni guarda mi clave bancaria. Puedo exportar o borrar mis datos y retirar esta autorización cuando quiera. El asistente usa un servicio externo de IA en Estados Unidos y solo recibe un resumen de mis números, sin nombres ni RUT.</label>
          </div>
        </div>
        <button class="btn btn-primary w-100 py-2" type="submit">Continuar al paso 2 →</button>
      </form>
    </div></div>`);
  }
  const full = S.accounts.length >= 3;
  const msg = S.importMsg ? `<div class="alert ${S.importMsg.ok ? 'alert-success' : 'alert-danger'} small" role="status">${esc(S.importMsg.text)}</div>` : '';
  return panel(`<div class="card"><div class="card-body p-4 p-sm-5">
    ${stepBar(2)}
    <h1 class="h3 fw-bold mb-1">Conecta o sube tu cartola</h1>
    <p class="small text-body-secondary mb-4">Puedes agregar hasta 3 cuentas, por ejemplo CuentaRUT y Mercado Pago.</p>
    ${S.accounts.length ? `<ul class="list-group mb-4">${S.accounts.map((a) => `<li class="list-group-item d-flex justify-content-between align-items-center"><div><strong>${esc(a.name)}</strong><div class="small text-body-secondary num">${a.rows.length} movimientos · hasta el ${FF.shortDate(a.rows[a.rows.length - 1].date)}</div></div><span class="badge badge-negocio">Lista</span></li>`).join('')}</ul>` : ''}
    ${(!full && FINTOC.enabled) ? `<div class="subtile subtile-negocio mb-4">
      <div class="d-flex justify-content-between align-items-center mb-1">
        <h2 class="h6 fw-bold mb-0">Conexión bancaria directa (Fintoc)</h2>
        <span class="badge badge-negocio">Solo lectura</span>
      </div>
      <p class="small text-body-secondary mb-3">Sincroniza tu banco sin entregar tu clave a FinFlow: te autenticas directo en el widget cifrado de Fintoc.</p>
      <button class="btn btn-primary w-100" data-act="fintoc-connect" ${FINTOC.busy ? 'disabled' : ''}>${FINTOC.busy ? 'Conectando…' : 'Conectar mi banco'}</button>
      <div class="form-text">¿Prefieres subir tu archivo? Hazlo manualmente aquí abajo.</div>
    </div>` : (!full ? `<div class="subtile subtile-negocio mb-4">
      <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-1">
        <h2 class="h6 fw-bold mb-0">Sincronización bancaria directa</h2>
        <span class="badge badge-negocio">Lectura segura</span>
      </div>
      <p class="small text-body-secondary mb-3">Vincula tu cuenta en modo solo lectura sin entregar tu clave bancaria, o sube el archivo descargado desde tu banco más abajo.</p>
      <div class="row g-2">
        <div class="col-sm-6"><button type="button" class="btn btn-outline-primary btn-sm w-100 touch-btn" data-act="fintoc-sandbox" data-tipo="rut" ${FINTOC.busy ? 'disabled' : ''}>${FINTOC.busy ? 'Sincronizando…' : 'Vincular BancoEstado CuentaRUT'}</button></div>
        <div class="col-sm-6"><button type="button" class="btn btn-outline-secondary btn-sm w-100 touch-btn" data-act="fintoc-sandbox" data-tipo="mp" ${FINTOC.busy ? 'disabled' : ''}>${FINTOC.busy ? 'Sincronizando…' : 'Vincular Mercado Pago'}</button></div>
      </div>
    </div>` : '')}
    ${full ? '' : `
    <label class="form-label small">¿De qué banco es tu archivo?</label>
    <div class="row row-cols-2 g-2 mb-3">${Object.keys(GUIDES).map((b) => `<div class="col"><button class="btn btn-outline-secondary btn-sm w-100 text-start touch-btn ${S.bank === b ? 'active' : ''}" data-act="bank" data-bank="${esc(b)}" aria-pressed="${S.bank === b}">${esc(b)}</button></div>`).join('')}</div>
    <div class="subtile mb-3">
      <h2 class="h6 fw-semibold mb-2">Cómo descargarla</h2>
      <ol class="small text-body-secondary ps-3 mb-0">${GUIDES[S.bank].map((g) => `<li>${esc(g)}</li>`).join('')}</ol>
    </div>
    <label class="dropzone d-flex flex-column align-items-center gap-2 text-center p-4 mb-3" id="dropzone" for="file"><span class="step-badge" aria-hidden="true">${I.upload}</span><strong>Arrastra tu archivo aquí o haz clic para elegir</strong><span class="small text-body-secondary">${S.bank === 'BancoEstado CuentaRUT' || S.bank === 'MACH' ? 'Formatos aceptados: PDF, Excel o CSV' : 'Formatos aceptados: Excel o CSV'}</span><input id="file" type="file" accept=".csv,.txt,.xlsx,.xls,.pdf" hidden></label>
    ${PDF.file ? `<form class="subtile mb-3" data-form="pdf-clave">
      <h2 class="h6 fw-semibold mb-1">Tu cartola PDF tiene clave</h2>
      <p class="small text-body-secondary mb-2">Escribe la clave de apertura de <strong>${esc(PDF.file.name)}</strong>. Se usa solo en tu navegador y nunca se guarda.</p>
      <div class="input-group"><input type="password" class="form-control" id="pdf-clave" aria-label="Clave del archivo" autocomplete="off" required><button class="btn btn-primary">Abrir</button></div>
      ${PDF.error ? `<div class="text-danger small mt-2" role="alert">${esc(PDF.error)}</div>` : ''}
    </form>` : ''}`}
    ${msg}
    ${S.accounts.length ? `<div class="subtile py-2 px-3 mt-2 mb-2 d-flex flex-wrap justify-content-between align-items-center gap-2 small">
      <span class="text-body-secondary">Entrarás en enfoque: <strong class="text-body">${modo === 'personal' ? 'Personal' : 'Negocio / Independiente'}</strong></span>
      <div class="btn-group btn-group-sm" role="group" aria-label="Cambiar enfoque antes de entrar">
        <button type="button" class="btn ${modo === 'negocio' ? 'btn-primary' : 'btn-outline-secondary'} py-0 px-2" data-act="onboard-modo" data-modo="negocio">Negocio</button>
        <button type="button" class="btn ${modo === 'personal' ? 'btn-primary' : 'btn-outline-secondary'} py-0 px-2" data-act="onboard-modo" data-modo="personal">Personal</button>
      </div>
    </div>
    <button class="btn btn-primary w-100 py-2 mt-1" data-act="finish">Ir a mi panel ${modo === 'personal' ? 'Personal' : 'de Negocio'} →</button>` : ''}
  </div></div>`);
}
