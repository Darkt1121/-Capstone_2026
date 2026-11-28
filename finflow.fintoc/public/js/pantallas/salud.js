/* Inteligencia ejecutiva del Panel:
   1) Salud financiera (0-100) y Días de Autonomía (Runway).
   2) Bolsillo Tributario SII Chile 2026 (Ley N° 21.133: 15,25 % Boletas de Honorarios).
   3) Simulador interactivo "¿Qué pasa si…?" en tiempo real sobre el motor FF.project. */
import { I, fmt, esc, signed, S, getModo } from '../app/estado.js';
import { dailyPlan } from '../graficos/panel.js';
import { chart, phrase, animateNext, setAnimateNext } from '../graficos/proyeccion.js';
import { FF } from '../logica/index.js';
import { cap } from './comunes.js';

export const TASA_SII_2026 = 0.1525; // 15,25 % retención honorarios Chile 2026 (Ley 21.133)

export const SIM = { extraIncome: 0, extraExpense: 0, dailyDelta: 0 };
export const hasSim = () => SIM.extraIncome !== 0 || SIM.extraExpense !== 0 || SIM.dailyDelta !== 0;
export function resetSim() { SIM.extraIncome = 0; SIM.extraExpense = 0; SIM.dailyDelta = 0; }

// 1. Cálculo objetivo de Autonomía (Runway) y Puntaje de Salud Financiera (0-100)
export function calcSalud(d) {
  const p = d.proj; const m = d.month;
  const desde90 = FF.addDays(d.today, -90);
  const histNoInt = d.txs.filter((t) => !t.internal && !t.dup && t.date <= d.today);
  const primera = histNoInt.length ? histNoInt[0].date : d.today;
  const ventana = Math.max(15, Math.min(90, FF.diffDays(primera, d.today) || 30));
  const salidas90 = histNoInt.filter((t) => t.amount < 0 && t.date > desde90).reduce((s, t) => s - t.amount, 0);
  const quemaDiaria = Math.max(1, Math.round(salidas90 / ventana));
  const diasTotal = Math.max(0, Math.floor(d.total / quemaDiaria));
  const diasSobreMinimo = Math.max(0, Math.floor(Math.max(0, d.total - p.minimum) / quemaDiaria));

  // Pilar 1: Liquidez y Proyección (0-40)
  let pLiquidez = 34;
  if (!p.alert && d.total >= p.minimum * 1.5) pLiquidez = 40;
  else if (p.alert) pLiquidez = p.alert.amount >= p.minimum * 0.85 && p.alert.belowOf20 <= 8 ? 21 : 11;

  // Pilar 2: Control de Presupuestos del mes (0-25)
  const ymHoy = FF.monthKey(d.today);
  const pres = FF.budgetStatus(S.presupuestos, d.txs, ymHoy);
  let pPres = 19;
  if (pres.length) {
    pPres = 25;
    for (const b of pres) { if (b.level === 'pasado') pPres -= 8; else if (b.level === 'cerca') pPres -= 4; }
    pPres = Math.max(5, pPres);
  }

  // Pilar 3: Resultado del Negocio o Balance Mensual Personal (0-20)
  let pNeg = 12;
  if (getModo() === 'personal') {
    const ingTot = m.ingreso_negocio + m.ingreso_personal;
    const gasTot = m.gasto_operacional + m.gasto_personal;
    if (ingTot > gasTot) pNeg = ingTot >= gasTot * 1.15 ? 20 : 16;
    else if (ingTot > 0 || gasTot > 0) pNeg = 8;
  } else if (m.utilidad > 0) pNeg = m.utilidad >= m.gasto_personal * 0.7 ? 20 : 15;
  else if (m.ingreso_negocio > 0 || m.gasto_operacional > 0) pNeg = 5;

  // Pilar 4: Orden Contable / Sin movimientos dudosos (0-15)
  const porRevisar = d.txs.filter((t) => !t.internal && t.review).length;
  const pOrden = Math.max(4, 15 - porRevisar * 2);

  const score = Math.min(100, Math.max(0, pLiquidez + pPres + pNeg + pOrden));
  const nivel = score >= 76
    ? { label: 'Salud sólida', cls: 'badge-negocio', stroke: 'var(--s1)' }
    : score >= 52
      ? { label: 'Atención preventiva', cls: 'badge-review', stroke: 'var(--warn)' }
      : { label: 'Caja exigida', cls: 'text-bg-danger', stroke: 'var(--danger)' };

  // Acción prioritaria #1 recomendada
  const pasados = pres.filter((b) => b.level === 'pasado');
  let accion = { texto: 'Tu caja está equilibrada. Puedes definir una nueva meta de ahorro.', act: 'tab', tab: 'plan', btn: 'Ver metas →' };
  if (p.alert) {
    const falta = Math.max(1000, Math.ceil((p.minimum - p.alert.amount) / 28 / 500) * 500);
    accion = { texto: `Riesgo semana del ${FF.shortDate(p.alert.start)}: prueba ahorrar ~${fmt(falta)}/día en el simulador.`, act: 'open-sim', tab: '', btn: 'Simular solución ↓' };
  } else if (pasados.length) {
    accion = { texto: `Superaste el presupuesto de ${pasados[0].categoria} este mes.`, act: 'tab', tab: 'plan', btn: 'Ajustar tope →' };
  } else if (porRevisar > 0) {
    accion = { texto: `Tienes ${porRevisar} ${porRevisar === 1 ? 'movimiento dudoso' : 'movimientos dudosos'} por confirmar.`, act: 'ver-revisar', tab: '', btn: 'Confirmar →' };
  }

  return { score, ...nivel, diasTotal, diasSobreMinimo, quemaDiaria, porRevisar, accion };
}

// 2. Cálculo Bolsillo SII Chile 2026 (15,25 % Boletas de Honorarios)
export function calcSII(d) {
  const ymHoy = FF.monthKey(d.today);
  const actual = FF.monthSummary(d.txs, ymHoy);
  // Si el mes en curso aún no registra cobros de negocio, mostramos el último mes cerrado para dar contexto real.
  const usarActual = actual.ingreso_negocio > 0;
  const ref = usarActual ? actual : d.month;
  const ymRef = usarActual ? ymHoy : d.ym;
  const retenido = !!S.siiRetenido;
  const ingresoBanco = ref.ingreso_negocio;

  if (retenido) {
    const brutoEstimado = ingresoBanco ? Math.round(ingresoBanco / (1 - TASA_SII_2026)) : 0;
    const retencionCubierta = brutoEstimado - ingresoBanco;
    return {
      ym: ymRef,
      mesNombre: FF.monthName(ymRef),
      retenido: true,
      ingresoBanco,
      brutoEstimado,
      gastoOperacional: ref.gasto_operacional,
      utilidadBruta: ref.utilidad,
      montoSII: retencionCubierta,
      utilidadLiquida: ref.utilidad,
    };
  }
  const reservaPorPagar = Math.round(ingresoBanco * TASA_SII_2026);
  return {
    ym: ymRef,
    mesNombre: FF.monthName(ymRef),
    retenido: false,
    ingresoBanco,
    brutoEstimado: ingresoBanco,
    gastoOperacional: ref.gasto_operacional,
    utilidadBruta: ref.utilidad,
    montoSII: reservaPorPagar,
    utilidadLiquida: ref.utilidad - reservaPorPagar,
  };
}

// Tarjeta de Autonomía de Caja y Salud Financiera (usada en lente Resumen)
export function healthCard(d) {
  const h = calcSalud(d);
  const R = 26; const C = (2 * Math.PI * R).toFixed(2);
  const off = (C * (1 - h.score / 100)).toFixed(2);
  return `
    <div class="card card-lift h-100">
      <div class="card-body d-flex flex-column justify-content-between gap-3">
        <div class="d-flex align-items-center gap-3">
          <div class="score-ring-wrap flex-shrink-0" role="img" aria-label="Puntaje de salud financiera ${h.score} de 100">
            <svg width="68" height="68" viewBox="0 0 68 68">
              <circle cx="34" cy="34" r="${R}" fill="none" stroke="var(--line)" stroke-width="6"/>
              <circle class="score-arc ${animateNext ? 'anim' : ''}" cx="34" cy="34" r="${R}" fill="none" style="stroke:${h.stroke};--ring-c:${C};--ring-off:${off}" stroke-width="6" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${off}" transform="rotate(-90 34 34)"/>
              <text x="34" y="38" text-anchor="middle" font-size="16" font-weight="800" fill="currentColor" class="num" data-count-int="${h.score}">${h.score}</text>
            </svg>
          </div>
          <div class="min-w-0">
            <div class="d-flex flex-wrap align-items-center gap-2 mb-1">
              <span class="step-num">Autonomía de caja</span>
              <span class="badge ${h.cls}">${h.label}</span>
            </div>
            <div class="fs-4 fw-bold num lh-sm">${h.diasTotal} días <span class="fs-6 fw-normal text-body-secondary">de respaldo total</span></div>
            <div class="small text-body-secondary num mt-1">${h.diasSobreMinimo} días sobre tu mínimo · ritmo total ~${fmt(h.quemaDiaria)}/día</div>
          </div>
        </div>
        <div class="subtile py-2 px-3 d-flex flex-wrap justify-content-between align-items-center gap-2 small">
          <span class="text-body-secondary">${esc(h.accion.texto)}</span>
          <button type="button" class="btn btn-sm btn-outline-primary py-1 px-2 text-nowrap" data-act="${h.accion.act}" ${h.accion.tab ? `data-tab="${h.accion.tab}"` : ''}>${esc(h.accion.btn)}</button>
        </div>
      </div>
    </div>`;
}

// Tarjeta Bolsillo SII Honorarios Chile 2026 (usada exclusivamente en lente Mi Negocio)
export function siiCard(d) {
  const sii = calcSII(d);
  return `
    <div class="card card-lift h-100">
      <div class="card-body d-flex flex-column justify-content-between gap-3">
        <div>
          <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
            <span class="step-num">Bolsillo SII · Honorarios 2026 (15,25 %)</span>
            <div class="btn-group btn-group-sm" role="group" aria-label="Modalidad retención SII">
              <button type="button" class="btn ${!sii.retenido ? 'btn-primary' : 'btn-outline-secondary'} py-1 px-2" data-act="sii-modo" data-retenido="0" aria-pressed="${!sii.retenido}">Pago directo F29</button>
              <button type="button" class="btn ${sii.retenido ? 'btn-primary' : 'btn-outline-secondary'} py-1 px-2" data-act="sii-modo" data-retenido="1" aria-pressed="${sii.retenido}">Empresa retuvo</button>
            </div>
          </div>
          <div class="row g-2 mt-1">
            <div class="col-6">
              <div class="subtile py-2 px-3 h-100">
                <div class="small text-body-secondary">${sii.retenido ? 'Retención ya cubierta' : 'Apartar para SII (15,25 %)'}</div>
                <div class="fs-5 fw-bold num mt-1 ${sii.retenido ? 'text-body-secondary' : 'text-warning-emphasis'}">${fmt(sii.montoSII)}</div>
              </div>
            </div>
            <div class="col-6">
              <div class="subtile subtile-negocio py-2 px-3 h-100">
                <div class="small text-body-secondary">Tu sueldo libre post-SII</div>
                <div class="fs-5 fw-bold num mt-1 ${sii.utilidadLiquida >= 0 ? 'text-primary-emphasis' : 'text-danger'}">${signed(sii.utilidadLiquida).replace(/^\+/, '')}</div>
              </div>
            </div>
          </div>
        </div>
        <div class="small text-body-secondary">
          En <strong>${cap(sii.mesNombre)}</strong> recibiste <strong class="num text-body">${fmt(sii.ingresoBanco)}</strong> de clientes${sii.retenido ? ` (~<span class="num">${fmt(sii.brutoEstimado)}</span> brutos con retención Ley 21.133 pagada por la empresa).` : ': aparta esa reserva antes de pasar la ganancia a tus gastos personales.'}
        </div>
      </div>
    </div>`;
}

export function healthAndSiiRow(d) {
  return `<div class="col-lg-6 fade-up">${healthCard(d)}</div><div class="col-lg-6 fade-up">${siiCard(d)}</div>`;
}

// 3. Motor de Simulación "¿Qué pasa si…?" sobre FF.project
export function simulateData(d) {
  if (!hasSim()) return d;
  const startSim = d.total - SIM.extraExpense;
  const base = FF.project(d.txs, startSim, d.today, S.minimum);
  const points = base.points.map((pt, idx) => {
    const delta = SIM.extraIncome + (idx + 1) * 7 * SIM.dailyDelta;
    const p10 = pt.p10 + delta;
    const p50 = pt.p50 + delta;
    const p90 = pt.p90 + delta;
    let belowOf20 = 0;
    if (p50 < S.minimum) {
      const span = Math.max(1, p90 - p50);
      belowOf20 = Math.min(20, Math.max(10, Math.round(10 + ((S.minimum - p50) / span) * 8)));
    } else if (p10 < S.minimum) {
      const span = Math.max(1, p50 - p10);
      belowOf20 = Math.max(1, Math.min(9, Math.round(((S.minimum - p10) / span) * 8)));
    }
    return { ...pt, p10, p50, p90, below: belowOf20 / 20, belowOf20 };
  });
  const worst = points.reduce((m, q) => (q.belowOf20 > m.belowOf20 || (q.belowOf20 === m.belowOf20 && q.p50 < m.p50) ? q : m), points[0]);
  const alert = base.enough && (worst.p50 < S.minimum || worst.belowOf20 >= 3)
    ? { week: worst.week, start: worst.start, end: worst.end, amount: worst.p50, belowOf20: Math.max(1, worst.belowOf20), daysCovered: Math.max(0, Math.floor(worst.p50 / base.dailyPersonal)) }
    : null;
  const totalSim = d.total - SIM.extraExpense + SIM.extraIncome + 28 * SIM.dailyDelta;
  return {
    ...d,
    total: totalSim,
    proj: { ...base, startBalance: startSim, points, alert },
  };
}

export function simStageHtml(d, opts = {}) {
  const sim = hasSim();
  const target = sim ? simulateData(d) : d;
  const p = target.proj; const a = p.alert;
  const baseAlert = d.proj.alert;
  const planSim = dailyPlan(target);
  const w = opts.w || 760; const h = opts.h || 200;

  let estadoBadge = a
    ? `<span class="badge badge-review">Atención semana del ${FF.shortDate(a.start)}</span>`
    : '<span class="badge badge-negocio">Sobre tu mínimo</span>';
  if (sim) {
    if (baseAlert && !a) estadoBadge = '<span class="badge badge-negocio">✓ ¡Riesgo evitado en simulación!</span>';
    else if (!baseAlert && a) estadoBadge = `<span class="badge text-bg-danger">⚠ Activa alerta (${FF.shortDate(a.start)})</span>`;
    else estadoBadge = `<span class="badge badge-personal">Escenario simulado</span>`;
  }

  return `
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
      <div class="d-flex flex-wrap align-items-center gap-2">
        ${estadoBadge}
        ${sim ? `<span class="small text-body-secondary">Margen diario resultante: <strong class="num ${planSim.perDay > 0 ? 'text-primary-emphasis' : 'text-danger'}">${fmt(planSim.perDay)}/día</strong> <span class="faint">(actual ${fmt(dailyPlan(d).perDay)}/día)</span></span>` : ''}
      </div>
      ${sim ? '<button type="button" class="btn btn-link btn-sm p-0 small" data-act="sim-reset">Restablecer datos reales</button>' : ''}
    </div>
    <div class="chart-wrap">${chart(target, { w, h, compact: !!opts.compact, noDrag: sim || !!opts.noDrag })}</div>
    <p class="small text-body-secondary mt-2 mb-0">${esc(phrase(p))}${p.enough ? ` En 4 semanas, saldo probable: <strong class="num text-body">${fmt(p.points[3].p50)}</strong> (rango <span class="num">${fmt(p.points[3].p10)}</span> a <span class="num">${fmt(p.points[3].p90)}</span>).` : ''}</p>`;
}

export function simControlsHtml(openDefault = false) {
  const isOpen = openDefault || hasSim();
  const esPer = getModo() === 'personal';
  return `
    <details class="plan-drawer" id="sim-drawer" ${isOpen ? 'open' : ''}>
      <summary class="plan-drawer-btn">
        <span class="d-inline-flex align-items-center gap-2"><span>⚡ Simulador "¿Qué pasa si…?"</span><span class="small text-body-secondary fw-normal d-none d-sm-inline">· Prueba ${esPer ? 'ingresos extra, compras o ahorro diario' : 'cobros extra, equipos o ahorro diario'} sin tocar tus datos</span></span>
        <span class="drawer-chevron" aria-hidden="true">▾</span>
      </summary>
      <div class="plan-drawer-body">
        <div class="d-flex flex-wrap align-items-center gap-2 mb-3">
          <span class="small text-body-secondary me-1">Escenarios rápidos:</span>
          <button type="button" class="btn btn-sm btn-outline-primary py-1 px-2" data-act="sim-preset" data-inc="250000" data-exp="0" data-day="0">${esPer ? '+ Ingreso extra $250 mil' : '+ Cobro proyecto $250 mil'}</button>
          <button type="button" class="btn btn-sm btn-outline-secondary py-1 px-2" data-act="sim-preset" data-inc="0" data-exp="180000" data-day="0">${esPer ? '− Gasto imprevisto $180 mil' : '− Compra equipo $180 mil'}</button>
          <button type="button" class="btn btn-sm btn-outline-secondary py-1 px-2" data-act="sim-preset" data-inc="0" data-exp="0" data-day="-3000">Ahorrar $3.000/día</button>
          ${hasSim() ? '<button type="button" class="btn btn-ghost-danger ms-auto" data-act="sim-reset">× Limpiar</button>' : ''}
        </div>
        <div class="row g-3">
          <div class="col-md-4">
            <div class="d-flex justify-content-between small mb-1">
              <label class="form-label mb-0" for="sim-ingreso">Ingreso extra puntual</label>
              <strong class="num text-success-emphasis" id="sim-lbl-ingreso">+${fmt(SIM.extraIncome)}</strong>
            </div>
            <input type="range" class="form-range" id="sim-ingreso" min="0" max="1000000" step="25000" value="${SIM.extraIncome}">
          </div>
          <div class="col-md-4">
            <div class="d-flex justify-content-between small mb-1">
              <label class="form-label mb-0" for="sim-gasto">Gasto o compra hoy</label>
              <strong class="num ${SIM.extraExpense ? 'text-danger' : 'text-body-secondary'}" id="sim-lbl-gasto">−${fmt(SIM.extraExpense)}</strong>
            </div>
            <input type="range" class="form-range" id="sim-gasto" min="0" max="800000" step="25000" value="${SIM.extraExpense}">
          </div>
          <div class="col-md-4">
            <div class="d-flex justify-content-between small mb-1">
              <label class="form-label mb-0" for="sim-diario">Ajuste gasto diario</label>
              <strong class="num ${SIM.dailyDelta < 0 ? 'text-primary-emphasis' : SIM.dailyDelta > 0 ? 'text-warning-emphasis' : 'text-body-secondary'}" id="sim-lbl-diario">${SIM.dailyDelta === 0 ? '$0/día' : (SIM.dailyDelta < 0 ? 'Ahorro ' + fmt(-SIM.dailyDelta) + '/día' : '+' + fmt(SIM.dailyDelta) + '/día')}</strong>
            </div>
            <input type="range" class="form-range" id="sim-diario" min="-10000" max="10000" step="1000" value="${SIM.dailyDelta}">
          </div>
        </div>
      </div>
    </details>`;
}

// Actualiza a 60fps solo el escenario del gráfico y etiquetas sin destruir el foco del slider <input type="range">.
export function refreshSimStage(d) {
  if (!d) return;
  const li = document.getElementById('sim-lbl-ingreso');
  const lg = document.getElementById('sim-lbl-gasto');
  const ld = document.getElementById('sim-lbl-diario');
  if (li) li.textContent = '+' + fmt(SIM.extraIncome);
  if (lg) { lg.textContent = '−' + fmt(SIM.extraExpense); lg.className = 'num ' + (SIM.extraExpense ? 'text-danger' : 'text-body-secondary'); }
  if (ld) {
    ld.textContent = SIM.dailyDelta === 0 ? '$0/día' : (SIM.dailyDelta < 0 ? 'Ahorro ' + fmt(-SIM.dailyDelta) + '/día' : '+' + fmt(SIM.dailyDelta) + '/día');
    ld.className = 'num ' + (SIM.dailyDelta < 0 ? 'text-primary-emphasis' : SIM.dailyDelta > 0 ? 'text-warning-emphasis' : 'text-body-secondary');
  }
  const stage = document.getElementById('sim-stage');
  if (stage) {
    setAnimateNext(false);
    const isCompact = stage.dataset.compact === '1';
    stage.innerHTML = simStageHtml(d, { w: 760, h: isCompact ? 200 : 300, compact: isCompact });
  }
}
