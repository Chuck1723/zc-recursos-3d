// Magia · Meta de subs con velas: cada sub enciende una vela con una chispa; al completar, todas arden en verde.
let F = {}, count = 0, shown = -1, goal = 5, nC = 5, per = 1, test = 0, done = false;
const $ = id => document.getElementById(id);
const fx = $('fx'), ctx = fx.getContext('2d');
let candles = [], parts = [], sparks = [], T0 = performance.now();
const KEYS = { goal: 'subscriber-goal', week: 'subscriber-week', month: 'subscriber-month', session: 'subscriber-session', total: 'subscriber-total' };

let editor = false, hideT = null;
window.addEventListener('onWidgetLoad', obj => {
  F = obj.detail.fieldData || {};
  editor = !!(obj.detail.overlay && obj.detail.overlay.isEditorMode);
  $('placa').src = F.placaUrl || '';
  $('title').textContent = F.title || 'Meta de Subs';
  goal = Math.max(1, +F.goal || 5);
  nC = Math.min(goal, Math.max(1, +F.maxCandles || 10));
  per = goal / nC;
  build();
  count = pick(obj.detail.session && obj.detail.session.data);
  render(true);
  requestAnimationFrame(loop);
  cycle();
});
// aparece cada X minutos durante Y segundos (y también cuando llega una sub)
let lastTotal = -1;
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
window.addEventListener('onSessionUpdate', obj => { const n = pick(obj.detail.session); if (n !== count) { count = n; render(false); } });
window.addEventListener('onEventReceived', obj => {
  const d = obj.detail || {};
  if (d.listener === 'widget-button' && d.event) {
    if (d.event.field === 'testAdd') { test += Math.ceil(per); render(false); }
    if (d.event.field === 'testReset') { test = 0; render(true); }
  }
});
function pick(s) { s = s || {}; return (+((s[KEYS[F.source || 'goal']] || {}).count ?? (s[KEYS[F.source || 'goal']] || {}).amount) || 0) + (+F.offset || 0); }

function build() {
  const row = $('row'); row.innerHTML = ''; candles = [];
  row.style.setProperty('--gap', (nC > 6 ? 1 : 3) + '%');
  for (let i = 0; i < nC; i++) {
    const el = document.createElement('div'); el.className = 'c';
    const im = document.createElement('img'); im.src = F.velaUrl || ''; el.appendChild(im); row.appendChild(el);
    candles.push({ el, im, lit: false, ign: 0, igT: -1, seed: Math.random() * 100, smokeT: 2 + Math.random() * 6 });
  }
  resize();
}
function resize() {
  const r = document.body.getBoundingClientRect();
  fx.width = r.width * devicePixelRatio; fx.height = r.height * devicePixelRatio;
  ctx.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
  fitPlaque();
}
function fitPlaque() {
  const ph = $('plaque').getBoundingClientRect().height, box = $('ptext');
  let f = Math.round(ph * 0.36);
  document.documentElement.style.setProperty('--tf', f + 'px');
  const need = () => $('title').getBoundingClientRect().width + $('count').getBoundingClientRect().width + f * 0.4;
  while (f > 8 && need() > box.clientWidth * 0.97) { f--; document.documentElement.style.setProperty('--tf', f + 'px'); }
}
window.addEventListener('resize', resize);

function wick(c) {
  const r = c.im.getBoundingClientRect();
  return { x: r.left + r.width * (+F.wickX || 0.457), y: r.top + r.height * (+F.wickY || 0.004), s: r.height / 300 };
}

function render(instant) {
  const total = Math.max(0, count + test);
  const lit = Math.min(nC, Math.floor(total / per + 1e-6));
  $('count').textContent = `${Math.min(total, 9999)} / ${goal}`;
  fitPlaque();
  candles.forEach((c, i) => {
    const should = i < lit;
    if (should && !c.lit) {
      c.lit = true;
      if (instant) { c.ign = 1; c.igT = -1; }
      else { c.ign = 0; c.igT = now() + (i - Math.max(0, shown)) * 0.5; launchSpark(c, c.igT); }
    } else if (!should && c.lit) { c.lit = false; c.ign = 0; c.igT = -1; puff(wick(c), 8); }
    c.im.style.setProperty('--lit', c.lit ? 1 : 0.72);
  });
  if (!instant && total !== lastTotal) show();
  lastTotal = total;
  shown = lit;
  const nowDone = total >= goal;
  if (nowDone && !done && !instant) celebrate();
  done = nowDone;
  $('w').classList.toggle('done', done);
  if (done && !instant) setTimeout(() => { $('title').textContent = F.doneText || '¡Meta cumplida!'; fitPlaque(); setTimeout(() => { $('title').textContent = F.title || 'Meta de Subs'; fitPlaque(); }, 7000); }, 900);
}

const now = () => (performance.now() - T0) / 1000;
function noise(x) { return Math.sin(x * 1.7) * 0.5 + Math.sin(x * 3.1 + 1.3) * 0.3 + Math.sin(x * 7.3 + 4.1) * 0.2; }
function hex(h, a) { h = (h || '#38ff8a').replace('#', ''); const n = parseInt(h.length === 3 ? h.split('').map(x => x + x).join('') : h, 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; }

function launchSpark(c, at) {
  const p = $('plaque').getBoundingClientRect();
  sparks.push({ c, at, from: { x: p.left + p.width / 2, y: p.top + p.height * 0.8 }, dur: 0.75 });
}
function puff(w, n) {
  for (let k = 0; k < n; k++) parts.push({ x: w.x, y: w.y, vx: (Math.random() - .5) * 30, vy: -20 - Math.random() * 30, life: 1.2 + Math.random(), age: 0, r: 4 + Math.random() * 6, kind: 'smoke' });
}
function burst(x, y, n, col) {
  for (let k = 0; k < n; k++) { const a = Math.random() * Math.PI * 2, v = 60 + Math.random() * 160; parts.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 40, life: .6 + Math.random() * .8, age: 0, r: 1.5 + Math.random() * 2, kind: 'spark', col }); }
}
function celebrate() {
  const f = $('flash'); f.classList.remove('on'); void f.offsetWidth; f.classList.add('on');
  candles.forEach((c, i) => { const w = wick(c); setTimeout(() => burst(w.x, w.y - 20, 26, Math.random() < .5 ? '#c9d3d6' : (F.flameColor || '#38ff8a')), 150 * i); });
}

function drawFlame(w, t, k, amp, col, core) {
  const f = 1 + 0.12 * noise(t * 9 + k) * amp;
  const sway = noise(t * 2.3 + k * 3) * 0.35 * amp;
  const h = 46 * w.s * f * amp, wd = 11 * w.s * (0.9 + 0.1 * amp);
  const tipx = w.x + sway * h * 0.5, tipy = w.y - h;
  // halo de luz
  const g = ctx.createRadialGradient(w.x, w.y - h * 0.45, 0, w.x, w.y - h * 0.45, 120 * w.s * (0.8 + 0.2 * f) * amp);
  g.addColorStop(0, hex(col, 0.42 * amp)); g.addColorStop(0.35, hex(col, 0.14 * amp)); g.addColorStop(1, hex(col, 0));
  ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = g;
  ctx.fillRect(w.x - 140 * w.s, w.y - 200 * w.s, 280 * w.s, 300 * w.s);
  // cuerpo de la llama
  ctx.beginPath(); ctx.moveTo(w.x - wd, w.y);
  ctx.bezierCurveTo(w.x - wd * 1.2, w.y - h * 0.45, tipx - wd * 0.3, tipy + h * 0.25, tipx, tipy);
  ctx.bezierCurveTo(tipx + wd * 0.3, tipy + h * 0.25, w.x + wd * 1.2, w.y - h * 0.45, w.x + wd, w.y);
  ctx.quadraticCurveTo(w.x, w.y + wd * 0.9, w.x - wd, w.y); ctx.closePath();
  const fg = ctx.createLinearGradient(w.x, w.y + wd, w.x, tipy);
  fg.addColorStop(0, hex('#1a6dff', 0.55)); fg.addColorStop(0.18, hex(col, 0.95)); fg.addColorStop(0.7, hex(col, 0.75)); fg.addColorStop(1, hex(col, 0));
  ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = fg; ctx.fill();
  // núcleo blanco
  ctx.beginPath(); ctx.ellipse(w.x + sway * h * 0.12, w.y - h * 0.25, wd * 0.45, h * 0.25, 0, 0, Math.PI * 2);
  const cg = ctx.createRadialGradient(w.x, w.y - h * 0.25, 0, w.x, w.y - h * 0.25, h * 0.3);
  cg.addColorStop(0, hex(core, 0.95)); cg.addColorStop(1, hex(core, 0)); ctx.fillStyle = cg; ctx.fill();
  ctx.globalCompositeOperation = 'source-over';
}

let last = 0;
function loop(ms) {
  const t = now(), dt = Math.min(0.05, t - last); last = t;
  const r = document.body.getBoundingClientRect();
  ctx.clearRect(0, 0, r.width, r.height);
  const col = done ? (F.doneColor || '#7dffb0') : (F.flameColor || '#38ff8a');
  candles.forEach((c, i) => {
    const w = wick(c);
    if (!c.lit) { drawFlame(w, t, c.seed, 0.5, F.idleColor || '#e9fff1', '#ffffff'); return; }
    if (c.igT >= 0) { if (t >= c.igT + 0.75) { if (c.ign === 0) { puff(w, 10); burst(w.x, w.y - 8, 14, F.flameColor || '#38ff8a'); } c.ign = Math.min(1, c.ign + dt / 0.6); } }
    const e = c.ign < 1 ? (1 - Math.pow(1 - c.ign, 3)) * (1 + 0.25 * Math.sin(c.ign * Math.PI)) : 1;
    if (e > 0) drawFlame(w, t, c.seed, e * (done ? 1.25 : 1), col, '#f4fff6');
    c.smokeT -= dt; if (c.smokeT <= 0 && c.ign >= 1) { parts.push({ x: w.x, y: w.y - 40 * w.s, vx: (Math.random() - .5) * 6, vy: -18, life: 2.5, age: 0, r: 2.5, kind: 'wisp' }); c.smokeT = 4 + Math.random() * 7; }
  });
  // chispas que viajan a encender
  sparks = sparks.filter(s => {
    const u = (t - s.at) / s.dur; if (u < 0) return true; if (u > 1) return false;
    const w = wick(s.c), cx = (s.from.x + w.x) / 2, cy = Math.min(s.from.y, w.y) - 80;
    const x = (1 - u) * (1 - u) * s.from.x + 2 * (1 - u) * u * cx + u * u * w.x, y = (1 - u) * (1 - u) * s.from.y + 2 * (1 - u) * u * cy + u * u * w.y;
    ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(x, y, 0, x, y, 18); g.addColorStop(0, hex('#ffffff', .95)); g.addColorStop(.3, hex(F.flameColor || '#38ff8a', .8)); g.addColorStop(1, hex(F.flameColor || '#38ff8a', 0));
    ctx.fillStyle = g; ctx.fillRect(x - 18, y - 18, 36, 36); ctx.globalCompositeOperation = 'source-over';
    if (Math.random() < .7) parts.push({ x, y, vx: (Math.random() - .5) * 40, vy: (Math.random() - .5) * 40, life: .5, age: 0, r: 1.6, kind: 'spark', col: '#c9d3d6' });
    return true;
  });
  // partículas
  parts = parts.filter(p => {
    p.age += dt; if (p.age > p.life) return false;
    p.x += p.vx * dt; p.y += p.vy * dt; const a = 1 - p.age / p.life;
    if (p.kind === 'spark') { p.vy += 120 * dt; ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = hex(p.col, a); ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 7); ctx.fill(); ctx.globalCompositeOperation = 'source-over'; }
    else { p.vx += Math.sin(p.age * 3 + p.x) * 8 * dt; p.r += (p.kind === 'wisp' ? 6 : 14) * dt; ctx.fillStyle = `rgba(150,175,160,${a * (p.kind === 'wisp' ? .22 : .35)})`; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 7); ctx.fill(); }
    return true;
  });
  requestAnimationFrame(loop);
}
