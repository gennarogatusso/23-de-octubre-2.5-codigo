// El joven: malla unica con esqueleto; tiembla de espaldas, gira la cabeza y corre en cuatro patas
import * as THREE from 'three';
import { malla, conHuesos, glb } from '../mundo/mallas.js';
import { acerca, clamp, lerp, suave, vn } from '../util.js';
export const matJoven = mats => mats.tri('piel', 'tela', [{ s: 0, e: 2.1, c: [.98, .95, .92], r: .9 }, { s: 1, e: 3.2, c: [2.5, 2.25, 1.85], r: 1 }, { s: 1, e: 3.4, c: [1.0, 1.1, 1.45], r: 1 }, { s: 0, e: 7, c: [.028, .021, .016], r: .62, plano: .6 }], { id: 'joven', ns: .8 });
export class Joven {
  constructor(j) { this.j = j; this.on = false; this.t = 0; }
  async armar() { const p = await glb('joven'); if (p) { this.m = p.scene; this.m.h = null; } else this.m = conHuesos(await malla('joven'), matJoven(this.j.mats)); this.g = new THREE.Group(); this.g.add(this.m); this.g.visible = false; this.j.esc.add(this.g); this.c = new THREE.Mesh((await malla('colgado')).g, matJoven(this.j.mats)); this.c.castShadow = this.c.receiveShadow = true; }
  poner(x, y, z, yaw) { this.on = true; this.g.visible = true; this.g.position.set(x, y, z); this.yaw = yaw; this.g.rotation.set(0, yaw, 0); this.modo = 'quieto'; this.t = 0; this.giroC = 0; this.f = 0; this.pose(0); }
  quitar() { this.on = false; this.g.visible = false; }
  pose(dt) { const h = this.m.h; if (!h) return; this.t += dt; const t = this.t, tr = (s, a) => vn(t * 11, s) * a, R = (b, x, y = 0, z = 0) => h[b].rotation.set(x, y, z);
    if (this.modo === 'corre') { this.f += dt * 2.75; const f = this.f * Math.PI * 2, s = Math.sin(f), c = Math.cos(f); this.m.position.y = .03 + .085 * Math.sin(f + .6) + .05; this.m.rotation.x = .10 * Math.sin(f + 1.2); R('torso', .30 * s); R('pecho', .26 * s); R('cuello', -.25 * s - .15); R('cabeza', -.18 * s - .1, .1 * Math.sin(f * .5)); for (const [n, d] of [['I', 0], ['D', .55]]) { const a = Math.sin(f + d), b = Math.cos(f + d); R('brazo' + n, -.75 * a - .15, 0, 0); R('ante' + n, .55 * Math.max(0, b) - .10); R('mano' + n, .5 * a); const a2 = Math.sin(f + 2.6 + d * .8), b2 = Math.cos(f + 2.6 + d * .8); R('muslo' + n, -.55 * a2 + .25, 0, 0); R('pierna' + n, .55 * Math.max(0, b2) - .55 * Math.max(0, -a2)); R('pie' + n, .5 * a2); } }
    else { this.m.position.y = 0; this.m.rotation.x = 0; const r = Math.sin(t * 3.4) * .018; R('torso', r + tr(1, .012)); R('pecho', r * 1.3 + tr(2, .018), tr(3, .014), tr(4, .014)); const g = this.giroC; R('cuello', tr(5, .02) + .15 * g, g * .95, 0); R('cabeza', tr(6, .035) + .10 * (1 - g), g * 1.35 + tr(7, .04), g * .28); for (const n of ['I', 'D']) { R('brazo' + n, tr(8, .012)); R('ante' + n, tr(9, .015)); } } }
}
