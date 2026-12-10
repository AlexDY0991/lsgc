/* 丽尚国潮 2027 年会盛典 · 开场片「丽耀山河 · 羊载鸿猷」 — fully code-rendered, 60 s.
   window.__seek(t) is a pure function of t: every random value is pre-drawn at init from fixed seeds,
   all timing comes from events.js (EV.c), which also drives the score (tools/score.py). */
(() => {
const W = 1920, H = 1080, FPS = EV.fps, DUR = EV.duration, c = EV.c;
window.__comp = { width: W, height: H, fps: FPS, duration: DUR };
const cv = document.getElementById('cv'), X = cv.getContext('2d');
const COL = { red: '#D7000F', kv: '#D3110C', gold: '#C9A063', goldHi: '#EBCB91', paper: '#F4EFE6', dim: 'rgba(244,239,230,.62)', ink: '#3A2416', wm: '#231815' };

// ------------------------------------------------------------------ maths
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const mix = (a, b, k) => a + (b - a) * k;
const lmix = (a, b, k) => Math.exp(mix(Math.log(a), Math.log(b), k));
const E = {
  lin: x => x, expoOut: x => x >= 1 ? 1 : 1 - Math.pow(2, -10 * x), expoIn: x => x <= 0 ? 0 : Math.pow(2, 10 * x - 10),
  cubicOut: x => 1 - Math.pow(1 - x, 3), cubicIn: x => x * x * x, quadIn: x => x * x,
  cubicInOut: x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2,
  quintInOut: x => x < .5 ? 16 * x ** 5 : 1 - Math.pow(-2 * x + 2, 5) / 2,
  sineInOut: x => -(Math.cos(Math.PI * x) - 1) / 2,
};
const P = (t, a, b, e = E.lin) => e(clamp((t - a) / (b - a)));
const kick = (t, h, dec = 0.12) => t < h ? 0 : P(t, h, h + 0.02) * Math.exp(-Math.max(0, t - h - 0.02) / dec);
function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
function noise(seed) { const r = rng(seed), p = []; for (let i = 0; i < 512; i++) p.push(r()); return x => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return p[i & 511] * (1 - u) + p[(i + 1) & 511] * u; }; }
const fbm = (n, x) => n(x) * .5 + n(x * 2.03 + 11) * .25 + n(x * 4.1 + 23) * .125 + n(x * 8.3 + 37) * .0625;
// standard entry (move + scale + opacity + blur on expo-out) and exit (expo-in)
function EN(t, T, d = 0.5, exT = 1e9, exD = 0.25) {
  const p = P(t, T, T + d, E.expoOut), q = P(t, exT, exT + exD, E.expoIn);
  return { p, q, a: P(t, T, T + 0.1) * (1 - q), bl: 12 * (1 - p) + 16 * q, on: t >= T && q < 1 };
}

// ------------------------------------------------------------------ drawing helpers
function txt(s, x, y, o) {
  const a = o.a ?? 1; if (!(a > 0.003)) return;
  X.save(); X.globalAlpha = a; X.translate(x, y);
  const k = o.k ?? 1; if (k !== 1) X.scale(k, k);
  if (o.bl > 0.3) X.filter = `blur(${o.bl.toFixed(2)}px)`;
  X.font = o.f; const ls = o.ls || 0; X.letterSpacing = ls + 'px';
  const al = o.al || 'center'; X.textAlign = al; X.textBaseline = o.bs || 'alphabetic';
  if (o.sh) { X.shadowColor = o.sh[0]; X.shadowBlur = o.sh[1]; X.shadowOffsetY = o.sh[2] || 0; }
  X.fillStyle = o.c || COL.paper;
  X.fillText(s, al === 'center' ? ls / 2 : 0, 0);
  X.restore();
}
function tw(s, f, ls = 0) { X.save(); X.font = f; X.letterSpacing = ls + 'px'; const w = X.measureText(s).width; X.restore(); return w; }
function vtxt(s, x, y, lh, o) { [...s].forEach((ch, i) => txt(ch, x, y + i * lh, o)); }
function glow(g, x, y, r, rgb, a) { if (a <= 0) return; const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, `rgba(${rgb},${a})`); gr.addColorStop(1, `rgba(${rgb},0)`); g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
function cover(img, x, y, w, h, fx = .5, fy = .5, zoom = 1) {
  const s = Math.max(w / img.width, h / img.height) * zoom, sw = w / s, sh = h / s;
  X.drawImage(img, (img.width - sw) * fx, (img.height - sh) * fy, sw, sh, x, y, w, h);
}
function blurTo(b) { X.filter = b > 0.3 ? `blur(${b.toFixed(2)}px)` : 'none'; }
const mk = () => { const e = document.createElement('canvas'); e.width = W; e.height = H; return e; };

// ------------------------------------------------------------------ vector assets
const L = window.LOGO, KV = window.KV;
const emP = new Path2D(); L.emblem.parts.forEach(p => emP.addPath(new Path2D(p.d)));
const wmP = new Path2D(); L.wordmark.chars.forEach(p => wmP.addPath(new Path2D(p.d)));
const flP = new Path2D(L.wordmark.flame.d);
const kvP = KV.chars.map(ch => new Path2D(ch.d));
function emAt(cx, cy, R) { X.translate(cx, cy); X.scale(R / 928, R / 928); X.translate(-929.5, -927); }
function kvChar(i, k, a, bl, fill, ox, oy, s, shadow) {           // KV title character i in a block at (ox,oy) scale s
  const ch = KV.chars[i], bx = (ch.bbox[0] + ch.bbox[2]) / 2, by = (ch.bbox[1] + ch.bbox[3]) / 2;
  if (!(a > 0.003)) return;
  X.save(); X.globalAlpha = a; blurTo(bl);
  X.translate(ox + bx * s, oy + by * s); X.scale(s * k, s * k); X.translate(-bx, -by);
  if (shadow) { X.shadowColor = shadow[0]; X.shadowBlur = shadow[1]; X.shadowOffsetY = shadow[2] || 0; }
  X.fillStyle = typeof fill === 'function' ? fill(ch) : fill; X.fill(kvP[i], 'evenodd'); X.restore();
}

// ------------------------------------------------------------------ city art (pre-rendered once)
function ridgePts(base, amp, fq, seed, sharp = 0, x0 = 0, x1 = W) { const n = noise(seed), pts = []; for (let x = x0; x <= x1 + 3; x += 3) { let v = fbm(n, x * fq); if (sharp) v = Math.pow(1 - Math.abs(v * 2 - 1), sharp); pts.push([x, base - v * amp]); } return pts; }
function fillPts(g, pts, col) { g.fillStyle = col; g.beginPath(); g.moveTo(pts[0][0], H + 5); pts.forEach(p => g.lineTo(p[0], p[1])); g.lineTo(pts[pts.length - 1][0], H + 5); g.closePath(); g.fill(); }
function rimPts(g, pts, col, lw = 1.6, bl = 10) { g.save(); g.strokeStyle = col; g.lineWidth = lw; g.shadowColor = col; g.shadowBlur = bl; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.stroke(); g.restore(); }
function sky(g, stops) { const gr = g.createLinearGradient(0, 0, 0, H); stops.forEach(([o, s]) => gr.addColorStop(o, s)); g.fillStyle = gr; g.fillRect(0, 0, W, H); }
function cityYellow(g, n, r) {
  const R = rng(21);
  sky(g, [[0, '#120804'], [.3, '#3a1b0a'], [.48, '#b0602a'], [.545, '#f7c172'], [.565, '#8a4a1c'], [1, '#0d0603']]);
  glow(g, 1000, 590, 640, '255,185,105', .5); glow(g, 1000, 590, 86, '255,236,190', 1); glow(g, 1000, 590, 40, '255,250,235', 1);
  for (let i = 0; i < 30; i++) { const y = 360 + R() * 210, x = R() * W, w = 200 + R() * 600; g.fillStyle = `rgba(255,${180 + R() * 50 | 0},120,${.04 + R() * .09})`; g.fillRect(x, y, w, 1.5 + R() * 3); }
  const A = ridgePts(608, 84, .0022, 3), B = ridgePts(664, 116, .0034, 5);
  fillPts(g, A, 'rgba(118,60,24,.94)'); fillPts(g, B, '#45210c');
  g.save(); g.beginPath(); g.moveTo(985, 616); g.bezierCurveTo(955, 720, 700, 830, 360, H); g.lineTo(1580, H); g.bezierCurveTo(1210, 850, 1065, 720, 1016, 616); g.closePath();
  let gr = g.createLinearGradient(0, 616, 0, H); gr.addColorStop(0, '#ffd796'); gr.addColorStop(.3, '#d07c34'); gr.addColorStop(1, '#4c230b'); g.fillStyle = gr; g.fill(); g.clip();
  for (let i = 0; i < 180; i++) { const y = 620 + Math.pow(R(), 1.4) * 460, x = 560 + R() * 960; g.fillStyle = `rgba(255,228,175,${.12 + R() * .4})`; g.fillRect(x, y, 8 + R() * 70 * (y - 600) / 480, 1.3); }
  g.restore();
  const NL = ridgePts(925, 150, .004, 8, 0, 0, 780).map(([x, y]) => [x, y + Math.pow(x / 780, 2) * 420 + Math.pow(Math.max(0, (140 - x) / 140), 2) * 260]);
  const NR = ridgePts(935, 140, .0045, 9, 0, 1160, W).map(([x, y]) => [x, y + Math.pow((W - x) / 760, 2) * 420 + Math.pow(Math.max(0, (x - W + 140) / 140), 2) * 260]);
  fillPts(n, NL, '#160a04'); fillPts(n, NR, '#160a04');
  rimPts(r, A, 'rgba(255,214,150,.7)', 1.4, 8); rimPts(r, B, 'rgba(255,200,130,.9)', 1.8, 10);
  rimPts(r, NL, 'rgba(255,190,120,.85)', 2.2, 12); rimPts(r, NR, 'rgba(255,190,120,.85)', 2.2, 12);
}
function cityJade(g, n, r) {
  const R = rng(41);
  sky(g, [[0, '#08130f'], [.33, '#2b4d43'], [.55, '#bcd2c4'], [.6, '#82a596'], [1, '#07110e']]);
  glow(g, 960, 540, 760, '230,245,225', .22);
  const LY = [[505, 240, 'rgba(150,186,170,.62)', .0032, 31], [595, 260, 'rgba(100,142,126,.8)', .004, 32], [695, 240, 'rgba(58,95,82,.92)', .005, 33], [800, 250, '#1f3c33', .0058, 34]];
  LY.forEach(([b, a, col, fq, sd], i) => {
    const pts = ridgePts(b, a, fq, sd, 1.6); fillPts(g, pts, col);
    const mg = g.createLinearGradient(0, b - 50, 0, b + 50); mg.addColorStop(0, 'rgba(220,235,226,0)'); mg.addColorStop(.5, 'rgba(220,235,226,.3)'); mg.addColorStop(1, 'rgba(220,235,226,0)'); g.fillStyle = mg; g.fillRect(0, b - 50, W, 100);
    rimPts(r, pts, `rgba(236,240,205,${.35 + i * .17})`, 1.2 + i * .3, 8);
  });
  let gr = g.createLinearGradient(0, 880, 0, H); gr.addColorStop(0, 'rgba(195,218,204,.6)'); gr.addColorStop(1, 'rgba(20,40,34,.95)'); g.fillStyle = gr; g.fillRect(0, 880, W, 200);
  for (let i = 0; i < 160; i++) { g.fillStyle = `rgba(232,246,238,${.1 + R() * .3})`; g.fillRect(R() * W, 890 + R() * 190, 10 + R() * 60, 1); }
  g.fillStyle = '#0d1d18'; g.beginPath(); g.moveTo(1010, 930); g.quadraticCurveTo(1060, 946, 1120, 930); g.lineTo(1108, 940); g.lineTo(1022, 940); g.closePath(); g.fill(); g.fillRect(1062, 896, 2.5, 36);
  g.beginPath(); g.moveTo(1040, 928); g.lineTo(1062, 900); g.lineTo(1086, 928); g.fillStyle = 'rgba(13,29,24,.8)'; g.fill();
  const NL = ridgePts(700, 420, .0055, 35, 1.3, 0, 640).map(([x, y]) => [x, y + Math.pow(x / 640, 1.6) * 760]);
  const NR = ridgePts(990, 150, .006, 36, 1.2, 1380, W).map(([x, y]) => [x, y + Math.pow((W - x) / 540, 2) * 300 + Math.pow(Math.max(0, (x - W + 140) / 140), 2) * 260]);
  fillPts(n, NL, '#0a1813'); fillPts(n, NR, '#0a1813');
  rimPts(r, NL, 'rgba(236,244,210,.85)', 2, 12); rimPts(r, NR, 'rgba(236,244,210,.7)', 1.8, 10);
}
function cityBlue(g, n, r) {
  const R = rng(51);
  sky(g, [[0, '#03070d'], [.44, '#112a40'], [.535, '#467795'], [.56, '#0d1c2b'], [1, '#030810']]);
  glow(g, 1420, 220, 380, '170,205,240', .25); g.fillStyle = 'rgba(236,243,248,.92)'; g.beginPath(); g.arc(1420, 220, 34, 0, 7); g.fill();
  const tops = []; let x = 0;
  while (x < W) {
    if (x > 880 && x < 1130) { x = 1130; continue; }
    const cbd = Math.exp(-Math.pow((x - 1480) / 260, 2)), bw = 16 + R() * 36, bh = 30 + Math.pow(R(), 2) * 150 + cbd * (120 + R() * 200);
    g.fillStyle = '#07111c'; g.fillRect(x, 605 - bh, bw, bh + 10); tops.push([x, 605 - bh, x + bw]);
    for (let wy = 605 - bh + 6; wy < 600; wy += 9) for (let wx = x + 3; wx < x + bw - 3; wx += 7) if (R() < .25) { g.fillStyle = `rgba(190,220,255,${.25 + R() * .5})`; g.fillRect(wx, wy, 2, 3); }
    x += bw + 2;
  }
  // six-harmonies pagoda by the river
  g.fillStyle = '#07111c'; const px = 1005;
  for (let i = 0; i < 7; i++) {
    const y = 600 - i * 40, w = 128 - i * 13, hw = w / 2;
    g.fillRect(px - hw * .78, y - 34, hw * 1.56, 34);
    g.beginPath(); g.moveTo(px - hw - 14, y - 30); g.quadraticCurveTo(px - hw, y - 34, px - hw * .7, y - 42); g.lineTo(px + hw * .7, y - 42); g.quadraticCurveTo(px + hw, y - 34, px + hw + 14, y - 30); g.lineTo(px + hw, y - 36); g.lineTo(px - hw, y - 36); g.closePath(); g.fill();
    for (let k = -2; k <= 2; k++) { g.fillStyle = `rgba(255,190,110,${.5 + R() * .4})`; g.fillRect(px + k * hw * .3 - 2, y - 24, 4, 7); g.fillStyle = '#07111c'; }
    tops.push([px - hw - 14, y - 32, px + hw + 14]);
  }
  g.fillRect(px - 2, 600 - 7 * 40 - 40, 4, 44);
  g.fillStyle = '#061019'; g.fillRect(0, 605, W, 475);
  for (let i = 0; i < 300; i++) { const xx = R() * W, y = 612 + R() * 90; g.fillStyle = `rgba(150,195,240,${.05 + R() * .18})`; g.fillRect(xx, y, 2, 10 + R() * 40); }
  const front = u => 690 + u * 260 + Math.sin(u * 11) * 16;
  n.beginPath(); n.moveTo(0, front(0)); for (let u = 0; u <= 1.001; u += .005) n.lineTo(u * W, front(u)); n.lineTo(W, H); n.lineTo(0, H); n.closePath();
  let gr = n.createLinearGradient(0, 690, 0, H); gr.addColorStop(0, '#1d3c55'); gr.addColorStop(1, '#040b13'); n.fillStyle = gr; n.fill();
  for (let k = 0; k < 30; k++) { n.strokeStyle = `rgba(225,240,255,${.5 - k * .015})`; n.lineWidth = k < 3 ? 2.6 : 1; n.beginPath(); for (let u = 0; u <= 1.001; u += .004) { const y = front(u) + k * 8 + Math.sin(u * 48 + k) * 2 * (k + 1) * .35; u ? n.lineTo(u * W, y) : n.moveTo(0, y); } n.stroke(); }
  for (let i = 0; i < 1800; i++) { const u = R(), y = front(u) - Math.pow(R(), 2.2) * 150; n.fillStyle = `rgba(235,245,255,${.15 + R() * .6})`; n.beginPath(); n.arc(u * W, y, .6 + R() * 1.9, 0, 7); n.fill(); }
  r.save(); r.strokeStyle = 'rgba(200,225,255,.85)'; r.shadowColor = 'rgba(200,225,255,.9)'; r.shadowBlur = 8; r.lineWidth = 1.4;
  tops.forEach(([x0, y, x1]) => { r.beginPath(); r.moveTo(x0, y); r.lineTo(x1, y); r.stroke(); }); r.restore();
  const crest = []; for (let u = 0; u <= 1.001; u += .004) crest.push([u * W, front(u)]); rimPts(r, crest, 'rgba(235,248,255,.95)', 2.4, 14);
}
function cityAmber(g, n, r) {
  const R = rng(61);
  sky(g, [[0, '#060403'], [.5, '#24120a'], [.585, '#5c3415'], [.6, '#120904'], [1, '#040302']]);
  const eaves = []; let x = -30;
  while (x < W) {
    const bw = 140 + R() * 120, top = 505 + R() * 60;
    const path = new Path2D(); path.moveTo(x - 16, top + 30); path.quadraticCurveTo(x + 10, top + 30, x + bw * .18, top + 12); path.quadraticCurveTo(x + bw * .5, top - 4, x + bw * .82, top + 12); path.quadraticCurveTo(x + bw - 10, top + 30, x + bw + 16, top + 30);
    g.fillStyle = '#0a0604'; g.beginPath(); g.moveTo(x, 630); g.lineTo(x, top + 30); g.lineTo(x - 16, top + 30); g.quadraticCurveTo(x + 10, top + 30, x + bw * .18, top + 12); g.quadraticCurveTo(x + bw * .5, top - 4, x + bw * .82, top + 12); g.quadraticCurveTo(x + bw - 10, top + 30, x + bw + 16, top + 30); g.lineTo(x + bw, top + 30); g.lineTo(x + bw, 630); g.closePath(); g.fill();
    for (let i = 0; i < 4; i++) { g.fillStyle = `rgba(255,170,80,${.3 + R() * .45})`; g.fillRect(x + 16 + i * (bw - 32) / 4, top + 50, (bw - 60) / 4, 30); }
    eaves.push(path); x += bw + 10;
  }
  g.fillStyle = '#070403'; g.fillRect(0, 628, W, 452);
  const lan = [];
  [[230, 60], [320, 46], [410, 34]].forEach(([y0, sag], row) => { for (let i = 0; i <= 16; i++) { const u = i / 16, lx = u * W + (row % 2) * 60, ly = y0 + Math.sin(u * Math.PI) * sag + Math.sin(u * Math.PI * 4) * 10; lan.push([lx, ly, 1 - row * .22]); } });
  lan.forEach(([lx, ly, s]) => {
    glow(n, lx, ly, 60 * s, '255,150,50', .5); n.fillStyle = '#ffb35c'; n.beginPath(); n.ellipse(lx, ly, 12 * s, 15 * s, 0, 0, 7); n.fill();
    n.fillStyle = 'rgba(255,232,185,.9)'; n.beginPath(); n.ellipse(lx, ly, 5 * s, 7 * s, 0, 0, 7); n.fill();
    for (let y = 650; y < H; y += 6 + R() * 8) { const a = .26 * (1 - (y - 650) / 430) * s; n.fillStyle = `rgba(255,160,70,${a})`; const ww = 6 + R() * 24; n.fillRect(lx - ww / 2 + Math.sin(y * .08) * 6, y, ww, 1.4); }
  });
  // painted boat
  const bx = 960, by = 790; n.fillStyle = '#0b0705';
  n.beginPath(); n.moveTo(bx - 260, by); n.quadraticCurveTo(bx, by + 46, bx + 260, by); n.lineTo(bx + 230, by + 26); n.lineTo(bx - 230, by + 26); n.closePath(); n.fill();
  n.fillRect(bx - 170, by - 70, 340, 70);
  n.beginPath(); n.moveTo(bx - 200, by - 66); n.quadraticCurveTo(bx, by - 104, bx + 200, by - 66); n.closePath(); n.fill();
  for (let i = 0; i < 8; i++) { n.fillStyle = `rgba(255,178,90,${.55 + R() * .35})`; n.fillRect(bx - 150 + i * 38, by - 56, 26, 34); }
  for (let y = by + 30; y < H; y += 7) { n.fillStyle = `rgba(255,170,80,${.2 * (1 - (y - by) / 300)})`; n.fillRect(bx - 150 + Math.sin(y * .1) * 8, y, 300, 1.4); }
  r.save(); r.strokeStyle = 'rgba(255,196,120,.9)'; r.shadowColor = 'rgba(255,180,90,.9)'; r.shadowBlur = 10; r.lineWidth = 1.8; eaves.forEach(p => r.stroke(p)); r.restore();
  r.save(); r.strokeStyle = 'rgba(255,196,120,.8)'; r.lineWidth = 1.6; r.shadowColor = 'rgba(255,180,90,.9)'; r.shadowBlur = 10; r.beginPath(); r.moveTo(bx - 200, by - 66); r.quadraticCurveTo(bx, by - 104, bx + 200, by - 66); r.stroke(); r.restore();
}
const CITY = [
  { name: '兰州', river: '黄河之阔', en: 'LANZHOU · YELLOW RIVER', art: cityYellow },
  { name: '丽水', river: '瓯江之碧', en: 'LISHUI · OUJIANG RIVER', art: cityJade },
  { name: '杭州', river: '钱塘之潮', en: 'HANGZHOU · QIANTANG RIVER', art: cityBlue },
  { name: '南京', river: '秦淮之柔', en: 'NANJING · QINHUAI RIVER', art: cityAmber },
];
function buildCities() {
  CITY.forEach(C => {
    C.bg = mk(); C.near = mk(); C.rim = mk();
    C.art(C.bg.getContext('2d'), C.near.getContext('2d'), C.rim.getContext('2d'));
    C.bgD = mk(); C.nearD = mk();
    const a = C.bgD.getContext('2d'); a.filter = 'brightness(.26) saturate(.5)'; a.drawImage(C.bg, 0, 0);
    const b = C.nearD.getContext('2d'); b.filter = 'brightness(.3) saturate(.5)'; b.drawImage(C.near, 0, 0);
  });
}

// ------------------------------------------------------------------ shared overlays (pre-drawn)
let GRAIN, IMG = {};
function buildGrain() { GRAIN = document.createElement('canvas'); GRAIN.width = GRAIN.height = 512; const g = GRAIN.getContext('2d'), d = g.createImageData(512, 512), r = rng(99); for (let i = 0; i < d.data.length; i += 4) { const v = 128 + (r() - .5) * 200; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } g.putImageData(d, 0, 0); }
function grain(t, a) { const f = Math.floor(t * FPS), r = rng(f * 7919 + 13), ox = r() * 512 | 0, oy = r() * 512 | 0; X.save(); X.globalCompositeOperation = 'overlay'; X.globalAlpha = a; X.translate(-ox, -oy); X.fillStyle = X.createPattern(GRAIN, 'repeat'); X.fillRect(0, 0, W + 512, H + 512); X.restore(); }
function vignette(a, rgb = '0,0,0') { const g = X.createRadialGradient(960, 540, 420, 960, 540, 1150); g.addColorStop(0, `rgba(${rgb},0)`); g.addColorStop(1, `rgba(${rgb},${a})`); X.fillStyle = g; X.fillRect(0, 0, W, H); }
const DUST = (() => { const r = rng(5); return Array.from({ length: 140 }, () => ({ x: r() * W, y: r() * H, s: .5 + r() * 1.8, v: 6 + r() * 22, ph: r() * 6.28, a: .15 + r() * .5 })); })();
function dust(t, rgb, a) { X.save(); X.globalCompositeOperation = 'lighter'; DUST.forEach(d => { const y = ((d.y - d.v * t) % H + H) % H, x = d.x + Math.sin(t * .4 + d.ph) * 20; X.fillStyle = `rgba(${rgb},${d.a * a * (.6 + .4 * Math.sin(t * 2 + d.ph))})`; X.beginPath(); X.arc(x, y, d.s, 0, 7); X.fill(); }); X.restore(); }

// ------------------------------------------------------------------ S1 序「一滴水」 0–8
const S1 = { ex: 960, ey: 388, R: 205, cx: 960, cy: 790 };
const SPLASH = (() => { const r = rng(7); return Array.from({ length: 26 }, () => { const a = -Math.PI * (.12 + .76 * r()), v = 220 + r() * 420; return { vx: Math.cos(a) * v * 1.5, vy: Math.sin(a) * v, s: 1.2 + r() * 3.4, g: 120 + r() * 60 }; }); })();
function dial(cx, cy, R, a, prog, rot) {
  X.save(); X.strokeStyle = `rgba(201,160,99,${a})`; X.lineWidth = 1;
  X.setLineDash([3, 7]); [R, R * .846, R * .42].forEach((rr, i) => { X.beginPath(); X.arc(cx, cy, rr, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * clamp(prog * 1.2 - i * .1)); X.stroke(); });
  const lp = clamp(prog * 1.3); X.beginPath(); X.moveTo(cx - R * 1.55 * lp, cy); X.lineTo(cx + R * 1.55 * lp, cy); X.stroke();
  X.setLineDash([]); X.beginPath(); X.arc(cx, cy, R * 1.18, 0, Math.PI * 2 * prog); X.stroke();
  const n = Math.floor(180 * prog);
  for (let i = 0; i < n; i++) { const th = i / 180 * Math.PI * 2 + rot, l = i % 15 == 0 ? 16 : (i % 5 == 0 ? 9 : 4), r0 = R * 1.18; X.beginPath(); X.moveTo(cx + Math.cos(th) * r0, cy + Math.sin(th) * r0); X.lineTo(cx + Math.cos(th) * (r0 + l), cy + Math.sin(th) * (r0 + l)); X.stroke(); }
  X.restore();
}
let S1focus = [960, 470], S1w = {};
function S1u(t) {
  if (t >= c.cities[0]) return;
  const { ex, ey, R, cx, cy } = S1;
  // camera dive into the red at the end
  const dz = P(t, c.dive, c.vac1, E.expoIn), k = lmix(1, 60, dz), fp = P(t, c.dive, c.dive + 0.5, E.cubicInOut);
  X.save(); X.translate(960, 540); X.scale(k, k); X.translate(-mix(960, S1focus[0], fp), -mix(540, S1focus[1], fp));
  let g = X.createRadialGradient(960, 560, 0, 960, 560, 1150); g.addColorStop(0, '#23160f'); g.addColorStop(.45, '#0e0a08'); g.addColorStop(1, '#030202'); X.fillStyle = g; X.fillRect(-W, -H, 3 * W, 3 * H);
  const water = P(t, c.impact - 0.3, c.impact + 1.2);
  if (water > 0) { const r = rng(17); X.save(); for (let i = 0; i < 260; i++) { const y = 660 + Math.pow(r(), 1.7) * 420, x = r() * W, len = 30 + r() * 300 * (y - 620) / 420; X.strokeStyle = `rgba(201,160,99,${(.025 + r() * .05) * water})`; X.lineWidth = 1; X.beginPath(); X.moveTo(x + Math.sin(t * .5 + i) * 10, y); X.lineTo(x + len, y); X.stroke(); } X.restore(); }
  dust(t, '230,190,130', .5 * P(t, 0, 1.5));
  // glint
  const gl = P(t, c.glint, c.fall, E.cubicOut) * (1 - P(t, c.fall, c.fall + 0.3));
  glow(X, cx, 120, 60, '255,220,160', .7 * gl); glow(X, cx, 120, 8, '255,250,235', gl);
  // falling drop
  if (t >= c.fall && t < c.impact) {
    const u = P(t, c.fall, c.impact, E.quadIn), y = mix(120, cy, u);
    X.save(); const tr = X.createLinearGradient(0, y - 260 * u - 20, 0, y); tr.addColorStop(0, 'rgba(255,60,40,0)'); tr.addColorStop(1, 'rgba(255,80,60,.55)'); X.fillStyle = tr; X.fillRect(cx - 1.2, y - 260 * u - 20, 2.4, 260 * u + 20);
    X.translate(cx, y); X.scale(1, 1 + u * .6); X.fillStyle = COL.red; X.shadowColor = 'rgba(255,40,30,.9)'; X.shadowBlur = 24;
    X.beginPath(); X.moveTo(0, -18); X.bezierCurveTo(6, -6, 11, 2, 11, 8); X.arc(0, 8, 11, 0, Math.PI); X.bezierCurveTo(-11, 2, -6, -6, 0, -18); X.fill();
    X.fillStyle = 'rgba(255,220,210,.8)'; X.beginPath(); X.ellipse(-4, 6, 2.5, 4, -.4, 0, 7); X.fill(); X.restore();
  }
  // ripples
  if (t >= c.impact) {
    for (let j = 15; j >= 0; j--) {
      const born = c.impact + j * 0.07, tau = t - born; if (tau < 0) continue;
      const rr = 18 + (1 - Math.exp(-tau / 1.6)) * (300 + j * 120) + tau * 18, a = Math.exp(-tau / 3.2) * (1 - j / 17), hot = j < 3;
      X.save(); X.shadowColor = hot ? 'rgba(255,40,30,.9)' : 'rgba(201,160,99,.7)'; X.shadowBlur = hot ? 18 : 10;
      X.strokeStyle = hot ? `rgba(230,20,25,${.95 * a})` : `rgba(214,178,118,${.6 * a})`; X.lineWidth = hot ? 2.4 : 1.3;
      X.beginPath(); X.ellipse(cx, cy, rr, rr * .2, 0, 0, Math.PI * 2); X.stroke(); X.restore();
    }
    const ki = kick(t, c.impact, .35);
    X.save(); X.translate(cx, cy); X.scale(1, .32); g = X.createRadialGradient(0, 0, 0, 0, 0, 170 + 200 * ki); g.addColorStop(0, `rgba(255,120,90,${.6 + .4 * ki})`); g.addColorStop(.12, `rgba(225,10,20,${.45 + .3 * ki})`); g.addColorStop(1, 'rgba(215,0,15,0)'); X.fillStyle = g; X.beginPath(); X.arc(0, 0, 370, 0, 7); X.fill(); X.restore();
    const tau = t - c.impact;
    if (tau < 1.0) SPLASH.forEach(s => { const x = cx + s.vx * tau * .5, y = cy + s.vy * tau + s.g * 4 * tau * tau; if (y > cy + 4) return; X.fillStyle = `rgba(255,70,50,${1 - tau})`; X.beginPath(); X.arc(x, y, s.s * (1 - tau * .5), 0, 7); X.fill(); });
    // beam
    const bt = mix(cy, 90, P(t, c.impact, c.impact + 0.5, E.expoOut)), ba = 1 - .5 * P(t, c.impact + 1.5, c.impact + 3);
    g = X.createLinearGradient(0, cy, 0, bt); g.addColorStop(0, `rgba(255,90,70,${.95 * ba})`); g.addColorStop(.45, `rgba(214,178,118,${.4 * ba})`); g.addColorStop(1, 'rgba(201,160,99,0)'); X.fillStyle = g; X.fillRect(cx - 1, bt, 2, cy - bt);
  }
  // construction + emblem
  const dp = P(t, c.dial, c.dial + 1.2, E.cubicOut);
  if (dp > 0) dial(ex, ey, R, .32, dp, t * .05);
  const hp = P(t, c.emblem, c.emblem + 1.1, E.cubicInOut);
  if (hp > 0) {
    X.save(); emAt(ex, ey, R);
    const lvl = mix(927 + 940, 927 - 960, P(t, c.fill, c.full, E.cubicInOut));
    if (t >= c.fill) {
      X.save(); X.clip(emP, 'evenodd'); const amp = 34 * (1 - P(t, c.full - .3, c.full));
      X.beginPath(); X.moveTo(-10, 2000); for (let x = -10; x <= 1870; x += 15) X.lineTo(x, lvl + Math.sin(x / 160 + t * 5) * amp + Math.sin(x / 63 + t * 3 + 1) * amp * .35); X.lineTo(1870, 2000); X.closePath();
      g = X.createLinearGradient(0, lvl, 0, 1854); g.addColorStop(0, '#ff3a2c'); g.addColorStop(.25, COL.red); g.addColorStop(1, '#6e0007'); X.fillStyle = g; X.fill(); X.restore();
    }
    const fk = kick(t, c.full, .4);
    X.shadowColor = `rgba(226,192,138,${.95})`; X.shadowBlur = 12 + 40 * fk; X.strokeStyle = '#E8C78F'; X.lineWidth = 1.7 * 928 / R;
    X.setLineDash([hp * 9000, 1e6]); X.stroke(emP); X.restore();
    if (fk > 0.01) glow(X, ex, ey, R * 2.2, '255,60,40', .5 * fk);
  }
  X.restore();
  if (t >= c.dive) { X.fillStyle = `rgba(215,0,15,${P(t, c.vac1 - 0.2, c.vac1)})`; X.fillRect(0, 0, W, H); }
  // caption
  if (t < c.dive + 0.2) {
    g = X.createLinearGradient(0, 840, 0, H); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.7)'); X.fillStyle = g; X.fillRect(0, 840, W, 240);
    const f = '46px S5', ls = 19, a = EN(t, c.text1, .6, c.textOut, .3), b = EN(t, c.text2, .6, c.textOut + .05, .3);
    txt(S1w.p1, S1w.x1, 960 + 24 * (1 - a.p) - 30 * a.q, { f, ls, al: 'left', a: a.a, bl: a.bl, sh: ['rgba(0,0,0,.9)', 30] });
    txt(S1w.p2, S1w.x2, 960 + 24 * (1 - b.p) - 30 * b.q, { f, ls, al: 'left', a: b.a, bl: b.bl, sh: ['rgba(0,0,0,.9)', 30] });
  }
}

// ------------------------------------------------------------------ S2 丽耀山河 8–22
const riverY = (x, ph) => 872 + 34 * Math.sin((x + ph) * .0021 + .5) + 10 * Math.sin((x + ph) * .0057);
function riverLine(t, ph, a, drawTo = W, toLine = 0) {
  if (a <= 0) return;
  X.save(); X.globalCompositeOperation = 'lighter';
  for (let k = 0; k < 9; k++) {
    const main = k === 4; X.strokeStyle = `rgba(226,190,128,${(main ? .95 : .16) * a})`; X.lineWidth = main ? 2.2 : 1;
    X.shadowColor = 'rgba(226,192,138,.9)'; X.shadowBlur = main ? 14 : 0; X.beginPath();
    for (let x = 0; x <= drawTo; x += 6) {
      const u = x / W, y0 = riverY(x, ph) + (k - 4) * 7 * (1 - u * .4), y = mix(y0, 72, toLine);
      x ? X.lineTo(x, y) : X.moveTo(x, y);
    }
    X.stroke();
  }
  // travelling light pulses
  for (let j = 0; j < 4; j++) { const x = ((t * 520 + j * 520) % (W + 400)) - 200; if (x > drawTo) continue; glow(X, x, mix(riverY(x, ph), 72, toLine), 40, '255,225,170', .55 * a); }
  X.restore();
}
function cityLayer(C, img, imgD, o, k, sweep) {
  X.save(); X.translate(o, 0); X.translate(960, 540); X.scale(k, k); X.translate(-960, -540);
  X.drawImage(imgD, 0, 0);
  if (sweep > 0) { X.beginPath(); X.rect(-50, -50, sweep + 50, H + 100); X.clip(); X.drawImage(img, 0, 0); }
  X.restore();
}
function drawCity(i, o, t, panel) {
  const C = CITY[i], T = c.cities[i];
  const sweep = panel ? W + 300 : mix(-60, W + 260, P(t, T, T + 0.85, E.cubicInOut));
  const k = 1 + 0.04 * P(t, T - 0.4, T + 2.4, E.sineInOut) + (panel ? 0.03 * P(t, c.fan, DUR, E.sineInOut) : 0);
  cityLayer(C, C.bg, C.bgD, o, k, sweep);
  if (sweep > 0) { X.save(); X.globalCompositeOperation = 'lighter'; X.translate(o, 0); X.translate(960, 540); X.scale(k, k); X.translate(-960, -540); X.beginPath(); X.rect(-50, -50, sweep + 50, H + 100); X.clip(); X.drawImage(C.rim, 0, 0); X.restore(); }
  cityLayer(C, C.near, C.nearD, panel ? o : o * 1.2, k * 1.02, sweep);
  if (!panel && sweep > -60 && sweep < W + 200) {   // the line of light that "lights up" the land
    const sx = o + sweep; X.save(); X.globalCompositeOperation = 'lighter';
    const g = X.createLinearGradient(sx - 220, 0, sx + 40, 0); g.addColorStop(0, 'rgba(255,215,150,0)'); g.addColorStop(.85, 'rgba(255,225,170,.38)'); g.addColorStop(1, 'rgba(255,240,210,0)');
    X.fillStyle = g; X.fillRect(sx - 220, 0, 260, H); X.fillStyle = 'rgba(255,245,225,.85)'; X.fillRect(sx - 1, 0, 2, H); X.restore();
  }
}
function S2u(t) {
  if (t < c.cities[0] || t >= c.year) return;
  let pos = 0; for (let i = 1; i < 4; i++) pos += P(t, c.cities[i] - 0.36, c.cities[i], E.quintInOut);
  const fk = P(t, c.fan, c.fan + 0.8, E.quintInOut);
  X.fillStyle = '#0B0807'; X.fillRect(0, 0, W, H);
  const fade = 1 - P(t, c.out1, c.out1 + 0.5, E.cubicIn);
  X.save(); X.globalAlpha = fade;
  if (fk <= 0) {
    for (let i = 0; i < 4; i++) { const o = (i - pos) * W; if (Math.abs(o) < W * 1.3) drawCity(i, o, t, false); }
  } else {
    for (let i = 0; i < 4; i++) {
      const sx = (i - 3) * W, rx = mix(sx, i * 480, fk), rw = mix(W, 480, fk);
      if (rx + rw < 0) continue;
      X.save(); X.beginPath(); X.rect(rx, 0, rw, H); X.clip(); drawCity(i, rx + rw / 2 - 960, t, true); X.restore();
    }
    X.fillStyle = `rgba(201,160,99,${.75 * fk})`; [480, 960, 1440].forEach(x => X.fillRect(mix((x / 480 - 3) * W, x, fk) - .5, 0, 1, H));
  }
  // dim for the title
  X.fillStyle = `rgba(0,0,0,${.55 * P(t, c.title1[0] - 0.3, c.title1[0])})`; X.fillRect(0, 0, W, H);
  let g = X.createLinearGradient(0, 700, 0, H); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.6)'); X.fillStyle = g; X.fillRect(0, 700, W, 380);
  X.restore();
  // river line: continuous through the scroll, then becomes the 2026 timeline
  const ph = pos * W * (1 - fk), toLine = P(t, c.toLine, c.year, E.cubicInOut);
  riverLine(t, ph, P(t, c.cities[0], c.cities[0] + 0.3) * (1 - toLine * .4), W * P(t, c.cities[0], c.cities[0] + 0.7, E.cubicOut), toLine);
  // city typography (scroll)
  if (fk < 1) for (let i = 0; i < 4; i++) {
    const T = c.cities[i], ex = i < 3 ? c.cities[i + 1] - 0.36 : c.fan, o = (i - pos) * W * 1.6;
    if (t < T || Math.abs(o) > W) continue;
    const C = CITY[i];
    [...C.name].forEach((ch, j) => { const e = EN(t, T + j * 0.07, .5, ex, .3); txt(ch, 250 + o, 330 + j * 250, { f: '240px BR', a: e.a * fade, bl: e.bl, k: mix(1.3, 1, e.p), sh: ['rgba(0,0,0,.55)', 40, 6] }); });
    const er = EN(t, T + 0.18, .5, ex, .3);
    vtxt(C.river, 470 + o, 250 + 30 * (1 - er.p), 62, { f: '42px S5', a: er.a * .92, bl: er.bl, sh: ['rgba(0,0,0,.7)', 16] });
    const ee = EN(t, T + 0.25, .5, ex, .3);
    txt(`0${i + 1} / 04`, 1780 + o, 130, { f: '22px O3', ls: 6, al: 'right', a: ee.a * .7, bl: ee.bl, c: COL.paper });
    txt(C.en, 1780 + o, 166, { f: '18px O3', ls: 7, al: 'right', a: ee.a * .8, bl: ee.bl, c: COL.goldHi });
  }
  // panel typography (fan)
  if (fk > 0) for (let i = 0; i < 4; i++) {
    const e = EN(t, c.fan + 0.55 + i * 0.08, .5, c.title1[0] - 0.35, .3);
    vtxt(CITY[i].name, i * 480 + 120, 230, 150, { f: '140px BR', a: e.a, bl: e.bl, k: mix(1.2, 1, e.p), sh: ['rgba(0,0,0,.6)', 30] });
    vtxt(CITY[i].river, i * 480 + 300, 160, 46, { f: '30px S5', a: e.a * .9, bl: e.bl });
  }
  // 丽耀山河
  const s = 0.4, ox = 960 - 1594 * s, oy = 470 - 423 * s;
  for (let i = 0; i < 4; i++) {
    const T = c.title1[i], p = P(t, T, T + 0.45, E.expoOut), q = P(t, c.out1, c.out1 + 0.35, E.expoIn); if (t < T) continue;
    kvChar(i, mix(1.6, 1, p) * mix(1, 1.12, q), P(t, T, T + 0.06) * (1 - q), 18 * (1 - p) + 14 * q,
      ch => { const gr = X.createLinearGradient(0, ch.bbox[1], 0, ch.bbox[3]); gr.addColorStop(0, '#FFF6E2'); gr.addColorStop(.6, '#F1D39A'); gr.addColorStop(1, '#D7A55C'); return gr; },
      ox, oy, s, ['rgba(0,0,0,.65)', 40, 8]);
  }
  const lk = kick(t, c.title1[3], .5); if (lk > .01) { X.save(); X.globalCompositeOperation = 'lighter'; glow(X, 960, 470, 700, '255,190,110', .25 * lk); X.restore(); }
  const es = EN(t, c.sub1, .5, c.out1 + 0.05, .3);
  txt('四水汇流 · 合力成潮', 960, 720 + 24 * (1 - es.p), { f: '46px S9', ls: 22, a: es.a, bl: es.bl, c: COL.paper, sh: ['rgba(0,0,0,.8)', 24] });
  txt('SHINING  MOUNTAINS  AND  RIVERS', 960, 772 + 24 * (1 - es.p), { f: '17px O3', ls: 9, a: es.a * .75, bl: es.bl, c: COL.goldHi });
  if (t < c.cities[0] + 0.25) { X.fillStyle = `rgba(255,236,200,${.85 * (1 - P(t, c.cities[0], c.cities[0] + 0.25, E.cubicOut))})`; X.fillRect(0, 0, W, H); }
}

// ------------------------------------------------------------------ S3 2026 22–39
const TL = { x0: 140, x1: 1780, y: 72 }, xm = m => TL.x0 + (TL.x1 - TL.x0) * (m - .5) / 12;
function markerMonth(t) {
  const steps = [[c.cards[0], 3.97], [c.cards[1], 6.15], [c.cards[2], 6.8], [c.cards[2] + 0.9, 7.65], [c.cards[3], 7.94], [c.wall, 12.4]];
  let prev = 1.0, m = mix(0.5, 1.0, P(t, c.year, c.year + .6, E.expoOut));
  steps.forEach(([T, v]) => { m += (v - prev) * P(t, T - 0.15, T + 0.3, E.expoOut); prev = v; });
  return m;
}
function timeline(t, a) {
  if (a <= 0) return;
  const tp = P(t, c.year, c.year + 0.6, E.cubicOut), m = markerMonth(t);
  X.save(); X.globalAlpha = a;
  X.fillStyle = 'rgba(244,239,230,.16)'; X.fillRect(TL.x0, TL.y - .5, TL.x1 - TL.x0, 1);
  X.fillStyle = COL.gold; X.fillRect(TL.x0, TL.y - 1, Math.max(0, xm(m) - TL.x0), 2);
  for (let i = 1; i <= 12; i++) {
    const x = xm(i), on = i <= m + .02, ap = clamp(tp * 14 - i);
    if (ap <= 0) continue;
    X.globalAlpha = a * ap; X.fillStyle = on ? COL.gold : 'rgba(244,239,230,.3)'; X.fillRect(x - .7, TL.y - 7, 1.4, 14);
    txt(String(i).padStart(2, '0'), x, TL.y + 32, { f: '16px O3', ls: 2, a: a * ap * (Math.abs(i - m) < .6 ? 1 : .45), c: COL.paper });
  }
  X.globalAlpha = a; const mx = xm(m);
  X.fillStyle = COL.red; X.beginPath(); X.arc(mx, TL.y, 6, 0, 7); X.fill();
  X.strokeStyle = 'rgba(215,0,15,.55)'; X.lineWidth = 1; X.beginPath(); X.arc(mx, TL.y, 15, 0, 7); X.stroke();
  txt('2026', TL.x0, TL.y - 20, { f: '15px O6', ls: 5, al: 'left', a: a * tp, c: COL.gold });
  txt('2027', TL.x1, TL.y - 20, { f: '15px O3', ls: 4, al: 'right', a: a * tp * .5, c: COL.paper });
  X.restore();
}
const fmt = (v, d) => v.toFixed(d);
const cnt = (v, t, T, d = 0, dur = 0.9) => fmt(v * P(t, T, T + dur, E.expoOut), d);
// element helper for cards: e(T, i) staggered entry from the right, exit to the left
function cardE(t, T, i) {
  const st = T + 0.05 + i * 0.06, nx = T + 1.86;
  const p = P(t, st, st + 0.5, E.expoOut), q = P(t, nx, nx + 0.16, E.expoIn);
  return { a: P(t, st, st + .1) * (1 - q), bl: 10 * (1 - p) + 14 * q, dx: 90 * (1 - p) - 160 * q, p, q };
}
function photo(img, x, y, w, h, e, fx = .5, fy = .5, label) {
  if (e.a <= 0) return;
  X.save(); X.globalAlpha = e.a; blurTo(e.bl); X.translate(x + e.dx * 1.4, y);
  X.shadowColor = 'rgba(0,0,0,.6)'; X.shadowBlur = 60; X.shadowOffsetY = 30; X.fillStyle = '#000'; X.fillRect(0, 0, w, h); X.shadowColor = 'transparent';
  X.translate(w / 2, h / 2); const z = mix(1.12, 1.0, e.p); X.translate(-w / 2, -h / 2);
  cover(img, 0, 0, w, h, fx, fy, z);
  X.strokeStyle = COL.red; X.lineWidth = 2; const b = 34, m = -14;
  [[m, m, 1, 1], [w - m, m, -1, 1], [m, h - m, 1, -1], [w - m, h - m, -1, -1]].forEach(([px, py, sx, sy]) => { X.beginPath(); X.moveTo(px, py + sy * b); X.lineTo(px, py); X.lineTo(px + sx * b, py); X.stroke(); });
  X.restore();
  if (label) txt(label, x + e.dx * 1.4 + 16, y + h - 20, { f: '17px S5', ls: 3, al: 'left', a: e.a * .9, bl: e.bl, c: 'rgba(244,239,230,.9)', sh: ['rgba(0,0,0,.9)', 10] });
}
function cardA(t, T) {
  const e = i => cardE(t, T, i);
  let q = e(0); txt('03.30', 140 + q.dx, 270, { f: '110px O3', ls: 4, al: 'left', a: q.a, bl: q.bl, c: COL.gold });
  q = e(1); txt('「智绘国潮 · AI视界」', 128 + q.dx, 362, { f: '50px S9', ls: 4, al: 'left', a: q.a, bl: q.bl });
  q = e(2); txt('首届 AI 视频创作大赛', 140 + q.dx, 428, { f: '50px S9', ls: 4, al: 'left', a: q.a, bl: q.bl });
  q = e(3); X.save(); X.globalAlpha = q.a; const gr = X.createLinearGradient(140, 0, 700, 0); gr.addColorStop(0, COL.gold); gr.addColorStop(1, 'rgba(201,160,99,0)'); X.fillStyle = gr; X.fillRect(140 + q.dx, 470, 560 * q.p, 1); X.restore();
  q = e(3); const n = cnt(35, t, T + 0.15), nw = tw('35', '330px O6', -6);
  txt(n, 128 + q.dx, 800, { f: '330px O6', ls: -6, al: 'left', a: q.a, bl: q.bl, sh: ['rgba(215,0,15,.35)', 60, 10] });
  q = e(4); txt('支队伍', 128 + nw + 24 + q.dx, 800, { f: '58px S9', ls: 8, al: 'left', a: q.a, bl: q.bl, c: COL.gold });
  q = e(5); txt('200余人参赛 · 10部决赛作品 · 浏览量5.2万 · 投票近万', 142 + q.dx, 890, { f: '28px S5', ls: 2, al: 'left', a: q.a, bl: q.bl, c: COL.dim });
  // champion badge
  q = e(4); const bx = 1400 + q.dx, by = 540, rot = t * .15;
  X.save(); X.globalAlpha = q.a; blurTo(q.bl); X.translate(bx, by); X.scale(mix(.8, 1, q.p), mix(.8, 1, q.p));
  X.strokeStyle = 'rgba(201,160,99,.7)'; X.lineWidth = 1.5; X.beginPath(); X.arc(0, 0, 260, 0, 7); X.stroke();
  X.setLineDash([3, 8]); X.strokeStyle = 'rgba(201,160,99,.35)'; X.beginPath(); X.arc(0, 0, 236, 0, 7); X.stroke(); X.setLineDash([]);
  for (let i = 0; i < 120; i++) { const th = i / 120 * Math.PI * 2 + rot, l = i % 10 ? 6 : 14; X.beginPath(); X.moveTo(Math.cos(th) * 268, Math.sin(th) * 268); X.lineTo(Math.cos(th) * (268 + l), Math.sin(th) * (268 + l)); X.stroke(); }
  X.restore();
  q = e(5); txt('冠军作品', bx, by - 120, { f: '30px S9', ls: 10, a: q.a, bl: q.bl, c: COL.gold });
  q = e(6); txt('《千年丽尚 国潮传承》', bx, by - 50, { f: '40px S9', ls: 2, a: q.a, bl: q.bl });
  q = e(7); const v = cnt(2935, t, T + 0.4, 0, 1.0), vw = tw('2935', '120px O6');
  txt(v, bx - 26, by + 84, { f: '120px O6', a: q.a, bl: q.bl }); txt('票', bx + vw / 2 + 4, by + 84, { f: '40px S9', al: 'left', a: q.a, bl: q.bl, c: COL.gold });
  q = e(8); txt('杭州环北', bx, by + 150, { f: '28px S5', ls: 8, a: q.a, bl: q.bl, c: COL.dim });
}
function cardB(t, T) {
  const e = i => cardE(t, T, i);
  let q = e(0); const ex = 520 + q.dx, ey = 580, R = 250;
  X.save(); X.globalAlpha = q.a; blurTo(q.bl);
  X.save(); X.globalCompositeOperation = 'lighter'; for (let i = 0; i < 48; i++) { const th = i / 48 * Math.PI * 2 + t * .05; const g = X.createLinearGradient(ex, ey, ex + Math.cos(th) * 900, ey + Math.sin(th) * 900); g.addColorStop(0, 'rgba(255,60,40,0)'); g.addColorStop(.35, `rgba(255,80,50,${i % 2 ? .035 : .06})`); g.addColorStop(1, 'rgba(255,80,50,0)'); X.fillStyle = g; X.beginPath(); X.moveTo(ex, ey); X.arc(ex, ey, 900, th - .025, th + .025); X.fill(); } X.restore();
  dial(ex, ey, R, .3, 1, t * .08);
  X.save(); emAt(ex, ey, R * mix(.85, 1, q.p)); X.shadowColor = 'rgba(255,20,20,.55)'; X.shadowBlur = 70; const g = X.createLinearGradient(0, 0, 1859, 1854); g.addColorStop(0, '#ff3528'); g.addColorStop(.45, COL.red); g.addColorStop(1, '#7c0008'); X.fillStyle = g; X.fill(emP, 'evenodd');
  X.shadowColor = 'transparent'; X.clip(emP, 'evenodd'); const sp = P(t, T + .3, T + 1.2, E.cubicInOut), sx = mix(-600, 2400, sp);
  const sg = X.createLinearGradient(sx - 200, 0, sx + 200, 0); sg.addColorStop(0, 'rgba(255,240,220,0)'); sg.addColorStop(.5, 'rgba(255,240,220,.4)'); sg.addColorStop(1, 'rgba(255,240,220,0)'); X.fillStyle = sg; X.fillRect(0, 0, 1859, 1854); X.restore();
  X.restore();
  q = e(1); txt('文化为魂 · 科技为翼 · 平台为基', 520 + q.dx, 950, { f: '26px S5', ls: 8, a: q.a, bl: q.bl, c: COL.gold });
  q = e(1); txt('06.05', 1020 + q.dx, 255, { f: '110px O3', ls: 4, al: 'left', a: q.a, bl: q.bl, c: COL.gold });
  q = e(2); txt('乔迁盛典 · 品牌焕新', 1020 + q.dx, 345, { f: '60px S9', ls: 6, al: 'left', a: q.a, bl: q.bl });
  q = e(3); txt('杭州 · 华润杭曜置地中心', 1022 + q.dx, 398, { f: '28px S5', ls: 6, al: 'left', a: q.a, bl: q.bl, c: COL.dim });
  photo(IMG.move, 1020, 440, 780, 438, e(4), .5, .38, '实拍 · 2026.06.05');
  ['潮启', '潮力', '潮行', '潮星', '潮聚'].forEach((s, i) => {
    const q2 = cardE(t, T + 0.1, 3 + i * 0.5); if (q2.a <= 0) return;
    const x = 1020 + i * 157.5 + q2.dx;
    X.save(); X.globalAlpha = q2.a; blurTo(q2.bl); X.fillStyle = i === 0 ? COL.red : 'rgba(215,0,15,.12)'; X.fillRect(x, 912, 150, 56); X.strokeStyle = COL.red; X.lineWidth = 1.5; X.strokeRect(x, 912, 150, 56); X.restore();
    txt(s, x + 75, 950, { f: '28px S9', ls: 7, a: q2.a, bl: q2.bl });
  });
}
function cardC(t, T) {
  const e = i => cardE(t, T, i);
  let q = e(0); txt('06.25 — 07.20', 140 + q.dx, 255, { f: '80px O3', ls: 3, al: 'left', a: q.a, bl: q.bl, c: COL.gold });
  q = e(1); txt('产教融合 · 校企同行', 140 + q.dx, 350, { f: '60px S9', ls: 6, al: 'left', a: q.a, bl: q.bl });
  const rows = [['06.25', '浙江理工大学', '全域战略合作'], ['07.16', '亚欧商厦 × 兰州财经大学', ''], ['07.20', '实践基地授牌', '丽尚学堂公开课']];
  rows.forEach(([d, a, b], i) => {
    const q2 = cardE(t, T + 0.2 + i * 0.25, 0), y = 490 + i * 125;
    X.save(); X.globalAlpha = q2.a; X.fillStyle = COL.red; X.beginPath(); X.arc(150 + q2.dx, y - 14, 6, 0, 7); X.fill(); X.fillStyle = 'rgba(244,239,230,.14)'; X.fillRect(140 + q2.dx, y + 48, 760, 1); X.restore();
    txt(d, 180 + q2.dx, y, { f: '38px O6', ls: 2, al: 'left', a: q2.a, bl: q2.bl, c: COL.gold });
    txt(a, 320 + q2.dx, y, { f: '40px S9', ls: 3, al: 'left', a: q2.a, bl: q2.bl });
    if (b) txt(b, 322 + q2.dx, y + 40, { f: '24px S5', ls: 3, al: 'left', a: q2.a * .8, bl: q2.bl, c: COL.dim });
  });
  photo(IMG.zstu, 1060, 250, 740, 494, e(3), .5, .4, '实拍 · 浙江理工大学签约');
}
function cardD(t, T) {
  const e = i => cardE(t, T, i);
  photo(IMG.nj, 780, 190, 1040, 693, e(4), .5, .5, '实拍 · 颁奖盛典 · 南京老门东');
  let q = e(0); txt('07.29', 110 + q.dx, 260, { f: '100px O3', ls: 4, al: 'left', a: q.a, bl: q.bl, c: COL.gold });
  q = e(1); txt('南京环北', 112 + q.dx, 340, { f: '44px S9', ls: 4, al: 'left', a: q.a, bl: q.bl });
  q = e(2); txt('首届高校服装设计大赛', 112 + q.dx, 400, { f: '44px S9', ls: 4, al: 'left', a: q.a, bl: q.bl });
  q = e(3); txt(cnt(187, t, T + 0.2), 96 + q.dx, 720, { f: '300px O6', ls: -6, al: 'left', a: q.a, bl: q.bl, sh: ['rgba(215,0,15,.35)', 60, 10] });
  q = e(4); X.save(); X.globalAlpha = q.a; X.fillStyle = COL.red; X.fillRect(112 + q.dx, 762, 10, 42); X.restore();
  txt('名设计学子', 140 + q.dx, 798, { f: '42px S9', ls: 8, al: 'left', a: q.a, bl: q.bl });
  [['38', '组', 'AI＋国潮原创成衣', 0], ['21', '所', '高校 · 来自 7 省', 0], ['4.4', '万', '人次直播观看', 1]].forEach(([n, u, l, d], i) => {
    const q2 = e(5 + i), x = 112 + i * 205 + q2.dx, v = cnt(+n, t, T + 0.35 + i * .06, d);
    X.save(); X.globalAlpha = q2.a; X.fillStyle = 'rgba(244,239,230,.25)'; X.fillRect(x, 846, 190, 1); X.restore();
    txt(v, x, 920, { f: '60px O6', al: 'left', a: q2.a, bl: q2.bl });
    txt(u, x + tw(n, '60px O6') + 8, 920, { f: '26px S9', al: 'left', a: q2.a, bl: q2.bl, c: COL.gold });
    txt(l, x, 960, { f: '19px S5', ls: 1, al: 'left', a: q2.a * .8, bl: q2.bl, c: COL.dim });
  });
}
function cardE5(t, T) {
  const e = i => cardE(t, T, i);
  let q = e(0);
  X.save(); X.globalAlpha = q.a * .09; X.font = '1000px O6'; X.textAlign = 'center'; X.strokeStyle = COL.gold; X.lineWidth = 2; X.strokeText('32', 960 + q.dx * .5, 920); X.restore();
  for (let j = 0; j < 4; j++) { const tau = t - T - j * 0.12; if (tau < 0 || tau > 1.8) continue; X.save(); X.strokeStyle = `rgba(214,178,118,${.5 * (1 - tau / 1.8)})`; X.lineWidth = 1.4; X.beginPath(); X.arc(960, 560, 60 + tau * 520, 0, 7); X.stroke(); X.restore(); }
  q = e(0); txt('亚欧商厦', 960 + q.dx, 260, { f: '40px S5', ls: 16, a: q.a, bl: q.bl, c: COL.gold });
  q = e(1); txt('32 周年庆', 960 + q.dx, 340, { f: '64px S9', ls: 10, a: q.a, bl: q.bl });
  q = e(2); const v = cnt(818.5, t, T + 0.15, 1), w1 = tw('818.5', '300px O6', -4), w2 = tw('万', '110px S9');
  txt(v, 960 - (w1 + w2 + 10) / 2 + q.dx, 650, { f: '300px O6', ls: -4, al: 'left', a: q.a, bl: q.bl, sh: ['rgba(215,0,15,.35)', 60, 10] });
  txt('万', 960 + (w1 + w2 + 10) / 2 - w2 + q.dx, 650, { f: '110px S9', al: 'left', a: q.a, bl: q.bl, c: COL.gold });
  q = e(3); txt('线上曝光', 960 + q.dx, 730, { f: '38px S5', ls: 14, a: q.a, bl: q.bl, c: COL.dim });
  q = e(4); txt('新增粉丝逾万  ·  单场客流 5000+', 960 + q.dx, 850, { f: '34px S9', ls: 4, a: q.a, bl: q.bl });
}
const WALL = [['200', '余人', '参赛'], ['35', '支', '参赛队伍'], ['10', '部', '决赛作品'], ['5.2', '万', '作品浏览'], ['2935', '票', '冠军作品得票'], ['21', '所', '参赛高校'],
  ['187', '名', '设计学子'], ['38', '组', '原创成衣'], ['4.4', '万', '人次直播观看'], ['69', '万', '大赛曝光'], ['818.5', '万', '周年庆线上曝光'], ['5000', '+', '单场客流']];
function wall(t) {
  const T = c.wall, push = P(t, c.wallPush, c.people, E.expoIn), k = lmix(1, 3.2, push);
  X.save(); X.translate(960, 560); X.scale(k, k); X.translate(-960, -560);
  WALL.forEach(([n, u, l], i) => {
    const col = i % 4, row = Math.floor(i / 4), x = 124 + col * 424, y = 190 + row * 254, st = T + i * 0.083;
    const p = P(t, st, st + 0.35, E.expoOut), a = P(t, st, st + 0.06); if (a <= 0) return;
    X.save(); X.globalAlpha = a; blurTo(8 * (1 - p)); X.translate(x + 200, y + 115); X.scale(mix(1.25, 1, p), mix(1.25, 1, p)); X.translate(-x - 200, -y - 115);
    const fl = kick(t, st, .25); X.fillStyle = `rgba(215,0,15,${.08 + .5 * fl})`; X.fillRect(x, y, 400, 230);
    X.strokeStyle = 'rgba(201,160,99,.4)'; X.lineWidth = 1; X.strokeRect(x + .5, y + .5, 399, 229); X.restore();
    const d = n.includes('.') ? 1 : 0, v = cnt(+n, t, st, d, .6), nw = tw(n, '92px O6');
    txt(v, x + 32, y + 130, { f: '92px O6', al: 'left', a, bl: 8 * (1 - p) });
    txt(u, x + (u === '+' ? 36 : 40) + nw, y + 130, { f: u === '+' ? '80px O6' : '36px S9', al: 'left', a, bl: 8 * (1 - p), c: COL.gold });
    txt(l, x + 34, y + 186, { f: '26px S5', ls: 3, al: 'left', a: a * .85, bl: 8 * (1 - p), c: COL.dim });
  });
  X.restore();
  X.fillStyle = `rgba(255,236,210,${P(t, c.people - 0.12, c.people)})`; X.fillRect(0, 0, W, H);
}
function S3u(t) {
  if (t < c.year || t >= c.horns) return;
  if (t < c.people) {
    X.save(); X.fillStyle = '#0B0807'; X.fillRect(0, 0, W, H);
    glow(X, 420, 640, 900, '120,20,14', .3); dust(t, '230,190,130', .35); X.restore();
    timeline(t, 1 - P(t, c.wallPush, c.people));
    // 2026
    const T = c.year, q = P(t, c.cards[0] - 0.3, c.cards[0] - 0.05, E.expoIn);
    [...'2026'].forEach((ch, i) => { const e = EN(t, T + i * 0.06, .5); txt(ch, 960 + (i - 1.5) * 230, 640 + 60 * (1 - e.p) - 80 * q, { f: '380px O6', a: e.a * (1 - q), bl: e.bl + 18 * q, k: mix(1.3, 1, e.p) }); });
    const es = EN(t, c.yearSub, .5); txt('这一年，我们一起走过', 960, 790 - 80 * q, { f: '44px S5', ls: 18, a: es.a * (1 - q), bl: es.bl + 18 * q, c: COL.gold });
    const cards = [cardA, cardB, cardC, cardD, cardE5];
    c.cards.forEach((T0, i) => { if (t >= T0 && t < T0 + 2.05) cards[i](t, T0); });
    // light wipe on each card change
    c.cards.concat([c.wall]).forEach(T0 => { const u = P(t, T0 - 0.12, T0 + 0.22, E.cubicInOut); if (u <= 0 || u >= 1) return; const x = mix(-200, W + 200, u); X.save(); X.globalCompositeOperation = 'lighter'; const g = X.createLinearGradient(x - 160, 0, x + 20, 0); g.addColorStop(0, 'rgba(255,210,150,0)'); g.addColorStop(.9, 'rgba(255,220,170,.22)'); g.addColorStop(1, 'rgba(255,240,220,0)'); X.fillStyle = g; X.fillRect(x - 160, 0, 180, H); X.restore(); });
    if (t >= c.wall) wall(t);
    return;
  }
  // 每一个数字背后，都是你
  const z = mix(1.0, 1.08, P(t, c.people, c.horns, E.sineInOut));
  X.save(); X.translate(960, 540); X.scale(z, z); X.translate(-960, -540); X.filter = 'saturate(.85) contrast(1.06)'; cover(IMG.hq, 0, 0, W, H, .5, .35); X.restore();
  X.fillStyle = 'rgba(70,30,10,.22)'; X.fillRect(0, 0, W, H);
  let g = X.createLinearGradient(0, 520, 0, H); g.addColorStop(0, 'rgba(10,6,4,0)'); g.addColorStop(1, 'rgba(10,6,4,.92)'); X.fillStyle = g; X.fillRect(0, 520, W, 560);
  vignette(.6);
  const f = '64px S9', ls = 16, w1 = tw('每一个数字背后，', f, ls), w2 = tw('都是你', f, ls), x0 = 960 - (w1 + w2) / 2;
  const a = EN(t, c.people + 0.3, .6, c.burn, .4), b = EN(t, c.people2, .6, c.burn + 0.05, .4);
  txt('每一个数字背后，', x0, 950 + 24 * (1 - a.p), { f, ls, al: 'left', a: a.a, bl: a.bl, sh: ['rgba(0,0,0,.8)', 24] });
  txt('都是你', x0 + w1, 950 + 24 * (1 - b.p), { f, ls, al: 'left', a: b.a, bl: b.bl, k: mix(1.2, 1, b.p), c: COL.goldHi, sh: ['rgba(0,0,0,.8)', 24] });
  X.fillStyle = `rgba(255,236,210,${1 - P(t, c.people, c.people + 0.35, E.cubicOut)})`; X.fillRect(0, 0, W, H);
  const burn = P(t, c.burn, c.horns, E.expoIn);
  if (burn > 0) { X.save(); X.globalCompositeOperation = 'lighter'; X.fillStyle = `rgba(255,200,120,${burn})`; X.fillRect(0, 0, W, H); X.restore(); }
}

// ------------------------------------------------------------------ S4 羊载鸿猷 + countdown 39–48
const HB = 330;   // horn base (top centre); both horns start here and curl outward and down
const HORN = (() => {             // one ram horn as a family of curves along a logarithmic spiral (right side; mirrored for left)
  const K = 22, r0 = 360, S = [960 + r0, HB], b = 0.18, th0 = -Math.PI, th1 = Math.PI * 0.72, n = 260, curves = [], ridges = [];
  const rr = th => r0 * Math.exp(-b * (th - th0)), ww = th => 84 * Math.pow(rr(th) / r0, 1.15);
  for (let k = 0; k < K; k++) { const pts = []; for (let i = 0; i <= n; i++) { const th = mix(th0, th1, i / n), r = rr(th) + ww(th) * (k / (K - 1) - .5); pts.push([S[0] + r * Math.cos(th), S[1] + r * Math.sin(th)]); } curves.push(pts); }
  for (let i = 4; i < n; i += 9) { const th = mix(th0, th1, i / n), r = rr(th), w = ww(th); ridges.push({ u: i / n, a: [S[0] + (r - w / 2) * Math.cos(th), S[1] + (r - w / 2) * Math.sin(th)], b: [S[0] + (r + w / 2) * Math.cos(th), S[1] + (r + w / 2) * Math.sin(th)] }); }
  return { curves, ridges, n };
})();
function horns(t, prog, rot, scale, glowA) {
  [1, -1].forEach(side => {
    X.save(); X.translate(960, HB); X.scale(side * scale, scale); X.rotate(rot); X.translate(-960, -HB);
    X.globalCompositeOperation = 'lighter'; X.lineCap = 'round';
    HORN.curves.forEach((pts, k) => {
      const kp = clamp(prog * 1.25 - k * 0.012), m = Math.floor(kp * HORN.n); if (m < 2) return;
      const edge = k === 0 || k === HORN.curves.length - 1;
      X.strokeStyle = edge ? `rgba(255,222,160,${.9 * glowA})` : `rgba(214,172,108,${(.18 + .22 * Math.sin(k * .7) ** 2) * glowA})`; X.lineWidth = edge ? 2 : 1;
      X.beginPath(); for (let i = 0; i <= m; i++) i ? X.lineTo(pts[i][0], pts[i][1]) : X.moveTo(pts[i][0], pts[i][1]); X.stroke();
    });
    X.strokeStyle = `rgba(255,214,150,${.35 * glowA})`; X.lineWidth = 1.2;
    HORN.ridges.forEach(r => { if (r.u > prog) return; X.beginPath(); X.moveTo(r.a[0], r.a[1]); X.lineTo(r.b[0], r.b[1]); X.stroke(); });
    // particles flowing along the outer edge
    const pts = HORN.curves[HORN.curves.length - 1];
    for (let j = 0; j < 14; j++) { const u = ((t * .22 + j / 14) % 1) * prog, p = pts[Math.floor(u * HORN.n)]; glow(X, p[0], p[1], 18, '255,220,160', .7 * glowA); }
    X.restore();
  });
}
function S4u(t) {
  if (t < c.horns || t >= c.boom) return;
  let g = X.createRadialGradient(960, 520, 0, 960, 520, 1200); g.addColorStop(0, '#2a120c'); g.addColorStop(.5, '#0d0807'); g.addColorStop(1, '#030202'); X.fillStyle = g; X.fillRect(0, 0, W, H);
  dust(t, '255,210,150', .6);
  const prog = P(t, c.horns, c.horns + 2.2, E.cubicOut);
  let rot = 0; c.count.forEach((T, i) => rot += 0.09 * P(t, T, T + 0.35, E.expoOut));
  const col = P(t, c.vac2, c.boom, E.expoIn), sc = mix(1, 0.86, P(t, c.count[0], c.vac2, E.sineInOut)) * (1 - col) + 0.001;
  const beat = c.count.reduce((s, T) => s + kick(t, T, .3), 0);
  horns(t, prog, rot + col * 2.5, sc, 1 + .5 * beat);
  // 2027 + 羊载鸿猷
  const out = P(t, c.out2, c.count[0] + 0.05, E.expoIn);
  [...'2027'].forEach((ch, i) => { const e = EN(t, c.digits[i], .5); txt(ch, 960 + (i - 1.5) * 150, 610 + 50 * (1 - e.p), { f: '230px O3', a: e.a * (1 - out), bl: e.bl + 20 * out, k: mix(1.4, 1, e.p) * mix(1, 1.4, out), c: COL.goldHi, sh: ['rgba(255,170,80,.5)', 40] }); });
  const s = 0.21, ox = 960 - 1553 * s, oy = 820 - 1188 * s;
  for (let i = 4; i < 8; i++) {
    const T = c.title2[i - 4]; if (t < T) continue; const p = P(t, T, T + 0.45, E.expoOut);
    kvChar(i, mix(1.6, 1, p) * mix(1, 1.3, out), P(t, T, T + 0.06) * (1 - out), 18 * (1 - p) + 20 * out,
      ch => { const gr = X.createLinearGradient(0, ch.bbox[1], 0, ch.bbox[3]); gr.addColorStop(0, '#FFF6E2'); gr.addColorStop(.6, '#F1D39A'); gr.addColorStop(1, '#D7A55C'); return gr; }, ox, oy, s, ['rgba(0,0,0,.6)', 30, 6]);
  }
  const tk = kick(t, c.title2[3], .5); if (tk > .01) { X.save(); X.globalCompositeOperation = 'lighter'; glow(X, 960, 820, 600, '255,190,110', .3 * tk); X.restore(); }
  // countdown
  c.count.forEach((T, i) => {
    if (t < T || t >= T + 1.0) return;
    const p = P(t, T, T + 0.35, E.expoOut), q = P(t, T + 0.82, T + 1.0, E.expoIn), a = P(t, T, T + 0.05) * (1 - q);
    txt(String(5 - i), 960, 690, { f: '440px O3', a, bl: 22 * (1 - p) + 18 * q, k: mix(1.7, 1, p) * mix(1, .8, q), c: '#FFF1D8', sh: ['rgba(255,150,60,.65)', 60] });
    X.save(); X.globalAlpha = a; X.strokeStyle = 'rgba(255,214,150,.9)'; X.lineWidth = 3; X.shadowColor = 'rgba(255,190,110,.9)'; X.shadowBlur = 16;
    X.beginPath(); X.arc(960, 540, 300, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * P(t, T, T + 1.0)); X.stroke(); X.restore();
    const pk = kick(t, T, .35); X.save(); X.strokeStyle = `rgba(255,214,150,${.6 * pk})`; X.lineWidth = 2; X.beginPath(); X.arc(960, 540, 300 + 260 * (1 - pk), 0, 7); X.stroke(); X.restore();
  });
  X.fillStyle = `rgba(255,236,200,${1 - P(t, c.horns, c.horns + 0.45, E.cubicOut)})`; X.fillRect(0, 0, W, H);
  if (col > 0) { X.save(); X.globalCompositeOperation = 'lighter'; glow(X, 960, 540, 200 + 900 * col, '255,220,170', col); X.restore(); }
}

// ------------------------------------------------------------------ S5 盛典 48–60
const FW = (() => { const r = rng(2027); return c.fireworks.map(([T, x, y], j) => ({ T, x, y, s: 0.9 + r() * 0.5, parts: Array.from({ length: 130 }, () => ({ th: r() * Math.PI * 2, v: 0.5 + r() * 0.5, col: ['232,150,20', '240,105,15', '215,30,25', '226,170,40'][Math.floor(r() * 4)], w: 1.6 + r() * 2.2 })) })); })();
function fireworks(t) {
  FW.forEach(f => {
    const tau = t - f.T; if (tau < 0 || tau > 2.2) return;
    const R = 230 * f.s, ex = u => 1 - Math.exp(-u / 0.32);
    if (tau < 0.25) glow(X, f.x, f.y, 160, '255,190,90', .8 * (1 - tau / 0.25));
    glow(X, f.x, f.y + 20 * tau, 260 * f.s * (1 - Math.exp(-tau / .3)), '255,200,120', .22 * Math.max(0, 1 - tau / 1.6));
    f.parts.forEach(p => {
      const pos = u => [f.x + Math.cos(p.th) * p.v * R * ex(u), f.y + Math.sin(p.th) * p.v * R * ex(u) + 70 * u * u];
      const a = Math.max(0, 1 - tau / 2.0), [x1, y1] = pos(tau), [x0, y0] = pos(Math.max(0, tau - 0.12));
      X.strokeStyle = `rgba(${p.col},${a})`; X.lineWidth = p.w * (1 - tau / 2.6); X.lineCap = 'round'; X.beginPath(); X.moveTo(x0, y0); X.lineTo(x1, y1); X.stroke();
      if (tau < 1.2) { X.fillStyle = `rgba(255,236,180,${a})`; X.beginPath(); X.arc(x1, y1, p.w * .9, 0, 7); X.fill(); }
      if (tau > 0.5 && (Math.sin(p.th * 50 + tau * 30) > .6)) { X.fillStyle = `rgba(255,236,190,${a})`; X.fillRect(x1 - 1, y1 - 1, 2, 2); }
    });
  });
}
// the finale is the client KV itself (kv_layers.js, split by tools/kv_layers.py): plate + 8 title characters +
// subtitle / HAPPY NEW YEAR / wordmark, assembled on the beat; from c.hold the frame is exactly the KV.
const GLIT = (() => { const r = rng(48); return Array.from({ length: 90 }, () => ({ x: r() * W, y: r() * H, s: 1 + r() * 2.4, v: 12 + r() * 30, ph: r() * 6.28 })); })();
const STARS = (() => { const r = rng(4802); return Array.from({ length: 28 }, () => ({ x: 40 + r() * 1840, y: 40 + r() * 1000, s: 8 + r() * 16, f: 1.2 + r() * 2.2, ph: r() * 6.28 })); })();
const DUSTB = (() => { const r = rng(4803); return Array.from({ length: 8 }, () => Array.from({ length: 22 }, () => ({ th: r() * 6.28, v: 110 + r() * 220, s: 1.2 + r() * 2.4 }))); })();
const KI = { chars: [] }; let TLC = null, SHC = null, FXC = null;
function lay(img, L, o) {                                    // a KV layer at its own KV position, scaled about its centre
  const a = o.a ?? 1; if (!(a > 0.003)) return;
  const cx = L.cx ?? L.x + L.w / 2, cy = L.cy ?? L.y + L.h / 2, k = o.k ?? 1, kx = o.kx ?? 1;
  X.save(); X.globalAlpha = a; blurTo(o.bl || 0);
  if (o.sh) { X.shadowColor = o.sh[0]; X.shadowBlur = o.sh[1]; X.shadowOffsetY = o.sh[2]; }
  X.translate(cx + (o.dx || 0), cy + (o.dy || 0)); X.scale(k * kx, k); X.translate(-cx, -cy);
  X.drawImage(img, 0, 0, L.w, L.h, L.x, L.y, L.w, L.h); X.restore();
}
function wipe(img, L, w, o) {                                // soft left-to-right reveal of a layer
  if (w >= 1) return lay(img, L, o);
  const pad = 60, g = FXC.getContext('2d'), cw = L.w + 2 * pad, ch = L.h + 2 * pad;
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, FXC.width, FXC.height);
  g.drawImage(img, pad, pad); g.globalCompositeOperation = 'destination-in';
  const e = 140, xw = pad + mix(-e, L.w + e, w), gr = g.createLinearGradient(xw - e, 0, xw, 0);
  gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, cw, ch);
  lay(FXC, { x: L.x - pad, y: L.y - pad, w: cw, h: ch }, o);
}
function star(x, y, s, a) {
  if (a <= 0.01) return; glow(X, x, y, s * 1.3, '255,236,190', a * .45);
  X.fillStyle = `rgba(255,250,232,${a})`; X.beginPath(); X.moveTo(x, y - s);
  X.quadraticCurveTo(x, y, x + s, y); X.quadraticCurveTo(x, y, x, y + s); X.quadraticCurveTo(x, y, x - s, y); X.quadraticCurveTo(x, y, x, y - s); X.fill();
}
function beams(t, a) {                                       // slow diagonal light bands, like the KV's own light streaks
  if (a <= 0) return; const tb = t - c.boom;
  X.save(); X.globalCompositeOperation = 'screen';
  for (let i = 0; i < 3; i++) {
    const u = ((tb * 60 + i * 760) % 2280) - 380, wd = 140 + 90 * i;
    X.save(); X.translate(u, 0); X.rotate(-0.62);
    const gr = X.createLinearGradient(-wd, 0, wd, 0); gr.addColorStop(0, 'rgba(255,236,190,0)'); gr.addColorStop(.5, `rgba(255,236,190,${(.17 - .035 * i) * a})`); gr.addColorStop(1, 'rgba(255,236,190,0)');
    X.fillStyle = gr; X.fillRect(-wd, -900, 2 * wd, 3200); X.restore();
  }
  X.restore();
}
function sheen(t) {                                          // a light pass across the red title, masked by its alpha
  c.sheen.forEach(T => {
    const sp = P(t, T, T + 1.0, E.cubicInOut); if (sp <= 0 || sp >= 1) return;
    const g = SHC.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, 960, 720); g.drawImage(TLC, 0, 0);
    g.globalCompositeOperation = 'source-in'; const sx = mix(-200, 1150, sp), gr = g.createLinearGradient(sx - 120, 220, sx + 120, 640);
    gr.addColorStop(0, 'rgba(255,240,205,0)'); gr.addColorStop(.5, 'rgba(255,236,196,.8)'); gr.addColorStop(1, 'rgba(255,240,205,0)'); g.fillStyle = gr; g.fillRect(0, 0, 960, 720);
    X.save(); X.globalCompositeOperation = 'lighter'; X.globalAlpha = .42 * Math.sin(Math.PI * sp); X.drawImage(SHC, 0, 0); X.restore();
  });
}
function S5u(t) {
  if (t < c.boom) return;
  if (t >= c.hold) { X.drawImage(KI.full, 0, 0, W, H); return; }
  const tb = t - c.boom, rest = Math.pow(1 - P(t, c.boom, c.hold), 2.2);
  const fade = 1 - P(t, c.hold - 0.6, c.hold, E.sineInOut), TT = [...c.kv1, ...c.kv2];
  let shk = 0; TT.forEach((T, i) => shk += kick(t, T, .09) * (i >= 4 ? 1.6 : 1));
  const sr = rng(Math.floor(t * FPS) * 31 + 5), sx = (sr() - .5) * 8 * shk, sy = (sr() - .5) * 8 * shk;
  // plate plane: slow settle 1.17 -> 1.0 (punch at the boom), fireworks, subtitle, HAPPY NEW YEAR, wordmark
  const Z = 1 + 0.10 * rest + 0.07 * (1 - P(t, c.boom, c.boom + 0.9, E.expoOut));
  X.save(); X.translate(960 + sx, 540 + sy); X.scale(Z, Z); X.translate(-960, -540);
  X.drawImage(KI.plate, 0, 0, W, H);
  beams(t, fade * P(t, c.boom, c.boom + 1.5));
  X.save(); X.globalAlpha = fade; fireworks(t); X.restore();
  X.save(); X.globalCompositeOperation = 'lighter'; TT.forEach((T, i) => { const L = KVL.chars[i]; glow(X, L.cx, L.cy, 240, '255,214,150', .22 * kick(t, T + 0.05, .28)); }); X.restore();
  const eg = EN(t, c.gala, .7), ee = EN(t, c.galaEn, .7), el = EN(t, c.logo, .7);
  if (eg.on) wipe(KI.sub, KVL.sub, P(t, c.gala, c.gala + 0.8, E.cubicOut), { a: eg.a, bl: eg.bl * .5, dy: 14 * (1 - eg.p) });
  lay(KI.en, KVL.en, { a: ee.a, bl: ee.bl * .5, kx: mix(1.3, 1, ee.p) });
  lay(KI.logo, KVL.logo, { a: el.a, bl: el.bl * .6, k: mix(.84, 1, el.p), dy: 14 * (1 - el.p) });
  const fk = kick(t, c.logo + 0.25, .45); if (fk > .01) { X.save(); X.globalCompositeOperation = 'lighter'; star(KVL.logo.x + 123, KVL.logo.y + 33, 30 * fk, .9 * fk); X.restore(); }
  X.restore();
  // title plane (a touch more parallax): 丽耀山河 slams on the boom, 羊载鸿猷 on the next bar
  const Zt = 1 + 0.16 * rest + 0.10 * (1 - P(t, c.boom, c.boom + 0.9, E.expoOut));
  X.save(); X.translate(470 + sx * 1.5, 450 + sy * 1.5); X.scale(Zt, Zt); X.translate(-470, -450);
  KVL.chars.forEach((L, i) => {
    const T = TT[i]; if (t < T) return;
    const p = P(t, T, T + 0.45, E.expoOut), p2 = P(t, T, T + 1.4, E.cubicOut);
    lay(KI.chars[i], L, { a: P(t, T, T + 0.06), bl: 18 * (1 - p), k: mix(1.7, 1, p), dy: -24 * (1 - p), sh: [`rgba(120,36,10,${(.4 * (1 - p2)).toFixed(3)})`, 26 * (1 - p2) + 2, 16 * (1 - p2)] });
  });
  sheen(t);
  X.save(); X.globalCompositeOperation = 'lighter';
  KVL.chars.forEach((L, i) => {
    const tau = t - TT[i] - 0.05; if (tau < 0 || tau > 0.9) return; const a = Math.pow(1 - tau / .9, 1.5);
    DUSTB[i].forEach(d => { const rr = d.v * (1 - Math.exp(-tau / .18)); X.fillStyle = `rgba(255,236,190,${a})`; X.beginPath(); X.arc(L.cx + Math.cos(d.th) * (rr + L.w * .35), L.cy + Math.sin(d.th) * (rr + L.h * .35) + 30 * tau * tau, d.s * (1 - tau * .6), 0, 7); X.fill(); });
  });
  X.restore();
  const rk = t - c.kv2[0]; if (rk >= 0 && rk < 1) { X.save(); X.strokeStyle = `rgba(255,246,220,${.8 * (1 - rk)})`; X.lineWidth = 3 * (1 - rk) + .5; X.beginPath(); X.arc(470, 450, 120 + 900 * E.expoOut(rk), 0, 7); X.stroke(); X.restore(); }
  X.restore();
  // screen space: rising gold dust + twinkling four-point glints
  const ga = fade * P(t, c.boom + 0.2, c.boom + 1.2);
  X.save(); X.globalCompositeOperation = 'lighter';
  GLIT.forEach(d => { const y = ((d.y - d.v * tb) % H + H) % H, tw_ = .5 + .5 * Math.sin(t * 3 + d.ph); X.fillStyle = `rgba(255,228,165,${.55 * tw_ * ga})`; X.beginPath(); X.arc(d.x + Math.sin(t * .5 + d.ph) * 14, y, d.s * tw_, 0, 7); X.fill(); });
  STARS.forEach(s => star(s.x, s.y, s.s, ga * Math.pow(Math.max(0, Math.sin(t * s.f + s.ph)), 3)));
  X.restore();
  // flash from the countdown, then the hand-off to the untouched KV
  const fl = 1 - P(t, c.boom, c.boom + 0.5, E.expoOut); if (fl > 0) { X.fillStyle = `rgba(255,252,244,${fl})`; X.fillRect(0, 0, W, H); }
  const hk = P(t, c.hold - 0.6, c.hold, E.sineInOut); if (hk > 0) { X.save(); X.globalAlpha = hk; X.drawImage(KI.full, 0, 0, W, H); X.restore(); }
}

// ------------------------------------------------------------------ seek + readiness
window.__seek = async (t) => {
  t = clamp(t, 0, DUR - 1e-4);
  X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = 1; X.globalCompositeOperation = 'source-over'; X.filter = 'none';
  X.fillStyle = '#000'; X.fillRect(0, 0, W, H);
  S1u(t); S2u(t); S3u(t); S4u(t); S5u(t);
  if (t < c.boom) { vignette(.55); grain(t, .2); }
  else if (t < c.hold) { const f = 1 - P(t, c.hold - 0.6, c.hold, E.sineInOut); if (f > 0) { vignette(.22 * f, '150,95,35'); grain(t, .09 * f); } }
};
window.__ready = (async () => {
  await new Promise(r => document.readyState === 'complete' ? r() : addEventListener('load', r));
  await Promise.all(['40px S9', '40px S5', '40px BR', '40px O3', '40px O6'].map(f => document.fonts.load(f, '丽耀山河2027')));
  await document.fonts.ready;
  const load = s => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.src = s; });
  [IMG.hq, IMG.move, IMG.nj, IMG.zstu] = await Promise.all(['img/hq_group.jpg', 'img/move_launch.jpg', 'img/nj_runway.jpg', 'img/zstu_sign.jpg'].map(load));
  KI.plate = await load(KVL.plate); KI.full = await load(KVL.full);
  KI.chars = await Promise.all(KVL.chars.map(L => load(L.src)));
  [KI.sub, KI.en, KI.logo] = await Promise.all([KVL.sub, KVL.en, KVL.logo].map(L => load(L.src)));
  TLC = document.createElement('canvas'); TLC.width = 960; TLC.height = 720; KVL.chars.forEach((L, i) => TLC.getContext('2d').drawImage(KI.chars[i], L.x, L.y));
  SHC = document.createElement('canvas'); SHC.width = 960; SHC.height = 720; FXC = document.createElement('canvas'); FXC.width = 900; FXC.height = 300;
  buildGrain(); buildCities();
  // caption layout + a dive focus point that lies inside the red mark
  const f = '46px S5', ls = 19, w1 = tw('每一条江河，', f, ls), w2 = tw('都始于一滴水', f, ls);
  S1w = { p1: '每一条江河，', p2: '都始于一滴水', x1: 960 - (w1 + w2) / 2, x2: 960 - (w1 + w2) / 2 + w1 };
  const tmp = mk().getContext('2d'); const { ex, ey, R } = S1;
  tmp.translate(ex, ey); tmp.scale(R / 928, R / 928); tmp.translate(-929.5, -927);
  for (let r = 0; r < 200; r += 2) { let hit = false; for (let a = 0; a < 6.28 && !hit; a += .3) { const x = ex - 60 + Math.cos(a) * r, y = ey + 110 + Math.sin(a) * r; if (tmp.isPointInPath(emP, x, y, 'evenodd')) { S1focus = [x, y]; hit = true; } } if (hit) break; }
  const q = new URLSearchParams(location.search);
  await window.__seek(q.has('t') ? +q.get('t') : 0);
  return true;
})();
})();
