import { THREE } from './core.js';
// 柔光箱环境，给缎面和金属反射
export function envMap(e, warm = 0xfff0dc) {
  const s = new THREE.Scene(); s.background = new THREE.Color(0xb9aca0); const b = (c, i, x, y, z, w, h) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  b(warm, 5, -6, 7, 5, 6, 5); b(0xffffff, 2.4, 7, 4, 4, 3, 7); b(0xffd9b0, 1.6, 0, 3, -8, 12, 3); b(0x5a4638, 0.6, 0, -6, 0, 20, 20); b(0xffffff, 3, 0, 10, 0, 8, 2);
  const p = new THREE.PMREMGenerator(e.r); e.scene.environment = p.fromScene(s, 0.03).texture; e.r.setRenderTarget(null);
}
