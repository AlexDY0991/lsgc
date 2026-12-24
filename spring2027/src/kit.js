// 手工材质包：毛毡 / 布纹 / 针织 / 纤维绒毛 / 羊毛卷 / 刺绣线迹 / 玻璃眼珠 / 画布贴图
import { THREE, clamp, lerp, rng, smooth } from '/newyear2027/src/core.js';
import { mesh, grp, C, tubeAlong } from '/newyear2027/src/sculpt.js';
const NOISE = `
float hN(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.x+p.y)*p.z); }
float vN(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(hN(i),hN(i+vec3(1,0,0)),f.x),mix(hN(i+vec3(0,1,0)),hN(i+vec3(1,1,0)),f.x),f.y),mix(mix(hN(i+vec3(0,0,1)),hN(i+vec3(1,0,1)),f.x),mix(hN(i+vec3(0,1,1)),hN(i+vec3(1,1,1)),f.x),f.y),f.z); }
float P_felt(vec2 u){ return 0.; }
float P_weave(vec2 u){ vec2 i=floor(u), f=abs(fract(u)-.5)*2.; float k=mod(i.x+i.y,2.); return k<.5 ? (1.-f.y*f.y)*(.72+.28*(1.-f.x)) : (1.-f.x*f.x)*(.6+.28*(1.-f.y)); }
float P_knit(vec2 u){ float fx=fract(u.x)-.5; float v=fract(u.y*.9-abs(fx)*1.15); float a=1.-pow(abs(v-.5)*2.,2.); float b=max(1.-pow(abs(abs(fx)-.25)*4.,2.),0.); return a*b*.65+b*.35; }
float P_cord(vec2 u){ float s=abs(fract(u.x)-.5)*2.; return 1.-s*s*s; }`;
const BUMP = `{ vec3 sx=dFdx(-vViewPosition), sy=dFdy(-vViewPosition); vec2 dh=vec2(dFdx(hh),dFdy(hh))*BUMPK; vec3 R1=cross(sy,normal), R2=cross(normal,sx); float det=dot(sx,R1); vec3 gr=sign(det)*(dh.x*R1+dh.y*R2); normal=normalize(abs(det)*normal-gr); }`;
export function cloth(o = {}) {
  const { color = '#ffffff', vc = false, kind = 'felt', scale = 40, bump = 0.02, fuzz = 0.5, vary = 0.25, stain = 0.16, side = THREE.FrontSide, tex = null, texScale = 1, texOff = [0, 0], std = null } = o;
  const m = std ? new THREE.MeshStandardMaterial({ color, vertexColors: vc, side, roughness: 0.6, envMapIntensity: 0.5, ...std }) : new THREE.MeshLambertMaterial({ color, vertexColors: vc, side });
  m.onBeforeCompile = (s) => {
    if (tex) s.uniforms.uTx = { value: tex };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP; varying vec3 vON;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOP=position; vON=normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vOP; varying vec3 vON;\n' + (tex ? 'uniform sampler2D uTx;\n' : '') + NOISE)
      .replace('#include <color_fragment>', `#include <color_fragment>
        vec3 an=pow(abs(normalize(vON)),vec3(5.)); an/=(an.x+an.y+an.z);
        float fb=vN(vOP*${(scale * 0.5).toFixed(2)})*.45+vN(vOP*vec3(${(scale * 2.1).toFixed(2)},${(scale * 0.8).toFixed(2)},${(scale * 1.7).toFixed(2)}))*.35+vN(vOP.yzx*vec3(${(scale * 3.4).toFixed(2)},${(scale * 1.1).toFixed(2)},${(scale * 2.9).toFixed(2)}))*.2;
        float hh=${kind === 'felt' ? 'fb' : `(P_${kind}(vOP.zy*${scale.toFixed(2)})*an.x+P_${kind}(vOP.xz*${scale.toFixed(2)})*an.y+P_${kind}(vOP.xy*${scale.toFixed(2)})*an.z)*.85+fb*.15`};
        ${tex ? `{ vec2 tu=(an.x>an.y&&an.x>an.z? vOP.zy : an.y>an.z? vOP.xz : vOP.xy)*${texScale.toFixed(3)}+vec2(${texOff[0].toFixed(3)},${texOff[1].toFixed(3)}); vec4 tc=texture2D(uTx,tu); diffuseColor.rgb=mix(diffuseColor.rgb,tc.rgb,tc.a); }` : ''}
        diffuseColor.rgb*=1.+(hh-.5)*${(vary * 2).toFixed(3)}; diffuseColor.rgb*=1.+(vN(vOP*2.3+7.)*.6+vN(vOP*6.1)*.4-.5)*${(stain * 2).toFixed(3)};`)
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + BUMP.replace('BUMPK', bump.toFixed(4)))
      .replace('#include <opaque_fragment>', std ? '#include <opaque_fragment>' : `float rim=pow(1.-clamp(dot(normalize(vViewPosition),normal),0.,1.),2.4); outgoingLight+=outgoingLight*rim*${fuzz.toFixed(3)}*(.5+.9*hh);\n#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => ['cloth', kind, scale, bump, fuzz, vary, stain, !!tex, texScale, texOff, !!std].join(); return m;
}
// 顶点色 + 固定表面法线的纤维材质（双面但不翻转法线，保证绒毛与本体受光一致）
const fiberMat = () => { const m = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }); m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'float faceDirection=1.; vec3 normal=normalize(vNormal); vec3 nonPerturbedNormal=normal;'); }; m.customProgramCacheKey = () => 'fiber'; return m; };
let _fm; const FM = () => (_fm ||= fiberMat());
// 三角面按面积采样
export function sampler(geo, seed = 1) {
  const g = geo.index ? geo.toNonIndexed() : geo, p = g.attributes.position, n = g.attributes.normal, c = g.attributes.color, T = p.count / 3, cdf = new Float32Array(T); const a = new THREE.Vector3(), b = new THREE.Vector3(), d = new THREE.Vector3(); let s = 0;
  for (let i = 0; i < T; i++) { a.fromBufferAttribute(p, i * 3); b.fromBufferAttribute(p, i * 3 + 1).sub(a); d.fromBufferAttribute(p, i * 3 + 2).sub(a); s += b.cross(d).length() / 2; cdf[i] = s; } const r = rng(seed);
  return { area: s, r, next() { const x = r() * s; let lo = 0, hi = T - 1; while (lo < hi) { const m = (lo + hi) >> 1; cdf[m] < x ? (lo = m + 1) : (hi = m); } let u = r(), v = r(); if (u + v > 1) { u = 1 - u; v = 1 - v; } const w = 1 - u - v, k = lo * 3; const mix = (A, q) => q === 0 ? A.getX(k) * w + A.getX(k + 1) * u + A.getX(k + 2) * v : q === 1 ? A.getY(k) * w + A.getY(k + 1) * u + A.getY(k + 2) * v : A.getZ(k) * w + A.getZ(k + 1) * u + A.getZ(k + 2) * v; const N = new THREE.Vector3(mix(n, 0), mix(n, 1), mix(n, 2)).normalize(); return { p: new THREE.Vector3(mix(p, 0), mix(p, 1), mix(p, 2)), n: N, c: c ? new THREE.Color(mix(c, 0), mix(c, 1), mix(c, 2)) : null }; } };
}
// 绒毛：每根一个细三角
export function fuzz(geo, { n = 9000, len = 0.05, w = 0.0045, color = '#ffffff', lie = 0.9, comb = [0, -0.2, 0], jitter = 0.18, seed = 1, keep = null, bright = 1.12 } = {}) {
  const S = sampler(geo, seed), r = S.r, P = [], N = [], K = [], base = C(color), t = new THREE.Vector3(), q = new THREE.Vector3(), cb = new THREE.Vector3(...comb);
  for (let i = 0; i < n; i++) { const s = S.next(); if (keep && !keep(s.p, s.n)) continue; t.set(r() - 0.5, r() - 0.5, r() - 0.5).cross(s.n).normalize(); const d = s.n.clone().addScaledVector(t, lie * (0.4 + r())).add(cb).normalize(), L = len * (0.45 + r() * 0.9); q.copy(d).cross(s.n).normalize().multiplyScalar(w * (0.6 + r() * 0.8)); const e = s.p.clone().addScaledVector(d, L); if (e.clone().sub(s.p).dot(s.n) < 0) e.addScaledVector(s.n, L * 0.35); P.push(s.p.x - q.x, s.p.y - q.y, s.p.z - q.z, s.p.x + q.x, s.p.y + q.y, s.p.z + q.z, e.x, e.y, e.z); const c = (s.c || base).clone().multiplyScalar(bright * (1 - jitter + r() * jitter * 2)); for (let k = 0; k < 3; k++) { N.push(s.n.x, s.n.y, s.n.z); K.push(c.r, c.g, c.b); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(K, 3)); return mesh(g, FM(), false, true);
}
// 羊毛卷：短螺旋毛线圈
const curlGeo = (() => { let g; return () => { if (g) return g; const pts = []; for (let i = 0; i <= 14; i++) { const u = i / 14, a = u * Math.PI * 2 * 1.35; pts.push([Math.cos(a) * 0.5 * (1 - u * 0.35), Math.sin(a) * 0.5 * (1 - u * 0.35), u * 0.55]); } g = tubeAlong(pts, 0.17, 20, 6, (u) => 0.75 + 0.35 * Math.sin(u * Math.PI)); const p = g.attributes.position, c = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { const k = clamp(0.6 + p.getZ(i) * 0.75, 0.5, 1.06); c.set([k, k, k], i * 3); } g.setAttribute('color', new THREE.BufferAttribute(c, 3)); return g; }; })();
export function curls(geo, { d = 0.075, size = 0.13, color = '#efe4cf', seed = 1, keep = null, max = 2600, jitter = 0.1, sink = 0.25 } = {}) {
  const S = sampler(geo, seed), r = S.r, got = [], cell = new Map(), key = (x, y, z) => `${Math.floor(x / d)},${Math.floor(y / d)},${Math.floor(z / d)}`;
  for (let i = 0; i < max * 9 && got.length < max; i++) { const s = S.next(); if (keep && !keep(s.p, s.n)) continue; const a = Math.floor(s.p.x / d), b = Math.floor(s.p.y / d), c = Math.floor(s.p.z / d); let ok = true; for (let x = -1; x <= 1 && ok; x++) for (let y = -1; y <= 1 && ok; y++) for (let z = -1; z <= 1 && ok; z++) for (const o of cell.get(`${a + x},${b + y},${c + z}`) || []) if (o.distanceToSquared(s.p) < d * d) { ok = false; break; } if (!ok) continue; const k = key(s.p.x, s.p.y, s.p.z); cell.has(k) ? cell.get(k).push(s.p) : cell.set(k, [s.p]); got.push(s); }
  const m = new THREE.InstancedMesh(curlGeo(), cloth({ vc: true, kind: 'felt', scale: 9, bump: 0.02, vary: 0.2, stain: 0, fuzz: 0.55 }), got.length), M = new THREE.Matrix4(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1), base = C(color);
  got.forEach((s, i) => { const nn = s.n.clone().add(new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).multiplyScalar(0.7)).normalize(); q.setFromUnitVectors(Z, nn); q2.setFromAxisAngle(Z, r() * 6.28); q.multiply(q2); const k = size * (0.75 + r() * 0.55); M.compose(s.p.clone().addScaledVector(s.n, -k * sink), q, new THREE.Vector3(r() < 0.5 ? k : -k, k, k)); m.setMatrixAt(i, M); m.setColorAt(i, base.clone().multiplyScalar(1 - jitter + r() * jitter * 1.6)); }); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; return m;
}
// 长毛：下垂的毛线束（年兽）
export function shag(geo, { n = 2200, len = 0.5, r0 = 0.022, colorFn, seed = 3, grav = 0.9, out = 0.7, keep = null, lenFn = null } = {}) {
  const S = sampler(geo, seed), r = S.r, P = [], N = [], K = [], I = [], SEG = 5, RAD = 4, t = new THREE.Vector3(), b = new THREE.Vector3();
  for (let i = 0; i < n; i++) { const s = S.next(); if (keep && !keep(s.p, s.n)) continue; const L = len * (0.6 + r() * 0.7) * (lenFn ? lenFn(s.p) : 1), d = s.n.clone().multiplyScalar(out).add(new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).multiplyScalar(0.7)).normalize(), p = s.p.clone().addScaledVector(s.n, -0.02), c = colorFn(s.p, r), base = P.length / 3, w = 5 + r() * 4, ph = r() * 6;
    for (let k = 0; k <= SEG; k++) { const u = k / SEG; t.copy(d).cross(s.n).normalize(); if (t.lengthSq() < 0.1) t.set(1, 0, 0); b.copy(t).cross(d).normalize(); const rr = r0 * (0.7 + 0.5 * Math.sin(u * 2.6)) * (1 - u * u * 0.85), sh = (0.55 + 0.55 * u); for (let j = 0; j < RAD; j++) { const a = (j / RAD) * 6.283, x = t.clone().multiplyScalar(Math.cos(a)).addScaledVector(b, Math.sin(a)); P.push(p.x + x.x * rr, p.y + x.y * rr, p.z + x.z * rr); const nn = x.multiplyScalar(0.75).addScaledVector(s.n, 0.6).normalize(); N.push(nn.x, nn.y, nn.z); K.push(c.r * sh, c.g * sh, c.b * sh); if (k < SEG) { const A = base + k * RAD + j, B = base + k * RAD + ((j + 1) % RAD); I.push(A, B, A + RAD, B, B + RAD, A + RAD); } }
      p.addScaledVector(d, L / SEG); d.y -= grav / SEG * (0.5 + u); d.x += Math.sin(u * w + ph) * 0.16; d.normalize(); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(K, 3)); g.setIndex(I); return mesh(g, FM(), true, true);
}
// 线迹：沿路径的一针一针
export function stitches(pts, { color = '#f3e6c8', gap = 0.07, len = 0.045, r = 0.008 } = {}) { const cv = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p))), L = cv.getLength(), n = Math.floor(L / gap), m = cloth({ color, kind: 'felt', scale: 60, bump: 0.004 }), g = grp(); for (let i = 0; i < n; i++) { const a = cv.getPointAt(clamp((i * gap) / L)), b = cv.getPointAt(clamp((i * gap + len) / L)); const e = mesh(new THREE.CapsuleGeometry(r, a.distanceTo(b), 3, 6), m, false); e.position.copy(a).lerp(b, 0.5); e.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize()); g.add(e); } return g; }
// 画布贴图
export function canvas(w, h, draw, { rep = false, srgb = true } = {}) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; }
// 羊眼：琥珀色玻璃 + 横向瞳孔
const eyeTex = (() => { const m = {}; return (iris, round) => (m[iris + round] ||= canvas(512, 256, (g) => { const c = C(iris); g.fillStyle = '#e9dcc0'; g.fillRect(0, 0, 512, 256); const R = 74; const q = g.createRadialGradient(128, 128, 8, 128, 128, R); const hx = (k) => '#' + c.clone().multiplyScalar(k).getHexString(); q.addColorStop(0, hx(1.25)); q.addColorStop(0.7, hx(0.9)); q.addColorStop(0.93, hx(0.35)); q.addColorStop(1, '#2a1a10'); g.fillStyle = q; g.beginPath(); g.arc(128, 128, R, 0, 7); g.fill(); g.strokeStyle = 'rgba(60,30,10,.25)'; g.lineWidth = 1.5; for (let i = 0; i < 60; i++) { const a = i / 60 * 6.283; g.beginPath(); g.moveTo(128 + Math.cos(a) * 26, 128 + Math.sin(a) * 26); g.lineTo(128 + Math.cos(a) * 66, 128 + Math.sin(a) * 66); g.stroke(); } g.fillStyle = '#120b08'; g.beginPath(); round ? g.arc(128, 128, 44, 0, 7) : g.roundRect(128 - 47, 128 - 17, 94, 34, 16); g.fill(); })); })();
export function eye(r, { iris = '#d08a2a', look = [0, 0], lid = 0.35, lidColor = '#d9b98f', low = 0.06, tilt = 0, round = false } = {}) { const g = grp(); const b = mesh(new THREE.SphereGeometry(r, 40, 28), new THREE.MeshStandardMaterial({ map: eyeTex(iris, round), roughness: 0.07, metalness: 0, envMapIntensity: 0.9 })); b.rotation.order = 'YXZ'; b.rotation.y = look[0]; b.rotation.x = -look[1]; g.add(b); // u=.25 → +z
  const lm = cloth({ color: lidColor, scale: 46, bump: 0.012, side: THREE.DoubleSide }); const R = r * 1.1; const up = mesh(new THREE.SphereGeometry(R, 36, 14, 0, Math.PI * 2, 0, Math.PI / 2), lm); up.rotation.x = lerp(-0.75, 1.0, lid); const un = mesh(new THREE.SphereGeometry(R * 0.995, 36, 14, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), lm); un.rotation.x = lerp(0.85, -0.6, low); const lids = grp(up, un); lids.rotation.z = tilt; g.add(lids); return g; }
export { THREE, clamp, lerp, rng, smooth, mesh, grp, C, tubeAlong };
