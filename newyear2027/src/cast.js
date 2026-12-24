// 角色：小丽（官方 IP）、小铜马（铜奔马致敬）、小羊、大鹅气球
import { THREE, clamp, lerp, rng, smooth } from './core.js';
import { sculpt, sd, smin, smax, felt, satin, gold, Build, mesh, grp, tubeAlong, C, mergeGeometries } from './sculpt.js';
const aim = (o, x, y, z) => { o.rotation.order = 'XYZ'; o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(x, y, z).normalize()); return o; };
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const S3 = (r, a = 32, b = 24, ...x) => new THREE.SphereGeometry(r, a, b, ...x);
const loadImg = (u) => new Promise((r, j) => { const i = new Image(); i.onload = () => r(i); i.onerror = j; i.src = u; });
const ctex = (cv) => { const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };

// ============ 小丽：官方原图分层（不重建五官） ============
export async function makeXiaoli() {
  const U = 2.75 / 965, PX = 514, FEET = 1062, tl = new THREE.TextureLoader(); // 原图像素 → 单位；脚底为原点
  const load = async (n) => { const t = await tl.loadAsync(`/assets/${n}.png`); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; };
  const hdat = async (n) => { const im = await loadImg(`/assets/xl_h_${n}.png`), c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data; return (u, v) => { const x = clamp(u) * (c.width - 1), y = clamp(v) * (c.height - 1), i = Math.floor(x), j = Math.floor(y), f = x - i, k = y - j, q = (a, b) => d[(Math.min(b, c.height - 1) * c.width + Math.min(a, c.width - 1)) * 4] / 255; return lerp(lerp(q(i, j), q(i + 1, j), f), lerp(q(i, j + 1), q(i + 1, j + 1), f), k); }; };
  const mats = [], tint = { value: new THREE.Color(1, 1, 1) };
  const layer = async (name, hname, depth, px, py, order) => { // px,py：轴心（原图像素）
    const g = new THREE.PlaneGeometry(1102 * U, 1164 * U, 74, 78), p = g.attributes.position, uv = g.attributes.uv, h = hname ? await hdat(hname) : null;
    for (let i = 0; i < p.count; i++) { p.setXYZ(i, p.getX(i) + (551 - px) * U, p.getY(i) + (py - 582) * U, h ? h(uv.getX(i), 1 - uv.getY(i)) * depth : 0); } g.computeVertexNormals();
    const map = await load(name), m = new THREE.MeshBasicMaterial({ map, transparent: true, alphaTest: 0.02 }); m.onBeforeCompile = (s) => { s.uniforms.uT = tint; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uT;').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb*=uT;'); };
    const o = mesh(g, m, true, false); o.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map, alphaTest: 0.5 }); o.renderOrder = 10 + order; mats.push(m); return o; };
  const root = grp(), bodyG = grp(), headG = grp(); root.add(bodyG); bodyG.add(headG);
  const bd = await layer('xl_body', 'body', 0.35, PX, FEET, 1); bodyG.add(bd);
  headG.position.set(0, (FEET - 556) * U, 0.02); const hd = await layer('xl_head', 'head', 0.55, PX, 556, 3); headG.add(hd);
  const bl = await layer('xl_blink', 'head', 0.55, PX, 556, 4); bl.position.z = 0.004; bl.castShadow = false; headG.add(bl);
  const wL = await layer('xl_wingL', null, 0, 318, 385, 2), wR = await layer('xl_wingR', null, 0, 710, 385, 2); wL.position.set((318 - PX) * U, (556 - 385) * U, 0.03); wR.position.set((710 - PX) * U, (556 - 385) * U, 0.03); headG.add(wL, wR);
  const pose = ({ sway = 0, tilt = 0, flap = 0, squash = 0, blink = 0, turn = 0, bob = 0 }) => { bodyG.rotation.z = sway; bodyG.scale.set(1 + squash * 0.06, 1 - squash * 0.08, 1); headG.rotation.z = tilt; headG.position.y = (FEET - 556) * U + bob; root.rotation.y = turn; wL.rotation.z = -flap; wR.rotation.z = flap; bl.visible = blink > 0.5; };
  pose({}); return { root, pose, tint: tint.value };
}

// ============ 小铜马：整匹马是一个随姿态变化的连续曲面 ============
export function makeHorse(step = 0.05) {
  const T = Math.PI * 2, PAT = C(0x2f6a60), DEEP = C(0x173f3b), HI = C(0x6fae9c), GO = C(0xd9a244), RED = C(0x8c0e17);
  const skinM = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.4, metalness: 0.28, envMapIntensity: 0.95 }), GOLD = gold(0xe3ae52, 0.34), ink = satin(0x0e0e10, 0.14, { envMapIntensity: 1.8 }), wh = new THREE.MeshBasicMaterial({ color: 0xffffff }), redS = satin(0x840d16, 0.5, { side: THREE.DoubleSide });
  const root = grp(), pel = grp(), hide = mesh(new THREE.BufferGeometry(), skinM), fur = mesh(new THREE.BufferGeometry(), satin(0xffffff, 0.5, { vertexColors: true, envMapIntensity: 0.5 })), neck = grp(), headG = grp(); root.add(pel); pel.add(hide, fur, neck); neck.add(headG);
  const H0 = 1.24, off = [0.0, 0.12, 0.5, 0.62];
  // 正向运动学：返回各关节点
  const solve = (q) => {
    const w = q.ph * T, r = q.run, k = q.skid; const L = [];
    for (let i = 0; i < 4; i++) { const f = i < 2, a = w + off[i] * T, z = (i % 2 ? -1 : 1) * (f ? 0.2 : 0.23); let hip = (Math.sin(a) * (f ? 0.9 : 0.9) + (f ? 0.3 : -0.12)) * r, kn = (f ? -Math.max(0, Math.cos(a + 0.4)) * 1.3 : 0.25 + Math.max(0, Math.cos(a + 0.35)) * 1.15) * r + (f ? 0 : 0.22 * (1 - r)); if (!f) hip -= 0.12 * (1 - r); hip = lerp(hip, f ? 0.82 : 0.5, k); kn = lerp(kn, f ? 0.02 : 0.35, k);
      const A = [f ? 0.6 : -0.68, f ? -0.12 : -0.02, z], l1 = f ? 0.5 : 0.58, l2 = f ? 0.44 : 0.46; const B = [A[0] + Math.sin(hip) * l1, A[1] - Math.cos(hip) * l1, z * 0.96], an = hip - kn * (f ? -1 : 1); const an2 = f ? hip + kn : hip - kn; const D = [B[0] + Math.sin(an2) * l2, B[1] - Math.cos(an2) * l2, z * 0.94]; const hf = [D[0] + Math.sin(an2 + 0.25) * 0.13, D[1] - Math.cos(an2 + 0.25) * 0.13, D[2]]; L.push({ A, B, D, hf, f }); }
    const na = 1.02 + q.nod + r * 0.1 * Math.sin(w - 1.0) - k * -0.25, N0 = [0.74, 0.2, 0], N1 = [N0[0] + Math.cos(na) * 0.5, N0[1] + Math.sin(na) * 0.5, 0], N2 = [N1[0] + Math.cos(na + 0.12) * 0.48, N1[1] + Math.sin(na + 0.12) * 0.48, 0];
    const ha = na - 1.55 + q.head, ch = Math.cos(ha), sh = Math.sin(ha), hp = (x, y, z = 0) => [N2[0] + x * ch - y * sh, N2[1] + x * sh + y * ch, z];
    const tail = []; const tb = lerp(1.0, 0.1, r); let x = -1.12, y = 0.32; for (let i = 0; i < 8; i++) { tail.push([x, y, 0.07 * Math.sin(w * 0.5 - i * 0.6) * i / 7]); const dir = lerp(-0.5, tb, clamp(i / 2.5)) + r * 0.45 * Math.sin(w - i * 0.8) * (i / 7) - i * 0.09 * r; x -= Math.cos(dir) * 0.19; y -= Math.sin(dir) * 0.19; }
    const mane = []; for (let i = 0; i < 7; i++) { const u = i / 6, b = u < 0.5 ? [lerp(N0[0], N1[0], u * 2), lerp(N0[1], N1[1], u * 2)] : [lerp(N1[0], N2[0], u * 2 - 1), lerp(N1[1], N2[1], u * 2 - 1)]; const nx = -Math.sin(na), ny = Math.cos(na); const s = [b[0] + nx * 0.2 * (1.25 - u * 0.4), b[1] + ny * 0.2 * (1.25 - u * 0.4), 0]; const fl = 0.1 + r * 0.16 + 0.1 * r * Math.sin(w - i * 0.8), dn = 0.12 * (1 - r) - 0.06 * r * Math.sin(w - i * 0.8 + 1); mane.push([s, [s[0] + nx * 0.1 - fl, s[1] + ny * 0.08 - dn, 0.03 * Math.sin(w - i)]]); }
    return { L, N0, N1, N2, hp, tail, mane, ha, na };
  };
  const cn = (px, py, pz, a, b, r1, r2, fz = 1) => { const bx = b[0] - a[0], by = b[1] - a[1], bz = (b[2] - a[2]) * fz, x = px - a[0], y = py - a[1], z = (pz - a[2]) * fz; const l = bx * bx + by * by + bz * bz; let h = l < 1e-9 ? 0 : (x * bx + y * by + z * bz) / l; h = h < 0 ? 0 : h > 1 ? 1 : h; const dx = x - bx * h, dy = y - by * h, dz = z - bz * h; return Math.sqrt(dx * dx + dy * dy + dz * dz) - (r1 + (r2 - r1) * h); };
  const el = (px, py, pz, cx, cy, cz, a, b, c) => { const x = px - cx, y = py - cy, z = pz - cz, k0 = Math.sqrt((x * x) / (a * a) + (y * y) / (b * b) + (z * z) / (c * c)), k1 = Math.sqrt((x * x) / (a * a * a * a) + (y * y) / (b * b * b * b) + (z * z) / (c * c * c * c)); return k1 < 1e-9 ? -Math.min(a, b, c) : (k0 * (k0 - 1)) / k1; };
  const geoFor = (q) => {
    const J = solve(q), { L, N0, N1, N2, hp, tail, mane } = J; const m0 = hp(0.06, 0.02), m1 = hp(0.56, -0.05), jaw = hp(0.2, -0.1), nz = hp(0.6, -0.01), eT = [-1, 1].map((s) => [hp(-0.05, 0.14, s * 0.12), hp(-0.1, 0.42, s * 0.15)]), fl = [hp(0.02, 0.2), hp(0.24, 0.3)];
    const flesh = (x, y, z) => { let d = el(x, y, z, 0.5, 0.05, 0, 0.56, 0.5, 0.43); d = smin(d, el(x, y, z, -0.62, 0.1, 0, 0.54, 0.5, 0.45), 0.4); d = smin(d, el(x, y, z, -0.05, 0.03, 0, 0.6, 0.41, 0.39), 0.25);
      if (x > 0.3 && y > -0.35) { d = smin(d, cn(x, y, z, N0, N1, 0.36, 0.25), 0.22); d = smin(d, cn(x, y, z, N1, N2, 0.25, 0.21), 0.1); d = smin(d, cn(x, y, z, m0, m1, 0.24, 0.15), 0.1); d = smin(d, el(x, y, z, jaw[0], jaw[1], 0, 0.2, 0.19, 0.2), 0.1); d = smin(d, el(x, y, z, nz[0], nz[1], 0, 0.17, 0.145, 0.165), 0.08); for (const e of eT) d = smin(d, cn(x, y, z, e[0], e[1], 0.09, 0.042), 0.05); }
      if (y < 0.35) for (const l of L) { d = smin(d, cn(x, y, z, l.A, l.B, l.f ? 0.215 : 0.27, 0.118), l.f ? 0.16 : 0.2); d = smin(d, cn(x, y, z, l.B, l.D, 0.112, 0.082), 0.05); d = smin(d, el(x, y, z, l.D[0], l.D[1], l.D[2], 0.105, 0.1, 0.1), 0.05); } return d; };
    const lock = (x, y, z, P, r0, fz) => { let d = 9; const n = P.length - 1; for (let i = 0; i < n; i++) { const R = (t) => r0 * (0.35 + 1.1 * Math.sin(Math.pow(t, 0.62) * 3.05)) * (1 - 0.35 * t); d = smin(d, cn(x, y, z, P[i], P[i + 1], Math.max(R(i / n), 0.012), Math.max(R((i + 1) / n), 0.012), fz), 0.05); } return d; };
    const bz = (A, B, D, n = 7) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, s = 1 - t; return [0, 1, 2].map((k) => s * s * A[k] + 2 * s * t * B[k] + t * t * D[k]); });
    // 尾：三股火焰形
    const tq = [[0, 0.17], [0.16, 0.13], [-0.17, 0.12]].map(([o, r], j) => { const P = tail.slice(0, j ? 7 : 8).map((q, i) => [q[0], q[1] + o * Math.sin((i / 7) * 2.2) + (i / 7) ** 2 * o * 0.9, q[2] + (j === 1 ? 0.05 : j === 2 ? -0.05 : 0)]); return [P, r]; });
    // 鬃：一排卷起的浪花
    const mq = mane.map((m, i) => { const [s, e] = m, dx = e[0] - s[0], dy = e[1] - s[1], L0 = 1.35; const mid = [s[0] + dx * 0.55 + 0.02, s[1] + dy * 0.4 + 0.13, 0], end = [s[0] + dx * L0 - 0.05, s[1] + dy * 0.7 + 0.02 + 0.03 * (i % 2), e[2]]; return bz([s[0] + 0.05, s[1] - 0.1, 0], mid, end, 6); });
    const fq = bz(hp(-0.08, 0.16), hp(0.12, 0.42), hp(0.3, 0.2), 6);
    const hair = (x, y, z) => { let d = 9; if (x > -0.2) { for (const P of mq) d = smin(d, lock(x, y, z, P, 0.15, 1.35), 0.035); d = smin(d, lock(x, y, z, fq, 0.12, 1.2), 0.03); } else for (const [P, r] of tq) d = smin(d, lock(x, y, z, P, r, 1.1), 0.04); return d; };
    const ps = [...L.flatMap((l) => [l.D, l.B]), nz, eT[0][1]], bb = (pts, m) => [[0, 1].map((i) => Math.min(...pts.map((q) => q[i])) - m), [0, 1].map((i) => Math.max(...pts.map((q) => q[i])) + m)];
    const b1 = bb([...ps, [-1.16, -0.4], [0.6, 0.55]], 0.26), b2 = bb([...mq.flat(), ...fq], 0.24), b3 = bb(tq.flatMap((q) => q[0]), 0.32); const tc = new THREE.Color();
    const g1 = sculpt((p) => flesh(p[0], p[1], p[2]), [...b1[0], -0.6], [...b1[1], 0.6], step, (p, n) => { const v = Math.sin(p[0] * 5 + Math.sin(p[1] * 7) * 1.3) * Math.sin(p[1] * 6 + p[2] * 5); tc.copy(PAT).lerp(DEEP, clamp(-n[1] * 0.55 + 0.12 + v * 0.08)); return tc.lerp(HI, clamp(n[1] * 0.3 + v * 0.05 - 0.05)); });
    const hc = (p, n) => tc.copy(RED).multiplyScalar(0.8 + 0.35 * Math.max(0, n[1])), hs = (p) => hair(p[0], p[1], p[2]);
    return [g1, mergeGeometries([sculpt(hs, [...b2[0], -0.24], [...b2[1], 0.24], step * 0.72, hc), sculpt(hs, [...b3[0], -0.34], [...b3[1], 0.34], step * 0.8, hc)])];
  };
  const cache = new Map(), NP = 48; const getGeo = (q) => { const k = [Math.round((((q.ph % 1) + 1) % 1) * NP) % NP, Math.round(q.run * 12), Math.round(q.skid * 12), Math.round(q.nod * 40), Math.round(q.head * 40)]; if (k[1] === 0) k[0] = 0; const id = k.join(); let g = cache.get(id); if (!g) { g = geoFor({ ph: k[0] / NP, run: k[1] / 12, skid: k[2] / 12, nod: k[3] / 40, head: k[4] / 40 }); cache.set(id, g); if (cache.size > 220) { const [o, og] = cache.entries().next().value; og.forEach((x) => x.dispose()); cache.delete(o); } } return g; };
  const UP = V(0, 1, 0), hoofG = new THREE.LatheGeometry([[0, -0.07], [0.12, -0.07], [0.142, -0.055], [0.135, 0.0], [0.108, 0.08], [0.112, 0.1], [0.1, 0.125], [0, 0.13]].map((q) => new THREE.Vector2(...q)), 28), hooves = [0, 1, 2, 3].map(() => { const h = mesh(hoofG, GOLD); pel.add(h); return h; });
  // 五官与马具（刚性挂在头/颈坐标系）
  for (const s of [-1, 1]) { const e = mesh(S3(0.088, 28, 20), ink); e.scale.set(0.95, 1.12, 0.55); e.position.set(0.2, 0.05, s * 0.2); headG.add(e); const h = mesh(S3(0.026, 12, 8), wh, false); h.position.set(0.225, 0.09, s * 0.25); headG.add(h); const no = mesh(S3(0.026, 12, 8), satin(0x0f2b28, 0.6), false); no.position.set(0.7, 0.03, s * 0.1); headG.add(no); const ro = mesh(new THREE.TorusGeometry(0.055, 0.018, 10, 24), GOLD); ro.position.set(0.42, -0.08, s * 0.205); headG.add(ro); }
  headG.add(mesh(tubeAlong([[0.5, -0.12, 0.17], [0.6, -0.12, 0.165], [0.7, -0.09, 0.1], [0.735, -0.07, 0], [0.7, -0.09, -0.1], [0.6, -0.12, -0.165], [0.5, -0.12, -0.17]], 0.011, 40, 8), satin(0x0f2b28, 0.6), false));
  const nb = aim(mesh(new THREE.TorusGeometry(0.187, 0.02, 10, 40), GOLD), 0.99, -0.12, 0); nb.position.set(0.42, -0.02, 0); headG.add(nb);
  for (const s of [-1, 1]) headG.add(mesh(tubeAlong([[0.42, -0.05, s * 0.195], [0.25, -0.12, s * 0.225], [0.06, -0.05, s * 0.245], [-0.02, 0.1, s * 0.2], [0.0, 0.2, s * 0.1], [0.0, 0.235, 0]], 0.016, 40, 8), GOLD));
  const col = mesh(new THREE.TorusGeometry(0.35, 0.04, 12, 56), GOLD); neck.add(col); const pom = grp(); const pb = mesh(S3(0.13, 24, 18), satin(0x8c0e17, 0.55)), be = mesh(S3(0.075, 20, 14), GOLD); be.position.y = -0.17; pom.add(pb, be); neck.add(pom);
  // 墨镜
  const shades = grp(); for (const s of [-1, 1]) { const l = mesh(new THREE.CylinderGeometry(0.185, 0.185, 0.05, 40), satin(0x08080b, 0.16, { envMapIntensity: 0.7 })); l.rotation.x = Math.PI / 2; l.scale.set(1.12, 1, 0.92); l.position.z = s * 0.315; const rm = mesh(new THREE.TorusGeometry(0.188, 0.022, 12, 44), GOLD); rm.scale.set(1.12, 0.92, 1); rm.position.z = s * 0.335; shades.add(l, rm); } const bar = mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.66, 12), GOLD); bar.rotation.x = Math.PI / 2; bar.position.set(0.1, 0.1, 0); shades.add(bar); headG.add(shades);
  // 鞍毯：贴合马背的曲面
  const saddle = grp(); { const pt = (u, v, o) => { const a = lerp(-1.18, 1.18, v), x = lerp(-0.5, 0.42, u), R = 0.47 + o; return [x, 0.05 + Math.cos(a) * R * 0.98, Math.sin(a) * R * 1.0]; }; const sheet = (u0, u1, v0, v1, o, m) => { const g = new THREE.PlaneGeometry(1, 1, 16, 36), p = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < p.count; i++) p.setXYZ(i, ...pt(lerp(u0, u1, uv.getX(i)), lerp(v0, v1, uv.getY(i)), o)); g.computeVertexNormals(); saddle.add(mesh(g, m)); }; const gs = satin(0xd9a244, 0.42, { side: THREE.DoubleSide, metalness: 0.5 }); sheet(0, 1, 0, 1, 0.03, redS); sheet(0, 0.07, 0, 1, 0.036, gs); sheet(0.93, 1, 0, 1, 0.036, gs); sheet(0, 1, 0, 0.045, 0.036, gs); sheet(0, 1, 0.955, 1, 0.036, gs);
    const pad = mesh(S3(1, 36, 20), redS); pad.scale.set(0.42, 0.07, 0.3); pad.position.set(-0.04, 0.54, 0); saddle.add(pad); for (const s of [-1, 1]) for (let i = 0; i < 9; i++) { const u = (i + 0.5) / 9, q = pt(u, s > 0 ? 1 : 0, 0.03), b = mesh(new THREE.CylinderGeometry(0.018, 0.03, 0.11, 8), GOLD); b.position.set(q[0], q[1] - 0.05, q[2]); saddle.add(b); } pel.add(saddle); }
  const pose = ({ ph = 0, run = 1, skid = 0, nod = 0, head = 0, shadesK = 0, hop = 0 }) => {
    const q = { ph, run, skid, nod, head }, w = ph * T, J = solve(q); [hide.geometry, fur.geometry] = getGeo(q); J.L.forEach((l, i) => { const h = hooves[i]; h.position.set(...l.hf); h.quaternion.setFromUnitVectors(UP, new THREE.Vector3(l.D[0] - l.hf[0], l.D[1] - l.hf[1], l.D[2] - l.hf[2]).normalize()); });
    pel.position.y = H0 + run * (0.12 + 0.15 * Math.sin(w + 0.9)) - skid * 0.2 + hop; pel.rotation.z = run * 0.1 * Math.sin(w - 0.5) + skid * 0.14;
    headG.position.set(J.N2[0], J.N2[1], 0); headG.rotation.z = J.ha; const mid = [lerp(J.N0[0], J.N1[0], 0.12), lerp(J.N0[1], J.N1[1], 0.12)]; col.position.set(mid[0], mid[1], 0); aim(col, Math.cos(J.na), Math.sin(J.na), 0); pom.position.set(mid[0] + Math.sin(J.na) * 0.4, mid[1] - Math.cos(J.na) * 0.4, 0); pom.rotation.z = run * 0.4 * Math.sin(w - 0.8);
    shades.visible = shadesK > 0; const k = clamp(shadesK); shades.position.set(0.22, 0.05 + (1 - k) * 2.4, 0); shades.rotation.z = (1 - k) * 1.6;
  };
  return { root, pel, pose, seat: V(-0.04, 0.6, 0.02), H0 };
}

// ============ 小羊 ============
export function makeSheep() {
  const root = grp(), pel = grp(); root.add(pel); const r = rng(7);
  const wool = [], N = 44; for (let i = 0; i < N; i++) { const y = 1 - ((i + 0.5) / N) * 2, a = i * 2.39996, q = Math.sqrt(1 - y * y); wool.push([Math.cos(a) * q * 0.72, y * 0.52, Math.sin(a) * q * 0.55, 0.235 + r() * 0.07]); }
  const wm = felt({ color: 0xfffaf0, fuzz: 0.75, noise: 0.12, scale: 34 });
  const wg = sculpt((p) => { let d = sd.ell(p, [0, 0, 0], [0.78, 0.6, 0.62]); for (const w of wool) d = smin(d, H3(p, w) - w[3], 0.07); return d; }, [-1.2, -1, -1], [1.2, 1, 1], 0.05); const body = mesh(wg, wm); pel.add(body);
  function H3(p, w) { return Math.hypot(p[0] - w[0], p[1] - w[1], p[2] - w[2]); }
  const skin = felt({ color: 0xfbdcc6, fuzz: 0.25, noise: 0.03, emissive: 0xfbdcc6, emissiveIntensity: 0.14 }), GOLD = gold(0xe6b257, 0.36), ink = satin(0x151214, 0.16, { envMapIntensity: 1.4 }), wh = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const head = grp(); head.position.set(0.72, 0.5, 0); pel.add(head);
  head.add(mesh(sculpt((p) => smin(sd.ell(p, [0.12, 0.05, 0], [0.42, 0.42, 0.42]), sd.ell(p, [0.42, -0.1, 0], [0.24, 0.2, 0.25]), 0.18), [-0.5, -0.55, -0.6], [0.85, 0.65, 0.6], 0.04), skin));
  const cap = []; for (let i = 0; i < 13; i++) { const a = i * 2.4, q = Math.sqrt(i / 13) * 0.36; cap.push([-0.02 + Math.cos(a) * q * 0.8, 0.4 - q * q * 0.8, Math.sin(a) * q, 0.17]); } const capM = mesh(sculpt((p) => { let d = 9; for (const w of cap) d = smin(d, H3(p, w) - w[3], 0.06); return d; }, [-0.65, 0, -0.65], [0.6, 0.8, 0.65], 0.04), wm); head.add(capM);
  const ears = [], eyes = [];
  for (const s of [-1, 1]) {
    // 金角：螺旋
    const pts = []; for (let i = 0; i <= 26; i++) { const u = i / 26, a = u * Math.PI * 2.7 + 1.9, R = 0.27 * (1 - u * 0.72); pts.push([-0.12 + Math.cos(a) * R, 0.2 + Math.sin(a) * R, s * (0.36 + u * 0.2)]); } head.add(mesh(tubeAlong(pts, 0.088, 60, 12, (u) => 1 - 0.8 * u), GOLD));
    const e = mesh(S3(0.088, 24, 18), ink); e.scale.set(0.75, 1.15, 0.95); e.position.set(0.45, 0.13, s * 0.235); e.rotation.y = -s * 0.55; head.add(e); eyes.push(e); const h = mesh(S3(0.028, 10, 8), wh, false); h.position.set(0.51, 0.18, s * 0.232); head.add(h); eyes.push(h);
    const ck = mesh(S3(0.09, 16, 10), felt({ color: 0xf59a8c, fuzz: 0.1 }), false); ck.scale.set(0.35, 0.6, 1); ck.position.set(0.485, -0.03, s * 0.285); ck.rotation.y = -s * 0.7; head.add(ck);
    const eg = grp(); const em = mesh(S3(1, 18, 12), skin); em.scale.set(0.09, 0.07, 0.2); em.position.z = s * 0.16; eg.add(em); eg.position.set(-0.02, 0.0, s * 0.4); head.add(eg); ears.push(eg);
  }
  const nose = mesh(S3(0.05, 14, 10), felt({ color: 0xe67f76 })); nose.scale.set(0.6, 0.7, 1.2); nose.position.set(0.655, -0.05, 0); head.add(nose);
  const mouth = mesh(S3(0.08, 18, 12), satin(0x7d2428, 0.6)); mouth.position.set(0.6, -0.2, 0); head.add(mouth);
  // 红绸结 + 金铃
  const bow = grp(), rs = satin(0x8c0e17, 0.45); for (const s of [-1, 1]) { const l = mesh(sculpt((p) => sd.ell(p, [0, 0.03, s * 0.17], [0.075, 0.12, 0.16]), [-0.12, -0.15, -0.38], [0.12, 0.2, 0.38], 0.025), rs); l.rotation.x = s * -0.25; bow.add(l); const t = mesh(tubeAlong([[0, -0.02, s * 0.03], [0.03, -0.14, s * 0.1], [0.02, -0.27, s * 0.13]], 0.05, 16, 10, (u) => 0.8 + u * 0.5), rs); bow.add(t); } bow.add(mesh(S3(0.075, 18, 14), rs)); const bell = mesh(S3(0.095, 22, 16), GOLD); bell.position.set(0.05, -0.15, 0); bow.add(bell); bow.position.set(1.02, 0.0, 0); bow.rotation.z = 0.2; pel.add(bow);
  const tail = mesh(S3(0.16, 16, 12), wm); tail.position.set(-0.85, 0.12, 0); pel.add(tail);
  const legs = [[0.42, 0.28], [0.42, -0.28], [-0.42, 0.28], [-0.42, -0.28]].map(([x, z]) => { const g = grp(); const b = new Build(); b.cyl(0.11, 0.1, 0.42, 0xf6d3bc, 0, -0.18, 0, 18); b.cyl(0.115, 0.13, 0.14, 0x6b4a3c, 0, -0.42, 0, 18); g.add(b.mesh(felt({ vc: true, fuzz: 0.25 }))); g.position.set(x, -0.42, z); pel.add(g); return g; });
  const H0 = 0.91;
  const pose = ({ ph = 0, run = 0, squash = 0, lean = 0, nod = 0, turn = 0, open = 0.35, blink = 0, hop = 0, ear = 0 }) => {
    const w = ph * Math.PI * 2; legs.forEach((l, i) => { l.rotation.z = Math.sin(w + (i % 3 ? Math.PI : 0)) * 0.6 * run - lean * 0.9; });
    pel.position.y = H0 + hop + run * Math.abs(Math.sin(w)) * 0.12 - squash * 0.25; pel.rotation.z = lean; body.scale.set(1 + squash * 0.18, 1 - squash * 0.22, 1 + squash * 0.18);
    head.rotation.set(0, turn, nod); mouth.scale.set(0.6, 0.12 + open * 1.0, 0.55 + open * 0.45); eyes.forEach((e, i) => { if (i % 2 === 0) e.scale.y = 1.15 * (1 - blink * 0.88); else e.visible = blink < 0.5; }); ears.forEach((e, i) => { e.rotation.x = (i ? 1 : -1) * (0.25 - ear * 0.7); });
  };
  return { root, pel, head, pose, mouthAt: V(0.66, -0.2, 0) };
}

// ============ 大鹅气球 ============
export function gooseGeo() {
  const W = C(0xffffff), O = C(0xf59a23);
  return sculpt((p) => { let d = sd.ell(p, [-0.1, 0, 0], [0.62, 0.42, 0.42]); d = smin(d, sd.cone(p, [-0.55, 0.12, 0], [-0.86, 0.36, 0], 0.2, 0.06), 0.15); d = smin(d, sd.cone(p, [0.35, 0.12, 0], [0.55, 0.86, 0], 0.21, 0.15), 0.16); d = smin(d, sd.ell(p, [0.6, 0.98, 0], [0.24, 0.21, 0.2]), 0.08); d = smin(d, sd.ell(p, [0.9, 0.93, 0], [0.2, 0.075, 0.12]), 0.02); for (const s of [-1, 1]) { d = smin(d, sd.ell(p, [-0.12, 0.06, s * 0.36], [0.38, 0.22, 0.12], 0.2), 0.06); d = smin(d, sd.ell(p, [0.02, -0.5, s * 0.16], [0.16, 0.06, 0.11]), 0.05); } return d; }, [-1.05, -0.65, -0.6], [1.2, 1.3, 0.6], 0.045, (p) => (p[0] > 0.755 && p[1] > 0.8) || p[1] < -0.43 ? O : W);
}
export function makeGoose(geo) {
  const g = grp(); g.add(mesh(geo, satin(0xffffff, 0.34, { vertexColors: true, envMapIntensity: 0.9 }))); const ink = satin(0x151214, 0.2); for (const s of [-1, 1]) { const e = mesh(S3(0.035, 12, 8), ink, false); e.position.set(0.69, 1.04, s * 0.172); g.add(e); } const b = mesh(new THREE.TorusGeometry(0.19, 0.05, 10, 24), satin(0x9c0f19, 0.5)); b.rotation.x = Math.PI / 2; b.rotation.y = -0.25; b.position.set(0.42, 0.42, 0); g.add(b); return g;
}
