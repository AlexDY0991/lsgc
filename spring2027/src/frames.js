// 四张定调图
import { THREE, mesh, C, cloth } from './kit.js';
import { Engine } from '/newyear2027/src/core.js';
import { envMap } from '/newyear2027/src/env.js';
import { sheep, nian } from './puppets.js';
import { firework } from './brand.js';
import { stage, put, canvasTape, ribbon } from './sets.js';
export async function build(cv, w, h, name, q) {
  const eng = new Engine(cv, w, h), sc = eng.scene, cam = eng.cam; envMap(eng); const O = eng.mOut.uniforms; O.grain.value = 0; O.bloom.value = 0.12; O.vig.value = 0.1; const L = eng.look; L.keySoft = 0.22; const S = stage(eng);
  if (name === 'cast1' || name === 'cast2') { sc.background = C('#b9a988'); const fl = mesh(new THREE.PlaneGeometry(40, 40), cloth({ color: '#b9a988' })); fl.rotation.x = -Math.PI / 2; sc.add(fl); eng.key.intensity = 2.0; eng.dome.intensity = 1.35; eng.key.color.set('#ffe2b8');
    if (name === 'cast1') { const a = sheep({ seed: 1, head: { lid: [0.42, 0.5] } }); a.position.set(-1.35, 0, 0); const b = sheep({ seed: 2, coat: '#ece5d4', badge: false, cuff: null, head: { face: '#4a3a33', snout: '#6b4c41', wool: '#ede2cc', iris: '#e0a02c', hat: 'white', lid: [0.3, 0.36], blush: '#7a4a3c' } }); b.position.set(0, 0, 0); const c = sheep({ seed: 3, coat: '#c98a2e', kind: 'knit', clothScale: 20, cuff: null, pen: false, badge: false, head: { horn: true, glasses: true, lid: [0.5, 0.42], face: '#d8b48a' }, legs: true }); c.position.set(1.35, 0, 0); sc.add(a, b, c); cam.position.set(0, 1.6, 8.2); cam.lookAt(0, 1.15, 0); cam.fov = 26; L.focus = 7.8; L.aperture = 0.05; L.center.set(0, 1.2, 0); L.shadowBox = 4; }
    else { const n = nian(); sc.add(n); cam.position.set(0, 2.2, 14); cam.lookAt(0, 2.05, 0); cam.fov = 24; L.focus = 13; L.aperture = 0.06; L.center.set(0, 2, 0); L.shadowBox = 5; } }
  if (name === 'wide') { S.wideSet();
    // 柜台 + 演员
    const a = sheep({ seed: 1, clothScale: 38, head: { lid: [0.4, 0.5] }, headRot: [0.04, 0.04, 0.03] }); put(sc, a, 0, 0.42, -0.95, 0, 1.06);
    const b = sheep({ seed: 2, clothScale: 38, coat: '#ece5d4', cuff: null, head: { face: '#4a3a33', snout: '#6b4c41', wool: '#ede2cc', iris: '#e0a02c', hat: 'white', lid: [0.28, 0.36], blush: '#7a4a3c' } }); put(sc, b, -3.6, 0.42, -0.95, 0.1, 1.06);
    const d = sheep({ seed: 3, coat: '#c98a2e', kind: 'knit', clothScale: 20, cuff: null, pen: false, head: { horn: true, glasses: true, lid: [0.46, 0.4], face: '#d8b48a' }, headRot: [0.05, -0.14, -0.04] }); put(sc, d, 3.6, 0.42, -0.95, -0.1, 1.06);
    // 顾客：一只围红围巾的小羊羔
    const k = sheep({ seed: 6, coat: '#efe0c0', kind: 'felt', cuff: null, pen: false, badge: false, collar: false, buttons: '#b3271d', scarf: '#c2301f', legs: true, headAt: [0, 1.7, 0.08], head: { lid: [0.22, 0.22], wool: '#f6eedb', face: '#eccfa8' }, arms: [[[-0.38, 1.05, 0], [-0.6, 0.78, 0.06], [-0.62, 0.52, 0.16]], [[0.38, 1.05, 0], [0.6, 0.78, 0.06], [0.62, 0.52, 0.16]]] }); put(sc, k, -1.85, 0.1, 1.95, 0.3, 0.74);
    // 前景：露出一角的大毛怪
    const n = nian({ jacket: false }); put(sc, n, 4.95, 0, 3.5, -2.5, 0.98); }
  if (name === 'close') { S.closeSet();
    const a = sheep({ seed: 1, head: { lid: [0.34, 0.47], look: [0.02, 0.02] }, headRot: [0.02, 0.05, 0.05], arms: [[[-0.4, 1.08, 0.02], [-0.72, 0.86, 0.3], [-0.5, 0.8, 0.78]], [[0.4, 1.08, 0.02], [0.68, 0.84, 0.3], [0.34, 0.86, 0.8]]] }); put(sc, a, -0.35, 0.44, -0.75, 0.08, 1.06); }
  if (name === 'nian') { await S.tailorSet();
    put(sc, nian({ look: [0.3, 0.12] }), -0.55, 0, 0, 0.06);
    const tl = sheep({ seed: 3, coat: '#c98a2e', kind: 'knit', clothScale: 20, cuff: null, pen: false, badge: false, legs: true, head: { horn: true, glasses: true, lid: [0.42, 0.36], face: '#d8b48a', look: [-0.3, 0] }, headRot: [0.1, -0.25, 0.08], arms: [[[-0.4, 1.08, 0.02], [-0.72, 1.0, 0.25], [-1.0, 0.92, 0.42]], [[0.4, 1.08, 0.02], [0.66, 0.85, 0.2], [0.44, 0.7, 0.56]]] }); put(sc, tl, 2.55, 1.62, -0.1, -0.3, 0.86);
    const tape = canvasTape(); const tp = ribbon([[1.73, 2.3, 0.42], [1.48, 2.18, 0.7], [1.2, 2.27, 0.86], [0.75, 2.38, 0.98], [0.35, 2.33, 1.06], [0.1, 2.0, 1.17], [0.02, 1.5, 1.22], [-0.02, 0.95, 1.2]], 0.075, tape); sc.add(tp);
    const b = sheep({ seed: 2, clothScale: 38, coat: '#ece5d4', badge: false, cuff: null, legs: true, head: { face: '#4a3a33', snout: '#6b4c41', wool: '#ede2cc', iris: '#e0a02c', hat: 'white', lid: [0.3, 0.36], blush: '#7a4a3c', look: [0.15, 0.1] }, headRot: [-0.05, 0.3, -0.05], arms: [[[-0.4, 1.08, 0.02], [-0.64, 0.82, 0.2], [-0.4, 0.72, 0.6]], [[0.4, 1.08, 0.02], [0.72, 1.02, 0.25], [0.96, 0.96, 0.5]]] }); put(sc, b, -3.2, 0.12, 1.2, 0.3, 0.9);  }
  if (name === 'roof') { await S.roofSet();
    for (const [x, y, R, c, k] of [[-10.6, 9.6, 2.3, '#ff6a3c', 1], [-6.6, 5.7, 1.5, '#ffc24a', 2], [5.6, 6.0, 1.6, '#ff6a5a', 3], [11.0, 10.4, 1.9, '#58d0a8', 4], [-12.0, 5.0, 1.3, '#ffc24a', 5]]) { const f = firework(R, c, k, 40); f.position.set(x, y, -12); sc.add(f); }
    const up = (l) => ({ look: [0, 0.22], lid: l });
    put(sc, nian({ roar: true, look: [0, 0.3] }), 0, 0.12, 0, 0, 0.98);
    put(sc, sheep({ seed: 1, clothScale: 38, head: up([0.3, 0.42]), headRot: [-0.12, 0.2, 0.04] }), -3.35, 0.5, 0.4, 0.22, 1.02);
    put(sc, sheep({ seed: 2, clothScale: 38, coat: '#ece5d4', cuff: null, head: { ...up([0.26, 0.32]), face: '#4a3a33', snout: '#6b4c41', wool: '#ede2cc', iris: '#e0a02c', hat: 'white', blush: '#7a4a3c' }, headRot: [-0.1, 0.3, -0.05] }), -5.2, 0.45, 0.1, 0.3, 1.02);
    put(sc, sheep({ seed: 3, coat: '#c98a2e', kind: 'knit', clothScale: 20, cuff: null, pen: false, head: { ...up([0.4, 0.34]), horn: true, glasses: true, face: '#d8b48a' }, headRot: [-0.1, -0.22, -0.04] }), 3.3, 0.5, 0.35, -0.22, 1.02);
    const lb = sheep({ seed: 6, coat: '#efe0c0', kind: 'felt', cuff: null, pen: false, badge: false, collar: false, buttons: '#b3271d', scarf: '#c2301f', legs: true, headAt: [0, 1.7, 0.08], head: { ...up([0.1, 0.1]), wool: '#f6eedb', face: '#eccfa8' }, arms: [[[-0.38, 1.05, 0], [-0.68, 1.2, 0.1], [-0.72, 1.55, 0.12]], [[0.38, 1.05, 0], [0.68, 1.2, 0.1], [0.72, 1.55, 0.12]]] }); put(sc, lb, 1.55, 0.92, 1.62, -0.15, 0.6); }
  return { eng };
}
