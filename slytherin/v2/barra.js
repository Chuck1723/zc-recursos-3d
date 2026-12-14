// Magia · Barra de últimos eventos: seguidor, sub, donación y bits; el nombre nuevo se escribe con tinta plateada.
let F = {}, sym = '$', T0 = performance.now(), last = 0, parts = [], pens = [];
const $ = id => document.getElementById(id);
const fx = $('fx'), fc = fx.getContext('2d');
const SLOTS = [
  { key: 'follower-latest', label: 'lblFollow', def: 'Último seguidor', icon: 'plumaUrl', cls: 'pluma' },
  { key: 'subscriber-latest', label: 'lblSub', def: 'Última suscripción', icon: 'estrellaUrl', cls: 'estrella' },
  { key: 'tip-latest', label: 'lblTip', def: 'Última donación', icon: 'monedaUrl', cls: 'moneda' },
  { key: 'cheer-latest', label: 'lblBits', def: 'Últimos bits', icon: 'gemaUrl', cls: 'gema' }
];
let PANELS = [{ x: 9.75, y: 21.76, w: 15.19, h: 57.64 }, { x: 30.31, y: 21.76, w: 15.27, h: 57.64 }, { x: 50.87, y: 21.76, w: 15.34, h: 57.64 }, { x: 71.58, y: 21.76, w: 15.19, h: 57.64 }];
const state = ['', '', '', ''], els = [];

let editor = false, hideT = null;
window.addEventListener('onWidgetLoad', obj => {
  F = obj.detail.fieldData || {};
  editor = !!(obj.detail.overlay && obj.detail.overlay.isEditorMode);
  sym = (obj.detail.currency && obj.detail.currency.symbol) || '$';
  try { if (F.panelsJson) PANELS = JSON.parse(F.panelsJson); } catch (e) {}
  $('barImg').src = F.barraUrl || '';
  const box = $('panels'); box.innerHTML = '';
  SLOTS.forEach((s, i) => {
    const q = PANELS[i], p = document.createElement('div'); p.className = 'p';
    p.style.cssText = `left:${q.x + 0.3}%;top:${q.y + 0.6}%;width:${q.w - 0.6}%;height:${q.h - 1.2}%`;
    p.innerHTML = `<div class="mist"></div><img class="ic" alt=""><div class="lbl"></div><div class="nmw"><div class="nm"></div></div><div class="amt"></div>`;
    box.appendChild(p);
    const e = { p, ic: p.querySelector('.ic'), lbl: p.querySelector('.lbl'), nm: p.querySelector('.nm'), amt: p.querySelector('.amt') };
    e.ic.src = F[s.icon] || ''; e.lbl.textContent = F[s.label] || s.def; els.push(e);
  });
  resize();
  const d = (obj.detail.session && obj.detail.session.data) || {};
  SLOTS.forEach((s, i) => set(i, d[s.key], true));
  requestAnimationFrame(loop);
  cycle();
});
function show(ms) {
  $('w').classList.remove('hid');
  clearTimeout(hideT);
  if (!editor && F.alwaysOn !== 'yes') hideT = setTimeout(() => $('w').classList.add('hid'), ms || Math.max(5, +F.showFor || 25) * 1000);
}
function cycle() {
  if (editor || F.alwaysOn === 'yes') return show();
  show();
  setInterval(() => show(), Math.max(0.5, +F.showEvery || 5) * 60000);
}
// llamas vivas sobre las dos velas pintadas de la barra
function noise(x) { return Math.sin(x * 1.7) * 0.5 + Math.sin(x * 3.1 + 1.3) * 0.3 + Math.sin(x * 7.3 + 4.1) * 0.2; }
function hexA(h, a) { h = (h || '#38ff8a').replace('#', ''); const n = parseInt(h, 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; }
function flame(x, y, s, t, k, col) {
  const f = 1 + 0.14 * noise(t * 9 + k), sway = noise(t * 2.3 + k * 3) * 0.35, h = 30 * s * f, wd = 7 * s, tx = x + sway * h * 0.5, ty = y - h;
  fc.globalCompositeOperation = 'lighter';
  const g = fc.createRadialGradient(x, y - h * 0.4, 0, x, y - h * 0.4, 70 * s * f); g.addColorStop(0, hexA(col, .45)); g.addColorStop(.4, hexA(col, .14)); g.addColorStop(1, hexA(col, 0));
  fc.fillStyle = g; fc.fillRect(x - 80 * s, y - 110 * s, 160 * s, 170 * s);
  fc.beginPath(); fc.moveTo(x - wd, y); fc.bezierCurveTo(x - wd * 1.2, y - h * .45, tx - wd * .3, ty + h * .25, tx, ty); fc.bezierCurveTo(tx + wd * .3, ty + h * .25, x + wd * 1.2, y - h * .45, x + wd, y); fc.quadraticCurveTo(x, y + wd * .9, x - wd, y); fc.closePath();
  const fg = fc.createLinearGradient(x, y + wd, x, ty); fg.addColorStop(0, hexA('#1a6dff', .5)); fg.addColorStop(.2, hexA(col, .95)); fg.addColorStop(.7, hexA(col, .7)); fg.addColorStop(1, hexA(col, 0));
  fc.fillStyle = fg; fc.fill();
  fc.beginPath(); fc.ellipse(x + sway * h * .12, y - h * .25, wd * .45, h * .25, 0, 0, 7); fc.fillStyle = 'rgba(245,255,248,.85)'; fc.fill();
  fc.globalCompositeOperation = 'source-over';
}
window.addEventListener('onSessionUpdate', obj => { const d = obj.detail.session || {}; SLOTS.forEach((s, i) => set(i, d[s.key], false)); });
window.addEventListener('onEventReceived', obj => {
  const d = obj.detail || {};
  if (d.listener === 'widget-button' && d.event && d.event.field === 'testAll') {
    const n = ['Draco_Mago', 'SerpienteVerde', 'LunaPlateada', 'Basilisco77'];
    SLOTS.forEach((s, i) => setTimeout(() => set(i, { name: n[i] + Math.floor(Math.random() * 99), amount: [0, 3, 25, 500][i] }, false), i * 700));
  }
});
function resize() {
  const b = document.body.getBoundingClientRect(), dp = devicePixelRatio;
  fx.width = b.width * dp; fx.height = b.height * dp; fc.setTransform(dp, 0, 0, dp, 0, 0);
  const ph = els[0] ? els[0].p.getBoundingClientRect().height : 120;
  document.documentElement.style.setProperty('--nf', Math.round(ph * 0.2) + 'px');
  document.documentElement.style.setProperty('--lf', Math.round(ph * 0.05) + 'px');
}
window.addEventListener('resize', resize);
// achica el nombre hasta que quepa en el panel (mínimo 35 % del tamaño base)
function fit(e) {
  const base = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--nf')) || 30;
  const maxW = e.p.clientWidth - 14; let f = base;
  e.nm.style.fontSize = f + 'px';
  while (f > base * 0.35 && e.nm.scrollWidth > maxW) { f -= 1; e.nm.style.fontSize = f + 'px'; }
}
const esc = s => String(s || '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmt = v => (+v || 0).toLocaleString('es-MX', { maximumFractionDigits: 2 });

function set(i, data, instant) {
  if (!data || !data.name) return;
  const s = SLOTS[i], e = els[i];
  let amt = '';
  if (s.key === 'subscriber-latest' && +data.amount > 1) amt = `${data.amount} meses`;
  if (s.key === 'tip-latest') amt = sym + fmt(data.amount);
  if (s.key === 'cheer-latest') amt = `${fmt(data.amount)} bits`;
  const sig = data.name + '|' + amt;
  if (sig === state[i]) return; state[i] = sig;
  if (instant) { e.nm.textContent = data.name; e.amt.textContent = amt; fit(e); return; }
  if (s.key === 'subscriber-latest' || F.showOn !== 'sub') show();
  e.nm.classList.remove('in'); e.nm.classList.add('out');
  smokeAt(e.nm);
  setTimeout(() => {
    e.nm.classList.remove('out'); e.nm.textContent = data.name; e.amt.textContent = amt; fit(e);
    void e.nm.offsetWidth; e.nm.classList.add('in');
    pens.push({ el: e.nm, t0: (performance.now() - T0) / 1000, dur: 1.1 });
    e.ic.classList.remove(s.cls); void e.ic.offsetWidth; e.ic.classList.add(s.cls);
  }, 600);
}
function smokeAt(el) {
  const r = el.getBoundingClientRect();
  for (let k = 0; k < 18; k++) parts.push({ x: r.left + Math.random() * r.width, y: r.top + r.height * (0.3 + Math.random() * 0.5), vx: (Math.random() - .5) * 20, vy: -15 - Math.random() * 25, life: 1 + Math.random() * .8, age: 0, r: 3 + Math.random() * 5, kind: 'smoke' });
}
function loop() {
  const t = (performance.now() - T0) / 1000, dt = Math.min(0.05, t - last); last = t;
  const b = document.body.getBoundingClientRect(); fc.clearRect(0, 0, b.width, b.height);
  const br = $('bar').getBoundingClientRect(), sc = br.height / 300;
  for (const [k, def] of [['candleL', '0.032,0.625'], ['candleR', '0.929,0.625']]) { const [u, v] = String(F[k] || def).split(',').map(Number); flame(br.left + br.width * u, br.top + br.height * v, sc, t, k === 'candleL' ? 1 : 7, F.flameColor || '#5dff9e'); }
  // punta de pluma plateada que acompaña la escritura
  pens = pens.filter(p => {
    const u = (t - p.t0) / p.dur; if (u > 1) return false;
    const r = p.el.getBoundingClientRect(), e = 1 - Math.pow(1 - u, 2.2);
    const x = r.left + r.width * e, y = r.top + r.height * (0.55 + Math.sin(u * 30) * 0.18);
    fc.globalCompositeOperation = 'lighter';
    const g = fc.createRadialGradient(x, y, 0, x, y, 14); g.addColorStop(0, 'rgba(255,255,255,.95)'); g.addColorStop(.35, 'rgba(125,255,176,.7)'); g.addColorStop(1, 'rgba(125,255,176,0)');
    fc.fillStyle = g; fc.fillRect(x - 14, y - 14, 28, 28); fc.globalCompositeOperation = 'source-over';
    if (Math.random() < .8) parts.push({ x, y, vx: (Math.random() - .5) * 30, vy: 10 + Math.random() * 30, life: .5, age: 0, r: 1.3, kind: 'spark' });
    return true;
  });
  parts = parts.filter(p => {
    p.age += dt; if (p.age > p.life) return false; p.x += p.vx * dt; p.y += p.vy * dt; const a = 1 - p.age / p.life;
    if (p.kind === 'spark') { fc.globalCompositeOperation = 'lighter'; fc.fillStyle = `rgba(215,230,225,${a})`; fc.beginPath(); fc.arc(p.x, p.y, p.r, 0, 7); fc.fill(); fc.globalCompositeOperation = 'source-over'; }
    else { p.r += 12 * dt; fc.fillStyle = `rgba(120,190,150,${a * .3})`; fc.beginPath(); fc.arc(p.x, p.y, p.r, 0, 7); fc.fill(); }
    return true;
  });
  requestAnimationFrame(loop);
}
