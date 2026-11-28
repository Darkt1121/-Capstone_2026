/* Pantalla Inicio adaptable al modo elegido antes de entrar:
   - Modo Personal: panel 100 % limpio de finanzas personales (sin SII ni métricas de empresa).
   - Modo Negocio / Independiente: panel con 3 lentes puros (Mi Negocio · Resumen general · Mi Vida Personal). */
import { I, fmt, esc, signed, S, BADGE, getModo } from '../app/estado.js';
import { pageTitle, firstName } from '../app/marco.js';
import { D } from '../app/render.js';
import { dailyPlan, gastosPorCategoria, serieSaldo, gastoAcumulado, lineChart, donut } from '../graficos/panel.js';
import { FF } from '../logica/index.js';
import { cap, txTitle, tieneBoleta, remindersCard, budgetsCard } from './comunes.js';
import { calcSalud, calcSII, healthCard, siiCard, simStageHtml, simControlsHtml } from './salud.js';

const wRow = (label, value, strong, tone = '') => `<div class="waterfall-row"><span class="${strong ? 'fw-semibold text-body' : 'text-body-secondary'}">${label}</span><span class="num ${strong ? 'fw-bold fs-6' : ''} ${tone}">${value}</span></div>`;

function lensSwitcher(lens, h, sii, plan) {
  const briefcaseIcon = I.briefcase || I.chart;
  const items = [
    { id: 'negocio', tone: 'negocio', icon: briefcaseIcon, label: 'Mi Negocio', meta: `Libre ${signed(sii.utilidadLiquida).replace(/^\+/, '')}` },
    { id: 'resumen', tone: 'resumen', icon: I.chart, label: 'Resumen general', meta: `Salud ${h.score}/100` },
    { id: 'personal', tone: 'personal', icon: I.user, label: 'Bolsillo personal', meta: `${fmt(plan.perDay)}/día` },
  ];
  return `
    <div class="lens-bar mb-4" role="tablist" aria-label="Lente del panel financiero">
      ${items.map((it) => {
        const active = lens === it.id;
        return `<button type="button" role="tab" aria-selected="${active}" class="lens-btn lens-${it.tone} ${active ? 'active' : ''}" data-act="lens" data-lens="${it.id}">
          <span class="icon lens-icon" aria-hidden="true">${it.icon}</span>
          <span class="lens-label">${it.label}</span>
          <span class="lens-meta num">${it.meta}</span>
        </button>`;
      }).join('')}
    </div>`;
}

// MODO PERSONAL PURO (sin SII, sin barra de negocio, 100 % finanzas personales)
function viewModoPersonalPuro(d, { desde, hasta, nombrePeriodo, fechaCorta, saldo, cambio, cambioPct, plan }) {
  const p = d.proj;
  const gastos = gastosPorCategoria(d.txs, desde, hasta);
  const totalGasto = gastos.reduce((s, x) => s + x.total, 0);

  const ymHoy = FF.monthKey(d.today); const ymAntes = FF.prevMonth(ymHoy); const diaHoy = Number(d.today.slice(8, 10));
  const acum = gastoAcumulado(d.txs, ymHoy, diaHoy);
  const acumAntes = gastoAcumulado(d.txs, ymAntes);
  const gastoHoy = acum[diaHoy - 1] || 0;
  const antesMismaFecha = acumAntes[Math.min(diaHoy, acumAntes.length) - 1] || 0;
  const dif = gastoHoy - antesMismaFecha;
  const n = Math.max(acum.length, acumAntes.length);
  const mesCap = (ym) => cap(FF.monthName(ym));

  const remHtml = remindersCard();
  const budHtml = budgetsCard();

  return `
    <div class="row g-3">
      <div class="col-lg-6 fade-up">
        ${healthCard(d)}
      </div>

      <div class="col-lg-6 fade-up">
        <div class="card card-lift h-100">
          <div class="card-body d-flex flex-column justify-content-between">
            <div>
              <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="step-num">Margen diario · próximas 4 semanas</span>
                <span class="badge ${BADGE.personal}">Finanzas personales</span>
              </div>
              ${plan.free > 0
                ? `<div class="small text-body-secondary">Puedes gastar con tranquilidad</div>
                   <div class="display-6 fw-bold my-1"><span class="num text-info-emphasis" data-count="${plan.perDay}">${fmt(plan.perDay)}</span> <span class="fs-6 fw-medium text-body-secondary">/ día</span></div>`
                : '<div class="fs-4 fw-bold text-danger-emphasis my-2">Hoy no queda margen libre sobre tu mínimo</div>'}
              <div class="waterfall-list mt-2">
                ${wRow('Saldo disponible hoy', fmt(d.total))}
                ${wRow('Pagos fijos proyectados', '−' + fmt(plan.fixed))}
                ${wRow('Reserva mínima protegida', '−' + fmt(p.minimum))}
              </div>
            </div>
            <div class="subtile subtile-personal mt-3 py-2 px-3 small text-body-secondary">
              Tu gasto diario histórico promedia <strong class="num text-body">${fmt(p.dailyPersonal)}</strong> al día.
            </div>
          </div>
        </div>
      </div>

      <div class="col-12 fade-up delay-1">
        <div class="card" id="proy-panel-card">
          <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">
            <div class="d-flex align-items-center gap-2">
              <span class="icon text-info-emphasis" aria-hidden="true">${I.chart}</span>
              <span>Proyección de tu saldo · próximas 4 semanas</span>
            </div>
            <button class="btn btn-outline-secondary btn-sm" data-act="tab" data-tab="proyeccion">Ajustar saldo mínimo →</button>
          </div>
          <div class="card-body" id="sim-stage" data-compact="1">
            ${simStageHtml(d, { w: 760, h: 200, compact: true })}
          </div>
          ${simControlsHtml(false)}
        </div>
      </div>

      <div class="col-lg-7 fade-up delay-2">
        <div class="card h-100">
          <div class="card-body d-flex flex-column">
            <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
              <div>
                <div class="small text-body-secondary">${d.bals.length === 1 ? 'Saldo en tu cuenta' : `Saldo consolidado en tus ${d.bals.length} cuentas`}</div>
                <div class="display-6 fw-bold num mt-1" data-count="${d.total}">${fmt(d.total)}</div>
              </div>
              <div class="text-sm-end">
                <span class="badge ${cambio >= 0 ? 'badge-negocio' : 'text-bg-danger'} num">${cambio >= 0 ? '▲ +' : '▼ −'}${fmt(Math.abs(cambio))}${cambioPct === null ? '' : ` (${cambio >= 0 ? '+' : '−'}${Math.abs(cambioPct)} %)`}</span>
                <div class="small text-body-secondary mt-1">en los ${nombrePeriodo}</div>
              </div>
            </div>
            <div class="my-auto">${lineChart({ series: [{ name: 'Saldo total', color: 'var(--personal)', vals: saldo }], n: saldo.length, xLabel: fechaCorta, zero: false, area: true, h: 165, aria: `Saldo total en los ${nombrePeriodo}` })}</div>
            <div class="d-flex flex-wrap gap-2 mt-3 pt-2 border-top">
              ${d.bals.map((b) => `<span class="badge badge-internal fw-medium num py-2 px-3">${esc(b.name)} · <strong class="text-body">${fmt(b.balance)}</strong></span>`).join('')}
            </div>
          </div>
        </div>
      </div>

      <div class="col-lg-5 fade-up delay-2">
        <div class="card h-100">
          <div class="card-header">Ritmo del mes · ${mesCap(ymHoy)}</div>
          <div class="card-body">
            <p class="small text-body-secondary mb-2">${antesMismaFecha ? `Llevas <strong class="num text-body">${fmt(gastoHoy)}</strong> (${fmt(Math.abs(dif))} ${dif > 0 ? 'más' : 'menos'} que en ${FF.monthName(ymAntes)} al día ${diaHoy}).` : `Gasto acumulado al día ${diaHoy}: <strong class="num text-body">${fmt(gastoHoy)}</strong>.`}</p>
            ${lineChart({ series: [{ name: mesCap(ymHoy), color: 'var(--personal)', vals: acum.concat(new Array(n - acum.length).fill(null)) }, { name: mesCap(ymAntes), color: 'var(--s-otros)', dash: true, vals: acumAntes.concat(new Array(n - acumAntes.length).fill(null)) }], n, xLabel: (i, largo) => (largo ? `Día ${i + 1}` : String(i + 1)), zero: true, h: 175, aria: `Ritmo de gasto de ${FF.monthName(ymHoy)}` })}
          </div>
        </div>
      </div>

      ${budHtml ? `<div class="${remHtml ? 'col-lg-6' : 'col-12'} fade-up delay-3">${budHtml}</div>` : ''}
      ${remHtml ? `<div class="${budHtml ? 'col-lg-6' : 'col-12'} fade-up delay-3">${remHtml}</div>` : ''}

      <div class="col-12 fade-up delay-3">
        <div class="card">
          <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">
            <span>En qué se va tu plata · ${nombrePeriodo}</span>
            <button class="btn btn-outline-secondary btn-sm" data-act="tab" data-tab="reporte">Abrir resumen mensual →</button>
          </div>
          <div class="card-body">
            ${totalGasto ? `<div class="row align-items-center g-4">
              <div class="col-sm-4">${donut(gastos, totalGasto)}</div>
              <div class="col-sm-8">
                <table class="table table-sm small mb-0 align-middle">
                  <thead><tr><th>Categoría</th><th class="text-end">Monto</th><th class="text-end">%</th></tr></thead>
                  <tbody>
                    ${gastos.map((g) => `<tr><td><span class="d-inline-flex align-items-center gap-2"><span class="dot-cat" style="background:${g.color}"></span>${esc(g.name)}</span></td><td class="text-end num fw-medium">${fmt(g.total)}</td><td class="text-end num text-body-secondary">${Math.round((g.total / totalGasto) * 100)} %</td></tr>`).join('')}
                  </tbody>
                </table>
              </div>
            </div>` : '<p class="small text-body-secondary mb-0 py-3 text-center">No hay gastos registrados en este período.</p>'}
          </div>
        </div>
      </div>
    </div>`;
}

// LENTE RESUMEN CONSOLIDADO (en modo Negocio / Independiente)
function viewResumen(d, { nombrePeriodo, fechaCorta, saldo, cambio, cambioPct, sii, plan }) {
  const m = d.month;
  const tot = m.ingreso_negocio + m.gasto_operacional + m.ingreso_personal + m.gasto_personal || 1;
  const pct = (v) => ((v / tot) * 100).toFixed(1);

  return `
    <div class="row g-3">
      <div class="col-lg-5 fade-up">
        ${healthCard(d)}
      </div>

      <div class="col-lg-7 fade-up">
        <div class="card h-100">
          <div class="card-body d-flex flex-column">
            <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
              <div>
                <div class="small text-body-secondary">${d.bals.length === 1 ? 'Saldo consolidado en tu cuenta' : `Patrimonio en tus ${d.bals.length} cuentas`}</div>
                <div class="display-6 fw-bold num mt-1" data-count="${d.total}">${fmt(d.total)}</div>
              </div>
              <div class="text-sm-end">
                <span class="badge ${cambio >= 0 ? 'badge-negocio' : 'text-bg-danger'} num">${cambio >= 0 ? '▲ +' : '▼ −'}${fmt(Math.abs(cambio))}${cambioPct === null ? '' : ` (${cambio >= 0 ? '+' : '−'}${Math.abs(cambioPct)} %)`}</span>
                <div class="small text-body-secondary mt-1">en los ${nombrePeriodo}</div>
              </div>
            </div>
            <div class="my-auto">${lineChart({ series: [{ name: 'Saldo total', color: 'var(--s1)', vals: saldo }], n: saldo.length, xLabel: fechaCorta, zero: false, area: true, h: 160, aria: `Saldo total en los ${nombrePeriodo}: de ${fmt(saldo[0])} a ${fmt(saldo[saldo.length - 1])}` })}</div>
            <div class="d-flex flex-wrap gap-2 mt-3 pt-2 border-top">
              ${d.bals.map((b) => `<span class="badge badge-internal fw-medium num py-2 px-3">${esc(b.name)} · <strong class="text-body">${fmt(b.balance)}</strong></span>`).join('')}
            </div>
          </div>
        </div>
      </div>

      <div class="col-12 fade-up delay-1">
        <div class="card" id="proy-panel-card">
          <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">
            <div class="d-flex align-items-center gap-2">
              <span class="icon text-primary-emphasis" aria-hidden="true">${I.chart}</span>
              <span>Proyección de caja · próximas 4 semanas</span>
            </div>
            <button class="btn btn-outline-secondary btn-sm" data-act="tab" data-tab="proyeccion">Ajustar mínimo y ver pagos fijos →</button>
          </div>
          <div class="card-body" id="sim-stage" data-compact="1">
            ${simStageHtml(d, { w: 760, h: 200, compact: true })}
          </div>
          ${simControlsHtml(false)}
        </div>
      </div>

      <div class="col-12 fade-up delay-2">
        <div class="card">
          <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">
            <span>Tus dos mundos separados · ${cap(sii.mesNombre)}</span>
            <button class="btn btn-outline-secondary btn-sm" data-act="tab" data-tab="reporte">Abrir reporte mensual →</button>
          </div>
          <div class="card-body">
            <div class="row g-3 mb-3">
              <div class="col-12 col-md-6">
                <button type="button" class="subtile subtile-negocio bridge-card w-100 text-start h-100" data-act="lens" data-lens="negocio">
                  <div class="d-flex justify-content-between align-items-center w-100">
                    <span class="badge ${BADGE.negocio}">Mi Negocio</span>
                    <span class="small fw-semibold text-primary-emphasis">Abrir lente negocio →</span>
                  </div>
                  <div class="fs-4 fw-bold num mt-2">${signed(sii.utilidadLiquida).replace(/^\+/, '')} <span class="fs-6 fw-normal text-body-secondary">libres post-SII</span></div>
                  <div class="small text-body-secondary num mt-1">Clientes +${fmt(sii.ingresoBanco)} · Costos −${fmt(sii.gastoOperacional)} · SII ${fmt(sii.montoSII)}</div>
                </button>
              </div>
              <div class="col-12 col-md-6">
                <button type="button" class="subtile subtile-personal bridge-card w-100 text-start h-100" data-act="lens" data-lens="personal">
                  <div class="d-flex justify-content-between align-items-center w-100">
                    <span class="badge ${BADGE.personal}">Bolsillo Personal</span>
                    <span class="small fw-semibold text-info-emphasis">Abrir lente personal →</span>
                  </div>
                  <div class="fs-4 fw-bold num mt-2">${fmt(plan.perDay)} <span class="fs-6 fw-normal text-body-secondary">/ día disponibles</span></div>
                  <div class="small text-body-secondary num mt-1">Gastos personales en ${FF.monthName(d.ym)}: −${fmt(m.gasto_personal)}</div>
                </button>
              </div>
            </div>
            <div class="progress-stacked" style="height:10px" aria-hidden="true">
              <div class="progress" style="width:${pct(m.ingreso_negocio)}%;height:10px"><div class="progress-bar"></div></div>
              <div class="progress" style="width:${pct(m.gasto_operacional)}%;height:10px"><div class="progress-bar bg-primary bg-opacity-50"></div></div>
              <div class="progress" style="width:${pct(m.ingreso_personal)}%;height:10px"><div class="progress-bar bar-personal-soft"></div></div>
              <div class="progress" style="width:${pct(m.gasto_personal)}%;height:10px"><div class="progress-bar bar-personal"></div></div>
            </div>
            ${m.internalCount ? `<p class="small text-body-secondary mt-3 mb-0"><span class="badge ${BADGE.internal} me-1">Entre tus cuentas</span> <strong class="num text-body">${fmt(m.internal)}</strong> en ${m.internalCount} ${m.internalCount === 1 ? 'traspaso propio' : 'traspasos propios'} excluidos automáticamente para no inflar ingresos ni gastos.</p>` : ''}
          </div>
        </div>
      </div>
    </div>`;
}

// LENTE MI NEGOCIO (100 % actividad independiente)
function viewNegocio(d, { desde, hasta, nombrePeriodo, sii }) {
  const gastosNeg = gastosPorCategoria(d.txs, desde, hasta, 'negocio');
  const totalCosto = gastosNeg.reduce((s, x) => s + x.total, 0);
  const totalCobros = d.txs.filter((t) => !t.internal && t.scope === 'negocio' && t.amount > 0 && t.date >= desde && t.date <= hasta).reduce((s, t) => s + t.amount, 0);
  const margenPct = sii.ingresoBanco > 0 ? Math.round((sii.utilidadBruta / sii.ingresoBanco) * 100) : null;

  const ymHoy = FF.monthKey(d.today);
  const meses = [FF.prevMonth(FF.prevMonth(FF.prevMonth(ymHoy))), FF.prevMonth(FF.prevMonth(ymHoy)), FF.prevMonth(ymHoy), ymHoy];
  const resMeses = meses.map((ym) => ({ ym, ...FF.monthSummary(d.txs, ym) }));
  const serieIng = resMeses.map((x) => x.ingreso_negocio);
  const serieCos = resMeses.map((x) => x.gasto_operacional);

  const ultimosNeg = d.txs.filter((t) => !t.internal && t.scope === 'negocio').slice().reverse().slice(0, 5);
  const boletasNeg = d.txs.filter((t) => !t.internal && t.scope === 'negocio' && tieneBoleta(t)).length;

  return `
    <div class="row g-3">
      <div class="col-lg-6 fade-up">
        <div class="card card-spotlight card-lift h-100">
          <div class="card-body d-flex flex-column justify-content-between">
            <div>
              <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="step-num">Resultado operativo · ${cap(sii.mesNombre)}</span>
                <span class="badge ${BADGE.negocio}">Solo negocio</span>
              </div>
              <div class="small text-body-secondary">Utilidad antes de impuestos</div>
              <div class="display-6 fw-bold num my-1 ${sii.utilidadBruta >= 0 ? 'text-primary-emphasis' : 'text-danger'}" data-count="${sii.utilidadBruta}">${signed(sii.utilidadBruta).replace(/^\+/, '')}</div>
              <div class="waterfall-list mt-3">
                ${wRow('Cobros a clientes', '+' + fmt(sii.ingresoBanco), false, 'text-success-emphasis')}
                ${wRow('Costos e insumos de trabajo', '−' + fmt(sii.gastoOperacional))}
                ${margenPct !== null ? wRow('Margen operativo', `${margenPct} %`, false) : ''}
                ${wRow(`En ${nombrePeriodo} (neto negocio)`, signed(totalCobros - totalCosto), true, totalCobros - totalCosto >= 0 ? 'text-primary-emphasis' : 'text-danger')}
              </div>
            </div>
            <div class="d-flex flex-wrap gap-2 mt-3 pt-2 border-top">
              <button type="button" class="btn btn-sm btn-outline-primary" data-act="ir-mov-scope" data-f="negocio">Ver movimientos de negocio →</button>
              <button type="button" class="btn btn-sm btn-outline-secondary" data-act="tab" data-tab="reporte">Reporte contable</button>
            </div>
          </div>
        </div>
      </div>

      <div class="col-lg-6 fade-up">
        ${siiCard(d)}
      </div>

      <div class="col-12 fade-up delay-1">
        <div class="card" id="proy-panel-card">
          <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">
            <div class="d-flex align-items-center gap-2">
              <span class="icon text-primary-emphasis" aria-hidden="true">${I.chart}</span>
              <span>Proyección de liquidez · próximas 4 semanas</span>
            </div>
            <button class="btn btn-outline-secondary btn-sm" data-act="tab" data-tab="proyeccion">Ajustar reserva mínima →</button>
          </div>
          <div class="card-body" id="sim-stage" data-compact="1">
            ${simStageHtml(d, { w: 760, h: 195, compact: true })}
          </div>
          ${simControlsHtml(false)}
        </div>
      </div>

      <div class="col-lg-7 fade-up delay-2">
        <div class="card h-100">
          <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">
            <span>Pulso de ingresos vs. costos del negocio</span>
            <div class="legend d-flex gap-3 small text-body-secondary">
              <span class="d-inline-flex align-items-center gap-1"><i style="background:var(--s1)"></i>Cobros</span>
              <span class="d-inline-flex align-items-center gap-1"><i style="background:var(--warn)"></i>Costos</span>
            </div>
          </div>
          <div class="card-body d-flex flex-column justify-content-center">
            ${lineChart({
              series: [
                { name: 'Cobros clientes', color: 'var(--s1)', vals: serieIng },
                { name: 'Costos operativos', color: 'var(--warn)', dash: true, vals: serieCos },
              ],
              n: meses.length,
              xLabel: (i) => cap(FF.monthName(meses[i]).slice(0, 3)),
              zero: true,
              area: true,
              h: 190,
              aria: 'Evolución mensual de cobros y costos del negocio',
            })}
          </div>
        </div>
      </div>

      <div class="col-lg-5 fade-up delay-2">
        <div class="card h-100">
          <div class="card-header d-flex justify-content-between align-items-center">
            <span>Costos de trabajo · ${nombrePeriodo}</span>
            <span class="badge badge-internal num">${boletasNeg} ${boletasNeg === 1 ? 'respaldo' : 'respaldos'}</span>
          </div>
          <div class="card-body">
            ${totalCosto ? `<div class="row align-items-center g-3">
              <div class="col-5">${donut(gastosNeg, totalCosto)}</div>
              <div class="col-7">
                <table class="table table-sm small mb-0 align-middle">
                  <tbody>
                    ${gastosNeg.map((g) => `<tr><td><span class="d-inline-flex align-items-center gap-2"><span class="dot-cat" style="background:${g.color}"></span>${esc(g.name)}</span></td><td class="text-end num fw-medium">${fmt(g.total)}</td></tr>`).join('')}
                  </tbody>
                </table>
              </div>
            </div>` : '<p class="small text-body-secondary mb-0 py-4 text-center">No hay gastos operacionales registrados en este período.</p>'}
          </div>
        </div>
      </div>

      <div class="col-12 fade-up delay-3">
        <div class="card">
          <div class="card-header d-flex justify-content-between align-items-center">
            <span>Últimos cobros e insumos de tu negocio</span>
            <button type="button" class="btn btn-outline-secondary btn-sm" data-act="ir-mov-scope" data-f="negocio">Abrir todos →</button>
          </div>
          ${ultimosNeg.length
            ? `<ul class="list-group list-group-flush">${ultimosNeg.map((t) => `<li class="list-group-item list-group-item-action tx-row d-flex justify-content-between align-items-center gap-3" role="button" tabindex="0" data-act="open-tx" data-id="${t.id}">
                <div class="min-w-0">
                  <div class="d-flex flex-wrap align-items-center gap-2">${txTitle(t)}${tieneBoleta(t) ? `<span class="badge badge-internal">${I.clip} Respaldo</span>` : ''}</div>
                  <div class="small text-body-secondary mt-1">${FF.shortDate(t.date)} · ${esc(t.accountName)}${t.tag ? ` · ${esc(cap(t.tag))}` : ''}</div>
                </div>
                <span class="tx-amt fw-bold num text-nowrap ${t.amount > 0 ? 'tx-pos' : ''}">${signed(t.amount)}</span>
              </li>`).join('')}</ul>`
            : '<div class="card-body small text-body-secondary text-center py-4">Aún no hay movimientos clasificados como Negocio.</div>'}
        </div>
      </div>
    </div>`;
}

// LENTE BOLSILLO PERSONAL (dentro de modo Negocio, separado de los costos operativos)
function viewPersonal(d, { desde, hasta, nombrePeriodo, plan }) {
  const p = d.proj;
  const gastosPer = gastosPorCategoria(d.txs, desde, hasta, 'personal');
  const totalGastoPer = gastosPer.reduce((s, x) => s + x.total, 0);

  const ymHoy = FF.monthKey(d.today); const ymAntes = FF.prevMonth(ymHoy); const diaHoy = Number(d.today.slice(8, 10));
  const acum = gastoAcumulado(d.txs, ymHoy, diaHoy, 'personal');
  const acumAntes = gastoAcumulado(d.txs, ymAntes, undefined, 'personal');
  const gastoHoy = acum[diaHoy - 1] || 0;
  const antesMismaFecha = acumAntes[Math.min(diaHoy, acumAntes.length) - 1] || 0;
  const dif = gastoHoy - antesMismaFecha;
  const n = Math.max(acum.length, acumAntes.length);
  const mesCap = (ym) => cap(FF.monthName(ym));

  const remHtml = remindersCard();
  const budHtml = budgetsCard();
  const metasHtml = S.metas.length
    ? `<div class="card card-lift h-100">
        <div class="card-header d-flex justify-content-between align-items-center"><span>Metas de ahorro</span><button class="btn btn-outline-secondary btn-sm" data-act="tab" data-tab="plan">Gestionar</button></div>
        <ul class="list-group list-group-flush">${S.metas.slice(0, 3).map((mt) => {
          const av = Math.min(100, Math.round((mt.ahorrado / (mt.monto || 1)) * 100));
          return `<li class="list-group-item">
            <div class="d-flex justify-content-between small mb-2"><strong>${esc(mt.nombre)}</strong><span class="num text-body-secondary"><strong class="text-body">${fmt(mt.ahorrado)}</strong> / ${fmt(mt.monto)} (${av} %)</span></div>
            <div class="progress" style="height:8px"><div class="progress-bar bar-personal" style="width:${av}%"></div></div>
          </li>`;
        }).join('')}</ul>
      </div>`
    : '';

  return `
    <div class="row g-3">
      <div class="col-lg-5 fade-up">
        <div class="card card-lift h-100">
          <div class="card-body d-flex flex-column">
            <div class="d-flex justify-content-between align-items-center mb-2">
              <span class="step-num">Margen diario · 4 semanas</span>
              <span class="badge ${BADGE.personal}">Solo personal</span>
            </div>
            ${plan.free > 0
              ? `<div class="small text-body-secondary">Puedes gastar con tranquilidad</div>
                 <div class="display-6 fw-bold my-1"><span class="num text-info-emphasis" data-count="${plan.perDay}">${fmt(plan.perDay)}</span> <span class="fs-6 fw-medium text-body-secondary">/ día</span></div>`
              : '<div class="fs-4 fw-bold text-danger-emphasis my-2">Hoy no queda margen libre sobre tu mínimo</div>'}
            <div class="waterfall-list mt-3 mb-3">
              ${wRow('Saldo disponible hoy', fmt(d.total))}
              ${wRow('Ingresos fijos proyectados', '+' + fmt(plan.income), false, 'text-success-emphasis')}
              ${wRow('Pagos fijos proyectados', '−' + fmt(plan.fixed))}
              ${wRow('Reserva mínima protegida', '−' + fmt(p.minimum))}
              ${wRow(plan.free > 0 ? 'Disponible para 28 días' : 'Faltante proyectado', fmt(plan.free), true, plan.free > 0 ? 'text-info-emphasis' : 'text-danger')}
            </div>
            <div class="subtile subtile-personal mt-auto py-2 px-3 small text-body-secondary">
              Tu gasto personal histórico promedia <strong class="num text-body">${fmt(p.dailyPersonal)}</strong> al día.
            </div>
          </div>
        </div>
      </div>

      <div class="col-lg-7 fade-up">
        <div class="card h-100">
          <div class="card-header">Ritmo de gasto personal · ${mesCap(ymHoy)} vs. ${FF.monthName(ymAntes)}</div>
          <div class="card-body">
            <div class="row g-2 mb-3">
              <div class="col-6">
                <div class="subtile subtile-personal h-100 py-2 px-3">
                  <div class="small text-body-secondary d-flex align-items-center gap-2"><span class="dot-cat" style="background:var(--personal)"></span>${mesCap(ymHoy)} (día ${diaHoy})</div>
                  <div class="fs-5 fw-bold num mt-1">${fmt(gastoHoy)}</div>
                </div>
              </div>
              <div class="col-6">
                <div class="subtile h-100 py-2 px-3">
                  <div class="small text-body-secondary d-flex align-items-center gap-2"><span class="dot-cat" style="background:var(--s-otros)"></span>${mesCap(ymAntes)} (día ${diaHoy})</div>
                  <div class="fs-5 fw-bold num text-body-secondary mt-1">${fmt(antesMismaFecha)}</div>
                </div>
              </div>
            </div>
            <p class="small text-body-secondary mb-2">${antesMismaFecha ? `En gastos personales vas <strong class="num text-body">${fmt(Math.abs(dif))}</strong> ${dif > 0 ? 'por encima' : 'por debajo'} de ${FF.monthName(ymAntes)} a la misma fecha.` : `Sin gastos personales en ${FF.monthName(ymAntes)} para comparar.`}</p>
            ${lineChart({ series: [{ name: mesCap(ymHoy), color: 'var(--personal)', vals: acum.concat(new Array(n - acum.length).fill(null)) }, { name: mesCap(ymAntes), color: 'var(--s-otros)', dash: true, vals: acumAntes.concat(new Array(n - acumAntes.length).fill(null)) }], n, xLabel: (i, largo) => (largo ? `Día ${i + 1}` : String(i + 1)), zero: true, h: 175, aria: `Gasto personal acumulado: ${FF.monthName(ymHoy)} ${fmt(gastoHoy)} al día ${diaHoy}` })}
          </div>
        </div>
      </div>

      ${budHtml ? `<div class="${remHtml || metasHtml ? 'col-lg-6' : 'col-12'} fade-up delay-1">${budHtml}</div>` : ''}
      ${remHtml ? `<div class="${budHtml ? 'col-lg-6' : (metasHtml ? 'col-lg-6' : 'col-12')} fade-up delay-1">${remHtml}</div>` : (!budHtml && metasHtml ? `<div class="col-12 fade-up delay-1">${metasHtml}</div>` : '')}
      ${budHtml && !remHtml && metasHtml ? `<div class="col-lg-6 fade-up delay-1">${metasHtml}</div>` : ''}

      <div class="col-12 fade-up delay-2">
        <div class="card">
          <div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2">
            <span>En qué se va tu plata personal · ${nombrePeriodo}</span>
            <button type="button" class="btn btn-outline-secondary btn-sm" data-act="ir-mov-scope" data-f="personal">Ver movimientos personales →</button>
          </div>
          <div class="card-body">
            ${totalGastoPer ? `<div class="row align-items-center g-4">
              <div class="col-sm-4">${donut(gastosPer, totalGastoPer)}</div>
              <div class="col-sm-8">
                <table class="table table-sm small mb-0 align-middle">
                  <thead><tr><th>Categoría personal</th><th class="text-end">Monto</th><th class="text-end">%</th></tr></thead>
                  <tbody>
                    ${gastosPer.map((g) => `<tr><td><span class="d-inline-flex align-items-center gap-2"><span class="dot-cat" style="background:${g.color}"></span>${esc(g.name)}</span></td><td class="text-end num fw-medium">${fmt(g.total)}</td><td class="text-end num text-body-secondary">${Math.round((g.total / totalGastoPer) * 100)} %</td></tr>`).join('')}
                  </tbody>
                </table>
              </div>
            </div>` : '<p class="small text-body-secondary mb-0 py-3 text-center">No hay gastos personales registrados en este período.</p>'}
          </div>
        </div>
      </div>
    </div>`;
}

export function tabInicio() {
  const d = D;
  const modo = getModo();
  const plan = dailyPlan(d);
  const h = calcSalud(d);
  const sii = calcSII(d);

  const dias = S.periodo || 90;
  const desde = FF.addDays(d.today, -(dias - 1));
  const hasta = d.today;
  const nombrePeriodo = { 30: 'últimos 30 días', 90: 'últimos 90 días', 180: 'últimos 6 meses' }[dias];
  const fechaCorta = (i) => FF.shortDate(FF.addDays(desde, i));

  const saldo = serieSaldo(S.accounts, desde, hasta);
  const cambio = saldo[saldo.length - 1] - saldo[0];
  const cambioPct = Math.abs(saldo[0]) >= 50000 ? Math.round((cambio / Math.abs(saldo[0])) * 100) : null;
  const ctx = { desde, hasta, nombrePeriodo, fechaCorta, saldo, cambio, cambioPct, h, sii, plan };

  const rightControls = `<div class="d-flex align-items-center gap-2">
    <span class="badge badge-internal d-none d-sm-inline-block fw-medium">Al ${FF.shortDate(d.today)}</span>
    <select class="form-select form-select-sm w-auto" id="periodo" aria-label="Período de los gráficos">${[[30, '30 días'], [90, '90 días'], [180, '6 meses']].map(([v, l]) => `<option value="${v}" ${dias === v ? 'selected' : ''}>${l}</option>`).join('')}</select>
  </div>`;

  if (modo === 'personal') {
    return `
      ${pageTitle(`Hola, ${esc(firstName())}`, 'Panel personal: tu margen diario seguro, presupuestos y proyección sin ruido empresarial.', rightControls)}
      ${viewModoPersonalPuro(d, ctx)}`;
  }

  const lens = ['resumen', 'negocio', 'personal'].includes(S.panelLens) ? S.panelLens : 'resumen';
  const subtitulo = {
    negocio: 'Panel de negocio: cobros a clientes, costos de trabajo, SII 2026 y liquidez.',
    resumen: 'Vista consolidada de tu liquidez total, autonomía y separación de cuentas.',
    personal: 'Tu bolsillo personal separado al 100 % de la operación del negocio.',
  }[lens];

  const body = lens === 'negocio'
    ? viewNegocio(d, ctx)
    : lens === 'personal'
      ? viewPersonal(d, ctx)
      : viewResumen(d, ctx);

  return `
    ${pageTitle(`Hola, ${esc(firstName())}`, subtitulo, rightControls)}
    ${lensSwitcher(lens, h, sii, plan)}
    ${body}`;
}
