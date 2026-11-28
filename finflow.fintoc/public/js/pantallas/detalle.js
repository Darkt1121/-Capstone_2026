/* Ventana de detalle de un movimiento: glosa original, ámbito Negocio/Personal, categoría, traspaso y boleta. */
import { I, esc, signed, S, getModo } from '../app/estado.js';
import { api } from '../app/importar.js';
import { D, render } from '../app/render.js';
import { FF } from '../logica/index.js';
import { categorias } from './comunes.js';

// Boleta del movimiento: ver, quitar o adjuntar (PDF, JPG o PNG de hasta 2 MB).
export function boletaBlock(t) {
  const b = S.boletas.find((x) => x.movimiento === t.id);
  const cuerpo = b
    ? `<div class="d-flex flex-wrap align-items-center justify-content-between gap-2 subtile py-2 px-3">
        <a class="btn btn-sm btn-outline-primary d-inline-flex align-items-center gap-1" href="/api/boletas/archivo?id=${encodeURIComponent(b.id)}" target="_blank" rel="noopener">${I.clip}Ver ${esc(b.nombre)}</a>
        <button class="btn btn-ghost-danger" data-act="quitar-boleta" data-id="${esc(b.id)}" title="Quitar boleta" aria-label="Quitar boleta">×</button>
      </div>`
    : S.user && !S.sample
      ? `<div class="d-flex flex-wrap align-items-center justify-content-between gap-2">
          <label class="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1 mb-0" for="boleta-file">${I.clip}Adjuntar boleta o factura</label>
          <span class="small text-body-secondary">PDF, JPG o PNG (máx. 2 MB)</span>
          <input type="file" id="boleta-file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" hidden>
        </div>`
      : '<div class="small text-body-secondary">Inicia sesión con tu cuenta para adjuntar boletas o facturas.</div>';
  return `<div class="pt-3 mt-3 border-top"><div class="small fw-semibold mb-2">Respaldo / Boleta</div>${cuerpo}<div class="small mt-1" id="boleta-msg" role="status"></div></div>`;
}
export function avisoBoleta(texto) { const m = document.getElementById('boleta-msg'); if (m) { m.textContent = texto; m.className = 'small mt-1 text-danger'; } }
export async function subirBoleta(file) {
  if (file.size > 2 * 1024 * 1024) return avisoBoleta('La boleta debe pesar menos de 2 MB.');
  const m = document.getElementById('boleta-msg'); if (m) { m.textContent = 'Subiendo…'; m.className = 'small mt-1 text-body-secondary'; }
  try {
    const datos = await new Promise((ok, mal) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1] || ''); r.onerror = () => mal(new Error('No pudimos leer el archivo.')); r.readAsDataURL(file); });
    const b = await api('/api/boletas', { method: 'POST', body: JSON.stringify({ movimiento: S.sheetId, nombre: file.name, datos }) });
    S.boletas = S.boletas.filter((x) => x.movimiento !== b.movimiento).concat(b); render();
  } catch (e) { avisoBoleta(e.message); }
}

// Ventana modal para inspeccionar y corregir un movimiento
export function sheet() {
  const t = D.txs.find((x) => x.id === S.sheetId); if (!t) return '';
  const key = FF.counterpartyKey(t.description);
  const merchantKey = FF.merchant(t.description).key;
  return `<div class="modal-backdrop show"></div>
  <div class="modal d-block scrim" tabindex="-1" data-act="close-sheet"><div class="modal-dialog modal-dialog-centered modal-dialog-scrollable">
    <div class="modal-content sheet" role="dialog" aria-modal="true" aria-labelledby="sheet-title" data-stop>
      <div class="modal-header align-items-start">
        <div>
          <h2 class="modal-title h5 fw-bold mb-0 text-break" id="sheet-title">${esc(t.comercio)}</h2>
          <div class="small text-body-secondary">${FF.shortDate(t.date)} · ${esc(t.accountName)}</div>
        </div>
        <button type="button" class="btn-close" data-act="close-sheet" aria-label="Cerrar"></button>
      </div>
      <div class="modal-body">
        <!-- Monto destacado + Glosa original del banco -->
        <div class="subtile mb-3">
          <div class="d-flex justify-content-between align-items-baseline gap-2 mb-1">
            <span class="small text-body-secondary">Monto del movimiento</span>
            <strong class="fs-4 num ${t.amount > 0 && !t.internal ? 'text-success-emphasis' : ''}">${signed(t.amount)}</strong>
          </div>
          <div class="small text-body-secondary text-break border-top pt-2 mt-2">
            <div><span class="faint">Glosa banco:</span> ${esc(t.description)}</div>
            <div class="mt-1"><span class="faint">Clasificación:</span> ${esc(t.internal ? t.internalReason || 'traspaso entre tus cuentas' : t.reason)}</div>
          </div>
        </div>

        ${t.dupOf ? `<div class="alert alert-warning small"><strong>¿Posible duplicado?</strong> Existe el mismo monto en ${esc(t.dupName)} el ${FF.shortDate(t.dupDate)}.
          <div class="d-flex flex-wrap gap-2 mt-2"><button class="btn btn-sm btn-warning" data-act="dup" data-v="juntar">Contarlo solo una vez</button><button class="btn btn-sm btn-outline-secondary" data-act="dup" data-v="mantener">Son movimientos distintos</button></div></div>` : ''}
        ${t.dup ? `<div class="alert alert-info small d-flex justify-content-between align-items-center gap-2"><span>Marcado como repetido junto al de ${esc(t.dupName)} (excluido).</span><button class="btn btn-link btn-sm p-0" data-act="dup" data-v="">Deshacer</button></div>` : ''}

        <!-- Selector principal: Negocio vs. Personal (solo en modo Negocio) y Categoría -->
        <div id="scope-block" style="${t.internal ? 'opacity:.4' : ''}">
          ${getModo() === 'personal' ? '' : `<label class="form-label small">¿A qué ámbito pertenece?</label>
          <div class="row g-2 mb-3" role="group" aria-label="Ámbito">
            <div class="col-6"><button type="button" class="btn scope-btn w-100 ${t.scope === 'negocio' ? 'active' : ''}" data-act="pick-scope" data-scope="negocio" aria-pressed="${t.scope === 'negocio'}">Negocio</button></div>
            <div class="col-6"><button type="button" class="btn scope-btn w-100 ${t.scope === 'personal' ? 'active' : ''}" data-act="pick-scope" data-scope="personal" aria-pressed="${t.scope === 'personal'}">Personal</button></div>
          </div>`}
          <div class="mb-3">
            <label class="form-label small" for="tx-cat">Categoría</label>
            <input class="form-control" id="tx-cat" list="cat-list-tx" maxlength="40" value="${esc(t.tag || '')}" placeholder="${getModo() === 'personal' ? 'Ej: supermercado, arriendo o salud' : 'Ej: supermercado o materiales'}">
            <datalist id="cat-list-tx">${categorias().map((c) => `<option value="${esc(c)}">`).join('')}</datalist>
            <div class="form-text">Al cambiarla, FinFlow recordará clasificar "${esc(merchantKey)}" en esta categoría.</div>
          </div>
        </div>

        <!-- Opciones de aplicación y traspaso propio -->
        <div class="subtile py-2 px-3 d-flex flex-column gap-2">
          <div class="form-check form-switch mb-0">
            <input class="form-check-input" type="checkbox" role="switch" id="apply-all" checked>
            <label class="form-check-label small" for="apply-all">Aplicar también a los demás movimientos de <strong>${esc(t.comercio || FF.titleCase(key) || 'esta contraparte')}</strong></label>
          </div>
          <div class="form-check form-switch border-top pt-2 mb-0">
            <input class="form-check-input" type="checkbox" role="switch" id="is-internal" ${t.internal ? 'checked' : ''}>
            <label class="form-check-label small" for="is-internal">Es traspaso entre mis propias cuentas <span class="text-body-secondary">(no cuenta como ingreso ni gasto)</span></label>
          </div>
        </div>

        ${getModo() === 'personal' && !S.boletas.some((x) => x.movimiento === t.id) ? '' : boletaBlock(t)}
      </div>
      <div class="modal-footer">
        <button class="btn btn-outline-secondary" data-act="close-sheet">Cancelar</button>
        <button class="btn btn-primary px-4" data-act="save-tx">Guardar cambios</button>
      </div>
    </div>
  </div></div>`;
}
