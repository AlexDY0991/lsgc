// 渲染核心：多重采样累积 —— 每帧 N 个子采样，每个子采样同时抖动
// 像素(抗锯齿) / 时间(运动模糊) / 镜头(景深) / 主光(软阴影) / 天光方向(环境遮蔽)
import * as THREE from 'three';
export { THREE };

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
export const prog = (t, a, b) => clamp((t - a) / (b - a));
export const E = {
  outCubic: (x) => 1 - Math.pow(1 - clamp(x), 3),
  inCubic: (x) => Math.pow(clamp(x), 3),
  outExpo: (x) => (clamp(x) >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(x))),
  inOut: (x) => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; },
  outBack: (x, s = 1.70158) => { x = clamp(x); return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); },
  spring: (x, f = 2.4, d = 5) => (x <= 0 ? 0 : 1 - Math.exp(-d * x) * Math.cos(f * Math.PI * 2 * x)),
};
export function kf(t, keys, ease = smooth) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, a] = keys[i - 1], [t1, b, e] = keys[i];
      const k = (e || ease)((t - t0) / (t1 - t0));
      return Array.isArray(a) ? a.map((v, j) => lerp(v, b[j], k)) : lerp(a, b, k);
    }
  }
  return keys[keys.length - 1][1];
}
export function rng(seed) { let s = seed >>> 0; return () => { s |= 0; s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

const FS_VERT = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';

export class Engine {
  constructor(canvas, w, h) {
    this.w = w; this.h = h;
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    r.setPixelRatio(1); r.setSize(w, h, false);
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace;
    r.autoClear = false;
    this.scene = new THREE.Scene();
    this.cam = new THREE.PerspectiveCamera(30, w / h, 0.5, 200);
    const opt = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true };
    this.rt = new THREE.WebGLRenderTarget(w, h, opt);
    this.acc = new THREE.WebGLRenderTarget(w, h, { type: THREE.FloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.blurA = new THREE.WebGLRenderTarget(w >> 2, h >> 2, { type: THREE.HalfFloatType, depthBuffer: false });
    this.blurB = this.blurA.clone();
    this.qs = new THREE.Scene(); this.qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.qs.add(this.quad);
    const base = { vertexShader: FS_VERT, depthTest: false, depthWrite: false };
    this.mAdd = new THREE.ShaderMaterial({ ...base, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation,
      uniforms: { t: { value: null }, k: { value: 1 } }, fragmentShader: 'varying vec2 vUv; uniform sampler2D t; uniform float k; void main(){ vec3 c=min(texture2D(t,vUv).rgb,vec3(8.)); gl_FragColor=vec4(c*k,k);} ' });
    this.mBlur = new THREE.ShaderMaterial({ ...base, uniforms: { t: { value: null }, d: { value: new THREE.Vector2() }, th: { value: 0 } },
      fragmentShader: `varying vec2 vUv; uniform sampler2D t; uniform vec2 d; uniform float th;
      void main(){ vec3 s=vec3(0.); float w=0.; for(int i=-8;i<=8;i++){ float g=exp(-float(i*i)/28.); vec3 c=texture2D(t,vUv+d*float(i)).rgb; if(th>0.) c=max(c-th,0.); s+=c*g; w+=g; } gl_FragColor=vec4(s/w,1.);} ` });
    this.mOut = new THREE.ShaderMaterial({ ...base, uniforms: { t: { value: this.acc.texture }, b: { value: this.blurB.texture }, seed: { value: 0 }, bloom: { value: 0.35 }, vig: { value: 0.22 }, fade: { value: 0 }, fadeCol: { value: new THREE.Color(0, 0, 0) }, grain: { value: 0.018 }, res: { value: new THREE.Vector2(w, h) } },
      fragmentShader: `varying vec2 vUv; uniform sampler2D t,b; uniform float seed,bloom,vig,fade,grain; uniform vec3 fadeCol; uniform vec2 res;
      float h12(vec2 p){ vec3 p3=fract(vec3(p.xyx)*.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
      vec3 tone(vec3 x){ x*=1.02; vec3 y=x; vec3 hi=0.88+0.12*(1.-exp(-(x-0.88)/0.12)); return mix(y,hi,step(0.88,x)); }
      void main(){ vec3 c=texture2D(t,vUv).rgb+texture2D(b,vUv).rgb*bloom; 
        vec2 q=(vUv-.5)*vec2(1.0,.9); c*=1.-vig*smoothstep(.25,.75,length(q)*1.25);
        c=tone(c); float l=dot(c,vec3(.2126,.7152,.0722)); c=max(mix(vec3(l),c,1.08),0.);
        c=mix(c,fadeCol,fade);
        c=mix(c*12.92,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c));
        float g=h12(gl_FragCoord.xy+seed*vec2(37.,17.))+h12(gl_FragCoord.yx+seed*vec2(11.,71.)+91.)-1.; c+=g*grain*(1.-fade);
        gl_FragColor=vec4(c,1.);} ` });
    // 灯光
    this.key = new THREE.DirectionalLight(0xffffff, 2.2); this.key.castShadow = true;
    this.dome = new THREE.DirectionalLight(0xffffff, 1.6); this.dome.castShadow = true;
    for (const [l, s] of [[this.key, 2048], [this.dome, 1024]]) { l.shadow.mapSize.set(s, s); l.shadow.bias = -0.0006; l.shadow.normalBias = 0.03; l.shadow.radius = 1; this.scene.add(l, l.target); }
    this.hemi = new THREE.HemisphereLight(0xffffff, 0xffe0c0, 0.7); this.scene.add(this.hemi);
    this.look = { keyDir: new THREE.Vector3(-0.5, 1, 0.75), keySoft: 0.12, shadowBox: 9, focus: 14, aperture: 0.06, center: new THREE.Vector3(0, 1.5, 0) };
  }
  // update(t) 必须是 t 的纯函数
  frame(t, update, { samples = 8, shutter = 0.5 / 24, seed = 0 } = {}) {
    const r = this.r;
    r.setRenderTarget(this.acc); r.setClearColor(0, 0); r.clear();
    for (let i = 0; i < samples; i++) {
      const o = (i * 7) % samples; // 时间与其他维度去相关
      const st = t + (samples > 1 ? ((o + 0.5) / samples - 0.5) * shutter : 0);
      update(st, i);
      const L = this.look, c = L.center, cam = this.cam;
      const u = halton(i + 1, 2), v = halton(i + 1, 3), a = halton(i + 1, 5), b = halton(i + 1, 7);
      const placed = (l, dir, box) => { dir.normalize(); l.target.position.copy(c); l.position.copy(c).addScaledVector(dir, 40); l.target.updateMatrixWorld(); const s = l.shadow.camera; if (s.right !== box) { s.left = -box; s.right = box; s.top = box; s.bottom = -box; s.near = 1; s.far = 80; s.updateProjectionMatrix(); } };
      const kd = L.keyDir.clone().normalize(); kd.x += (u - 0.5) * 2 * L.keySoft; kd.y += (v - 0.5) * 2 * L.keySoft; const alt = this.altShadow, doK = !alt || i % 2 === 0, doD = !alt || i === 0 || i % 2 === 1; this.key.shadow.autoUpdate = this.dome.shadow.autoUpdate = !alt; if (alt) { this.key.shadow.needsUpdate = doK; this.dome.shadow.needsUpdate = doD; } if (doK) placed(this.key, kd, L.shadowBox); // altShadow：两盏灯的阴影轮流更新，省一半阴影开销
      const ph = ((i + 0.5) / samples + 0.13) * Math.PI * 2 * 0.61803 * samples, rr = Math.sqrt((i + 0.5) / samples) * 0.96;
      if (doD) placed(this.dome, new THREE.Vector3(Math.cos(ph) * rr, Math.sqrt(1 - rr * rr) + 0.05, Math.sin(ph) * rr * 0.9 + 0.25), L.shadowBox * 1.1);
      // 景深 + 亚像素
      cam.updateMatrixWorld(); cam.updateProjectionMatrix();
      const la = a * Math.PI * 2, lr = Math.sqrt(b) * L.aperture * (samples > 3 ? 1 : 0);
      const dx = Math.cos(la) * lr, dy = Math.sin(la) * lr;
      const right = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
      const p0 = cam.position.clone(); cam.position.addScaledVector(right, dx).addScaledVector(up, dy); cam.updateMatrixWorld();
      const hh = Math.tan((cam.fov * Math.PI) / 360) * L.focus, hw = hh * cam.aspect, e = cam.projectionMatrix.elements;
      e[8] += -dx / hw + ((u - 0.5) * 2) / this.w; e[9] += -dy / hh + ((v - 0.5) * 2) / this.h;
      cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
      r.setRenderTarget(this.rt); r.setClearColor(0, 1); r.clear(); r.render(this.scene, cam);
      cam.position.copy(p0);
      this.quad.material = this.mAdd; this.mAdd.uniforms.t.value = this.rt.texture; this.mAdd.uniforms.k.value = 1 / samples;
      r.setRenderTarget(this.acc); r.render(this.qs, this.qc);
    }
    const bl = this.mBlur.uniforms; this.quad.material = this.mBlur;
    bl.t.value = this.acc.texture; bl.th.value = 0.95; bl.d.value.set(3 / this.w * (this.w / 1920) * 1.5, 0); r.setRenderTarget(this.blurA); r.render(this.qs, this.qc);
    bl.t.value = this.blurA.texture; bl.th.value = 0; bl.d.value.set(0, 3 / this.h * (this.h / 1080) * 1.5); r.setRenderTarget(this.blurB); r.render(this.qs, this.qc);
    this.quad.material = this.mOut; this.mOut.uniforms.seed.value = seed % 97; r.setRenderTarget(null); r.render(this.qs, this.qc);
  }
}
