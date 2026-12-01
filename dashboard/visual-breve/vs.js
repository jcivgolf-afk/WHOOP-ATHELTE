/* ---------- los datos de la pieza ---------- */

const QSCHOOL = '2027-03-01'; // referencia fija: el Q School de PGA Tour Americas

dash.calc('vs_dias', {
  title: 'Días hasta el Q School',
  description: 'Del último día con registro de WHOOP al 1 de marzo de 2027.',
  inputs: ['whoop_diario'],
  fn: (whoop_diario) => {
    const con = (whoop_diario || []).filter((r) => r && r.fecha && r.recuperacion !== '' && r.recuperacion !== null);
    if (!con.length) return [];
    const ultimo = con[con.length - 1].fecha;
    const dia = 86400000;
    return [{dias: Math.round((Date.parse('2027-03-01') - Date.parse(ultimo)) / dia), desde: ultimo}];
  },
});

dash.calc('vs_motor', {
  title: 'HRV: mejor día de agosto contra el último',
  description: 'El HRV más alto de agosto de 2026 y el del último día con registro.',
  inputs: ['whoop_diario'],
  fn: (whoop_diario) => {
    const con = (whoop_diario || []).filter((r) => r && r.hrv !== '' && r.hrv !== null);
    if (!con.length) return [];
    const ago = con.filter((r) => String(r.fecha).slice(0, 7) === '2026-08');
    const mejor = ago.length ? ago.reduce((a, b) => (+b.hrv > +a.hrv ? b : a)) : null;
    const hoy = con[con.length - 1];
    const filas = [];
    if (mejor) filas.push({que: 'Mejor de agosto', hrv: Math.round(+mejor.hrv), fecha: mejor.fecha, foco: 0});
    filas.push({que: 'Hoy', hrv: Math.round(+hoy.hrv), fecha: hoy.fecha, foco: 1});
    return filas;
  },
});

dash.calc('vs_z2', {
  title: 'Reparto del tiempo corriendo desde agosto',
  description: 'Promedio ponderado por minutos de los meses de agosto en adelante.',
  inputs: ['zonas'],
  fn: (zonas) => {
    const ms = (zonas || []).filter((r) => r && r.mes >= '2026-08' && +r.minutos > 0);
    if (!ms.length) return [];
    const tot = ms.reduce((s, r) => s + +r.minutos, 0);
    const pond = (c) => Math.round(ms.reduce((s, r) => s + +r[c] * +r.minutos, 0) / tot);
    return [{z2: pond('z2'), duro: pond('z3') + pond('z4'), minutos: tot}];
  },
});

dash.calc('vs_meta', {
  title: 'Zona 2: hoy contra la meta',
  description: 'La fila de la meta de tiempo en zona 2 del tablero.',
  inputs: ['metas'],
  fn: (metas) => {
    const m = (metas || []).find((r) => r && String(r.meta).indexOf('Z2') >= 0);
    if (!m) return [];
    return [{que: 'Hoy', pct: +m.actual, foco: 0}, {que: 'Meta de enero', pct: +m.objetivo, foco: 1}];
  },
});

dash.calc('vs_hitos', {
  title: 'Las fechas que no se mueven',
  description: 'Las citas de prioridad A del calendario 2027, con el nombre acortado.',
  inputs: ['temporada'],
  fn: (temporada) => (temporada || [])
    .filter((r) => r && r.prioridad === 'A')
    .map((r) => ({
      fecha: r.fecha,
      corto: String(r.evento).split(' (')[0].split(' - ')[0],
      foco: String(r.evento).indexOf('Q SCHOOL') === 0 ? 1 : 0,
    })),
});

/* ---------- el motor de la pieza (esqueleto del tipo) ---------- */

const root = document.querySelector('#dash-root'), vs = root.querySelector('.vs'), stage = vs.querySelector('.vs-stage');
const [chs, caps, mks] = ['.vs-ch', '.vs-cap', '.vs-mk'].map((q) => [...vs.querySelectorAll(q)]);
const still = matchMedia('(prefers-reduced-motion: reduce)');
const words = (el) => el.textContent.replace(/\s+/g, ' ').trim();
const write = (el, s) => { if (el && el.textContent !== s) el.textContent = s; };
const says = (i) => [...(caps[i]?.querySelectorAll('.vs-s:not([hidden])') ?? [])];
const called = (i) => ['.vs-label', 'h1, h2, h3'].map((q) => chs[i]?.querySelector(q)).map((el) => (el ? words(el) : '')).find(Boolean) ?? String(i + 1);
const fmt = {};
let said = [], durs = [], cur = 0, t = Infinity, playing = false, begun = false, raf = 0, last = 0, heard = null, was = null, pace = 1;
const phase = () => root.getAttribute('data-dash-read-phase');

const paced = (at) => (phase() ? at * pace : at);
const cue = (i, word) => paced(Math.max(0, said[i].indexOf(word)) / 15);
const moved = (t, from, len = 0.6) => d3.easeCubicOut(Math.max(0, Math.min(1, (t - from) / len)));
const places = (v) => { const [m, e = 0] = String(v).split('e'); return Math.min(100, Math.max(0, (m.split('.')[1] ?? '').length - e)) || 0; };
const shown = (s) => (String(s).match(/\.(\d+)/)?.[1] ?? '').length;
const count = (real, copy, p, value, f) => {
  real.style.opacity = p < 1 ? 0 : 1; copy.style.opacity = p > 0 && p < 1 ? 1 : 0;
  if (p >= 1) return;
  let s = f(value * p);
  if (shown(s) > shown(f(value))) s = f(+(value * p).toFixed(places(value)));
  write(copy, s);
};

/* ---------- las gráficas ---------- */

const col = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const MESC = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];
const fMesC = (s) => { const [a, m] = String(s).split('-'); return MESC[+m - 1] + " '" + a.slice(2); };
const fFecha = (s) => { const [a, m, d] = String(s).split('-'); return (d ? +d + ' ' : '') + MESC[+m - 1] + ' ' + a; };

function vacio(el, src) {
  if (src.status === 'loading') { el.replaceChildren(); return true; }
  el.classList.remove('dash-skeleton');
  if (src.status !== 'ok' || !Array.isArray(src.data) || !src.data.length) { el.replaceChildren(document.createTextNode('—')); return true; }
  return false;
}

function marca(el, fuente, campo, donde) {
  el.dataset.source = fuente; el.dataset.field = campo;
  if (donde) el.dataset.where = donde; else el.dataset.row = '0';
  fig(el);
}

// Barras horizontales desde cero, con su valor al lado.
function barras(el, fuente, filas, campo, sufijo) {
  el.replaceChildren();
  el.style.setProperty('--vs-acento', dash.colors[0]);
  const caja = document.createElement('div'); caja.className = 'vs-rows';
  const max = d3.max(filas, (r) => +r[campo]) || 1;
  filas.forEach((r) => {
    const fila = document.createElement('div'); fila.className = 'vs-row';
    const n = document.createElement('div'); n.className = 'vs-name'; n.textContent = r.que;
    const pista = document.createElement('div'); pista.className = 'vs-track';
    const b = document.createElement('div'); b.className = 'vs-bar';
    b.dataset.parte = String(+r[campo] / max); b.dataset.foco = String(r.foco || 0);
    const v = document.createElement('div'); v.className = 'vs-val';
    const marc = document.createElement('b');
    marca(marc, fuente, campo, 'que=' + encodeURIComponent(r.que));
    v.appendChild(marc);
    if (sufijo) v.appendChild(document.createTextNode(sufijo));
    pista.append(b, v); fila.append(n, pista); caja.appendChild(fila);
  });
  el.appendChild(caja);
}

dash.draw('d-motor', (el) => {
  const src = dash.data('vs_motor');
  if (vacio(el, src)) return;
  barras(el, 'vs_motor', src.data, 'hrv', ' ms');
});

dash.draw('d-meta', (el) => {
  const src = dash.data('vs_meta');
  if (vacio(el, src)) return;
  barras(el, 'vs_meta', src.data, 'pct', '%');
});

dash.draw('d-zonas', (el) => {
  const src = dash.data('zonas');
  if (vacio(el, src)) return;
  const filas = src.data.filter((r) => r && r.mes >= '2026-08' && +r.minutos > 0);
  if (!filas.length) { el.replaceChildren(document.createTextNode('—')); return; }
  el.replaceChildren();
  el.style.setProperty('--vs-acento', dash.colors[0]);
  const ZS = [
    {c: 'z1', eti: 'Z1', color: col('--cds-chart-reference')},
    {c: 'z2', eti: 'Z2', color: dash.colors[0]},
    {c: 'z3', eti: 'Z3', color: col('--cds-chart-muted')},
    {c: 'z4', eti: 'Z4', color: col('--cds-chart-muted')},
    {c: 'z5', eti: 'Z5', color: col('--cds-chart-muted')},
  ];
  const caja = document.createElement('div'); caja.className = 'vs-rows';
  filas.forEach((r) => {
    const fila = document.createElement('div'); fila.className = 'vs-row';
    const n = document.createElement('div'); n.className = 'vs-name'; n.textContent = fMesC(r.mes);
    const pista = document.createElement('div'); pista.className = 'vs-track';
    const pila = document.createElement('div'); pila.className = 'vs-pila';
    ZS.forEach((z) => {
      const p = +r[z.c] || 0;
      if (p <= 0) return;
      const s = document.createElement('div'); s.className = 'vs-seg';
      s.style.width = p + '%'; s.style.background = z.color;
      s.style.opacity = z.c === 'z2' ? '1' : '0.5';
      pila.appendChild(s);
    });
    const v = document.createElement('div'); v.className = 'vs-val';
    const marc = document.createElement('b');
    marca(marc, 'zonas', 'z2', 'mes=' + encodeURIComponent(r.mes));
    v.append(marc, document.createTextNode('% en Z2'));
    pista.append(pila, v); fila.append(n, pista); caja.appendChild(fila);
  });
  el.appendChild(caja);
  const ley = document.createElement('div'); ley.className = 'vs-leyenda';
  [{eti: 'Zona 2 · 138–152', color: dash.colors[0], op: '1'}, {eti: 'Las demás', color: col('--cds-chart-muted'), op: '0.5'}].forEach((z) => {
    const s = document.createElement('span');
    const i = document.createElement('i'); i.className = 'vs-llave'; i.style.background = z.color; i.style.opacity = z.op;
    s.append(i, document.createTextNode(z.eti)); ley.appendChild(s);
  });
  el.appendChild(ley);
});

dash.draw('d-hitos', (el) => {
  const src = dash.data('vs_hitos');
  if (vacio(el, src)) return;
  el.replaceChildren();
  el.style.setProperty('--vs-acento', dash.colors[0]);
  const caja = document.createElement('div'); caja.className = 'vs-linea';
  src.data.forEach((r) => {
    const h = document.createElement('div'); h.className = 'vs-hito'; h.dataset.foco = String(r.foco || 0);
    const p = document.createElement('div'); p.className = 'vs-punto';
    const txt = document.createElement('div');
    const f = document.createElement('div'); f.className = 'vs-fecha'; f.textContent = fFecha(r.fecha);
    const e = document.createElement('div'); e.className = 'vs-evento';
    marca(e, 'vs_hitos', 'corto', 'fecha=' + encodeURIComponent(r.fecha));
    txt.append(f, e); h.append(p, txt); caja.appendChild(h);
  });
  el.appendChild(caja);
});

/* ---------- las escenas ---------- */

const crece = (el, p) => { for (const b of el.querySelectorAll('.vs-bar')) b.style.width = (+b.dataset.parte * p * 100) + '%'; };
const crecePila = (el, p) => { for (const b of el.querySelectorAll('.vs-pila')) b.style.width = (p * 100) + '%'; };
const valores = (el, p) => { for (const v of el.querySelectorAll('.vs-val')) v.style.opacity = String(p); };

const scenes = [
  (t) => {
    const real = chs[0].querySelector('[data-draw="fig"]');
    const copia = chs[0].querySelector('[data-draw="copy"]');
    const d = dash.data('vs_dias');
    const v = (d.status === 'ok' && d.data && d.data[0]) ? +d.data[0].dias : null;
    if (!real || !copia || v === null || !Number.isFinite(v)) return;
    count(real, copia, moved(t, 0, 1.3), v, (x) => String(Math.round(x)));
  },
  (t) => {
    const el = chs[1].querySelector('[data-draw="d-motor"]'); if (!el) return;
    const p = moved(t, cue(1, 'variabilidad'), 0.8);
    crece(el, p); valores(el, p >= 1 ? 1 : 0);
  },
  (t) => {
    const el = chs[2].querySelector('[data-draw="d-zonas"]'); if (!el) return;
    const p = moved(t, cue(2, 'corriendo'), 0.9);
    crecePila(el, p); valores(el, p >= 1 ? 1 : 0);
  },
  (t) => {
    const el = chs[3].querySelector('[data-draw="d-meta"]'); if (!el) return;
    const p = moved(t, cue(3, 'meta'), 0.8);
    crece(el, p); valores(el, p >= 1 ? 1 : 0);
  },
  (t) => {
    const el = chs[4].querySelector('[data-draw="d-hitos"]'); if (!el) return;
    const hs = [...el.querySelectorAll('.vs-hito')];
    hs.forEach((h, i) => { h.style.opacity = String(moved(t, cue(4, 'enero') + i * 0.12, 0.5)); });
  },
];

/* ---------- el resto del motor ---------- */

function fig(el) {
  const dec = (s) => { try { return decodeURIComponent(s); } catch { return s; } };
  const {source, field, where, row: n} = el.dataset, d = dash.data(source), rows = d.status === 'ok' && Array.isArray(d.data) ? d.data : [];
  const row = where == null ? rows[+(n ?? 0)] : rows.find((r) => where.split('&').every((p) => {
    const i = p.indexOf('='); return i > 0 && String(r[dec(p.slice(0, i)).trim()] ?? '') === dec(p.slice(i + 1)); }));
  const v = row?.[field];
  write(el, v == null || v === '' ? '—' : (fmt[source + '.' + field] ?? String)(v));
}
dash.draw('fig', fig);
for (const name of ['runs', 'now', 'copy']) dash.draw(name, () => {});
const due = new Map();
function timing() {
  said = chs.map((_, i) => says(i).map(words).join(' ')); durs = said.map((s) => s.length / 15 + 1);
  chs.forEach((_, i) => { let at = 0; for (const s of says(i)) { const w = words(s), j = said[i].indexOf(w, at); due.set(s, (j < 0 ? at : j) / 15); if (j >= 0) at = j + w.length; } });
  write(vs.querySelector('.vs-runs'), String(Math.round(d3.sum(durs) / 5) * 5));
}
function draw(i, t) {
  scenes[i]?.(still.matches || t >= paced(durs[i]) ? Infinity : t);
  const ss = says(i), k = begun ? ss.findLastIndex((s) => t >= paced(due.get(s))) : 0;
  ss.forEach((s, j) => s.classList.toggle('vs-on', j === Math.max(0, k)));
}
function frame() {
  draw(cur, t);
  mks.forEach((m, j) => { for (const bar of m.children) bar.style.width = (j < cur ? 1 : j > cur ? 0 : t === Infinity ? +begun : Math.min(1, t / paced(durs[cur]))) * 100 + '%'; });
}
function show(i, from) {
  if (i !== cur) { draw(cur, Infinity); if (!phase()) write(vs.querySelector('.vs-now'), called(i)); }
  [cur, t] = [i, from];
  for (const set of [chs, caps]) set.forEach((el, j) => el.classList.toggle('vs-on', j === i));
  chs.forEach((ch, j) => ch.setAttribute('aria-hidden', String(j !== i)));
  for (const set of [mks, caps]) set.forEach((el, j) => (j === i ? el.setAttribute('aria-current', 'true') : el.removeAttribute('aria-current')));
  mks.forEach((m, j) => m.getAttribute('aria-label') === called(j) || m.setAttribute('aria-label', called(j)));
  frame();
}
function tick(now) {
  raf = 0;
  if (!vs.isConnected || (phase() ? phase() !== 'playing' : !playing)) return;
  t += last ? Math.min(0.1, (now - last) / 1000) : 0; last = now;
  if (phase() || t < durs[cur]) frame();
  else if (cur < chs.length - 1) show(cur + 1, 0);
  else return play(false);
  raf = requestAnimationFrame(tick);
}
const kick = () => { if (!raf) { last = 0; raf = requestAnimationFrame(tick); } };
function look() { const on = phase() ? /starting|playing/.test(phase()) : playing; vs.classList.toggle('vs-playing', on); vs.querySelector('.vs-controls .vs-toggle')?.setAttribute('aria-label', on ? 'Pausa' : 'Play'); }
function play(on) { playing = on; begun ||= on; look(); frame(); if (on) kick(); }
const from = (i) => (show(Math.max(0, Math.min(chs.length - 1, i)), 0), phase() || play(true));
const on = (q, f) => { const b = vs.querySelector('.vs-controls ' + q); if (b) b.onclick = f; };
on('.vs-toggle', () => phase() || (playing ? play(false) : t < durs[cur] ? play(true) : from(cur === chs.length - 1 ? 0 : cur)));
on('.vs-back', () => from(cur - 1));
on('.vs-next', () => from(cur + 1));
mks.forEach((m, j) => (m.onclick = () => from(j)));
on('.vs-cc', (e) => e.currentTarget.setAttribute('aria-pressed', String(!vs.classList.toggle('vs-hush'))));
stage.onpointermove = stage.onpointerdown = (e) => {
  const m = e.pointerType === 'mouse', move = e.type === 'pointermove', l = stage.classList;
  if (move && Math.abs(e.clientX - stage.x) + Math.abs(e.clientY - stage.y) < 4) return;
  [stage.x, stage.y] = [e.clientX, e.clientY];
  l.toggle('vs-idle', false); l.toggle('vs-touch', !m); l.toggle('vs-held', move && !!e.target.closest('.vs-controls'));
  clearTimeout(stage.idle); if (m) stage.idle = setTimeout(() => l.add('vs-idle'), 3000);
};
still.onchange = () => (vs.isConnected ? frame() : (still.onchange = null));

const mo = new MutationObserver(() => {
  if (!vs.isConnected) return mo.disconnect();
  const now = vs.querySelector('[data-dash-read-now]'), p = phase(), again = p === 'starting' && was !== 'starting';
  const through = heard && p === 'playing' && was === 'playing';
  const before = was; was = p;
  if (!p) { if (heard) t /= pace; heard = null; if (before) play(/starting|playing/.test(before)); return; }
  playing = false; begun = true; look();
  write(vs.querySelector('.vs-now'), '');
  if (now && (now !== heard || again)) {
    if (through) pace = Math.max(0.5, Math.min(1.5, t / (durs[cur] - 1) || 1));
    const i = caps.indexOf((heard = now));
    if (i >= 0) show(i, 0);
  }
  if (p === 'ended') show(cur, Infinity);
  kick();
});
mo.observe(root, {subtree: true, attributes: true, attributeFilter: ['data-dash-read-phase', 'data-dash-read-now']});

let paper = false;
function seat() {
  const top = vs.querySelector('.vs-in').getBoundingClientRect().top;
  chs.forEach((ch, i) => { const row = ch.querySelector('.vs-say, .vs-draw'); if (row && caps[i]) caps[i].style.top = row.getBoundingClientRect().top - top + 'px'; });
  if (durs.length) frame();
  if (paper && durs.length) scenes.forEach((scene) => scene(Infinity));
}

let box = vs.parentElement;
while (box.parentElement && !/auto|scroll/.test(getComputedStyle(box).overflowY)) box = box.parentElement;
const fit = () => vs.style.setProperty('--room', Math.max(240, box.getBoundingClientRect().bottom - box.scrollTop - vs.getBoundingClientRect().top
  - parseFloat(getComputedStyle(root).paddingBottom) - parseFloat(getComputedStyle(box).paddingBottom)) + 'px');
const ro = new ResizeObserver(() => (vs.isConnected ? (fit(), seat()) : ro.disconnect())); for (const el of [box, stage, ...vs.querySelectorAll('.vs-draw')]) ro.observe(el);
document.fonts.ready.then(() => vs.isConnected && seat());
addEventListener('beforeprint', () => vs.isConnected && (paper = true, play(false), show(cur, Infinity), seat()));
addEventListener('afterprint', () => (paper = false));

dash.onData(fit);
dash.draw('settle', () => { timing(); show(cur, t); seat(); });
