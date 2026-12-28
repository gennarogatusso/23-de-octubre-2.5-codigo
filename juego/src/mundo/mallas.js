// Carga las mallas organicas (SDF) y arma SkinnedMesh; si el usuario puso su .glb, usa ese
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const B = import.meta.env?.BASE_URL ?? './', cache = {};
export async function malla(n) {
  if (cache[n]) return cache[n]; const b = await (await fetch(`${B}mallas/${n}.bin`)).arrayBuffer(), L = new Uint32Array(b, 0, 1)[0], j = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, L))); let o = 4 + L; const N = j.n, g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b, o, N * 3), 3)); o += N * 12; g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(b, o, N * 4), 4, true)); const nn = g.attributes.normal; g.setAttribute('normal', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(nn.array, 4), 3, 0, true)); o += N * 4; g.setAttribute('aDat', new THREE.BufferAttribute(new Uint8Array(b, o, N * 4), 4, true)); o += N * 4;
  if (j.huesos.length) { g.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint8Array(b, o, N * 4), 4)); o += N * 4; g.setAttribute('skinWeight', new THREE.BufferAttribute(new Uint8Array(b, o, N * 4), 4, true)); o += N * 4; }
  if (j.uv) { g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(b, o, N * 2), 2)); o += N * 8; }
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(b, o, j.t * 3), 1)); g.computeBoundingSphere(); return cache[n] = { g, huesos: j.huesos, j };
}
/** planta escaneada: se mece mas cuanto mas arriba */
export async function mallaPlanta(n, k = 1, alto = 0) { const { g } = await malla(n), P = g.attributes.position, w = new Float32Array(P.count); g.computeBoundingBox(); const h = alto || g.boundingBox.max.y || 1; for (let i = 0; i < P.count; i++) w[i] = Math.max(0, P.getY(i) / h) ** 1.35 * k; g.setAttribute('aViento', new THREE.BufferAttribute(w, 1)); return g; }
/** arbol exportado: agrega el peso del viento segun la altura */
export async function mallaArbol(n, alto, hoja) { const { g } = await malla(n), P = g.attributes.position, w = new Float32Array(P.count); if (!hoja && !g.enterrado) { g.enterrado = 1; for (let i = 0; i < P.count; i++) if (P.getY(i) < .02 && Math.hypot(P.getX(i), P.getZ(i)) < .6) P.setY(i, -.7); g.computeBoundingSphere(); } /* el tronco sigue bajo tierra: en pendiente no queda en el aire */ for (let i = 0; i < P.count; i++) { const y = Math.max(0, P.getY(i)) / alto, r = Math.hypot(P.getX(i), P.getZ(i)) / alto; w[i] = hoja ? .35 + .85 * y : Math.min(1, y ** 1.6 * .55 + r * 1.1); } g.setAttribute('aViento', new THREE.BufferAttribute(w, 1)); return g; }
export function conHuesos({ g, huesos }, mat) {
  const m = new THREE.SkinnedMesh(g, mat), H = huesos.map(h => { const b = new THREE.Bone(); b.name = h.n; return b; }), por = {}; huesos.forEach((h, i) => { const p = h.p >= 0 ? huesos[h.p].pos : [0, 0, 0]; H[i].position.set(h.pos[0] - p[0], h.pos[1] - p[1], h.pos[2] - p[2]); if (h.p >= 0) H[h.p].add(H[i]); por[h.n] = H[i]; }); huesos.forEach((h, i) => { if (h.p < 0) m.add(H[i]); });
  m.updateMatrixWorld(true); m.bind(new THREE.Skeleton(H)); m.castShadow = m.receiveShadow = true; m.h = por; m.base = Object.fromEntries(Object.entries(por).map(([k, b]) => [k, b.position.clone()])); m.boundingSphere = new THREE.Sphere(g.boundingSphere.center.clone(), g.boundingSphere.radius * 1.35); return m;
}
export async function glb(n) { // modelo propio en public/models
  try { const r = await fetch(`${B}models/${n}.glb`, { method: 'HEAD' }); if (!r.ok || (r.headers.get('content-type') || '').includes('text/html')) return null; const q = await new GLTFLoader().loadAsync(`${B}models/${n}.glb`); q.scene.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); return q; } catch { return null; }
}
