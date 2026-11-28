/* Pantalla Plan: vista enfocada en Presupuestos y Metas, con formularios desplegables y reglas colapsadas. */
import { fmt, esc, S, BADGE } from '../app/estado.js';
import { pageTitle } from '../app/marco.js';
import { D } from '../app/render.js';
import { FF } from '../logica/index.js';
import { cap, categorias, budgetList } from './comunes.js';

export function tabPlan() {
  const d = D; const ym = FF.monthKey(d.today);
  const usanRegla = d.txs.filter((t) => t.source === 'regla').length;
  const presupuestosEstado = FF.budgetStatus(S.presupuestos, d.txs, ym);

  const etiqueta = { ok: ['badge-negocio', 'En ritmo'], justo: ['badge-review', 'Ajustado'], mal: ['text-bg-danger', 'No alcanza'] };
  const barra = { ok: 'bg-success', justo: 'bg-warning', mal: 'bg-danger' };

  const metas = S.metas.map((m, i) => {
    const g = FF.goalStatus(m, d.txs, d.today, d.proj);
    const fechaTxt = m.fecha.split('-').reverse().join('/');
    let notaMeta = '¡Meta completada!';
    if (g.left > 0) {
      notaMeta = g.months > 0 && d.today <= m.fecha
        ? `Faltan <strong class="num text-body">${fmt(g.left)}</strong> · necesitas <strong class="num text-body">${fmt(g.needed)}/mes</strong> (${g.months} ${g.months === 1 ? 'mes' : 'meses'})`
        : `Plazo cumplido · faltan <strong class="num text-body">${fmt(g.left)}</strong>`;
      if (g.surplus !== null && g.surplus < g.needed) {
        notaMeta += ` · te sobran ~${fmt(Math.max(0, g.surplus))}/mes`;
      }
    }
    return `<li class="list-group-item">
      <div class="d-flex justify-content-between align-items-center gap-2 mb-1">
        <div class="d-flex align-items-center gap-2 flex-wrap">
          <strong>${esc(m.nombre)}</strong>
          <span class="badge ${etiqueta[g.state][0]}">${etiqueta[g.state][1]}</span>
        </div>
        <button class="btn btn-ghost-danger flex-shrink-0" data-act="quitar-meta" data-i="${i}" title="Quitar meta" aria-label="Quitar meta ${esc(m.nombre)}">×</button>
      </div>
      <div class="d-flex justify-content-between align-items-baseline gap-2 small mb-2">
        <span class="num"><strong class="text-body fs-6">${fmt(m.ahorrado)}</strong> <span class="text-body-secondary">de ${fmt(m.monto)} (${g.pct} %)</span></span>
        <span class="text-body-secondary num">Meta: ${fechaTxt}</span>
      </div>
      <div class="progress mb-2" style="height:8px" role="progressbar" aria-label="Avance de ${esc(m.nombre)}" aria-valuenow="${g.pct}" aria-valuemin="0" aria-valuemax="100"><div class="progress-bar ${barra[g.state]}" style="width:${g.pct}%"></div></div>
      <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 small">
        <span class="text-body-secondary">${notaMeta}</span>
        ${m.aporte && g.left > 0 ? `<button class="btn btn-sm btn-outline-primary py-1 px-2 text-nowrap num" data-act="aportar" data-i="${i}">+ Sumar ${fmt(m.aporte)}</button>` : ''}
      </div>
    </li>`;
  }).join('');

  return `
    ${pageTitle('Plan', 'Define cuánto gastar cada mes y cuánto guardar para tus metas.')}

    <div class="row g-4 align-items-start fade-up delay-1">
      <!-- Izquierda: Presupuestos Mensuales -->
      <div class="col-lg-6">
        <div class="card">
          <div class="card-header d-flex justify-content-between align-items-center">
            <span>Presupuestos de ${FF.monthName(ym)}</span>
            <span class="small text-body-secondary fw-normal">Aviso al 80 % y 100 %</span>
          </div>
          ${budgetList(presupuestosEstado, true)}
          <details class="plan-drawer" ${!S.presupuestos.length ? 'open' : ''}>
            <summary class="plan-drawer-btn">
              <span>+ Agregar o ajustar presupuesto</span>
              <span class="drawer-chevron" aria-hidden="true">▾</span>
            </summary>
            <div class="plan-drawer-body">
              <form class="row g-2 align-items-end" data-form="presupuesto">
                <div class="col-sm-5">
                  <label class="form-label small" for="pre-cat">Categoría</label>
                  <input class="form-control" id="pre-cat" list="cat-list" required maxlength="40" placeholder="Ej: supermercado">
                </div>
                <div class="col-sm-4">
                  <label class="form-label small" for="pre-monto">Tope mensual</label>
                  <div class="input-group">
                    <span class="input-group-text">$</span>
                    <input class="form-control num" id="pre-monto" type="number" inputmode="numeric" min="1000" step="1000" placeholder="80000" required>
                  </div>
                </div>
                <div class="col-sm-3">
                  <button class="btn btn-primary w-100" type="submit">Guardar</button>
                </div>
              </form>
            </div>
          </details>
        </div>
      </div>

      <!-- Derecha: Metas de Ahorro -->
      <div class="col-lg-6">
        <div class="card">
          <div class="card-header d-flex justify-content-between align-items-center">
            <span>Metas de ahorro</span>
            <span class="small text-body-secondary fw-normal">Según tu excedente real</span>
          </div>
          <ul class="list-group list-group-flush">${metas || '<li class="list-group-item small text-body-secondary py-4 text-center">Aún no tienes metas activas.</li>'}</ul>
          <details class="plan-drawer" ${!S.metas.length ? 'open' : ''}>
            <summary class="plan-drawer-btn">
              <span>+ Nueva meta de ahorro</span>
              <span class="drawer-chevron" aria-hidden="true">▾</span>
            </summary>
            <div class="plan-drawer-body">
              <form class="row g-2" data-form="meta">
                <div class="col-12">
                  <label class="form-label small" for="meta-nombre">¿Para qué ahorras?</label>
                  <input class="form-control" id="meta-nombre" required maxlength="60" placeholder="Ej: Fondo de emergencia">
                </div>
                <div class="col-sm-6">
                  <label class="form-label small" for="meta-monto">Monto objetivo</label>
                  <div class="input-group">
                    <span class="input-group-text">$</span>
                    <input class="form-control num" id="meta-monto" type="number" inputmode="numeric" min="1000" step="1000" placeholder="1500000" required>
                  </div>
                </div>
                <div class="col-sm-6">
                  <label class="form-label small" for="meta-fecha">Para cuándo</label>
                  <input class="form-control" id="meta-fecha" type="date" required min="${FF.addDays(d.today, 1)}">
                </div>
                <div class="col-12 mt-2">
                  <details>
                    <summary class="small opt-toggle">+ Opciones iniciales (cuánto llevas o aporte fijo)</summary>
                    <div class="row g-2 mt-1">
                      <div class="col-sm-6">
                        <label class="form-label small" for="meta-ahorrado">Ya llevo ahorrado</label>
                        <div class="input-group">
                          <span class="input-group-text">$</span>
                          <input class="form-control num" id="meta-ahorrado" type="number" inputmode="numeric" min="0" step="1000" placeholder="0">
                        </div>
                      </div>
                      <div class="col-sm-6">
                        <label class="form-label small" for="meta-aporte">Aporte mensual fijo</label>
                        <div class="input-group">
                          <span class="input-group-text">$</span>
                          <input class="form-control num" id="meta-aporte" type="number" inputmode="numeric" min="0" step="1000" placeholder="Opcional">
                        </div>
                      </div>
                    </div>
                  </details>
                </div>
                <div class="col-12 mt-3">
                  <button class="btn btn-primary w-100" type="submit">Crear meta</button>
                </div>
              </form>
            </div>
          </details>
        </div>
      </div>
    </div>

    <!-- Sección secundaria colapsada: Reglas automáticas de clasificación -->
    <details class="card rules-accordion mt-4 fade-up delay-2">
      <summary class="card-header d-flex justify-content-between align-items-center gap-3">
        <div>
          <span>Reglas automáticas de clasificación</span>
          <span class="small text-body-secondary fw-normal ms-2 d-none d-sm-inline">· ${S.reglas.length ? `${S.reglas.length} ${S.reglas.length === 1 ? 'regla activa' : 'reglas activas'} (${usanRegla} movs.)` : 'Se crean solas cuando corriges un movimiento'}</span>
        </div>
        <span class="d-inline-flex align-items-center gap-2">
          ${S.reglas.length ? `<span class="badge badge-internal num">${S.reglas.length}</span>` : ''}
          <span class="drawer-chevron" aria-hidden="true">▾</span>
        </span>
      </summary>
      ${S.reglas.length ? `<ul class="list-group list-group-flush">
        ${S.reglas.map((r, i) => `<li class="list-group-item d-flex justify-content-between align-items-center gap-2">
          <div class="small rule-flow">
            <span class="text-body-secondary">Si dice</span>
            <span class="rule-token">${esc(r.texto)}</span>
            <span class="text-body-secondary">→</span>
            <strong>${esc(cap(r.categoria))}</strong>
            <span class="badge ${BADGE[r.ambito]}">${r.ambito === 'negocio' ? 'Negocio' : 'Personal'}</span>
          </div>
          <button class="btn btn-ghost-danger flex-shrink-0" data-act="quitar-regla" data-i="${i}" title="Quitar regla" aria-label="Quitar regla ${esc(r.texto)}">×</button>
        </li>`).join('')}
      </ul>` : ''}
      <div class="plan-drawer-body ${S.reglas.length ? 'border-top' : ''}">
        <form class="row g-2 align-items-end" data-form="regla">
          <div class="col-sm-4">
            <label class="form-label small" for="regla-texto">Si la glosa dice</label>
            <input class="form-control" id="regla-texto" required minlength="2" maxlength="60" placeholder="Ej: ferretería">
          </div>
          <div class="col-sm-4">
            <label class="form-label small" for="regla-cat">Categoría</label>
            <input class="form-control" id="regla-cat" list="cat-list" required maxlength="40" placeholder="Ej: materiales">
          </div>
          <div class="col-sm-2">
            <label class="form-label small" for="regla-ambito">Ámbito</label>
            <select class="form-select" id="regla-ambito">
              <option value="personal">Personal</option>
              <option value="negocio">Negocio</option>
            </select>
          </div>
          <div class="col-sm-2">
            <button class="btn btn-primary w-100" type="submit">Agregar</button>
          </div>
        </form>
      </div>
    </details>

    <datalist id="cat-list">${categorias().map((c) => `<option value="${esc(c)}">`).join('')}</datalist>`;
}
