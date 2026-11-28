/* Pantalla Movimientos: extracto continuo, buscador con totales dinámicos y filtros limpios. */
import { I, fmt, esc, signed, S, BADGE, getModo } from '../app/estado.js';
import { pageTitle } from '../app/marco.js';
import { D } from '../app/render.js';
import { FF } from '../logica/index.js';
import { cap, tieneBoleta, txTitle } from './comunes.js';

export function txCounts() {
  const c = { todos: 0, negocio: 0, personal: 0, revisar: 0, internas: 0 };
  for (const t of D.txs) { c.todos++; if (t.internal) c.internas++; else { c[t.scope]++; if (t.review) c.revisar++; } }
  return c;
}

export function visibleTxs() {
  const q = S.query.trim().toUpperCase();
  return D.txs.filter((t) => {
    if (S.accFilter !== 'todas' && t.account !== S.accFilter) return false;
    if (S.filter === 'negocio' && (t.internal || t.scope !== 'negocio')) return false;
    if (S.filter === 'personal' && (t.internal || t.scope !== 'personal')) return false;
    if (S.filter === 'revisar' && (t.internal || !t.review)) return false;
    if (S.filter === 'internas' && !t.internal) return false;
    if (q && !t.description.toUpperCase().includes(q) && !t.comercio.toUpperCase().includes(q) && !(t.tag || '').toUpperCase().includes(q) && !String(Math.abs(t.amount)).includes(q.replace(/\D/g, '') || '§')) return false;
    return true;
  }).slice().reverse();
}

export function chipFor(t) {
  if (t.dup) return `<span class="badge ${BADGE.internal}">Repetido (excluido)</span>`;
  if (t.internal) return `<span class="badge ${BADGE.internal}">Entre tus cuentas</span>`;
  if (getModo() === 'personal') {
    return `${t.tag ? `<span class="badge ${BADGE.personal}">${esc(cap(t.tag))}</span>` : ''}${t.review ? ` <span class="badge ${BADGE.review}">${t.dupOf ? '¿Repetido?' : 'Por revisar'}</span>` : ''}`;
  }
  return `<span class="badge ${BADGE[t.scope]}">${t.scope === 'negocio' ? 'Negocio' : 'Personal'}</span>${t.review ? ` <span class="badge ${BADGE.review}">${t.dupOf ? '¿Repetido?' : 'Por revisar'}</span>` : ''}`;
}

const DIAS_SEM = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb'];
function fechaExtracto(iso) {
  const dt = new Date(iso + 'T12:00:00');
  const dia = Number.isNaN(dt.getTime()) ? '' : DIAS_SEM[dt.getDay()] + ' · ';
  return dia + FF.shortDate(iso);
}

function inicialComercio(t) {
  if (t.internal || t.dup) return '⇄';
  const ch = String(t.comercio || '?').trim().charAt(0).toUpperCase();
  return /[A-ZÁÉÍÓÚÑ0-9]/.test(ch) ? ch : '•';
}

export function tabMovs() {
  const esPersonal = getModo() === 'personal';
  if (esPersonal && (S.filter === 'negocio' || S.filter === 'personal')) S.filter = 'todos';
  const c = txCounts(); const list = visibleTxs();
  const F = esPersonal
    ? [['todos', 'Todos'], ['revisar', 'Por revisar'], ['internas', 'Entre tus cuentas']]
    : [['todos', 'Todos'], ['negocio', 'Negocio'], ['personal', 'Personal'], ['revisar', 'Por revisar'], ['internas', 'Entre tus cuentas']];
  const hayFiltroActivo = S.query.trim() !== '' || S.accFilter !== 'todas' || S.filter !== 'todos';

  // Totales dinámicos sobre la lista filtrada
  let entradas = 0; let salidas = 0; let volInternas = 0;
  const netoPorDia = {};
  for (const t of list) {
    if (t.dup) continue;
    if (t.internal) { if (t.amount > 0) volInternas += t.amount; continue; }
    if (t.amount > 0) entradas += t.amount; else salidas -= t.amount;
    netoPorDia[t.date] = (netoPorDia[t.date] || 0) + t.amount;
  }
  const neto = entradas - salidas;

  const visibles = list.slice(0, 160);
  let rowsHtml = ''; let cur = '';
  for (const t of visibles) {
    if (t.date !== cur) {
      cur = t.date;
      const nd = netoPorDia[cur];
      const subDia = S.filter === 'internas' || nd === undefined
        ? ''
        : `<span class="num fw-medium">${nd === 0 ? '$0' : signed(nd)}</span>`;
      rowsHtml += `<div class="tx-date-bar"><span>${fechaExtracto(t.date)}</span>${subDia}</div>`;
    }
    const avCls = t.internal || t.dup ? '' : (t.scope === 'negocio' ? 'tx-avatar-negocio' : 'tx-avatar-personal');
    const catTxt = !t.internal && !t.dup && t.tag ? `<span>${esc(cap(t.tag))}</span><span>·</span>` : '';
    const boletaIcon = tieneBoleta(t) ? `<span class="icon text-primary-emphasis" title="Tiene boleta adjunta">${I.clip}</span>` : '';
    rowsHtml += `<button type="button" class="tx-row ${t.internal || t.dup ? 'is-internal' : ''}" data-act="open-tx" data-id="${esc(t.id)}">
      <span class="tx-avatar ${avCls}" aria-hidden="true">${esc(inicialComercio(t))}</span>
      <span class="tx-main">
        <span class="d-flex justify-content-between align-items-baseline gap-2">
          <span class="d-inline-flex align-items-center gap-2 text-truncate">${txTitle(t)}${boletaIcon}</span>
          <span class="d-inline-flex align-items-center flex-shrink-0">
            <span class="tx-amt fw-bold num text-nowrap ${t.amount > 0 && !t.internal && !t.dup ? 'pos' : ''}">${signed(t.amount)}</span>
            <span class="tx-chev" aria-hidden="true">›</span>
          </span>
        </span>
        <span class="tx-meta">${chipFor(t)}${catTxt}<span>${esc(t.accountName)}</span></span>
      </span>
    </button>`;
  }

  const resumenTotales = S.filter === 'internas'
    ? `<span class="small text-body-secondary">Traspasos propios excluidos: <strong class="num text-body">${fmt(volInternas)}</strong></span>`
    : `<div class="d-flex flex-wrap align-items-center gap-3 small">
        ${entradas ? `<span class="text-body-secondary">Entradas <strong class="num text-success-emphasis">+${fmt(entradas)}</strong></span>` : ''}
        ${salidas ? `<span class="text-body-secondary">Salidas <strong class="num text-body">−${fmt(salidas)}</strong></span>` : ''}
        <span class="text-body-secondary">Balance <strong class="num ${neto >= 0 ? 'text-primary-emphasis' : 'text-danger'}">${signed(neto)}</strong></span>
      </div>`;

  return `
    ${pageTitle('Movimientos', 'Toca cualquier fila para ver la glosa bancaria, ajustar su categoría o adjuntar boleta.', '<button class="btn btn-outline-primary btn-sm touch-btn" data-act="add-account">+ Importar cartola</button>')}

    ${c.revisar > 0 && S.filter === 'todos' && !S.query ? `<div class="alert alert-warning d-flex flex-wrap justify-content-between align-items-center gap-2 py-2 px-3 mb-3 small fade-up">
      <span>Tienes <strong>${c.revisar} ${c.revisar === 1 ? 'movimiento' : 'movimientos'}</strong> sin regla clara que conviene confirmar.</span>
      <button class="btn btn-sm btn-outline-secondary py-1 px-2" data-act="filter" data-f="revisar">Revisar ahora →</button>
    </div>` : ''}

    <div class="row g-2 mb-3 fade-up delay-1">
      <div class="col-md"><input class="form-control" id="q" type="search" placeholder="Buscar por comercio, categoría, glosa o monto…" aria-label="Buscar movimiento" value="${esc(S.query)}"></div>
      <div class="col-md-auto"><select class="form-select" id="accf" aria-label="Filtrar por cuenta"><option value="todas">Todas las cuentas</option>${S.accounts.map((a) => `<option value="${a.id}" ${S.accFilter === a.id ? 'selected' : ''}>${esc(a.name)}</option>`).join('')}</select></div>
    </div>

    <div class="d-flex gap-2 overflow-auto pb-2 mb-3 fade-up delay-1" role="group" aria-label="Filtrar movimientos">${F.map(([id, l]) => `<button class="btn btn-sm text-nowrap touch-btn ${S.filter === id ? 'btn-primary' : 'btn-outline-secondary'}" data-act="filter" data-f="${id}" aria-pressed="${S.filter === id}">${l} <span class="badge ${S.filter === id ? 'bg-dark bg-opacity-25 text-reset' : 'badge-internal'} num ms-1">${c[id]}</span></button>`).join('')}</div>

    <div class="fade-up delay-2">
      ${list.length ? `
        <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 px-1 mb-2">
          <div class="d-inline-flex align-items-center gap-2 small text-body-secondary">
            <span><strong class="num text-body">${list.length}</strong> ${list.length === 1 ? 'movimiento' : 'movimientos'}</span>
            ${hayFiltroActivo ? '<button type="button" class="btn btn-link btn-sm p-0 small" data-act="clear-filters">Limpiar filtros</button>' : ''}
          </div>
          ${resumenTotales}
        </div>
        <div class="card tx-ledger overflow-hidden">
          ${rowsHtml}
          ${list.length > 160 ? `<div class="card-footer small text-body-secondary text-center">Mostrando los 160 movimientos más recientes de <span class="num">${list.length}</span>. Usa el buscador para filtrar más atrás.</div>` : ''}
        </div>
      ` : `<div class="card p-5 text-center fade-up">
        <p class="text-body-secondary mb-2">No encontramos movimientos con este filtro.</p>
        ${hayFiltroActivo ? '<div><button type="button" class="btn btn-outline-secondary btn-sm" data-act="clear-filters">Mostrar todos los movimientos</button></div>' : ''}
      </div>`}
    </div>`;
}
