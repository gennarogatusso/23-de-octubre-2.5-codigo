// Colisiones 2D con hash espacial: circulos y segmentos
import { clamp } from '../util.js';
const C = 10;
export class Colisiones {
  constructor() { this.h = new Map(); }
  _k(x, z) { return (Math.floor((x + 400) / C) << 10) | Math.floor((z + 900) / C); }
  _put(o, x0, z0, x1, z1) { for (let i = Math.floor((x0 + 400) / C); i <= Math.floor((x1 + 400) / C); i++) for (let j = Math.floor((z0 + 900) / C); j <= Math.floor((z1 + 900) / C); j++) { const k = (i << 10) | j; (this.h.get(k) || this.h.set(k, []).get(k)).push(o); } return o; }
  circ(x, z, r, h = 9) { return this._put({ x, z, r, h, on: true }, x - r - .5, z - r - .5, x + r + .5, z + r + .5); }
  /** ba, bb: altura (absoluta) de la panza en cada punta; si pasas agachado por debajo, no choca */
  seg(a, b, r = .08, h = 1.2, ba = null, bb = null) { return this._put({ a, b, r, h, ba, bb, on: true }, Math.min(a[0], b[0]) - .6, Math.min(a[1], b[1]) - .6, Math.max(a[0], b[0]) + .6, Math.max(a[1], b[1]) + .6); }
  caja(x, z, hx, hz, rot = 0, h = 2) { const c = Math.cos(rot), s = Math.sin(rot), p = [[-hx, -hz], [hx, -hz], [hx, hz], [-hx, hz]].map(([u, v]) => [x + u * c + v * s, z - u * s + v * c]), out = []; for (let i = 0; i < 4; i++) out.push(this.seg(p[i], p[(i + 1) % 4], .05, h)); return out; }
  resolver(p, r, y = 0, alto = 9) { this.techo = false; let t = false; for (let it = 0; it < 2; it++) { const l = this.h.get(this._k(p.x, p.z)); if (!l) return t; for (const o of l) { if (!o.on) continue; let cx, cz; if (o.a) { const vx = o.b[0] - o.a[0], vz = o.b[1] - o.a[1], q = clamp(((p.x - o.a[0]) * vx + (p.z - o.a[1]) * vz) / (vx * vx + vz * vz + 1e-9)); cx = o.a[0] + vx * q; cz = o.a[1] + vz * q; if (o.ba !== null) { const pz = o.ba + (o.bb - o.ba) * q - y; if (pz > alto) { if (pz < 1.80 && Math.hypot(p.x - cx, p.z - cz) < r + o.r + .1) this.techo = true; continue; } if (Math.hypot(p.x - cx, p.z - cz) < r + o.r + .12) this.bajo = pz; } } else { cx = o.x; cz = o.z; } const dx = p.x - cx, dz = p.z - cz, R = r + o.r, d2 = dx * dx + dz * dz; if (d2 < R * R) { const d = Math.sqrt(d2) || 1e-4; p.x = cx + dx / d * R; p.z = cz + dz / d * R; t = true; } } } return t; }
}
