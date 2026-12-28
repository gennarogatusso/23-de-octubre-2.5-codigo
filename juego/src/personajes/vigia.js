// El Vigia: solo se mueve cuando no lo miras. Alto, flaco, del color de un cipres muerto.
import * as THREE from 'three';
import { malla } from '../mundo/mallas.js';
import { clamp, angDif, acerca } from '../util.js';
export class Vigia {
  constructor(j) { this.j = j; this.on = false; this.expo = 0; this.p = new THREE.Vector3(); this.t = 0; }
  async armar() { const mm = await Promise.all([0, 1, 2].map(i => malla('vigia' + i))), mt = this.j.mats.tri('muerta', 'corteza', [{ s: 0, e: .85, c: [.60, .575, .54], r: 1 }, { s: 0, e: .85, c: [.70, .68, .65] }], { id: 'vigia', ns: 1.1 }); this.m = mm.map(q => { const m = new THREE.Mesh(q.g, mt); m.castShadow = m.receiveShadow = true; m.visible = false; this.j.esc.add(m); return m; }); }
  poner(x, z, pose = 0) { const T = this.j.T, J = this.j.jug.p; this.p.set(x, T.altura(x, z), z); this.pose = pose; this.m.forEach((m, i) => { m.visible = i === pose; m.position.copy(this.p); m.position.y -= .02; m.rotation.set(0, Math.atan2(J.x - x, J.z - z), 0); }); this.on = true; this.visto = 0; this.sinVer = 0; this.sal = .5 + Math.random(); }
  /** busca un tronco para esconderse a distancia ~d del jugador */
  tronco(d0, d1, oculto = true, ang = null) { const { veg, jug, T } = this.j, J = jug.p, L = []; for (const i of veg.cerca_(J.x, J.z, d1)) { const t = veg.X[i], dx = t[0] - J.x, dz = t[2] - J.z, d = Math.hypot(dx, dz); if (d < d0 || t[7] > 4) continue; const a = angDif(Math.atan2(-dx, -dz), jug.yaw), v = Math.abs(a); if (oculto && v < .95) continue; if (ang !== null && Math.abs(angDif(Math.atan2(-dx, -dz), ang)) > .6) continue; L.push([t, d, v + (t[7] >= 3 ? -.6 : 0) + Math.random() * 1.2]); } if (!L.length) return null; L.sort((a, b) => a[2] - b[2]); const [t, d] = L[0], ux = (t[0] - J.x) / d, uz = (t[2] - J.z) / d, s = Math.random() < .5 ? 1 : -1, r = veg.radioDe(t) + .34; return [t[0] - uz * s * r - ux * .12, t[2] + ux * s * r - uz * .12]; }
  aparecer(d0 = 9.5, d1 = 15, oculto = true, ang = null) { const q = this.tronco(d0, d1, oculto, ang); if (!q) return false; this.poner(q[0], q[1], Math.random() < .5 ? 0 : 1); this.vida = 0; this.saltos = 0; this.ex2 = 0; this.exilio = 0; return true; }
  irse() { this.on = false; this.m.forEach(m => m.visible = false); }
  dist() { return Math.hypot(this.p.x - this.j.jug.p.x, this.p.z - this.j.jug.p.z); }
  /** angulo al centro de la vista y si algo lo tapa */
  mirada() { const { jug, veg } = this.j, J = jug.p, dx = this.p.x - J.x, dz = this.p.z - J.z, d = Math.hypot(dx, dz), a = Math.abs(angDif(Math.atan2(-dx, -dz), jug.yaw)); let tapa = 0; for (const i of veg.cerca_((J.x + this.p.x) / 2, (J.z + this.p.z) / 2, d / 2 + .5)) { const t = veg.X[i], k = ((t[0] - J.x) * dx + (t[2] - J.z) * dz) / (d * d); if (k < .05 || k > .93) continue; if (Math.hypot(t[0] - J.x - dx * k, t[2] - J.z - dz * k) < veg.radioDe(t) * .9) tapa = 1; } const luz = (jug.nivel > .2 || this.j.cielo.claro > .15) && d < 15; return { a, d, enCuadro: a < .92 && jug.pitch > -.95 && !tapa && luz, centro: a < .42 && !tapa && luz && Math.abs(jug.pitch) < .8 }; }
  paso(dt) {
    const j = this.j, jug = j.jug; if (!this.on) { this.expo = Math.max(0, this.expo - dt * 1.3); return; } this.vida += dt; const v = this.mirada(); if (v.centro) this.expo += dt * (v.d < 4 ? 1.9 : 1); else this.expo = Math.max(0, this.expo - dt * (v.enCuadro ? .35 : 1.0));
    if (v.enCuadro) { this.sinVer = 0; if (!this.visto) { this.visto = 1; j.alVerVigia?.(v.d); } } else this.sinVer += dt;
    if (jug.tapado > .7 || !jug.prendido) { this.exilio += dt; if (this.exilio > (v.d < 4 ? 4.2 : 2.6) && jug.velo < 1.0) return this.irse(); } else this.exilio = Math.max(0, this.exilio - dt * .5);
    // se mueve solo sin testigos
    this.sal -= dt; if (!v.enCuadro && this.sinVer > .55 && this.sal < 0 && jug.tapado < .5) { const d = v.d; if (d > 3.4) { const obj = Math.max(2.4, d - (2.0 + Math.random() * 2.6) * (j.fotos >= 4 ? 1.2 : 1)), q = this.tronco(Math.max(1.9, obj - 1.4), obj + 1.2, false, null); const el = q && Math.abs(angDif(Math.atan2(-(q[0] - jug.p.x), -(q[1] - jug.p.z)), jug.yaw)) > .95 ? q : null; if (el) { this.poner(el[0], el[1], obj < 4 ? 2 : Math.random() < .5 ? 0 : 1); this.saltos++; j.audio.suena(Math.random() < .5 ? 'crujido_' : 'rama_', { pos: { x: el[0], y: this.p.y + 1.6, z: el[1] }, vol: .5, ref: 2.2, rate: .75 }); } this.sal = 1.5 + Math.random() * 1.8; } }
    if (v.d < 3.6 && !v.enCuadro) { this.cercaT = (this.cercaT || 0) + dt; if (!this.nuca) { this.nuca = true; const b = this.p; j.audio.suena('nuca_', { pos: { x: b.x, y: jug.p.y + 1.75, z: b.z }, vol: .9, ref: 1.2, rev: .1, ocl: false }); } if (this.cercaT > 6.5) return j.atrapado('vigia'); } else { this.cercaT = 0; if (v.d > 5) this.nuca = false; }
    if (this.expo > 6 || v.d < (j.fase === 'escape' ? .8 : 1.05)) return j.atrapado('vigia'); if (v.d > 27 || this.vida > 55 && !v.enCuadro) this.irse();
  }
}
