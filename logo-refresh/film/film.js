/* 丽尚国潮 · Logo 焕新 — code-rendered film.
   window.__seek(t) is a pure function of t (no clocks); all timing comes from events.js (EV.c). */
(() => {
const W = 1920, H = 1080, FPS = EV.fps, DUR = EV.duration, c = EV.c;
window.__comp = { width: W, height: H, fps: FPS, duration: DUR };

// ---------------------------------------------------------------- tokens (sampled from the brand assets)
const COL = {
  paper: '#F4EFE6', red: '#C0141C', redHi: '#D7000F', redDeep: '#A20D15', ink: '#231815',
  white: '#FFFFFF', oldRed: '#C9242B', mark: '#A90F17'
};
const SANS = "LSSans, LSSerif, sans-serif", SERIF = "LSSerif, LSSans, serif";

// ---------------------------------------------------------------- maths
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const mix = (a, b, k) => a + (b - a) * k;
const lmix = (a, b, k) => Math.exp(mix(Math.log(a), Math.log(b), k));
const E = {
  lin: x => x,
  expoOut: x => x >= 1 ? 1 : 1 - Math.pow(2, -10 * x),
  expoIn: x => x <= 0 ? 0 : Math.pow(2, 10 * x - 10),
  cubicIn: x => x * x * x,
  cubicOut: x => 1 - Math.pow(1 - x, 3),
  quadIn: x => x * x,
  cubicInOut: x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2,
  quintInOut: x => x < .5 ? 16 * x ** 5 : 1 - Math.pow(-2 * x + 2, 5) / 2,
  sineInOut: x => -(Math.cos(Math.PI * x) - 1) / 2,
};
const P = (t, a, b, e = E.lin) => e(clamp((t - a) / (b - a)));
// a 1-frame attack + exponential decay, continuous in t
const kick = (t, h, dec = 0.12) => t < h ? 0 : P(t, h, h + 0.02) * Math.exp(-Math.max(0, t - h - 0.02) / dec);
const f2 = v => (Math.round(v * 100) / 100);
function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }

// ---------------------------------------------------------------- svg helpers
const NS = 'http://www.w3.org/2000/svg';
const svg = document.getElementById('stage');
const defs = el('defs', {}, svg);
function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function set(e, attrs) {
  const cache = e.__c || (e.__c = {});
  for (const k in attrs) {
    let v = attrs[k];
    if (typeof v === 'number') { if (!isFinite(v)) throw new Error('bad value ' + k); v = String(f2(v)); }
    if (cache[k] !== v) { e.setAttribute(k, v); cache[k] = v; }
  }
}
const show = (e, on) => set(e, { display: on ? 'inline' : 'none' });
let fid = 0;
function blurrable(e) {
  const id = 'bf' + (fid++);
  const f = el('filter', { id, x: '-60%', y: '-60%', width: '220%', height: '220%', 'color-interpolation-filters': 'sRGB' }, defs);
  e.__bl = { id, g: el('feGaussianBlur', { stdDeviation: 0 }, f) };
  return e;
}
function blur(e, sd) {
  if (!(sd > 0.15)) { set(e, { filter: 'none' }); return; }
  set(e, { filter: `url(#${e.__bl.id})` }); set(e.__bl.g, { stdDeviation: f2(sd) });
}
const cam = (fx, fy, k, rot = 0, ax = 960, ay = 540) =>
  `translate(${f2(ax)} ${f2(ay)}) rotate(${f2(rot)}) scale(${k.toFixed(5)}) translate(${f2(-fx)} ${f2(-fy)})`;

// ---------------------------------------------------------------- logo geometry
const L = window.LOGO;
const EM_C = [929.5, 927], EM_R = 928;
const emT = (cx, cy, R, rot = 0) => `translate(${f2(cx)} ${f2(cy)}) rotate(${f2(rot)}) scale(${(R / EM_R).toFixed(5)}) translate(-929.5 -927)`;
const EM_DIR = [[0, -1], [0.8, 0.6], [-0.8, 0.6]];           // parts: 0 top, 1 right, 2 left
L.emblem.parts.forEach((p, i) => el('path', { id: 'em' + i, d: p.d }, defs));
L.wordmark.chars.forEach((p, i) => el('path', { id: 'wm' + i, d: p.d, 'fill-rule': 'evenodd' }, defs));
el('path', { id: 'wmF', d: L.wordmark.flame.d }, defs);
L.slogan.chars.forEach((p, i) => el('path', { id: 'sl' + i, d: p.d, 'fill-rule': 'evenodd' }, defs));
el('path', { id: 'olS', d: L.oldlogo.seal.d, 'fill-rule': 'evenodd' }, defs);
L.oldlogo.chars.forEach((p, i) => el('path', { id: 'olC' + i, d: p.d, 'fill-rule': 'evenodd' }, defs));
el('path', { id: 'olPY', d: L.oldlogo.py.d, 'fill-rule': 'evenodd' }, defs);
const FL_C = L.wordmark.flame.centroid, FL_IN = L.wordmark.flame.inner;
// slogan glyph physical scale from the PDF (smask 160 px placed at these ppi)
const SL_PPI = [348, 369, 289, 298, 318, 321, 348, 332, 310];
const SL_F = SL_PPI.map(p => 160 / p);

function use(id, attrs, parent) { return el('use', Object.assign({ href: '#' + id }, attrs), parent); }
function emblem(parent, fill, attrs = {}) {
  const g = el('g', attrs, parent);
  const parts = [0, 1, 2].map(i => use('em' + i, { fill }, g));
  return { g, parts };
}
function band(parent, id, w, alpha = 0.55) {     // a soft light band for sheens
  const gr = el('linearGradient', { id, x1: '0', x2: '1', y1: '0', y2: '0' }, defs);
  el('stop', { offset: '0', 'stop-color': '#fff', 'stop-opacity': 0 }, gr);
  el('stop', { offset: '0.5', 'stop-color': '#fff', 'stop-opacity': alpha }, gr);
  el('stop', { offset: '1', 'stop-color': '#fff', 'stop-opacity': 0 }, gr);
  return el('rect', { x: -w / 2, y: -4000, width: w, height: 8000, fill: `url(#${id})` }, parent);
}
function bgImage(parent, href, op = 1) {
  return el('image', { href, x: -96, y: -54, width: 2112, height: 1188, preserveAspectRatio: 'xMidYMid slice', opacity: op }, parent);
}
function text(parent, str, attrs) { const t = el('text', attrs, parent); t.textContent = str; return t; }

// red world: brand header pattern (emblem + plum + bamboo) tiled, plus a vignette
const pat = el('pattern', { id: 'redPat', patternUnits: 'userSpaceOnUse', width: 3000, height: 152 }, defs);
el('image', { href: 'img/pattern_red.jpg', x: 0, y: 0, width: 3000, height: 152.25, preserveAspectRatio: 'none' }, pat);
const vg = el('radialGradient', { id: 'vig', cx: '0.5', cy: '0.5', r: '0.75' }, defs);
el('stop', { offset: '0.45', 'stop-color': '#3a0004', 'stop-opacity': 0 }, vg);
el('stop', { offset: '1', 'stop-color': '#3a0004', 'stop-opacity': 0.42 }, vg);
const vgp = el('radialGradient', { id: 'vigP', cx: '0.5', cy: '0.5', r: '0.8' }, defs);
el('stop', { offset: '0.55', 'stop-color': '#6b5a48', 'stop-opacity': 0 }, vgp);
el('stop', { offset: '1', 'stop-color': '#6b5a48', 'stop-opacity': 0.16 }, vgp);
function redWorld(parent) {
  el('rect', { width: W, height: H, fill: COL.red }, parent);
  el('rect', { width: W, height: H, fill: 'url(#redPat)', opacity: 0.55 }, parent);
}
const vignette = (parent, id = 'vig') => el('rect', { width: W, height: H, fill: `url(#${id})` }, parent);

// =============================================================== S1 · old seal (0 – 4.0)
const S1 = {}; {
  const g = S1.g = el('g', {}, svg);
  el('rect', { width: W, height: H, fill: COL.paper }, g);
  S1.bg = el('g', {}, g); bgImage(S1.bg, 'img/bg_ink_p.jpg', 1);
  vignette(g, 'vigP');
  S1.cam = el('g', {}, g);
  // old logo space -> world: seal Ø 400 px, logo centred
  const OS = 0.384; S1.OS = OS;
  S1.oldT = `translate(960 540) scale(${OS}) translate(-1222 -1117)`;
  S1.sealC = [960, 540 + (767 - 1117) * OS]; S1.sealR = 521 * OS;
  S1.shadow = blurrable(el('circle', { cx: S1.sealC[0], cy: S1.sealC[1], r: S1.sealR, fill: '#2a1a12', opacity: 0 }, S1.cam));
  S1.inkRing = blurrable(el('circle', { cx: S1.sealC[0], cy: S1.sealC[1], r: S1.sealR, fill: 'none', stroke: COL.oldRed, opacity: 0 }, S1.cam));
  // measuring ring + crosshair
  S1.meas = el('g', {}, S1.cam);
  S1.mRing = el('circle', { cx: 0, cy: 0, r: 245, fill: 'none', stroke: COL.redHi }, S1.meas);
  S1.mTicks = [];
  for (let i = 0; i < 36; i++) {
    const a = i / 36 * Math.PI * 2 - Math.PI / 2, r0 = 252, r1 = i % 9 === 0 ? 272 : 262;
    S1.mTicks.push(el('line', { x1: Math.cos(a) * r0, y1: Math.sin(a) * r0, x2: Math.cos(a) * r1, y2: Math.sin(a) * r1, stroke: COL.redHi, 'stroke-width': 1.6 }, S1.meas));
  }
  S1.hx = el('line', { stroke: COL.redHi, 'stroke-width': 1.4, opacity: 0.55 }, S1.cam);
  S1.vx = el('line', { stroke: COL.redHi, 'stroke-width': 1.4, opacity: 0.55 }, S1.cam);
  // seal in 3 clipped parts (same 3-part structure as the new emblem)
  S1.sealWrap = blurrable(el('g', {}, S1.cam));
  S1.sealG = el('g', {}, S1.sealWrap);
  const [scx, scy] = [1222, 767];
  const clips = [
    `M0 0 H2704 V${scy + 20} H0 Z`,
    `M0 ${scy + 20} H${scx} V2256 H0 Z`,
    `M${scx} ${scy + 20} H2704 V2256 H${scx} Z`];
  S1.parts = clips.map((d, i) => {
    const cp = el('clipPath', { id: 'olClip' + i }, defs); el('path', { d }, cp);
    const pg = el('g', { 'clip-path': `url(#olClip${i})` }, S1.sealG);
    const inner = el('g', {}, pg);
    use('olS', { fill: COL.oldRed }, inner);
    return inner;
  });
  S1.dot = el('circle', { cx: S1.sealC[0], cy: S1.sealC[1], r: 12, fill: COL.redHi, opacity: 0 }, S1.cam);
  // old wordmark in 6 glitch strips (+ red ghost)
  S1.wordWrap = blurrable(el('g', {}, S1.cam));
  const ow = el('g', { transform: S1.oldT }, S1.wordWrap);
  const items = ['olC0', 'olC1', 'olC2', 'olC3', 'olPY'];
  S1.strips = []; const y0 = 1380, y1 = 2000, N = 6, hS = (y1 - y0) / N;
  for (let i = 0; i < N; i++) {
    const cp = el('clipPath', { id: 'owClip' + i }, defs);
    el('rect', { x: 0, y: y0 + i * hS - (i === 0 ? 200 : 0), width: 2704, height: hS + 0.6 + (i === 0 || i === N - 1 ? 300 : 0) }, cp);
    const sg = el('g', { 'clip-path': `url(#owClip${i})` }, ow);
    const ghost = el('g', { opacity: 0 }, sg), main = el('g', {}, sg);
    S1.strips.push({
      ghost, main,
      g: items.map(id => use(id, { fill: COL.oldRed }, ghost)),
      m: items.map(id => use(id, { fill: COL.ink }, main))
    });
  }
  const R = rng(7); S1.amp = S1.strips.map(() => c.glitch.map(() => (R() < .5 ? -1 : 1) * (40 + 80 * R())));
  // scan bar
  S1.scan = el('g', { opacity: 0 }, S1.cam);
  const sg = el('linearGradient', { id: 'scanG', x1: 0, x2: 0, y1: 0, y2: 1 }, defs);
  el('stop', { offset: 0, 'stop-color': COL.redHi, 'stop-opacity': 0 }, sg);
  el('stop', { offset: 1, 'stop-color': COL.redHi, 'stop-opacity': 0.14 }, sg);
  el('rect', { x: -200, y: -140, width: 2320, height: 140, fill: 'url(#scanG)' }, S1.scan);
  el('rect', { x: -200, y: -1, width: 2320, height: 2.2, fill: COL.redHi }, S1.scan);
  // SINCE 1992
  S1.since = blurrable(el('g', {}, S1.cam));
  S1.sinceT = text(S1.since, 'SINCE 1992', { x: 960 + 5, y: 940, 'font-family': SANS, 'font-weight': 500, 'font-size': 30, 'letter-spacing': 10, 'text-anchor': 'middle', fill: COL.ink });
  S1.rl = el('line', { y1: 929, y2: 929, stroke: COL.redHi, 'stroke-width': 2 }, S1.since);
  S1.rr = el('line', { y1: 929, y2: 929, stroke: COL.redHi, 'stroke-width': 2 }, S1.since);
}
function S1u(t) {
  const on = t < c.drop; show(S1.g, on); if (!on) return;
  const st = c.stamp;
  // camera
  let k = 1 + 0.10 * P(t, st, 3.5, E.sineInOut);
  k *= lmix(1, 2.3, P(t, c.implode, c.drop, E.quadIn));
  const fy = mix(540, S1.sealC[1], P(t, 2.8, 3.6, E.cubicInOut));
  const a = 8 * kick(t, st, 0.09);
  const sx = a * Math.sin(2 * Math.PI * 21 * (t - st)), sy = a * Math.cos(2 * Math.PI * 17 * (t - st));
  set(S1.cam, { transform: cam(960, fy, k, 0, 960 + sx, 540 + sy) });
  set(S1.bg, { transform: `translate(${f2(sx * .3)} ${f2((540 - fy) * 0.15 + sy * .3)}) scale(${(1 + (k - 1) * 0.15).toFixed(4)})` });
  // seal descent + stamp
  const d = P(t, 0, st, E.cubicIn);
  const press = 1 - 0.035 * P(t, st, st + 0.03) * (1 - P(t, st + 0.03, st + 0.28, E.cubicOut));
  const sS = mix(1.8, 1, d) * press;
  const [cx, cy] = S1.sealC;
  // explode / implode
  const ex = P(t, c.explode, c.explode + 0.35, E.expoOut);
  const im = P(t, c.implode, c.vacuum1, E.expoIn);
  const sc = sS * (1 - 0.94 * im), rot = 140 * im;
  set(S1.sealG, { transform: `translate(${cx} ${f2(cy)}) rotate(${f2(rot)}) scale(${sc.toFixed(4)}) translate(${-cx} ${f2(-cy)}) ${S1.oldT}` });
  const off = [[0, -90], [-80, 60], [80, 60]], rr = [0, -6, 6];
  S1.parts.forEach((p, i) => set(p, { transform: `translate(${f2(off[i][0] * ex)} ${f2(off[i][1] * ex)}) rotate(${f2(rr[i] * ex)} 1222 767)` }));
  set(S1.sealWrap, { opacity: f2(P(t, 0, 0.2) * (1 - P(t, 3.72, 3.76))) });
  blur(S1.sealWrap, mix(14, 0, d) / k);
  set(S1.dot, { opacity: f2(P(t, 3.71, 3.75)), r: f2(12 * (1 - 0.35 * Math.sin(Math.PI * P(t, c.vacuum1, c.drop)))) });
  // shadow while descending; ink ring at the stamp
  set(S1.shadow, { r: f2(S1.sealR * sS * 1.02), cy: f2(cy + mix(70, 4, d)), opacity: f2(0.16 * P(t, 0, st) * (1 - P(t, st, st + 0.2))) });
  blur(S1.shadow, mix(40, 6, d));
  const ir = P(t, st, st + 0.6, E.expoOut);
  set(S1.inkRing, { r: f2(S1.sealR * mix(1.0, 1.5, ir)), 'stroke-width': f2(mix(18, 1, ir)), opacity: f2(t < st ? 0 : 0.35 * (1 - P(t, st, st + 0.6))) });
  blur(S1.inkRing, 3);
  // measuring ring
  const m = P(t, c.since, c.since + 0.5, E.expoOut), mo = 1 - P(t, c.explode, c.explode + 0.4);
  const L0 = 2 * Math.PI * 245, ms = (1 + 0.15 * P(t, c.explode, c.explode + 0.4, E.cubicIn)) * (1 - 0.9 * im);
  set(S1.meas, { transform: `translate(${cx} ${f2(cy)}) rotate(${f2(-90 + 25 * Math.max(0, t - c.since))}) scale(${ms.toFixed(4)})`, opacity: f2(mo * (t > c.since ? 1 : 0)) });
  set(S1.mRing, { 'stroke-dasharray': `${f2(L0)} ${f2(L0)}`, 'stroke-dashoffset': f2(L0 * (1 - m)), 'stroke-width': f2(1.8 / k) });
  S1.mTicks.forEach((tk, i) => set(tk, { opacity: f2(clamp(m * 36 - i)) }));
  const hx = P(t, 1.6, 2.0, E.expoOut) * 320;
  set(S1.hx, { x1: f2(cx - hx), x2: f2(cx + hx), y1: f2(cy), y2: f2(cy), opacity: f2(0.55 * mo), 'stroke-width': f2(1.4 / k) });
  set(S1.vx, { x1: cx, x2: cx, y1: f2(cy - hx * 0.9), y2: f2(cy + hx * 0.9), opacity: f2(0.55 * mo), 'stroke-width': f2(1.4 / k) });
  // old wordmark: rise, glitch strips, per-char drop
  const items = 5;
  S1.strips.forEach((s, i) => {
    let dx = 0, env = 0;
    c.glitch.forEach((h, j) => { const e = kick(t, h, 0.075); dx += S1.amp[i][j] * e; env += e; });
    set(s.main, { transform: `translate(${f2(dx)} 0)` });
    set(s.ghost, { transform: `translate(${f2(-dx * 0.7)} 0)`, opacity: f2(clamp(env) * 0.75) });
    for (let j = 0; j < items; j++) {
      const ci = Math.min(j, 3), T = j === 4 ? c.charDrop[0] : c.charDrop[ci];
      const pe = P(t, c.oldWordmark + 0.05 * j, c.oldWordmark + 0.05 * j + 0.45, E.expoOut);
      const dr = P(t, T, T + 0.3, E.cubicIn);
      const tr = `translate(0 ${f2(110 * (1 - pe) + 260 * dr)})`;
      const op = f2(P(t, c.oldWordmark + 0.05 * j, c.oldWordmark + 0.05 * j + 0.12) * (1 - P(t, T + 0.08, T + 0.3)));
      set(s.m[j], { transform: tr, opacity: op }); set(s.g[j], { transform: tr, opacity: op });
    }
  });
  blur(S1.wordWrap, 8 * (1 - P(t, c.oldWordmark, c.oldWordmark + 0.45, E.expoOut)) / k);
  set(S1.scan, { transform: `translate(0 ${f2(mix(170, 990, P(t, c.glitch[0], 2.9)))})`, opacity: f2(P(t, 2.0, 2.04) * (1 - P(t, 2.84, 2.9))) });
  // SINCE 1992 + red rules
  const sp = P(t, c.since, c.since + 0.35, E.expoOut), sx2 = P(t, c.since, c.since + 0.4, E.expoOut);
  const so = P(t, c.since, c.since + 0.1) * (1 - P(t, c.explode, c.explode + 0.25, E.cubicIn));
  set(S1.since, { opacity: f2(so), transform: `translate(0 ${f2(20 * (1 - sp) + 30 * P(t, c.explode, c.explode + 0.25, E.cubicIn))})` });
  blur(S1.since, 6 * (1 - sp) / k);
  set(S1.rl, { x1: f2(830 - 70 * sx2), x2: 830 }); set(S1.rr, { x1: 1100, x2: f2(1100 + 70 * sx2) });
}

// =============================================================== S2 · construct (4.0 – 6.0)
const S2 = {}; {
  const g = S2.g = el('g', {}, svg);
  const cp = el('clipPath', { id: 'revealClip' }, defs);
  S2.rev = el('circle', { cx: 960, cy: 540, r: 10 }, cp);
  const in_ = el('g', { 'clip-path': 'url(#revealClip)' }, g);
  redWorld(in_);
  S2.cam = el('g', {}, in_);
  vignette(in_);
  const R = 280, m = 143 * R / EM_R; S2.R = R;
  S2.lines = [];
  const ln = (ang, len, t0) => S2.lines.push({ e: el('line', { stroke: '#fff', 'stroke-width': 1.6 }, S2.cam), ang, len, t0 });
  ln(0, 1400, 4.0); ln(90, 900, 4.0625); ln(45, 1100, 4.3125); ln(135, 1100, 4.375);
  S2.circles = [[R, 4.125], [R - m, 4.19], [R - 2 * m, 4.25], [R - 3 * m, 4.31], [1.5 * R, 4.44], [2.2 * R, 4.5], [3.1 * R, 4.56]]
    .map(([r, t0]) => ({ e: el('circle', { cx: 960, cy: 540, r, fill: 'none', stroke: '#fff' }, S2.cam), r, t0 }));
  S2.ticks = [];
  for (let i = 0; i < 72; i++) {
    const a = i / 72 * Math.PI * 2 - Math.PI / 2, r0 = 1.5 * R + 6, r1 = r0 + (i % 9 === 0 ? 26 : 12);
    S2.ticks.push(el('line', { x1: 960 + Math.cos(a) * r0, y1: 540 + Math.sin(a) * r0, x2: 960 + Math.cos(a) * r1, y2: 540 + Math.sin(a) * r1, stroke: '#fff', 'stroke-width': 1.6 }, S2.cam));
  }
  // two construction labels
  const a45 = -Math.PI / 4;
  S2.lab = el('g', { opacity: 0 }, S2.cam);
  el('line', { x1: 960, y1: 540, x2: 960 + Math.cos(a45 - Math.PI / 2) * R, y2: 540 + Math.sin(a45 - Math.PI / 2) * R, stroke: '#fff', 'stroke-width': 2 }, S2.lab);
  text(S2.lab, 'R', { x: 960 + Math.cos(a45 - Math.PI / 2) * R * 0.5 - 30, y: 540 + Math.sin(a45 - Math.PI / 2) * R * 0.5 - 6, 'font-family': SANS, 'font-weight': 500, 'font-size': 30, fill: '#fff' });
  S2.lab2 = el('g', { opacity: 0 }, S2.cam);
  const ar = 1.5 * R + 60;
  el('path', { d: `M${960 + ar} 540 A${ar} ${ar} 0 0 0 ${f2(960 + ar * Math.cos(a45))} ${f2(540 + ar * Math.sin(a45))}`, fill: 'none', stroke: '#fff', 'stroke-width': 2 }, S2.lab2);
  text(S2.lab2, '45°', { x: 960 + (ar + 22) * Math.cos(a45 / 2), y: 540 + (ar + 22) * Math.sin(a45 / 2) + 10, 'font-family': SANS, 'font-weight': 500, 'font-size': 30, fill: '#fff' });
  // emblem: fill (sweep) + stroke draw
  S2.em = el('g', { transform: emT(960, 540, R) }, S2.cam);
  const fc = el('clipPath', { id: 'emFillClip' }, defs); S2.fillRect = el('rect', { x: -100, y: 2000, width: 2100, height: 4000 }, fc);
  const fg = el('g', { 'clip-path': 'url(#emFillClip)' }, S2.em);
  S2.fill = [0, 1, 2].map(i => use('em' + i, { fill: '#fff' }, fg));
  S2.stroke = [0, 1, 2].map(i => use('em' + i, { fill: 'none', stroke: '#fff', 'stroke-linejoin': 'round' }, S2.em));
  S2.pulse = el('circle', { cx: 960, cy: 540, r: R, fill: 'none', stroke: '#fff', opacity: 0 }, S2.cam);
}
function S2init() { S2.len = [0, 1, 2].map(i => document.getElementById('em' + i).getTotalLength()); }
function S2u(t) {
  const on = t >= c.drop && t < c.snap; show(S2.g, on); if (!on) return;
  const R = S2.R;
  set(S2.rev, { r: f2(mix(12, 1250, P(t, c.drop, c.drop + 0.32, E.expoOut))) });
  const pk = P(t, c.drop, 5.1, E.expoOut);
  const k = mix(1.45, 1.0, pk) * (1 + 0.025 * P(t, c.formed, c.snap, E.sineInOut)) * (1 + 0.012 * kick(t, c.formed, 0.15));
  const rot = mix(-18, 0, pk) + 2.5 * P(t, c.formed, c.snap, E.sineInOut);
  set(S2.cam, { transform: cam(960, 540, k, rot) });
  const ga = 0.6 - 0.32 * P(t, c.formed, c.formed + 0.4);
  S2.lines.forEach(l => {
    const p = P(t, l.t0, l.t0 + 0.32, E.expoOut) * l.len, a = l.ang * Math.PI / 180;
    set(l.e, { x1: f2(960 - Math.cos(a) * p), y1: f2(540 - Math.sin(a) * p), x2: f2(960 + Math.cos(a) * p), y2: f2(540 + Math.sin(a) * p), opacity: f2(ga * (p > 0 ? 1 : 0)), 'stroke-width': f2(1.6 / k) });
  });
  S2.circles.forEach(o => {
    const L0 = 2 * Math.PI * o.r, p = P(t, o.t0, o.t0 + 0.36, E.expoOut);
    set(o.e, { 'stroke-dasharray': `${f2(L0)} ${f2(L0)}`, 'stroke-dashoffset': f2(L0 * (1 - p)), opacity: f2(ga * (p > 0 ? 1 : 0)), 'stroke-width': f2(1.6 / k), transform: 'rotate(-90 960 540)' });
  });
  const tp = P(t, 4.56, 4.9);
  S2.ticks.forEach((tk, i) => set(tk, { opacity: f2(ga * clamp(tp * 72 - i)), 'stroke-width': f2(1.6 / k) }));
  set(S2.lab, { opacity: f2(ga * P(t, 4.62, 4.75)) }); set(S2.lab2, { opacity: f2(ga * P(t, 4.69, 4.82)) });
  // stroke draw: top 4.0 · left 4.25 · right 4.5
  const order = [0, 2, 1], s = R / EM_R;
  order.forEach((pi, j) => {
    const T = c.strokes[j], L0 = S2.len[pi];
    const p = P(t, T, T + 0.45, E.cubicInOut);
    set(S2.stroke[pi], { 'stroke-dasharray': `${f2(L0)} ${f2(L0)}`, 'stroke-dashoffset': f2(L0 * (1 - p)), 'stroke-width': f2(4.2 / (s * k)), opacity: f2((p > 0 ? 1 : 0) * (1 - P(t, c.formed, c.formed + 0.25))) });
  });
  set(S2.fillRect, { y: f2(mix(1870, -20, P(t, c.fill, c.fill + 0.3, E.expoOut))) });
  // breath: parts open and snap back on the cut
  const o = P(t, c.breathOut, 5.85, E.expoOut) * (1 - P(t, 5.85, c.snap, E.cubicIn));
  const offs = [[0, -200], [170, 130], [-170, 130]];
  [0, 1, 2].forEach(i => { const tr = `translate(${f2(offs[i][0] * o)} ${f2(offs[i][1] * o)})`; set(S2.fill[i], { transform: tr }); set(S2.stroke[i], { transform: tr }); });
  const pp = P(t, c.formed, c.formed + 0.7, E.expoOut);
  set(S2.pulse, { r: f2(R * mix(1, 1.9, pp)), 'stroke-width': f2(mix(4, 1, pp) / k), opacity: f2(t < c.formed ? 0 : 0.8 * (1 - P(t, c.formed, c.formed + 0.7))) });
}

// =============================================================== S3 · macro + pattern (6.0 – 8.05)
const S3 = {}; {
  const g = S3.g = el('g', {}, svg);
  el('rect', { width: W, height: H, fill: COL.paper }, g);
  bgImage(g, 'img/paper_p.jpg', 1);
  S3.whip = el('g', {}, g);
  el('rect', { x: -200, y: -200, width: W + 400, height: H + 400, fill: 'none' }, S3.whip);
  S3.cam = el('g', {}, S3.whip);
  S3.SP = 230; S3.RT = 92;
  S3.guides = el('g', {}, S3.cam);
  S3.gc = [1.18, 1.42, 1.9].map(f => el('circle', { cx: 960, cy: 540, r: S3.RT * f, fill: 'none', stroke: COL.redHi, 'vector-effect': 'non-scaling-stroke', 'stroke-width': 1.5 }, S3.guides));
  S3.gl = [0, 90, 45, 135].map(a => { const r = a * Math.PI / 180, L0 = S3.RT * 2.6; return el('line', { x1: 960 - Math.cos(r) * L0, y1: 540 - Math.sin(r) * L0, x2: 960 + Math.cos(r) * L0, y2: 540 + Math.sin(r) * L0, stroke: COL.redHi, 'vector-effect': 'non-scaling-stroke', 'stroke-width': 1.2 }, S3.guides); });
  S3.tiles = [];
  for (let j = -2; j <= 2; j++) for (let i = -4; i <= 4; i++) {
    const tg = el('g', {}, S3.cam);
    const e = emblem(tg, COL.redHi);
    S3.tiles.push({ i, j, d: Math.max(Math.abs(i), Math.abs(j)), tg, e, back: (i + j) % 2 === 0 ? COL.redHi : COL.ink, hero: i === 0 && j === 0 });
  }
  S3.hero = S3.tiles.find(x => x.hero);
  // move hero to the top of the stack
  S3.cam.appendChild(S3.hero.tg);
  const hc = el('clipPath', { id: 'heroClip' }, defs);
  S3.heroClipG = el('g', {}, hc); [0, 1, 2].forEach(i => use('em' + i, {}, S3.heroClipG));
  const sh = el('g', { 'clip-path': 'url(#heroClip)' }, S3.cam);
  S3.sheen = band(sh, 'sheen1', 40, 0.6);
}
function S3u(t) {
  const on = t >= c.snap && t < 8.05; show(S3.g, on); if (!on) return;
  const kM = 1000 / S3.RT;
  const u = P(t, c.pullback, c.pullback + 0.5, E.cubicInOut);
  const kA = kM * mix(1.0, 0.9, P(t, c.snap, c.pullback, E.sineInOut));
  const k = lmix(kA, 1.0, u);
  const ax = mix(1180, 960, u), ay = mix(720, 540, u);
  set(S3.cam, { transform: cam(960, 540, k, 0, ax, ay) });
  set(S3.whip, { transform: `translate(${f2(-2200 * P(t, c.whip, c.whip + 0.3, E.quintInOut))} 0)` });
  set(S3.guides, { opacity: f2(0.55 * (1 - P(t, c.pullback, c.pullback + 0.3))) });
  const heroRot = mix(-16, 0, P(t, c.snap, c.pullback, E.expoOut));
  S3.tiles.forEach(T => {
    const cx = 960 + T.i * S3.SP, cy = 540 + T.j * S3.SP;
    if (!T.hero && k > 4.2) { show(T.tg, false); return; }
    show(T.tg, true);
    const f0 = c.flipBase + 0.05 + 0.09 * T.d, fp = T.hero ? 0 : P(t, f0, f0 + 0.3, E.cubicInOut);
    let sx = Math.cos(Math.PI * fp); if (Math.abs(sx) < 0.002) sx = 0.002 * Math.sign(sx || 1);
    const fill = sx >= 0 ? COL.redHi : T.back;
    const q = T.hero ? 0 : P(t, c.shrink + 0.03 * T.d, c.shrink + 0.03 * T.d + 0.2, E.cubicIn);
    const sc = 1 - q;
    if (sc <= 0.001) { show(T.tg, false); return; }
    set(T.tg, { transform: `translate(${cx} ${cy}) scale(${(sx * sc).toFixed(4)} ${sc.toFixed(4)})` });
    set(T.e.g, { transform: emT(0, 0, S3.RT, T.hero ? heroRot : 0) });
    T.e.parts.forEach(p => set(p, { fill }));
  });
  set(S3.heroClipG, { transform: `translate(960 540) ${emT(0, 0, S3.RT, heroRot)}` });
  const sp = P(t, c.sheen1 - 0.05, c.sheen1 + 0.4, E.cubicInOut);
  set(S3.sheen, { transform: `translate(${f2(960 + mix(-1.4, 1.4, sp) * S3.RT)} 540) rotate(20)`, opacity: f2(sp > 0 && sp < 1 ? 1 : 0) });
}

// =============================================================== S4/S5 · wordmark swap + flame (7.72 – 12.0)
const WM = { x0: 260, y0: 384.4, s: 0.6721 };
const wmX = x => WM.x0 + x * WM.s, wmY = y => WM.y0 + y * WM.s;
const S4 = {}; {
  const g = S4.g = el('g', {}, svg);
  S4.whip = el('g', {}, g);
  el('rect', { x: 0, y: 0, width: W, height: H, fill: COL.paper }, S4.whip);
  S4.bg = el('g', {}, S4.whip); bgImage(S4.bg, 'img/bg_ink_p.jpg', 0.85);
  vignette(S4.whip, 'vigP');
  S4.cam = el('g', {}, S4.whip);
  // guides
  S4.hl = [0, 463, 231.5].map((y, i) => el('line', { y1: wmY(y), y2: wmY(y), stroke: COL.redHi, 'vector-effect': 'non-scaling-stroke', 'stroke-width': i === 2 ? 1 : 1.5, opacity: i === 2 ? 0.3 : 0.55 }, S4.cam));
  S4.vl = L.wordmark.chars.map(ch => [ch.bbox[0], ch.bbox[2]].map(x => el('line', { x1: wmX(x), x2: wmX(x), stroke: COL.redHi, 'vector-effect': 'non-scaling-stroke', 'stroke-width': 1.5, opacity: 0.55 }, S4.cam)));
  S4.ripples = c.ripples.map(() => el('circle', { cx: wmX(FL_IN[0]), cy: wmY(FL_IN[1]), r: 10, fill: 'none', stroke: COL.redHi, 'vector-effect': 'non-scaling-stroke', 'stroke-width': 2.2, opacity: 0 }, S4.cam));
  // wordmark
  S4.wm = el('g', { transform: `translate(${WM.x0} ${WM.y0}) scale(${WM.s})` }, S4.cam);
  const N = 7, hS = 463 / N; S4.N = N;
  S4.chars = L.wordmark.chars.map((ch, k) => {
    const [nx0, , nx1] = ch.bbox, ncx = (nx0 + nx1) / 2;
    const ob = L.oldlogo.chars[k].bbox, f = 463 / (ob[3] - ob[1]), ocx = (ob[0] + ob[2]) / 2;
    const oldT = `translate(${f2(ncx - ocx * f)} ${f2(-ob[1] * f)}) scale(${f.toFixed(4)})`;
    const full = use('wm' + k, { fill: COL.ink, display: 'none' }, S4.wm);
    const strips = [];
    for (let i = 0; i < N; i++) {
      const cp = el('clipPath', { id: `wmS${k}_${i}` }, defs);
      el('rect', { x: nx0 - 700, y: i * hS - (i === 0 ? 100 : 0), width: nx1 - nx0 + 1400, height: hS + 0.8 + (i === 0 || i === N - 1 ? 100 : 0) }, cp);
      const sg = el('g', { 'clip-path': `url(#wmS${k}_${i})` }, S4.wm);
      const og = el('g', {}, sg); use('olC' + k, { fill: COL.ink, transform: oldT }, og);
      const ng = el('g', {}, sg); use('wm' + k, { fill: COL.ink }, ng);
      strips.push({ sg, og, ng });
    }
    const scan = el('line', { y1: -60, y2: 523, stroke: COL.redHi, 'vector-effect': 'non-scaling-stroke', 'stroke-width': 3, opacity: 0 }, S4.wm);
    return { full, strips, scan, w: nx1 - nx0, nx0, nx1 };
  });
  S4.flame = use('wmF', { fill: COL.redHi, display: 'none' }, S4.wm);
  // sheen clipped to the wordmark
  const wc = el('clipPath', { id: 'wmClip' }, defs);
  const wcg = el('g', { transform: `translate(${WM.x0} ${WM.y0}) scale(${WM.s})` }, wc);
  [0, 1, 2, 3].forEach(i => use('wm' + i, {}, wcg)); use('wmF', {}, wcg);
  const shg = el('g', { 'clip-path': 'url(#wmClip)' }, S4.cam);
  S4.sheen = band(shg, 'sheen2', 120, 0.5);
}
function S4u(t) {
  const on = t >= c.whip && t < 12.0; show(S4.g, on); if (!on) return;
  const wp = P(t, c.whip, c.whip + 0.3, E.quintInOut);
  set(S4.whip, { transform: `translate(${f2(2200 * (1 - wp))} 0)` });
  // camera: macro truck char to char, pull back, kick, dive into the flame
  const cx = L.wordmark.chars.map(ch => wmX((ch.bbox[0] + ch.bbox[2]) / 2));
  let fx = cx[0];
  for (let k = 1; k < 4; k++) fx += (cx[k] - cx[k - 1]) * P(t, c.swaps[k] - 0.3, c.swaps[k] - 0.02, E.cubicInOut);
  const rv = P(t, c.reveal, c.reveal + 0.5, E.cubicInOut);
  let k = lmix(2.35, 1.0, rv); fx = mix(fx, 960, rv); let fy = 540;
  k *= 1 + 0.03 * kick(t, c.flameLand, 0.18);
  const pu = P(t, c.sheen2, c.dive, E.sineInOut);
  k *= mix(1, 1.07, pu);
  const dv = P(t, c.dive, 11.95, E.expoIn), df = P(t, c.dive, 11.92, E.cubicInOut);
  k *= lmix(1, 60, dv);
  fx = mix(fx, wmX(FL_IN[0]), df); fy = mix(fy, wmY(FL_IN[1]), df);
  set(S4.cam, { transform: cam(fx, fy, k) });
  set(S4.bg, { transform: `translate(${f2((960 - fx) * 0.12)} 0) scale(${(1 + (Math.min(k, 3) - 1) * 0.1).toFixed(4)})` });
  // guides
  const go = 1 - P(t, 9.9, 10.3);
  const hp = P(t, 7.85, 8.35, E.expoOut);
  S4.hl.forEach(l => set(l, { x1: -1500, x2: f2(mix(-1500, 3500, hp)), display: go > 0 ? 'inline' : 'none' }));
  S4.vl.forEach((pair, kk) => {
    const p = P(t, c.swaps[kk] - 0.25, c.swaps[kk] + 0.05, E.expoOut), ext = 140 + 311 / 2;
    pair.forEach(l => set(l, { y1: f2(540 - ext * p), y2: f2(540 + ext * p), opacity: f2(0.55 * go * (p > 0 ? 1 : 0)) }));
  });
  // char swaps (old -> new) in 7 strips, alternating directions
  S4.chars.forEach((ch, kk) => {
    const T = c.swaps[kk], done = t >= T + 0.62;
    show(ch.full, done);
    ch.strips.forEach((s, i) => {
      show(s.sg, !done);
      if (done) return;
      const dir = i % 2 ? -1 : 1, o0 = T + i * 0.018;
      const po = P(t, o0, o0 + 0.18, E.cubicIn), pn = P(t, o0 + 0.04, o0 + 0.34, E.expoOut);
      set(s.og, { transform: `translate(${f2(-dir * ch.w * 1.15 * po)} 0)`, opacity: f2(1 - P(t, o0 + 0.06, o0 + 0.18)) });
      set(s.ng, { transform: `translate(${f2(dir * ch.w * 1.15 * (1 - pn))} 0)`, opacity: f2(P(t, o0 + 0.04, o0 + 0.1)) });
    });
    const sp = P(t, T, T + 0.24, E.cubicInOut);
    set(ch.scan, { x1: f2(mix(ch.nx0 - 30, ch.nx1 + 30, sp)), x2: f2(mix(ch.nx0 - 30, ch.nx1 + 30, sp)), opacity: f2(sp > 0 && sp < 1 ? 0.9 : 0) });
  });
  // flame: sweep in huge, land in the slot of 国
  if (t >= c.flameIn) {
    show(S4.flame, true);
    const pa = P(t, c.flameIn, c.flameHit, E.cubicIn), pb = P(t, c.flameHit, c.flameLand, E.quintInOut);
    const ox = mix(mix(3600, 220, pa), 0, pb), oy = mix(mix(1500, 90, pa), 0, pb);
    const sc = lmix(26, 1, pb), rot = mix(mix(-70, -25, pa), 0, pb);
    const [fcx, fcy] = FL_C;
    set(S4.flame, { transform: `translate(${f2(ox)} ${f2(oy)}) translate(${f2(fcx)} ${f2(fcy)}) rotate(${f2(rot)}) scale(${sc.toFixed(4)}) translate(${f2(-fcx)} ${f2(-fcy)})` });
  } else show(S4.flame, false);
  S4.ripples.forEach((r, i) => {
    const h = c.ripples[i], p = P(t, h, h + 1.0, E.expoOut);
    set(r, { r: f2(mix(30, 900, p)), opacity: f2(t < h ? 0 : 0.65 * (1 - P(t, h, h + 1.0))) });
  });
  const shp = P(t, c.sheen2, c.sheen2 + 0.45, E.cubicInOut);
  set(S4.sheen, { transform: `translate(${f2(mix(200, 1720, shp))} 540) rotate(18)`, opacity: f2(shp > 0 && shp < 1 ? 1 : 0) });
}

// =============================================================== S6 · slogan (11.92 – 14.5)
const S6 = {}; {
  const g = S6.g = el('g', {}, svg);
  redWorld(g);
  S6.bgCam = el('g', {}, g);
  S6.mark = emblem(S6.bgCam, COL.mark, { opacity: 0.5 });
  S6.cam = el('g', {}, g);
  vignette(g);
  S6.X = L.slogan.chars.map((_, k) => 960 + (k - 4) * 250);
  S6.rule = el('line', { y1: 715, y2: 715, stroke: '#fff', 'stroke-width': 1.5, opacity: 0.6 }, S6.cam);
  S6.chars = L.slogan.chars.map((ch, k) => {
    const wrap = blurrable(el('g', {}, S6.cam));
    const inner = el('g', {}, wrap);
    use('sl' + k, { fill: '#fff' }, inner);
    const tick = el('line', { x1: S6.X[k], x2: S6.X[k], y1: 709, y2: 721, stroke: '#fff', 'stroke-width': 2, opacity: 0 }, S6.cam);
    return { wrap, inner, sc: 526 * SL_F[k] / 800, w: ch.w, h: ch.h, tick };
  });
}
function S6u(t) {
  const on = t >= 11.92 && t < c.slam; show(S6.g, on); if (!on) return;
  set(S6.g, { opacity: f2(P(t, 11.93, 11.98)) });
  const pull = P(t, c.sloganPull, c.sloganPull + 0.45, E.expoOut);
  const k = mix(1.55, 0.7, pull);
  const fx = mix(mix(S6.X[1], S6.X[7], P(t, 11.95, 14.0, E.sineInOut)), 960, pull);
  set(S6.cam, { transform: cam(fx, 560, k) });
  const kb = 1 + (k - 1) * 0.3;
  set(S6.bgCam, { transform: cam(fx * 0.3 + 960 * 0.7, 540, kb) });
  set(S6.mark.g, { transform: emT(1300, 600, 640, 6 * (t - 12)) });
  let last = -1;
  S6.chars.forEach((ch, k2) => {
    const T = c.slogan[k2], p = P(t, T - 0.05, T + 0.25, E.expoOut);
    if (t >= T - 0.05) last = k2;
    const s = ch.sc * mix(1.7, 1, p);
    set(ch.inner, { transform: `translate(${S6.X[k2]} 540) scale(${s.toFixed(4)}) translate(${f2(-ch.w / 2)} ${f2(-ch.h / 2)})` });
    set(ch.wrap, { opacity: f2(P(t, T - 0.05, T + 0.05)) });
    blur(ch.wrap, 12 * (1 - p) / k);
    set(ch.tick, { opacity: f2(0.7 * P(t, T, T + 0.1)) });
  });
  const lp = P(t, c.slogan[0] - 0.05, c.slogan[8] + 0.2, E.lin);
  set(S6.rule, { x1: S6.X[0] - 140, x2: f2(mix(S6.X[0] - 140, S6.X[8] + 140, lp)), 'stroke-width': f2(1.5 / k), opacity: f2(lp > 0 ? 0.6 : 0) });
}

// =============================================================== S7 · 1992 → 2026 · 品牌焕新 (14.5 – 16.0)
const S7 = {}; {
  const g = S7.g = el('g', {}, svg);
  el('rect', { width: W, height: H, fill: COL.paper }, g);
  bgImage(g, 'img/paper_p.jpg', 1);
  vignette(g, 'vigP');
  S7.cam = el('g', {}, g);
  S7.digWrap = blurrable(el('g', {}, S7.cam));
  S7.dig = el('g', {}, S7.digWrap);
  const seqs = [[1, 2], [9, 0], [9, 0, 1, 2], [2, 3, 4, 5, 6]];
  S7.cols = seqs.map((seq, ci) => {
    const x = 960 + (ci - 1.5) * 218;
    const cp = el('clipPath', { id: 'digClip' + ci }, defs);
    el('rect', { x: x - 130, y: 290, width: 260, height: 340 }, cp);
    const cg = el('g', { 'clip-path': `url(#digClip${ci})` }, S7.dig);
    const strip = el('g', {}, cg);
    seq.forEach((d, n) => text(strip, String(d), { x, y: 600 + n * 400, 'font-family': SANS, 'font-weight': 700, 'font-size': 380, 'text-anchor': 'middle', fill: COL.redHi }));
    return { strip, n: seq.length };
  });
  // year ruler 1992 … 2026 (one tick per year)
  S7.ruler = el('g', {}, S7.cam);
  S7.base = el('line', { y1: 690, y2: 690, x1: 470, x2: 470, stroke: COL.ink, 'stroke-width': 2 }, S7.ruler);
  S7.ticks = [];
  for (let y = 1992; y <= 2026; y++) {
    const x = 470 + (y - 1992) * (980 / 34), major = y === 1992 || y === 2026 || y % 10 === 0;
    S7.ticks.push(el('line', { x1: x, x2: x, y1: 690, y2: 690 + (major ? 26 : 12), stroke: COL.ink, 'stroke-width': major ? 2.4 : 1.6, opacity: 0 }, S7.ruler));
  }
  S7.y0 = text(S7.ruler, '1992', { x: 470, y: 756, 'font-family': SANS, 'font-weight': 500, 'font-size': 28, 'text-anchor': 'middle', fill: COL.ink, opacity: 0 });
  S7.y1 = text(S7.ruler, '2026', { x: 1450, y: 756, 'font-family': SANS, 'font-weight': 500, 'font-size': 28, 'text-anchor': 'middle', fill: COL.ink, opacity: 0 });
  S7.marker = el('path', { d: 'M-11 -20 L11 -20 L0 -4 Z', fill: COL.redHi, opacity: 0 }, S7.ruler);
  S7.titleWrap = blurrable(el('g', {}, S7.cam));
  S7.title = text(S7.titleWrap, '品牌焕新', { x: 960 + 15, y: 890, 'font-family': SERIF, 'font-weight': 900, 'font-size': 112, 'letter-spacing': 30, 'text-anchor': 'middle', fill: COL.ink });
  S7.dot = el('circle', { cx: 960, cy: 540, r: 12, fill: COL.redHi, opacity: 0 }, g);
}
function S7u(t) {
  const on = t >= c.slam && t < c.final + 0.02; show(S7.g, on); if (!on) return;
  const col = P(t, c.vacuum2, 15.97, E.expoIn);
  const k = (1 + 0.07 * P(t, c.push, c.vacuum2, E.cubicInOut)) * (1 - 0.995 * col) * (1 + 0.012 * kick(t, c.roll + 0.2, 0.15));
  set(S7.cam, { transform: cam(960, 560, k, 0, 960, 560) });
  const sp = P(t, c.slam, c.slam + 0.3, E.expoOut);
  set(S7.dig, { transform: `translate(960 470) scale(${mix(1.3, 1, sp).toFixed(4)}) translate(-960 -470)` });
  set(S7.digWrap, { opacity: f2(P(t, c.slam, c.slam + 0.06)) }); blur(S7.digWrap, 10 * (1 - sp) / Math.max(k, 0.05));
  S7.cols.forEach((cl, ci) => {
    const r = P(t, c.roll + 0.05 * ci, c.roll + 0.05 * ci + 0.38, E.expoOut) * (cl.n - 1);
    set(cl.strip, { transform: `translate(0 ${f2(-r * 400)})` });
  });
  const bp = P(t, c.slam, c.slam + 0.35, E.expoOut);
  set(S7.base, { x2: f2(mix(470, 1450, bp)) });
  S7.ticks.forEach((tk, i) => set(tk, { opacity: f2(P(t, c.slam + 0.008 * i, c.slam + 0.008 * i + 0.1)) }));
  set(S7.y0, { opacity: f2(0.75 * P(t, c.slam + 0.05, c.slam + 0.2)) }); set(S7.y1, { opacity: f2(0.75 * P(t, c.slam + 0.25, c.slam + 0.4)) });
  const mp = P(t, c.roll, c.roll + 0.4, E.expoOut);
  set(S7.marker, { transform: `translate(${f2(mix(470, 1450, mp))} 690)`, opacity: f2(P(t, c.slam + 0.1, c.slam + 0.2)) });
  const tp = P(t, c.title, c.title + 0.35, E.expoOut);
  set(S7.titleWrap, { opacity: f2(P(t, c.title, c.title + 0.1)), transform: `translate(0 ${f2(40 * (1 - tp))})` });
  blur(S7.titleWrap, 8 * (1 - tp) / Math.max(k, 0.05));
  // the collapse leaves a red dot that travels up to where the emblem will bloom
  const dp = P(t, 15.8, c.final, E.cubicInOut);
  set(S7.dot, { opacity: f2(P(t, 15.8, 15.86)), cy: f2(mix(560, 330, dp)), r: f2(mix(10, 18, dp)) });
}

// =============================================================== S8 · end lockup (16.0 – 20.0)
const S8 = {}; {
  const g = S8.g = el('g', {}, svg);
  el('rect', { width: W, height: H, fill: COL.paper }, g);
  S8.bg = el('g', {}, g); bgImage(S8.bg, 'img/bg_ink_p.jpg', 1);
  vignette(g, 'vigP');
  S8.cam = el('g', {}, g);
  S8.pulse = el('circle', { cx: 960, cy: 330, r: 115, fill: 'none', stroke: COL.redHi, opacity: 0 }, S8.cam);
  S8.emWrap = blurrable(el('g', {}, S8.cam));
  S8.em = emblem(S8.emWrap, COL.redHi);
  S8.WE = { x0: 580, y0: 500, s: 760 / 2083 };
  S8.wmWrap = blurrable(el('g', {}, S8.cam));
  const wg = el('g', { transform: `translate(${S8.WE.x0} ${S8.WE.y0}) scale(${S8.WE.s.toFixed(5)})` }, S8.wmWrap);
  S8.wc = [0, 1, 2, 3].map(i => use('wm' + i, { fill: COL.ink }, wg));
  S8.fl = use('wmF', { fill: COL.redHi }, wg);
  S8.flRing = el('circle', { cx: S8.WE.x0 + FL_IN[0] * S8.WE.s, cy: S8.WE.y0 + FL_IN[1] * S8.WE.s, r: 10, fill: 'none', stroke: COL.redHi, 'stroke-width': 1.6, opacity: 0 }, S8.cam);
  S8.sl = L.slogan.chars.map((ch, k) => {
    const wrap = blurrable(el('g', {}, S8.cam));
    const sc = 121.5 * SL_F[k] / 800;
    use('sl' + k, { fill: COL.redHi, transform: `translate(${960 + (k - 4) * 70} 742) scale(${sc.toFixed(5)}) translate(${f2(-ch.w / 2)} ${f2(-ch.h / 2)})` }, wrap);
    return wrap;
  });
  S8.footer = blurrable(el('g', {}, S8.cam));
  const ft = el('text', { x: 960, y: 846, 'font-family': SANS, 'font-weight': 500, 'font-size': 28, 'letter-spacing': 6, 'text-anchor': 'middle', fill: COL.ink, opacity: 0.85 }, S8.footer);
  const ts = (s, a = {}) => { const e = el('tspan', a, ft); e.textContent = s; return e; };
  ts('SINCE 1992'); ts('  ·  ', { fill: COL.redHi, 'font-weight': 700 }); ts('品牌焕新 ', { 'font-family': SERIF, 'font-weight': 600 }); ts('2026');
  // closing sheen across emblem + wordmark
  const ec = el('clipPath', { id: 'endClip' }, defs);
  S8.clipEm = el('g', {}, ec); [0, 1, 2].forEach(i => use('em' + i, {}, S8.clipEm));
  const ewg = el('g', { transform: `translate(${S8.WE.x0} ${S8.WE.y0}) scale(${S8.WE.s.toFixed(5)})` }, ec);
  [0, 1, 2, 3].forEach(i => use('wm' + i, {}, ewg)); use('wmF', {}, ewg);
  const shg = el('g', { 'clip-path': 'url(#endClip)' }, S8.cam);
  S8.sheen = band(shg, 'sheen3', 110, 0.55);
}
function S8u(t) {
  const on = t >= c.final; show(S8.g, on); if (!on) return;
  const k = 1 + 0.035 * P(t, c.final, DUR, E.sineInOut);
  set(S8.cam, { transform: cam(960, 540, k) });
  set(S8.bg, { transform: `scale(${(1 + 0.012 * P(t, c.final, DUR, E.sineInOut)).toFixed(4)})` });
  const bp = P(t, c.final, c.final + 0.45, E.expoOut);
  set(S8.em.g, { transform: `translate(960 330) scale(${mix(0.55, 1, bp).toFixed(4)}) translate(-960 -330) ${emT(960, 330, 115)}` });
  const offs = [[0, -260], [230, 180], [-230, 180]];
  S8.em.parts.forEach((p, i) => set(p, { transform: `translate(${f2(offs[i][0] * (1 - bp))} ${f2(offs[i][1] * (1 - bp))})` }));
  set(S8.emWrap, { opacity: f2(P(t, c.final, c.final + 0.06)) }); blur(S8.emWrap, 10 * (1 - bp));
  const pp = P(t, c.final, c.final + 0.8, E.expoOut);
  set(S8.pulse, { r: f2(115 * mix(1, 2.4, pp)), 'stroke-width': f2(mix(4, 1, pp)), opacity: f2(0.6 * (1 - P(t, c.final, c.final + 0.8))) });
  S8.wc.forEach((u, i) => {
    const T = c.endWordmark + 0.05 * i, p = P(t, T, T + 0.45, E.expoOut);
    set(u, { transform: `translate(0 ${f2(40 * (1 - p) / S8.WE.s)})`, opacity: f2(P(t, T, T + 0.12)) });
  });
  blur(S8.wmWrap, 8 * (1 - P(t, c.endWordmark, c.endWordmark + 0.5, E.expoOut)));
  const fp = P(t, c.endFlame, c.endFlame + 0.35, E.expoOut), [fcx, fcy] = FL_C;
  set(S8.fl, { transform: `translate(${fcx} ${f2(fcy)}) scale(${mix(2.2, 1, fp).toFixed(4)}) translate(${-fcx} ${f2(-fcy)})`, opacity: f2(P(t, c.endFlame, c.endFlame + 0.06)) });
  const rp = P(t, c.endFlame + 0.1, c.endFlame + 0.8, E.expoOut);
  set(S8.flRing, { r: f2(mix(14, 150, rp)), opacity: f2(t < c.endFlame + 0.1 ? 0 : 0.55 * (1 - P(t, c.endFlame + 0.1, c.endFlame + 0.8))) });
  S8.sl.forEach((w, i) => {
    const T = c.endSlogan + 0.05 * i, p = P(t, T, T + 0.35, E.expoOut);
    set(w, { opacity: f2(P(t, T, T + 0.1)), transform: `translate(0 ${f2(16 * (1 - p))})` }); blur(w, 6 * (1 - p));
  });
  const fo = P(t, c.footer, c.footer + 0.4, E.expoOut);
  set(S8.footer, { opacity: f2(P(t, c.footer, c.footer + 0.12)), transform: `translate(0 ${f2(18 * (1 - fo))})` }); blur(S8.footer, 6 * (1 - fo));
  set(S8.clipEm, { transform: emT(960, 330, 115) });
  const sp = P(t, c.sheen3, c.sheen3 + 0.7, E.cubicInOut);
  set(S8.sheen, { transform: `translate(${f2(mix(500, 1420, sp))} 540) rotate(18)`, opacity: f2(sp > 0 && sp < 1 ? 1 : 0) });
}

// ---------------------------------------------------------------- seek + readiness
window.__seek = async (t) => {
  t = clamp(t, 0, DUR - 1e-4);
  S1u(t); S2u(t); S3u(t); S4u(t); S6u(t); S7u(t); S8u(t);
};
window.__ready = (async () => {
  await new Promise(r => document.readyState === 'complete' ? r() : addEventListener('load', r));
  await Promise.all([
    document.fonts.load("500 30px LSSans", 'SINCE 1992'), document.fonts.load("700 380px LSSans", '0123456789'),
    document.fonts.load("900 112px LSSerif", '品牌焕新'), document.fonts.load("600 28px LSSerif", '品牌焕新')]);
  await document.fonts.ready;
  await Promise.all([...document.images].map(i => i.decode ? i.decode().catch(() => {}) : 0));
  await Promise.all(['img/bg_ink_p.jpg', 'img/paper_p.jpg', 'img/pattern_red.jpg'].map(src => { const i = new Image(); i.src = src; return i.decode(); }));
  S2init();
  const q = new URLSearchParams(location.search);
  await window.__seek(q.has('t') ? +q.get('t') : 0);
  return true;
})();
})();
