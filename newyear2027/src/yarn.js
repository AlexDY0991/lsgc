// 毛线数字：三股捻线的管状几何，可每帧重算（6 被扯散 → 7）
import { THREE, clamp, lerp, smooth, E } from './core.js';
import { mesh, grp } from './sculpt.js';
const G = {
  2: [[0.03, 0.72], [0.06, 0.88], [0.2, 0.99], [0.4, 0.98], [0.56, 0.85], [0.56, 0.66], [0.42, 0.45], [0.22, 0.24], [0.05, 0.07], [0.06, 0.035], [0.12, 0.03], [0.35, 0.035], [0.62, 0.03]],
  0: [[0.31, 1.0], [0.13, 0.9], [0.03, 0.62], [0.03, 0.36], [0.13, 0.1], [0.31, 0.0], [0.49, 0.1], [0.59, 0.36], [0.59, 0.62], [0.49, 0.9], [0.31, 1.0], [0.24, 0.98]],
  6: [[0.53, 0.94], [0.4, 1.0], [0.24, 0.92], [0.1, 0.7], [0.03, 0.42], [0.07, 0.15], [0.24, 0.01], [0.43, 0.03], [0.58, 0.18], [0.58, 0.4], [0.44, 0.55], [0.26, 0.53], [0.13, 0.4]],
  7: [[0.02, 0.86], [0.02, 0.95], [0.06, 0.97], [0.3, 0.965], [0.52, 0.97], [0.585, 0.955], [0.57, 0.88], [0.46, 0.64], [0.34, 0.34], [0.26, 0.0]],
};
const N = 220, M = 18;
export function sample(d, H, n = N) { const c = new THREE.CatmullRomCurve3(G[d].map(([x, y], i) => new THREE.Vector3((x - 0.31) * H, y * H, d === 6 && i > 9 ? 0.02 : 0)), false, 'centripetal'); c.arcLengthDivisions = 600; return c.getSpacedPoints(n - 1); }
export class Yarn {
  constructor(mat, n = N, m = M) { this.n = n; this.m = m; const g = (this.g = new THREE.BufferGeometry()); this.pos = new Float32Array(n * (m + 1) * 3); this.nor = new Float32Array(n * (m + 1) * 3); this.col = new Float32Array(n * (m + 1) * 3); g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(this.nor, 3)); g.setAttribute('color', new THREE.BufferAttribute(this.col, 3)); const ix = []; for (let i = 0; i < n - 1; i++) for (let j = 0; j < m; j++) { const a = i * (m + 1) + j, b = a + m + 1; ix.push(a, a + 1, b, b, a + 1, b + 1); } g.setIndex(ix); this.mesh = mesh(g, mat); this.mesh.frustumCulled = false; }
  set(P, rad) { // P: Vector3[n]；rad(i) 半径
    const { n, m, pos, nor, col } = this, t = new THREE.Vector3(), u = new THREE.Vector3(0, 0, 1), v = new THREE.Vector3(), q = new THREE.Vector3(); let s = 0;
    for (let i = 0; i < n; i++) { t.subVectors(P[Math.min(i + 1, n - 1)], P[Math.max(i - 1, 0)]); if (t.lengthSq() < 1e-10) t.set(1, 0, 0); t.normalize(); u.addScaledVector(t, -u.dot(t)); if (u.lengthSq() < 1e-6) u.set(0, 1, 0).addScaledVector(t, -t.y); u.normalize(); v.crossVectors(t, u); const r = rad(i); if (i) s += P[i].distanceTo(P[i - 1]) / Math.max(r, 0.05); const tw = s * 1.05, cap = Math.min(1, Math.sqrt(Math.max(0.0, Math.min(i, n - 1 - i) / 3)));
      for (let j = 0; j <= m; j++) { const a = (j / m) * Math.PI * 2, w = a * 1.5 + tw, lobe = Math.abs(Math.cos(w)), rr = r * cap * (0.78 + 0.26 * lobe), dr = -0.26 * Math.sign(Math.cos(w)) * Math.sin(w) * 1.5, ca = Math.cos(a), sa = Math.sin(a), k = (i * (m + 1) + j) * 3;
        pos[k] = P[i].x + (u.x * ca + v.x * sa) * rr; pos[k + 1] = P[i].y + (u.y * ca + v.y * sa) * rr; pos[k + 2] = P[i].z + (u.z * ca + v.z * sa) * rr;
        q.set(0, 0, 0).addScaledVector(u, ca).addScaledVector(v, sa).addScaledVector(u, sa * dr * 0.8).addScaledVector(v, -ca * dr * 0.8).addScaledVector(t, -dr * 0.7).normalize(); nor[k] = q.x; nor[k + 1] = q.y; nor[k + 2] = q.z; const c = 0.5 + 0.6 * lobe; col[k] = col[k + 1] = col[k + 2] = c; } }
    for (const a of ['position', 'normal', 'color']) this.g.attributes[a].needsUpdate = true; }
}
