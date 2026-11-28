/* Estructura de la app y Copiloto 2.0 "Fin" ("Pregúntale a FinFlow"):
   - IA en vivo con Groq + motor analítico local de respaldo.
   - Acciones ejecutables en 1 clic (presupuestos, metas, saldo mínimo y simulador).
   - Mini-tarjetas visuales dentro de las respuestas (Generative UI).
   - Conciencia de Modo (Personal vs. Negocio) y pestaña activa + Insight proactivo.
   - Entrada por voz nativa (es-CL), streaming fluido, copiado y memoria de sesión. */
import { I, fmt, esc, S, BADGE, brand, getModo } from './estado.js';
import { api } from './importar.js';
import { notifBoton, avisoSimple } from './notificaciones.js';
import { D, render, go } from './render.js';
import { dailyPlan, spendByTag } from '../graficos/panel.js';
import { setAnimateNext } from '../graficos/proyeccion.js';
import { FF } from '../logica/index.js';
import { tabCal } from '../pantallas/calendario.js';
import { cap, mayus } from '../pantallas/comunes.js';
import { sheet } from '../pantallas/detalle.js';
import { tabInicio } from '../pantallas/inicio.js';
import { tabMovs } from '../pantallas/movimientos.js';
import { tabPerfil } from '../pantallas/perfil.js';
import { tabPlan } from '../pantallas/plan.js';
import { tabProy } from '../pantallas/proyeccion.js';
import { tabReporte } from '../pantallas/reporte.js';
import { SIM, calcSalud, calcSII, simulateData } from '../pantallas/salud.js';

export const CHAT_STORE = 'finflow-chat-v2';

// Pestañas del menú. Es una función para que use los íconos recién cuando se dibuja.
export const TABS = () => [['inicio', 'Inicio', I.home], ['movimientos', 'Movimientos', I.list], ['proyeccion', 'Proyección', I.chart], ['plan', 'Plan', I.target], ['calendario', 'Calendario', I.cal], ['perfil', 'Perfil', I.user]];
export const navButtons = (cls) => TABS().map(([id, label, icon]) => `<button class="nav-link d-flex align-items-center ${cls} ${S.tab === id ? 'active' : ''}" data-act="tab" data-tab="${id}" ${S.tab === id ? 'aria-current="page"' : ''}>${icon}<span>${label}</span></button>`).join('');
export const pageTitle = (title, sub, right) => `<div class="d-flex flex-wrap justify-content-between align-items-end gap-3 border-bottom pb-3 mb-4 fade-up"><div><h1 class="h2 fw-bold mb-1">${title}</h1>${sub ? `<p class="small text-body-secondary mb-0">${sub}</p>` : ''}</div>${right || ''}</div>`;

export function viewApp() {
  if (S.chatOpen === null) S.chatOpen = window.innerWidth >= 1200;
  const body = { inicio: tabInicio, movimientos: tabMovs, proyeccion: tabProy, plan: tabPlan, reporte: tabReporte, calendario: tabCal, perfil: tabPerfil }[S.tab]();
  const titulo = { inicio: 'Panel', movimientos: 'Movimientos', proyeccion: 'Proyección', plan: 'Plan', reporte: 'Reporte', calendario: 'Calendario', perfil: 'Perfil' }[S.tab];
  const nombre = (S.user && S.user.name) || S.holder || '';
  const iniciales = nombre.split(' ').filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join('') || 'FF';
  const modo = getModo();
  const bIcon = I.briefcase || I.chart;
  return `
    <div class="d-flex">
      <nav class="rail d-none d-lg-flex flex-column align-items-center gap-1 py-3 border-end" aria-label="Navegación principal">
        <div class="mb-3"><span class="brand-mark" title="FinFlow">${I.logo}</span></div>
        ${navButtons('flex-column')}
        <span class="avatar mt-auto mb-5" title="${esc(nombre)}">${esc(iniciales)}</span>
      </nav>
      <div class="flex-grow-1 app-col">
        <header class="app-top glass-bar d-flex align-items-center gap-2 px-3 px-lg-4 border-bottom">
          <span class="d-lg-none">${brand()}</span>
          <nav class="d-none d-lg-block small" aria-label="Estás en"><ol class="breadcrumb mb-0">
            <li class="breadcrumb-item"><button class="btn btn-link btn-sm p-0 align-baseline" data-act="tab" data-tab="inicio">Inicio</button></li>
            <li class="breadcrumb-item active fw-medium" aria-current="page">${titulo}</li>
          </ol></nav>
          <div class="topbar-mode-switch d-inline-flex align-items-center ms-1" role="group" aria-label="Modo Negocio o Personal">
            <button type="button" class="topbar-mode-btn mode-neg ${modo === 'negocio' ? 'active' : ''}" data-act="switch-modo" data-modo="negocio" aria-pressed="${modo === 'negocio'}" title="Modo Negocio / Independiente">${bIcon}<span>Negocio</span></button>
            <button type="button" class="topbar-mode-btn mode-per ${modo === 'personal' ? 'active' : ''}" data-act="switch-modo" data-modo="personal" aria-pressed="${modo === 'personal'}" title="Modo Finanzas Personales">${I.user}<span>Personal</span></button>
          </div>
          ${S.sample ? '<div class="d-inline-flex align-items-center gap-2 ms-1"><button class="btn btn-sm btn-primary d-none d-sm-inline-block" data-act="go-auth">Crear mi cuenta</button><button class="btn btn-sm btn-link text-body-secondary px-1" data-act="salir-ejemplo">Salir</button></div>' : ''}
          ${notifBoton()}
          <button type="button" class="btn btn-sm copilot-btn ${S.chatOpen ? 'active' : ''} d-inline-flex align-items-center gap-2" data-act="chat" aria-expanded="${S.chatOpen}" aria-controls="chat">
            <span class="copilot-avatar">${botIcon()}<i class="copilot-online" aria-hidden="true"></i></span>
            <span class="d-none d-sm-inline copilot-label">Pregúntale a FinFlow</span>
            <span class="d-sm-none small fw-bold">IA</span>
          </button>
        </header>
        <main class="px-3 px-lg-4 py-4 app-main"><div class="mx-auto" style="max-width:1200px">${body}</div></main>
      </div>
      ${chatPanel()}
    </div>
    <nav class="navbar fixed-bottom glass-bar border-top d-lg-none p-0 bottom-nav" aria-label="Navegación principal"><div class="nav nav-fill w-100">${navButtons('flex-column')}</div></nav>
    ${S.sheetId ? sheet() : ''}`;
}

export function firstName() { return (S.holder || (S.user && S.user.name) || '').split(' ')[0] || 'hola'; }

// Íconos diferidos (evita problemas de orden de evaluación circular con estado.js)
const botIcon = () => I.bot || '<svg class="ff-bot-svg" viewBox="0 0 32 32" fill="none" aria-hidden="true"><line x1="16" y1="3.5" x2="16" y2="7" stroke="#34D399" stroke-width="2" stroke-linecap="round"/><circle class="bot-ant" cx="16" cy="3" r="2.2" fill="#38BDF8"/><rect x="2.5" y="13" width="3" height="7" rx="1.5" fill="#059669"/><rect x="26.5" y="13" width="3" height="7" rx="1.5" fill="#0284C7"/><rect x="5" y="7" width="22" height="19" rx="7" fill="#10B981" stroke="#34D399" stroke-width="1.2"/><rect x="7.5" y="10" width="17" height="12.5" rx="4.5" fill="#090D16"/><path d="M9.8 12h4.2" stroke="rgba(255,255,255,0.24)" stroke-width="1.2" stroke-linecap="round"/><rect class="bot-eye" x="10.6" y="13.6" width="3.2" height="4.2" rx="1.6" fill="#38BDF8"/><rect class="bot-eye" x="18.2" y="13.6" width="3.2" height="4.2" rx="1.6" fill="#34D399"/><path d="M13.5 19.4c1.3 1.1 3.7 1.1 5 0" stroke="#34D399" stroke-width="1.6" stroke-linecap="round"/></svg>';
const micIcon = () => I.mic || '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 19v3M8 22h8"/></svg>';
const copyIcon = () => I.copy || '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>';
const sparkIcon = () => I.spark || '⚡';

function cargarChatGuardado() {
  try {
    if (typeof sessionStorage === 'undefined') return [];
    const raw = JSON.parse(sessionStorage.getItem(CHAT_STORE) || '[]');
    return Array.isArray(raw) ? raw.slice(-16) : [];
  } catch (e) { return []; }
}
export function guardarChat() {
  try {
    if (typeof sessionStorage !== 'undefined') sessionStorage.setItem(CHAT_STORE, JSON.stringify(AI.msgs.slice(-16)));
  } catch (e) { /* sin sessionStorage */ }
}
export function limpiarChat() {
  AI.msgs = []; AI.error = '';
  try { if (typeof sessionStorage !== 'undefined') sessionStorage.removeItem(CHAT_STORE); } catch (e) { /* nada */ }
}

export const AI = { enabled: false, localFallback: false, busy: false, listening: false, copiedIdx: -1, msgs: cargarChatGuardado(), error: '' };

// Lo que recibe el asistente: solo totales ya calculados, adaptados al modo activo y sin nombres ni RUT.
export function aiSummary() {
  const d = D; const p = d.proj;
  const modo = getModo();
  const tagOf = {}; for (const t of d.txs) if (t.tag) tagOf[FF.counterpartyKey(t.description)] = t.tag;
  const month = (ym) => {
    const s = FF.monthSummary(d.txs, ym);
    return {
      mes: FF.monthName(ym),
      ingresos_negocio: s.ingreso_negocio,
      gastos_negocio: s.gasto_operacional,
      utilidad_negocio: s.utilidad,
      ingresos_personales: s.ingreso_personal,
      gastos_personales: s.gasto_personal,
      traspasos_propios_excluidos: s.internal,
      cantidad_traspasos_propios: s.internalCount,
      gastos_por_categoria: spendByTag(d.txs, ym).map((t) => ({ categoria: t.name, total: t.total })),
    };
  };
  const internasTot = d.txs.filter((t) => t.internal);
  const salud = calcSalud(d);
  const sii = calcSII(d);
  return {
    modo_activo: modo,
    pestana_actual: S.tab,
    fecha_de_los_datos: d.today,
    saldo_total: d.total,
    cuentas: d.bals.map((b) => ({ cuenta: b.name, saldo: b.balance })),
    salud_financiera: {
      puntaje_0_a_100: salud.score,
      estado: salud.label,
      dias_autonomia_total_sin_ingresos: salud.diasTotal,
      dias_sobre_el_minimo: salud.diasSobreMinimo,
      gasto_diario_total_promedio: salud.quemaDiaria,
    },
    impuestos_sii_chile_2026: modo === 'personal' ? null : {
      tasa_retencion_honorarios: '15,25 % (Ley 21.133)',
      mes_referencia: sii.mesNombre,
      modalidad: sii.retenido ? 'empresa retuvo el 15,25 %' : 'pago directo F29 (debe reservar 15,25 %)',
      monto_reserva_o_retencion: sii.montoSII,
      utilidad_liquida_post_sii: sii.utilidadLiquida,
    },
    minimo_que_quiere_mantener: p.minimum,
    puede_gastar_por_dia: dailyPlan(d).perDay,
    gasto_personal_promedio_por_dia: p.dailyPersonal,
    mes_en_curso: month(FF.monthKey(d.today)),
    meses_anteriores: [month(d.ym), month(FF.prevMonth(d.ym))],
    traspasos_entre_cuentas_propias_historial: {
      monto_total_excluido: internasTot.reduce((s, t) => (t.amount > 0 ? s + t.amount : s), 0),
      movimientos_detectados: internasTot.length,
      explicacion: 'Excluidos automáticamente de ingresos y gastos por coincidir con el titular',
    },
    calidad_clasificacion: {
      movimientos_totales: d.txs.length,
      clasificados_con_reglas_propias: d.txs.filter((t) => t.source === 'regla').length,
      pendientes_por_revisar: d.txs.filter((t) => !t.internal && t.review).length,
      posibles_duplicados: d.txs.filter((t) => t.dupOf).length,
    },
    fijos_proximas_4_semanas: p.upcoming.map((u) => ({ fecha: u.date, que: tagOf[FF.counterpartyKey(u.name)] ? FF.titleCase(u.name) : (u.amount > 0 ? 'ingreso recurrente' : 'pago fijo'), monto: u.amount })),
    proyeccion_4_semanas: p.points.map((q) => ({ semana: q.week, desde: q.start, hasta: q.end, saldo_probable: Math.round(q.p50), rango: [Math.round(q.p10), Math.round(q.p90)] })),
    alerta: p.alert ? `podría bajar del mínimo la semana del ${FF.shortDate(p.alert.start)}, llegando a ${fmt(p.alert.amount)}` : 'sin alerta',
    presupuestos_del_mes: FF.budgetStatus(S.presupuestos, d.txs, FF.monthKey(d.today)).map((b) => ({ categoria: b.categoria, tope: b.monto, gastado: b.spent, porcentaje: b.pct })),
    metas_de_ahorro: S.metas.map((m, i) => {
      const g = FF.goalStatus(m, d.txs, d.today, p);
      return { meta: 'meta ' + (i + 1), monto: m.monto, fecha: m.fecha, ahorrado: m.ahorrado, porcentaje_avance: g.pct, estado: g.state, necesita_al_mes: g.needed, evaluacion: g.text };
    }),
  };
}

// Diagnóstico proactivo del día (se muestra apenas abres el copiloto).
export function insightDelDia() {
  if (!D) return null;
  const p = D.proj;
  const h = calcSalud(D);
  const ym = FF.monthKey(D.today);
  const pres = FF.budgetStatus(S.presupuestos, D.txs, ym).sort((a, b) => b.pct - a.pct);
  const porRevisar = D.txs.filter((t) => !t.internal && t.review).length;

  if (p.alert) {
    return {
      tono: 'warn',
      etiqueta: `Radar preventivo · ${FF.shortDate(p.alert.start)}`,
      texto: `Tu saldo proyectado llega a ${fmt(p.alert.amount)}, bajo tu mínimo de ${fmt(p.minimum)}.`,
      q: `Simula ahorrar $3.000 al día`,
      btn: '⚡ Simular ahorro en 1 clic',
    };
  }
  if (pres.length && pres[0].pct >= 80) {
    const b = pres[0];
    return {
      tono: b.pct >= 100 ? 'danger' : 'warn',
      etiqueta: `Presupuesto de ${b.categoria}`,
      texto: `Vas en ${b.pct} % (${fmt(b.spent)} de ${fmt(b.monto)}) durante ${FF.monthName(ym)}.`,
      q: '¿Cómo voy con mis presupuestos de este mes?',
      btn: 'Analizar presupuestos →',
    };
  }
  if (porRevisar > 0) {
    return {
      tono: 'info',
      etiqueta: 'Orden inteligente',
      texto: `Detecté ${porRevisar} ${porRevisar === 1 ? 'movimiento dudoso' : 'movimientos dudosos'} que conviene revisar.`,
      q: '¿Qué movimientos están pendientes por revisar?',
      btn: 'Ver resumen →',
    };
  }
  return {
    tono: 'ok',
    etiqueta: `Salud financiera · ${h.score}/100`,
    texto: `Cuentas con ${h.diasTotal} días de autonomía y ${fmt(dailyPlan(D).perDay)}/día disponibles sobre tu mínimo.`,
    q: 'Simula qué pasa si gano $250.000 extra',
    btn: '⚡ Probar simulación',
  };
}

// Sugerencias dinámicas adaptadas al Modo (Personal vs. Negocio) y a la pestaña activa.
export function sugerenciasContextuales() {
  if (!D) return ['¿Cuánto saldo tengo?', '¿Cuánto puedo gastar por día?'];
  const p = D.proj;
  const ym = FF.monthKey(D.today);
  const pres = FF.budgetStatus(S.presupuestos, D.txs, ym);
  const enAlerta = pres.some((b) => b.level !== 'ok');
  const esPer = getModo() === 'personal';

  if (S.tab === 'movimientos') {
    return [
      '¿Qué movimientos están pendientes por revisar?',
      esPer ? '¿Cuántos traspasos entre mis cuentas se excluyeron?' : '¿Cuánto gané de verdad en mi negocio sin traspasos propios?',
      '¿Cuánto gasté en supermercado el mes pasado?',
      'Pon un presupuesto de $100.000 en supermercado',
    ];
  }
  if (S.tab === 'proyeccion') {
    return [
      p.alert ? `¿Por qué podría bajar de mi mínimo la semana del ${FF.shortDate(p.alert.start)}?` : '¿Cómo viene mi proyección para las próximas 4 semanas?',
      'Simula ahorrar $3.000 al día',
      `Cambia mi saldo mínimo a ${fmt(Math.max(100000, p.minimum + 50000))}`,
      '¿Qué pagos fijos vienen en las próximas semanas?',
    ];
  }
  if (S.tab === 'plan') {
    return [
      '¿Cómo voy con mis presupuestos de este mes?',
      'Pon un presupuesto de $100.000 en supermercado',
      S.metas.length ? '¿Llego a mi meta de ahorro y me alcanza para el arriendo?' : 'Crea una meta de $1.000.000 para vacaciones',
      '¿Cuánto puedo gastar por día sin tocar mi mínimo?',
    ];
  }

  const out = [];
  out.push(p.alert
    ? `¿Por qué podría bajar de mi mínimo la semana del ${FF.shortDate(p.alert.start)}?`
    : '¿Cómo viene mi proyección para las próximas 4 semanas?');
  out.push(esPer
    ? '¿Cuánto puedo gastar por día sin tocar mi mínimo?'
    : '¿Cuánto gané de verdad en mi negocio sin traspasos propios?');
  out.push(enAlerta
    ? '¿Cómo voy con mis presupuestos de este mes?'
    : (esPer ? 'Pon un presupuesto de $100.000 en supermercado' : '¿Cuánto debo apartar para el SII este mes?'));
  out.push(S.metas.length
    ? (esPer ? 'Simula qué pasa si gano $250.000 extra' : '¿Llego a mi meta de ahorro y me alcanza para el arriendo?')
    : 'Simula qué pasa si gano $250.000 extra');
  return out;
}

// ---------- Parser de Intenciones Ejecutables (Copiloto Agéntico en 1 Clic) ----------
export function extraerMontoCLP(texto) {
  const s = String(texto || '').trim();
  const mill = s.match(/(\d+(?:[.,]\d+)?)\s*millon(?:es)?/i);
  if (mill) return Math.round(parseFloat(mill[1].replace(',', '.')) * 1000000);
  const mil = s.match(/(\d+(?:[.,]\d+)?)\s*(?:mil|\bk\b)/i);
  if (mil) return Math.round(parseFloat(mil[1].replace(',', '.')) * 1000);
  const clp = s.replace(/\./g, '').match(/\$?\s*(\d{3,9})\b/);
  return clp ? Number(clp[1]) : 0;
}

export function detectarPropuestaAccion(pregunta) {
  if (!D) return null;
  const q = mayus(pregunta);
  const monto = extraerMontoCLP(pregunta);

  // 1. Ajustar saldo mínimo
  if (/(?:CAMBIA|AJUSTA|SUBE|BAJA|DEJA|PON|FIJA).*MINIMO|MINIMO\s+(?:EN|A|DE)/.test(q) && monto >= 10000) {
    return {
      tipo: 'minimo',
      monto,
      titulo: 'Ajustar reserva mínima',
      detalle: `Cambiar de ${fmt(S.minimum)} a ${fmt(monto)}`,
      btn: `Aplicar mínimo ${fmt(monto)}`,
    };
  }

  // 2. Crear o actualizar presupuesto
  if ((/(?:CREA|PON|PONME|DEFINE|FIJA|AGREGA|AJUSTA|CAMBIA).*(?:PRESUPUESTO|TOPE)/.test(q) || /^(?:PRESUPUESTO|TOPE)\s+(?:DE|PARA|EN)/.test(q)) && monto >= 5000) {
    const conocidas = [...new Set([...FF.CATEGORIAS, ...S.presupuestos.map((p) => p.categoria), ...D.txs.map((t) => t.tag).filter(Boolean)])];
    let cat = conocidas.filter((c) => c && c !== 'otros' && q.includes(mayus(c))).sort((a, b) => b.length - a.length)[0];
    if (!cat) {
      const mCat = String(pregunta).match(/(?:en|para)\s+([a-záéíóúñ ]{3,28})$/i);
      cat = mCat ? mCat[1].trim().toLowerCase() : 'supermercado';
    }
    return {
      tipo: 'presupuesto',
      categoria: cat.toLowerCase().slice(0, 40),
      monto,
      titulo: `Presupuesto mensual · ${cap(cat)}`,
      detalle: `Tope mensual de ${fmt(monto)}`,
      btn: `Guardar tope de ${fmt(monto)}`,
    };
  }

  // 3. Crear meta de ahorro
  if (/(?:CREA|NUEVA|AGREGA|DEFINE|PON|PONME)\s+(?:UNA?\s+)?META/.test(q) && monto >= 20000) {
    const mNom = String(pregunta).match(/(?:para|llamada)\s+([a-záéíóúñ0-9 ]{3,35})/i);
    const nombre = mNom ? cap(mNom[1].replace(/\bpor\b.*$/i, '').trim()).slice(0, 50) : 'Fondo de ahorro';
    const fecha = FF.addDays(D.today, 300);
    const aporte = Math.max(10000, Math.round(monto / 10 / 1000) * 1000);
    return {
      tipo: 'meta',
      nombre,
      monto,
      aporte,
      fecha,
      titulo: `Nueva meta · ${nombre}`,
      detalle: `Objetivo ${fmt(monto)} · sugerido ${fmt(aporte)}/mes`,
      btn: `Crear meta (${fmt(monto)})`,
    };
  }

  // 4. Simular escenario "¿Qué pasa si…?"
  if ((/SIMULA|QUE PASA SI|SI COBRO|SI GANO|SI RECIBO|SI COMPRO|SI GASTO|SI AHORRO/.test(q)) && monto >= 500) {
    let inc = 0; let exp = 0; let day = 0;
    if (/AHORR|REDUZCO|BAJO.*GASTO|AL DIA|\/DIA|DIARIO/.test(q)) day = -Math.min(20000, monto);
    else if (/COMPRO|GASTO|PAGO|EQUIPO|IMPREVISTO/.test(q)) exp = monto;
    else inc = monto;
    const desc = inc ? `Ingreso puntual +${fmt(inc)}` : exp ? `Gasto hoy −${fmt(exp)}` : `Ahorro diario ${fmt(-day)}/día`;
    return {
      tipo: 'simular',
      inc,
      exp,
      day,
      titulo: 'Simulador interactivo',
      detalle: desc,
      btn: '⚡ Aplicar en el gráfico en vivo',
    };
  }

  return null;
}

export function ejecutarAccionChat(idx) {
  const m = AI.msgs[idx];
  if (!m || !m.accion || m.accion.aplicada) return;
  const a = m.accion;
  if (a.tipo === 'minimo') {
    S.minimum = a.monto;
    a.aplicada = true;
    guardarChat();
    avisoSimple('Reserva mínima actualizada', `Tu saldo mínimo protegido quedó en ${fmt(a.monto)}.`);
    setAnimateNext(true);
    render();
    return;
  }
  if (a.tipo === 'presupuesto') {
    S.presupuestos = S.presupuestos.filter((p) => p.categoria !== a.categoria).concat({ categoria: a.categoria, monto: a.monto });
    a.aplicada = true;
    guardarChat();
    avisoSimple('Presupuesto guardado', `Tope mensual de ${fmt(a.monto)} activado para ${cap(a.categoria)}.`);
    setAnimateNext(true);
    render();
    return;
  }
  if (a.tipo === 'meta') {
    if (S.metas.length < 20) {
      S.metas.push({ nombre: a.nombre, monto: a.monto, fecha: a.fecha, aporte: a.aporte, ahorrado: 0 });
    }
    a.aplicada = true;
    guardarChat();
    avisoSimple('Meta creada', `Se agregó "${a.nombre}" (${fmt(a.monto)}) a tu Plan.`);
    setAnimateNext(true);
    render();
    return;
  }
  if (a.tipo === 'simular') {
    SIM.extraIncome = a.inc || 0;
    SIM.extraExpense = a.exp || 0;
    SIM.dailyDelta = a.day || 0;
    a.aplicada = true;
    guardarChat();
    if (S.tab !== 'inicio' && S.tab !== 'proyeccion') S.tab = 'inicio';
    if (getModo() === 'negocio' && S.tab === 'inicio' && S.panelLens === 'personal') S.panelLens = 'resumen';
    if (window.innerWidth < 1200) S.chatOpen = false;
    setAnimateNext(true);
    render();
    const dr = document.getElementById('sim-drawer');
    if (dr) { dr.open = true; if (dr.scrollIntoView) dr.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    avisoSimple('Escenario simulado', `${a.detalle} aplicado sobre tu curva de proyección.`);
  }
}

// ---------- Mini-tarjetas visuales dentro del chat (Generative UI) ----------
export function tarjetaVisualParaMensaje(pregunta, respuesta) {
  if (!D) return '';
  const txt = mayus((pregunta || '') + ' ' + (respuesta || ''));
  const esPer = getModo() === 'personal';

  if (!esPer && /\bSII\b|IMPUESTO|HONORARIO|RETENCION|F29/.test(txt)) {
    const sii = calcSII(D);
    return `<div class="chat-viz-card mt-2">
      <div class="d-flex justify-content-between align-items-center small mb-1"><span class="fw-semibold">Bolsillo SII · ${cap(sii.mesNombre)}</span><span class="badge ${BADGE.negocio}">15,25 %</span></div>
      <div class="row g-2 text-center">
        <div class="col-6"><div class="chat-viz-tile"><div class="faint">Reserva SII</div><div class="fw-bold num text-warning-emphasis">${fmt(sii.montoSII)}</div></div></div>
        <div class="col-6"><div class="chat-viz-tile"><div class="faint">Libre post-SII</div><div class="fw-bold num text-primary-emphasis">${fmt(sii.utilidadLiquida)}</div></div></div>
      </div>
    </div>`;
  }

  if (/SALUD|AUTONOMIA|RUNWAY|PUNTAJE/.test(txt)) {
    const h = calcSalud(D);
    return `<div class="chat-viz-card mt-2">
      <div class="d-flex justify-content-between align-items-center small mb-1"><span class="fw-semibold">Salud financiera</span><span class="badge ${h.cls} num">${h.score}/100</span></div>
      <div class="progress mb-2" style="height:7px"><div class="progress-bar" style="width:${h.score}%;background:${h.stroke}"></div></div>
      <div class="d-flex justify-content-between small text-body-secondary num"><span>${h.diasTotal} días respaldo</span><span>~${fmt(h.quemaDiaria)}/día</span></div>
    </div>`;
  }

  if (/PRESUPUESTO|TOPE/.test(txt) && S.presupuestos.length) {
    const ym = FF.monthKey(D.today);
    const list = FF.budgetStatus(S.presupuestos, D.txs, ym).sort((a, b) => b.pct - a.pct).slice(0, 3);
    const col = { ok: '', cerca: 'bg-warning', pasado: 'bg-danger' };
    return `<div class="chat-viz-card mt-2 d-flex flex-column gap-2">
      ${list.map((b) => `<div>
        <div class="d-flex justify-content-between small mb-1"><span>${esc(cap(b.categoria))}</span><span class="num fw-semibold">${fmt(b.spent)} / ${fmt(b.monto)} (${b.pct} %)</span></div>
        <div class="progress" style="height:6px"><div class="progress-bar ${col[b.level]}" style="width:${Math.min(100, b.pct)}%"></div></div>
      </div>`).join('')}
    </div>`;
  }

  if (/META|AHORR/.test(txt) && S.metas.length && !/SIMULA/.test(txt)) {
    const m0 = S.metas[0];
    const av = Math.min(100, Math.round((m0.ahorrado / (m0.monto || 1)) * 100));
    return `<div class="chat-viz-card mt-2">
      <div class="d-flex justify-content-between small mb-1"><span class="fw-semibold">${esc(m0.nombre)}</span><span class="num">${av} %</span></div>
      <div class="progress mb-1" style="height:7px"><div class="progress-bar bar-personal" style="width:${av}%"></div></div>
      <div class="d-flex justify-content-between small text-body-secondary num"><span>${fmt(m0.ahorrado)} ahorrados</span><span>Meta ${fmt(m0.monto)}</span></div>
    </div>`;
  }

  if (/PROYECCION|MINIMO|SEMANA|ALERTA|RANGO/.test(txt) && D.proj.points.length === 4) {
    const pts = D.proj.points;
    const min = D.proj.minimum;
    const maxV = Math.max(min * 1.15, ...pts.map((x) => x.p50), 1);
    return `<div class="chat-viz-card mt-2">
      <div class="d-flex justify-content-between small mb-2"><span class="fw-semibold">Próximas 4 semanas</span><span class="faint num">Mínimo ${fmt(min)}</span></div>
      <div class="chat-spark-grid">
        ${pts.map((pt) => {
          const hPct = Math.max(16, Math.min(100, Math.round((Math.max(0, pt.p50) / maxV) * 100)));
          const warn = pt.p50 < min || pt.belowOf20 >= 3;
          return `<div class="chat-spark-col">
            <div class="chat-spark-bar-wrap"><div class="chat-spark-bar ${warn ? 'is-warn' : ''}" style="height:${hPct}%"></div></div>
            <span class="faint">S${pt.week}</span>
            <strong class="num">${Math.round(pt.p50 / 1000)}k</strong>
          </div>`;
        }).join('')}
      </div>
    </div>`;
  }

  return '';
}

// Chips de navegación rápida al pie de cada respuesta del asistente.
export function accionesParaMensaje(pregunta, respuesta) {
  const txt = mayus((pregunta || '') + ' ' + (respuesta || ''));
  const esPer = getModo() === 'personal';
  const chips = [];
  const add = (act, tab, label) => {
    if (chips.length >= 2) return;
    if (act === 'tab' && S.tab === tab) return;
    if (!chips.some((c) => c[0] === act && c[1] === tab)) chips.push([act, tab, label]);
  };
  if (/PROYECCION|MINIMO|SEMANA|ALERTA|RANGO|ARRIENDO/.test(txt)) add('tab', 'proyeccion', 'Ver Proyección →');
  if (/PRESUPUESTO|TOPE|META|AHORR|REGLA/.test(txt)) add('tab', 'plan', 'Ir a Plan →');
  if (!esPer && /NEGOCIO|UTILIDAD|OPERACIONAL|TRASPASO|SII/.test(txt)) add('tab', 'reporte', 'Abrir Reporte →');
  if (/REVISAR|DUPLICADO|REPETIDO/.test(txt)) add('ver-revisar', '', 'Revisar movimientos →');
  if (/SUPERMERCADO|CATEGORIA|GASTE|COBRO|TRASPASO/.test(txt)) add('tab', 'movimientos', 'Ver Movimientos →');
  return chips;
}

// Motor local de respaldo en JS con estructura ejecutiva y vista previa de acciones.
export function respuestaLocal(pregunta, r) {
  const d = D; const p = d.proj; const plan = dailyPlan(d);
  const q = mayus(pregunta);
  const esPer = getModo() === 'personal';
  const ymHoy = FF.monthKey(d.today);
  const ymPasado = d.ym;
  const pidePasado = /MES PASADO|ANTERIOR|ULTIMO MES/.test(q) || q.includes(mayus(FF.monthName(ymPasado)));
  const ymObj = pidePasado ? ymPasado : ymHoy;
  const nombreMesObj = FF.monthName(ymObj);

  // 0. Intenciones ejecutables (Simular, Presupuesto, Mínimo, Meta)
  const prop = detectarPropuestaAccion(pregunta);
  if (prop) {
    if (prop.tipo === 'simular') {
      const prev = { ...SIM };
      SIM.extraIncome = prop.inc || 0; SIM.extraExpense = prop.exp || 0; SIM.dailyDelta = prop.day || 0;
      const simD = simulateData(d);
      Object.assign(SIM, prev);
      const s4 = simD.proj.points[3].p50;
      const nuevoPlan = dailyPlan(simD);
      return `Con **${prop.detalle.toLowerCase()}**, tu saldo probable en 4 semanas pasaría a **${fmt(s4)}**.\n- Margen diario resultante: **${fmt(nuevoPlan.perDay)}/día** (actual ${fmt(plan.perDay)}/día).\n- Estado frente a tu mínimo (${fmt(p.minimum)}): **${simD.proj.alert ? `atención semana del ${FF.shortDate(simD.proj.alert.start)}` : 'sin alerta de liquidez'}**.\nPulsa el botón de abajo para verlo trazado en vivo sobre tu gráfico.`;
    }
    if (prop.tipo === 'presupuesto') {
      const gastadoHoy = d.txs.filter((t) => !t.internal && t.amount < 0 && FF.monthKey(t.date) === ymHoy && mayus(t.tag || '') === mayus(prop.categoria)).reduce((s, t) => s - t.amount, 0);
      const pct = Math.round((gastadoHoy / prop.monto) * 100);
      return `Preparé tu presupuesto mensual de **${fmt(prop.monto)}** para **${cap(prop.categoria)}**.\n- Gasto acumulado en ${FF.monthName(ymHoy)}: **${fmt(gastadoHoy)}** (${pct} % del nuevo tope).\nConfírmalo en 1 clic aquí abajo para activarlo y recibir alertas si te acercas al 80 %.`;
    }
    if (prop.tipo === 'minimo') {
      const nuevoLibre = d.total + plan.income - plan.fixed - prop.monto;
      const porDia = Math.max(0, Math.floor(nuevoLibre / 28 / 100) * 100);
      return `Si ajustas tu saldo mínimo protegido a **${fmt(prop.monto)}**, tu margen diario seguro quedará en **${fmt(porDia)}/día**.\n- Saldo actual en cuentas: **${fmt(d.total)}**.\nConfirma abajo para actualizar tu línea roja de reserva.`;
    }
    if (prop.tipo === 'meta') {
      return `Listo para crear tu meta **${prop.nombre}** por **${fmt(prop.monto)}**.\n- Aporte mensual sugerido (10 meses): **${fmt(prop.aporte)}**.\n- Margen diario actual disponible: **${fmt(plan.perDay)}/día**.\nPulsa el botón inferior para agregarla a tu Plan.`;
    }
  }

  // 1. Pendientes por revisar / duplicados
  if (/PENDIENTE|REVISAR|DUDOSO|DUPLICADO/.test(q)) {
    const rev = r.calidad_clasificacion.pendientes_por_revisar;
    const dups = r.calidad_clasificacion.posibles_duplicados;
    return rev
      ? `Tienes **${rev} ${rev === 1 ? 'movimiento pendiente' : 'movimientos pendientes'}** por confirmar${dups ? ` (incluyendo **${dups}** posible duplicado)` : ''}.\n- Movimientos clasificados con tus reglas: **${r.calidad_clasificacion.clasificados_con_reglas_propias}** de ${r.calidad_clasificacion.movimientos_totales}.\n- Confirmarlos mejora la precisión de tus reportes y presupuestos.`
      : `Todo está al día: tienes **0 movimientos dudosos** pendientes de revisión sobre **${r.calidad_clasificacion.movimientos_totales}** registros.`;
  }

  // 1b. Impuestos SII / Salud financiera
  if (/\bSII\b|IMPUESTO|HONORARIO|RETENCION|F29|RENTA/.test(q)) {
    const sii = calcSII(d);
    return sii.retenido
      ? `En ${sii.mesNombre} tus clientes empresa ya cubrieron aproximadamente **${fmt(sii.montoSII)}** de retención SII (15,25 % Ley 21.133).\n- Ingreso líquido recibido en banco: **${fmt(sii.ingresoBanco)}** (~${fmt(sii.brutoEstimado)} brutos).\n- Utilidad líquida disponible de tu negocio: **${fmt(sii.utilidadLiquida)}**.`
      : `Sobre tus ingresos de negocio de ${sii.mesNombre} (${fmt(sii.ingresoBanco)}), conviene apartar **${fmt(sii.montoSII)}** para el SII (15,25 % honorarios 2026).\n- Utilidad neta antes de impuestos: **${fmt(d.month.utilidad)}**.\n- Liquidez real post-SII para ti: **${fmt(sii.utilidadLiquida)}**.`;
  }
  if (/AUTONOMIA|RUNWAY|SALUD|PUNTAJE|DIAS DE RESPALDO|DEJO DE FACTURAR/.test(q)) {
    const h = calcSalud(d);
    return `Tu puntaje de salud financiera es **${h.score}/100 (${h.label})** y cuentas con **${h.diasTotal} días** de autonomía total.\n- Ritmo de salida diario promedio: **${fmt(h.quemaDiaria)}** al día.\n- Colchón antes de tocar tu mínimo (${fmt(p.minimum)}): **${h.diasSobreMinimo} días**.`;
  }

  // Categoría específica
  const todasCats = [...new Set([...FF.CATEGORIAS, ...S.reglas.map((x) => x.categoria), ...S.presupuestos.map((x) => x.categoria), ...d.txs.map((t) => t.tag).filter(Boolean)])];
  const catMatch = todasCats.filter((c) => c && c !== 'otros' && q.includes(mayus(c))).sort((a, b) => b.length - a.length)[0];
  if (catMatch && !/PRESUPUESTO/.test(q)) {
    const sumaMes = (ym) => d.txs.filter((t) => !t.internal && t.amount < 0 && FF.monthKey(t.date) === ym && mayus(t.tag || '') === mayus(catMatch)).reduce((s, t) => s - t.amount, 0);
    const gastado = sumaMes(ymObj);
    const otroYm = pidePasado ? ymHoy : ymPasado;
    const otroGasto = sumaMes(otroYm);
    const pre = r.presupuestos_del_mes.find((b) => mayus(b.categoria) === mayus(catMatch));
    if (!gastado && !otroGasto) return `No registras gastos en **${catMatch}** durante ${nombreMesObj} ni en ${FF.monthName(otroYm)}.`;
    const bullets = [];
    if (otroGasto) bullets.push(`- Comparación: en ${FF.monthName(otroYm)} ${pidePasado ? 'llevas' : 'fueron'} **${fmt(otroGasto)}**.`);
    if (pre) bullets.push(`- Presupuesto mensual: **${fmt(pre.gastado)}** usados de **${fmt(pre.tope)}** (${pre.porcentaje} %).`);
    return `En ${nombreMesObj} ${pidePasado ? 'gastaste' : 'llevas'} **${fmt(gastado)}** en ${catMatch}.${bullets.length ? '\n' + bullets.join('\n') : ''}`;
  }

  // 2. Utilidad / Negocio vs. Personal / Traspasos propios
  if (/NEGOCIO|UTILIDAD|GANANCIA|GANE|TRASPASO/.test(q) && !/ARRIENDO|META/.test(q)) {
    const mp = r.meses_anteriores[0];
    if (esPer && /TRASPASO/.test(q)) {
      const totInt = r.traspasos_entre_cuentas_propias_historial;
      return `FinFlow detectó y excluyó **${fmt(totInt.monto_total_excluido)}** en **${totInt.movimientos_detectados} traspasos** entre tus propias cuentas.\n- Así mover dinero entre tus cuentas no se duplica como ingreso ni como gasto.`;
    }
    const items = [
      `- Ingresos del negocio: **${fmt(mp.ingresos_negocio)}** · Gastos operacionales: **${fmt(mp.gastos_negocio)}**.`,
      `- Gastos personales separados: **${fmt(mp.gastos_personales)}**.`,
    ];
    if (mp.traspasos_propios_excluidos) items.push(`- Traspasos propios excluidos: **${fmt(mp.traspasos_propios_excluidos)}** (${mp.cantidad_traspasos_propios} ${mp.cantidad_traspasos_propios === 1 ? 'movimiento' : 'movimientos'} entre tus cuentas que no inflan ingresos).`);
    return `En ${mp.mes}, la utilidad real de tu negocio fue **${fmt(mp.utilidad_negocio)}**.\n${items.join('\n')}`;
  }

  // 3. Metas de ahorro
  if (/META|AHORR/.test(q)) {
    if (!S.metas.length) return 'Todavía no tienes metas de ahorro creadas. Dime por ejemplo *"Crea una meta de $1.000.000 para vacaciones"* y la configuro en 1 clic.';
    const m0 = S.metas[0];
    const g0 = FF.goalStatus(m0, d.txs, d.today, p);
    const items = [`- Necesitas guardar **${fmt(g0.needed)}** al mes hasta el ${m0.fecha.split('-').reverse().join('/')}.`];
    if (/ARRIENDO/.test(q)) {
      const arr = p.upcoming.find((u) => u.amount < 0 && /ARRIENDO|RENTA/.test(mayus(u.name)));
      if (arr) items.push(`- Tu arriendo de **${fmt(Math.abs(arr.amount))}** ya está contemplado en los pagos fijos de tu proyección.`);
    }
    if (p.alert) items.push(`- Ojo con la semana del ${FF.shortDate(p.alert.start)}: podrías acercarte a **${fmt(p.alert.amount)}** (bajo tu mínimo de ${fmt(p.minimum)}).`);
    return `En tu meta **${m0.nombre}** llevas **${fmt(m0.ahorrado)}** de **${fmt(m0.monto)}** (${g0.pct} %).\n${items.join('\n')}`;
  }

  // 4. "¿Me alcanza para pagar el arriendo / $X?"
  if (/ALCANZA|PUEDO PAGAR|PUEDO COMPRAR|PUEDO GASTAR EN|ARRIENDO/.test(q)) {
    const fijoArriendo = p.upcoming.find((u) => u.amount < 0 && /ARRIENDO|RENTA/.test(mayus(u.name))) || p.recurring.find((u) => u.sign < 0 && /ARRIENDO|RENTA/.test(mayus(u.name)));
    const numMatch = extraerMontoCLP(pregunta);
    if (/ARRIENDO/.test(q) && fijoArriendo) {
      const montoArr = Math.abs(fijoArriendo.amount || fijoArriendo.last || 0);
      return `Sí te alcanza para cubrir tu arriendo estimado de **${fmt(montoArr)}** con tu saldo actual de **${fmt(d.total)}**.\n- Ese cobro ya está descontado dentro de los pagos fijos de las próximas 4 semanas.\n- ${p.alert ? `Cuida tus gastos variables: la semana del ${FF.shortDate(p.alert.start)} podrías bajar a **${fmt(p.alert.amount)}** (tu mínimo es ${fmt(p.minimum)}).` : `Mantienes un margen diario seguro de **${fmt(plan.perDay)}** sobre tu mínimo.`}`;
    }
    if (numMatch >= 1000) {
      const librePost = plan.free - numMatch;
      if (librePost >= 0) return `Sí te alcanza para **${fmt(numMatch)}** manteniendo protegido tu mínimo de ${fmt(p.minimum)}.\n- Saldo disponible hoy: **${fmt(d.total)}**.\n- Margen libre restante para 4 semanas: **${fmt(librePost)}**.`;
      if (d.total >= numMatch) return `Tienes saldo hoy (**${fmt(d.total)}**) para pagar **${fmt(numMatch)}**, pero comprometerías tu reserva mínima de **${fmt(p.minimum)}** frente a los próximos pagos fijos.`;
      return `Hoy no te alcanza: **${fmt(numMatch)}** supera tu saldo total disponible de **${fmt(d.total)}**.`;
    }
  }

  // 5. Presupuestos
  if (/PRESUPUESTO|TOPE/.test(q)) {
    if (!r.presupuestos_del_mes.length) return 'Aún no tienes presupuestos este mes. Escríbeme *"Pon un presupuesto de $100.000 en supermercado"* para crearlo directo desde acá.';
    const orden = r.presupuestos_del_mes.slice().sort((a, b) => b.porcentaje - a.porcentaje);
    const pasados = orden.filter((b) => b.porcentaje >= 100);
    const items = orden.slice(0, 3).map((b) => `- ${cap(b.categoria)}: **${fmt(b.gastado)}** de ${fmt(b.tope)} (${b.porcentaje} %).`);
    return `${pasados.length ? `Superaste el tope en **${pasados.length} ${pasados.length === 1 ? 'categoría' : 'categorías'}**` : `Tienes **${orden.length} presupuestos** bajo control`} en ${r.mes_en_curso.mes}.\n${items.join('\n')}`;
  }

  // 6. Proyección / Alerta
  if (/PROYECCION|SEMANA|MINIMO|CORTO|ALERTA|RANGO|POR QUE/.test(q)) {
    const s4 = r.proyeccion_4_semanas[3];
    const cargos = p.upcoming.filter((u) => u.amount < 0);
    const topCargos = cargos.slice().sort((a, b) => a.amount - b.amount).slice(0, 2).map((u) => `${FF.titleCase(u.name)} (${fmt(Math.abs(u.amount))} el ${FF.shortDate(u.date)})`).join(' y ');
    if (p.alert) {
      return `La semana del ${FF.shortDate(p.alert.start)} tu saldo podría llegar a **${fmt(p.alert.amount)}**, bajo tu mínimo de **${fmt(p.minimum)}**.\n- Pagos fijos que presionan la caja: ${topCargos || 'cargos recurrentes del mes'}.\n- Para evitarlo, mantén tus gastos diarios cerca o bajo **${fmt(plan.perDay)}** (hoy promedias ${fmt(p.dailyPersonal)}/día).`;
    }
    return `Tu proyección se mantiene sobre tu mínimo de **${fmt(p.minimum)}** durante las próximas 4 semanas.\n- Saldo probable en semana 4: **${fmt(s4.saldo_probable)}** (rango ${fmt(s4.rango[0])} a ${fmt(s4.rango[1])}).\n- Margen diario seguro: **${fmt(plan.perDay)}**.`;
  }

  // 7. Pagos fijos próximos
  if (/FIJO|COBRO|CUENTAS POR PAGAR|VIENE|VENCE/.test(q)) {
    const cargos = p.upcoming.filter((u) => u.amount < 0);
    if (!cargos.length) return 'No se detectan pagos fijos pendientes para las próximas 4 semanas.';
    const totalCargos = cargos.reduce((s, u) => s + Math.abs(u.amount), 0);
    const items = cargos.slice(0, 3).map((u) => `- ${FF.shortDate(u.date)}: ${FF.titleCase(u.name)} por **${fmt(Math.abs(u.amount))}**.`);
    return `En las próximas 4 semanas vienen **${cargos.length} pagos fijos** por **${fmt(totalCargos)}**.\n${items.join('\n')}`;
  }

  // 8. Margen diario / Saldo y cuentas
  if (/POR DIA|DIARIO|HOY|MARGEN|SALDO|PLATA|TENGO|CUENTA/.test(q)) {
    const items = r.cuentas.map((c) => `- ${c.cuenta}: **${fmt(c.saldo)}**.`);
    items.push(`- Margen diario seguro (protegiendo tu mínimo de ${fmt(p.minimum)}): **${fmt(plan.perDay)}** / día.`);
    return `Tu saldo total consolidado es **${fmt(r.saldo_total)}** al ${FF.shortDate(r.fecha_de_los_datos)}.\n${items.join('\n')}`;
  }

  // 9. Resumen ejecutivo por defecto (adaptado a Personal vs. Negocio)
  const mp = r.meses_anteriores[0];
  if (esPer) {
    return `Hoy cuentas con **${fmt(r.saldo_total)}** de saldo total y puedes gastar **${fmt(r.puede_gastar_por_dia)}** al día con tranquilidad.\n- Gastos personales en ${mp.mes}: **${fmt(mp.gastos_personales)}**.\n- Reserva mínima protegida: **${fmt(r.minimo_que_quiere_mantener)}** (${r.alerta}).`;
  }
  return `Hoy cuentas con **${fmt(r.saldo_total)}** de saldo total y un margen seguro de **${fmt(r.puede_gastar_por_dia)}** por día.\n- Utilidad neta del negocio en ${mp.mes}: **${fmt(mp.utilidad_negocio)}**.\n- Reserva mínima protegida: **${fmt(r.minimo_que_quiere_mantener)}** (${r.alerta}).`;
}

// Formateo seguro y rico: escapa HTML, aplica **negritas**, convierte cifras $ y % a .num tabular y arma listas <ul>.
function lineaRica(s) {
  return s
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/([+−-]?\$\d+(?:\.\d{3})*(?:,\d+)?(?:\s*(?:mil|M))?|\b\d+(?:[.,]\d+)?\s*%)/g, '<span class="num">$1</span>');
}
export function formatoIA(texto) {
  const limpio = esc(String(texto || '').trim());
  const lineas = limpio.split(/\n+/);
  let html = ''; let enLista = false;
  for (const raw of lineas) {
    const ln = raw.trim();
    if (!ln) continue;
    const itemMatch = ln.match(/^(?:[-•*])\s+(.*)$/);
    if (itemMatch) {
      if (!enLista) { html += '<ul class="chat-list mb-2">'; enLista = true; }
      html += `<li>${lineaRica(itemMatch[1])}</li>`;
    } else {
      if (enLista) { html += '</ul>'; enLista = false; }
      html += `<p class="mb-2">${lineaRica(ln)}</p>`;
    }
  }
  if (enLista) html += '</ul>';
  return html;
}

export function chatPanel() {
  const esPer = getModo() === 'personal';
  const ideas = sugerenciasContextuales();
  const yaPreguntadas = new Set(AI.msgs.filter((m) => m.rol === 'usuario').map((m) => mayus(m.texto)));
  const sugerenciasRestantes = ideas.filter((q) => !yaPreguntadas.has(mayus(q)));
  const modoBadge = AI.enabled && !AI.localFallback
    ? '<span class="badge badge-negocio">IA en vivo</span>'
    : '<span class="badge badge-internal" title="Motor analítico instantáneo en tu navegador">Motor activo</span>';

  const ins = insightDelDia();
  const insightHtml = ins ? `<div class="chat-insight chat-insight-${ins.tono} mb-2">
      <div class="d-flex justify-content-between align-items-center gap-2 mb-1">
        <span class="chat-insight-tag">${sparkIcon()} ${esc(ins.etiqueta)}</span>
      </div>
      <div class="small text-body-secondary mb-2">${esc(ins.texto)}</div>
      <button type="button" class="btn btn-sm btn-outline-primary py-1 px-2 w-100" data-act="ask-idea" data-q="${esc(ins.q)}">${esc(ins.btn)}</button>
    </div>` : '';

  const introTexto = esPer
    ? 'Analizo tu saldo, presupuestos y proyección, y también puedo <strong>crear presupuestos, metas o simular escenarios</strong> por ti.'
    : 'Analizo tu negocio, reserva SII y liquidez, y también puedo <strong>ejecutar simulaciones, presupuestos o metas</strong> en 1 clic.';

  const inicio = `<div class="d-flex gap-2 fade-up"><span class="chat-logo">${botIcon()}</span><div class="chat-ia small">
      <div class="chat-ia-bubble mb-2">
        <p class="mb-1">Hola, <strong>${esc(firstName())}</strong>. Soy <strong>Fin</strong>, tu copiloto financiero.</p>
        <p class="text-body-secondary mb-0">${introTexto}</p>
      </div>
      ${insightHtml}
      <div class="d-flex flex-column align-items-start gap-2 mt-2">${ideas.map((q) => `<button class="btn btn-sm btn-outline-secondary text-start w-100 chat-idea-btn" data-act="ask-idea" data-q="${esc(q)}">${esc(q)}</button>`).join('')}</div>
    </div></div>`;

  const msgs = AI.msgs.map((m, idx) => {
    if (m.rol === 'usuario') return `<div class="chat-yo px-3 py-2 small">${esc(m.texto)}</div>`;
    const prevQ = idx > 0 && AI.msgs[idx - 1].rol === 'usuario' ? AI.msgs[idx - 1].texto : '';
    const vizCard = tarjetaVisualParaMensaje(prevQ, m.texto);
    const execCard = m.accion
      ? `<div class="chat-exec-card mt-2 ${m.accion.aplicada ? 'is-done' : ''}">
          <div class="d-flex justify-content-between align-items-center gap-2 mb-1">
            <strong class="small">${esc(m.accion.titulo)}</strong>
            <span class="badge ${m.accion.aplicada ? BADGE.negocio : BADGE.personal}">${m.accion.aplicada ? '✓ Aplicado' : '1 clic'}</span>
          </div>
          <div class="small text-body-secondary num mb-2">${esc(m.accion.detalle)}</div>
          ${m.accion.aplicada
            ? '<button type="button" class="btn btn-sm btn-success w-100 py-1" disabled>✓ Cambio aplicado en tu panel</button>'
            : `<button type="button" class="btn btn-sm btn-primary w-100 py-1" data-act="chat-exec" data-idx="${idx}">${esc(m.accion.btn)}</button>`}
        </div>`
      : '';
    const chips = accionesParaMensaje(prevQ, m.texto);
    const copyBtn = `<button type="button" class="btn btn-link btn-sm chat-copy-btn p-0 ms-auto" data-act="chat-copy" data-idx="${idx}" title="Copiar respuesta" aria-label="Copiar respuesta">${AI.copiedIdx === idx ? '✓ Copiado' : copyIcon()}</button>`;
    const footerHtml = `<div class="chat-actions align-items-center">${chips.map(([act, tab, lbl]) => `<button class="btn btn-outline-primary chat-action-chip" data-act="${act}" ${tab ? `data-tab="${tab}"` : ''}>${esc(lbl)}</button>`).join('')}${copyBtn}</div>`;
    return `<div class="d-flex gap-2"><span class="chat-logo">${botIcon()}</span><div class="chat-ia small"><div class="chat-ia-bubble"><div data-stream="${idx}">${formatoIA(m.texto)}</div>${vizCard}${execCard}</div>${footerHtml}</div></div>`;
  }).join('');

  const quickStrip = AI.msgs.length && sugerenciasRestantes.length && !AI.busy
    ? `<div class="chat-quick-strip mb-2" aria-label="Otras preguntas sugeridas">${sugerenciasRestantes.map((q) => `<button type="button" class="btn btn-outline-secondary chat-quick-pill" data-act="ask-idea" data-q="${esc(q)}">${esc(q)}</button>`).join('')}</div>`
    : '';

  const ph = AI.listening
    ? 'Escuchando… habla ahora'
    : (esPer ? 'Pregunta o pide crear un presupuesto, meta o simulación…' : 'Pregunta por SII, liquidez o pide simular un cobro…');

  return `<aside id="chat" class="chat-panel ${S.chatOpen ? 'open' : ''} flex-column border-start" aria-label="Pregúntale a FinFlow">
    <div class="d-flex align-items-center gap-2 px-3 app-top glass-bar border-bottom">
      <span class="chat-logo">${botIcon()}</span>
      <div class="flex-grow-1 min-w-0">
        <strong class="small d-block text-truncate lh-sm">Fin · Copiloto IA</strong>
        <span class="faint" style="font-size:0.7rem">${esPer ? 'Enfoque Personal' : 'Enfoque Negocio'}</span>
      </div>
      ${modoBadge}
      ${AI.msgs.length ? '<button class="btn btn-link btn-sm text-body-secondary p-0 ms-1" data-act="chat-nuevo">Limpiar</button>' : ''}
      <button type="button" class="btn-close btn-sm" data-act="chat" aria-label="Cerrar el asistente"></button>
    </div>
    <div class="chat-msgs flex-grow-1 d-flex flex-column gap-3 p-3" id="chat-msgs" aria-live="polite">
      ${AI.msgs.length ? msgs : inicio}
      ${AI.busy ? `<div class="d-flex gap-2 align-items-center"><span class="chat-logo">${botIcon()}</span><div class="chat-ia-bubble small d-inline-flex align-items-center gap-2"><span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span><span class="text-body-secondary">Calculando sobre tus datos…</span></div></div>` : ''}
      ${AI.error ? `<div class="alert alert-danger py-2 small mb-0">${esc(AI.error)}</div>` : ''}
    </div>
    <form class="p-3 border-top" data-form="ask">
      ${quickStrip}
      <div class="input-group">
        <input class="form-control" id="ask-q" maxlength="300" required placeholder="${ph}" aria-label="Pregunta o instrucción para Fin" ${AI.busy ? 'disabled' : ''}>
        <button class="btn btn-outline-secondary chat-mic-btn ${AI.listening ? 'is-listening' : ''}" type="button" data-act="chat-mic" title="${AI.listening ? 'Detener micrófono' : 'Hablar con Fin (voz en español)'}" aria-label="Dictar por voz" ${AI.busy ? 'disabled' : ''}>${micIcon()}</button>
        <button class="btn btn-primary" type="submit" aria-label="Enviar" ${AI.busy ? 'disabled' : ''}>${I.send}</button>
      </div>
      <div class="form-text">${AI.enabled && !AI.localFallback ? 'Privacidad protegida: sin nombres ni RUT. Puedes dictar o ejecutar acciones en 1 clic.' : 'Análisis instantáneo en tu navegador. Puedes pedir simulaciones, presupuestos o metas.'}</div>
    </form>
  </aside>`;
}

// Efecto de escritura progresiva (streaming visual a 60fps en el navegador; instantáneo en tests / reduced-motion).
let streamTimer = null;
function animarStreamingDOM(idx, textoCompleto) {
  clearInterval(streamTimer);
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const nodo = document.querySelector(`[data-stream="${idx}"]`);
  if (!nodo || typeof requestAnimationFrame === 'undefined') return;
  const palabras = String(textoCompleto || '').split(/(\s+)/);
  if (palabras.length <= 4) return;
  let k = 3;
  const paso = Math.max(2, Math.ceil(palabras.length / 22));
  nodo.innerHTML = formatoIA(palabras.slice(0, k).join(''));
  streamTimer = setInterval(() => {
    const target = document.querySelector(`[data-stream="${idx}"]`);
    if (!target) { clearInterval(streamTimer); return; }
    k = Math.min(palabras.length, k + paso);
    target.innerHTML = formatoIA(palabras.slice(0, k).join(''));
    const caja = document.getElementById('chat-msgs');
    if (caja) caja.scrollTop = caja.scrollHeight;
    if (k >= palabras.length) clearInterval(streamTimer);
  }, 22);
}

// Entrada por voz nativa en español (Web Speech API, 100 % local del navegador sin subir audio a terceros).
let recVoz = null;
export function toggleVozChat() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    avisoSimple('Voz no disponible', 'Tu navegador actual no soporta dictado por voz. Prueba en Chrome o Edge.');
    return;
  }
  if (AI.listening && recVoz) {
    try { recVoz.stop(); } catch (e) { /* nada */ }
    AI.listening = false; setAnimateNext(false); render();
    return;
  }
  recVoz = new SR();
  recVoz.lang = 'es-CL';
  recVoz.interimResults = true;
  recVoz.maxAlternatives = 1;
  let finalTxt = '';
  AI.listening = true; setAnimateNext(false); render();
  recVoz.onresult = (ev) => {
    let parcial = '';
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      if (ev.results[i].isFinal) finalTxt += ev.results[i][0].transcript;
      else parcial += ev.results[i][0].transcript;
    }
    const inp = document.getElementById('ask-q');
    if (inp) inp.value = (finalTxt || parcial).trim();
  };
  recVoz.onerror = () => { AI.listening = false; setAnimateNext(false); render(); };
  recVoz.onend = () => {
    AI.listening = false;
    const inp = document.getElementById('ask-q');
    const dicho = (finalTxt || (inp && inp.value) || '').trim();
    setAnimateNext(false); render();
    if (dicho) ask(dicho);
  };
  try { recVoz.start(); } catch (e) { AI.listening = false; render(); }
}

export function copiarMensajeChat(idx) {
  const m = AI.msgs[idx];
  if (!m) return;
  const limpio = String(m.texto || '').replace(/\*\*([^*]+)\*\*/g, '$1');
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(limpio).then(() => {
      AI.copiedIdx = idx; setAnimateNext(false); render();
      setTimeout(() => { if (AI.copiedIdx === idx) { AI.copiedIdx = -1; setAnimateNext(false); render(); } }, 1800);
    }).catch(() => {});
  }
}

export async function ask(q) {
  q = String(q || '').trim(); if (!q || AI.busy) return;
  const historia = AI.msgs.slice(-6).map((m) => ({ rol: m.rol, texto: m.texto }));
  const resumen = aiSummary();
  const accion = detectarPropuestaAccion(q);
  AI.msgs.push({ rol: 'usuario', texto: q });
  guardarChat();
  AI.busy = true; AI.error = ''; setAnimateNext(false); render();
  let textoResp = '';
  if (AI.enabled) {
    try {
      const r = await api('/api/asistente', { method: 'POST', body: JSON.stringify({ pregunta: q, resumen, historia }) });
      AI.localFallback = false;
      textoResp = r.respuesta;
    } catch (e) {
      AI.localFallback = true;
      textoResp = respuestaLocal(q, resumen);
    }
  } else {
    const reducido = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!reducido) await new Promise((ok) => setTimeout(ok, 180));
    AI.localFallback = true;
    textoResp = respuestaLocal(q, resumen);
  }
  const nuevoIdx = AI.msgs.length;
  AI.msgs.push({ rol: 'asistente', texto: textoResp, ...(accion ? { accion } : {}) });
  guardarChat();
  AI.busy = false; setAnimateNext(false); render();
  animarStreamingDOM(nuevoIdx, textoResp);
  const campo = document.getElementById('ask-q'); if (campo && window.innerWidth >= 992) campo.focus();
}
