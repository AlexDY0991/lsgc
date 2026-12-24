// 代码雕塑：SDF → surface nets 网格；几何合并器；材质
import { THREE, clamp, lerp, rng } from './core.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
export { mergeGeometries, RoundedBoxGeometry };
export const C = (h) => new THREE.Color(h);

const H = Math.hypot;
export const sd = {
  ell: (p, c, r, rz = 0) => { let x = p[0] - c[0], y = p[1] - c[1], z = p[2] - c[2]; if (rz) { const cs = Math.cos(-rz), sn = Math.sin(-rz), nx = x * cs - y * sn; y = x * sn + y * cs; x = nx; } const k0 = H(x / r[0], y / r[1], z / r[2]), k1 = H(x / (r[0] * r[0]), y / (r[1] * r[1]), z / (r[2] * r[2])); return k1 < 1e-9 ? -Math.min(...r) : (k0 * (k0 - 1)) / k1; },
  sph: (p, c, r) => H(p[0] - c[0], p[1] - c[1], p[2] - c[2]) - r,
  // 变径胶囊
  cone: (p, a, b, r1, r2) => { const bx = b[0] - a[0], by = b[1] - a[1], bz = b[2] - a[2], px = p[0] - a[0], py = p[1] - a[1], pz = p[2] - a[2]; const h = clamp((px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz)); return H(px - bx * h, py - by * h, pz - bz * h) - lerp(r1, r2, h); },
};
export const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25; };
export const smax = (a, b, k) => -smin(-a, -b, k);

export function sculpt(sdf, min, max, step, colorFn) {
  const n = [0, 1, 2].map((i) => Math.ceil((max[i] - min[i]) / step) + 1), [nx, ny, nz] = n;
  const f = new Float32Array(nx * ny * nz), id = (i, j, k) => i + nx * (j + ny * k), p = [0, 0, 0];
  const B = 4, far = step * B * 0.87 * 1.5; for (let k = 0; k < nz; k += B) for (let j = 0; j < ny; j += B) for (let i = 0; i < nx; i += B) {
    p[0] = min[0] + (i + 1.5) * step; p[1] = min[1] + (j + 1.5) * step; p[2] = min[2] + (k + 1.5) * step; const d = sdf(p), skip = Math.abs(d) > far; const k1 = Math.min(k + B, nz), j1 = Math.min(j + B, ny), i1 = Math.min(i + B, nx);
    for (let c = k; c < k1; c++) for (let b = j; b < j1; b++) for (let a = i; a < i1; a++) { if (skip) { f[id(a, b, c)] = d; continue; } p[0] = min[0] + a * step; p[1] = min[1] + b * step; p[2] = min[2] + c * step; f[id(a, b, c)] = sdf(p); } }
  const vi = new Int32Array(nx * ny * nz).fill(-1), pos = [], nor = [], col = [], idx = [];
  const e = step * 0.5, grad = (q) => { const g = [0, 1, 2].map((a) => { const u = [...q], v = [...q]; u[a] += e; v[a] -= e; return sdf(u) - sdf(v); }), l = H(...g) || 1; return g.map((x) => x / l); };
  const cs = []; for (let c = 0; c < 8; c++) cs.push([c & 1, (c >> 1) & 1, (c >> 2) & 1]);
  const ed = []; for (let a = 0; a < 8; a++) for (let b = a + 1; b < 8; b++) if (H(cs[a][0] - cs[b][0], cs[a][1] - cs[b][1], cs[a][2] - cs[b][2]) === 1) ed.push([a, b]);
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let m = 0; const v = cs.map((c, q) => { const x = f[id(i + c[0], j + c[1], k + c[2])]; if (x < 0) m |= 1 << q; return x; });
    if (m === 0 || m === 255) continue;
    let s = [0, 0, 0], w = 0; for (const [a, b] of ed) if (v[a] < 0 !== v[b] < 0) { const t = v[a] / (v[a] - v[b]); for (let d = 0; d < 3; d++) s[d] += lerp(cs[a][d], cs[b][d], t); w++; }
    let q = [min[0] + (i + s[0] / w) * step, min[1] + (j + s[1] / w) * step, min[2] + (k + s[2] / w) * step];
    let g = grad(q), d = sdf(q); q = q.map((x, a) => x - g[a] * clamp(d, -step * 0.6, step * 0.6)); g = grad(q);
    vi[id(i, j, k)] = pos.length / 3; pos.push(...q); nor.push(...g);
    if (colorFn) { const c = colorFn(q, g); col.push(c.r, c.g, c.b); }
  }
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const a = f[id(i, j, k)] < 0;
    const face = (b, q) => { if (a === b) return; const [A, B, D, F] = q; if (Math.min(A, B, D, F) < 0) return; a ? idx.push(A, B, D, A, D, F) : idx.push(A, D, B, A, F, D); };
    face(f[id(i + 1, j, k)] < 0, [vi[id(i, j - 1, k - 1)], vi[id(i, j, k - 1)], vi[id(i, j, k)], vi[id(i, j - 1, k)]]);
    face(f[id(i, j + 1, k)] < 0, [vi[id(i - 1, j, k - 1)], vi[id(i - 1, j, k)], vi[id(i, j, k)], vi[id(i, j, k - 1)]]);
    face(f[id(i, j, k + 1)] < 0, [vi[id(i - 1, j - 1, k)], vi[id(i, j - 1, k)], vi[id(i, j, k)], vi[id(i - 1, j, k)]]);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  if (colorFn) g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); return g;
}

// ---- 材质：毛毡 / 绸缎 / 金 ----
const NOISE = `
float hN(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.x+p.y)*p.z); }
float vN(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(hN(i),hN(i+vec3(1,0,0)),f.x),mix(hN(i+vec3(0,1,0)),hN(i+vec3(1,1,0)),f.x),f.y),mix(mix(hN(i+vec3(0,0,1)),hN(i+vec3(1,0,1)),f.x),mix(hN(i+vec3(0,1,1)),hN(i+vec3(1,1,1)),f.x),f.y),f.z); }`;
export function felt(opt = {}) {
  const { color = 0xffffff, vc = false, fuzz = 0.45, noise = 0.1, scale = 26, side = THREE.FrontSide, map = null, emissive = 0, emissiveIntensity = 1 } = opt;
  const m = new THREE.MeshLambertMaterial({ color, vertexColors: vc, side, map, emissive, emissiveIntensity });
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOP=position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP;' + NOISE)
      .replace('#include <color_fragment>', `#include <color_fragment>\nfloat nz=vN(vOP*${scale.toFixed(1)})*.6+vN(vOP*${(scale * 2.7).toFixed(1)})*.4; diffuseColor.rgb*=1.+(nz-.5)*${(noise * 2).toFixed(3)};`)
      .replace('#include <opaque_fragment>', `float rim=pow(1.-clamp(dot(normalize(vViewPosition),normal),0.,1.),2.6); outgoingLight+=diffuseColor.rgb*rim*${fuzz.toFixed(3)}*(.4+.8*nz)*(reflectedLight.directDiffuse+reflectedLight.indirectDiffuse+.12)/(max(diffuseColor.rgb,vec3(.06)))*.55;\n#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => ['felt', fuzz, noise, scale].join(); return m;
}
export const satin = (color, rough = 0.5, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0, envMapIntensity: 0.55, ...o });
export const gold = (color = 0xe0a94a, rough = 0.36) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0.85, envMapIntensity: 1.25 });

// ---- 合并器：把许多小几何体按顶点色并成一个网格 ----
export class Build {
  constructor() { this.g = []; }
  add(geo, color, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s = 1) {
    let g = geo.index ? geo.toNonIndexed() : geo.clone(); for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal' && k !== 'color') g.deleteAttribute(k);
    const m = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), Array.isArray(s) ? new THREE.Vector3(...s) : new THREE.Vector3(s, s, s)); g.applyMatrix4(m);
    if (color !== null) { const c = C(color), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { a[i * 3] = c.r; a[i * 3 + 1] = c.g; a[i * 3 + 2] = c.b; } g.setAttribute('color', new THREE.BufferAttribute(a, 3)); }
    this.g.push(g); return this;
  }
  box(w, h, d, c, x, y, z, r = 0.04, ...rot) { return this.add(new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.01, h / 2.01, d / 2.01)), c, x, y, z, ...rot); }
  cyl(r1, r2, h, c, x, y, z, seg = 20, ...rot) { return this.add(new THREE.CylinderGeometry(r1, r2, h, seg), c, x, y, z, ...rot); }
  ball(r, c, x, y, z, s = 1, seg = 18) { return this.add(new THREE.SphereGeometry(r, seg, Math.ceil(seg * 0.7)), c, x, y, z, 0, 0, 0, s); }
  mesh(mat, cast = true) { const m = new THREE.Mesh(mergeGeometries(this.g), mat || felt({ vc: true })); m.castShadow = cast; m.receiveShadow = true; return m; }
}
export const mesh = (g, m, cast = true, recv = true) => { const o = new THREE.Mesh(g, m); o.castShadow = cast; o.receiveShadow = recv; return o; };
export const grp = (...c) => { const g = new THREE.Group(); if (c.length) g.add(...c); return g; };
export function tubeAlong(pts, r, seg = 40, rad = 8, taper = null) {
  const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p))); const g = new THREE.TubeGeometry(curve, seg, 1, rad, false), p = g.attributes.position, q = new THREE.Vector3();
  for (let i = 0; i <= seg; i++) { const c = curve.getPointAt(i / seg), rr = r * (taper ? taper(i / seg) : 1); for (let j = 0; j <= rad; j++) { const k = i * (rad + 1) + j; q.fromBufferAttribute(p, k).sub(c).multiplyScalar(rr).add(c); p.setXYZ(k, q.x, q.y, q.z); } }
  return g;
}
