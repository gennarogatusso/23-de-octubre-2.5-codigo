// Reloj del juego y posicion real del sol, la luna y las estrellas en El Bolsón (41,96° S, 71,53° O) el 23 de octubre de 2026
import * as THREE from 'three';
import { clamp, lerp, suave, vn } from '../util.js';
const G = Math.PI / 180, LAT = -41.96 * G, LON = -71.53, JD0 = 2461336.5 + 3 / 24; // 0 h local (UTC-3) del 23/10/2026
export const INICIO = 19 * 3600 + 27 * 60; // el sol ya toca la cordillera
const s_ = x => Math.sin(x * G), c_ = x => Math.cos(x * G);
const alHorizonte = (ra, de, lst) => { const H = lst - ra, sa = Math.sin(LAT) * Math.sin(de) + Math.cos(LAT) * Math.cos(de) * Math.cos(H), el = Math.asin(clamp(sa, -1, 1)), az = Math.atan2(-Math.sin(H) * Math.cos(de), Math.sin(de) * Math.cos(LAT) - Math.cos(de) * Math.sin(LAT) * Math.cos(H)); return { el, az, d: new THREE.Vector3(Math.cos(el) * Math.sin(az), Math.sin(el), -Math.cos(el) * Math.cos(az)) }; };
const lstDe = jd => ((280.46061837 + 360.98564736629 * (jd - 2451545) + LON) % 360) * G;
const ecl = (lam, bet) => { const e = 23.436 * G; return [Math.atan2(Math.sin(lam) * Math.cos(e) - Math.tan(bet) * Math.sin(e), Math.cos(lam)), Math.asin(Math.sin(bet) * Math.cos(e) + Math.cos(bet) * Math.sin(e) * Math.sin(lam))]; };
export function sol(seg) { const jd = JD0 + seg / 86400, n = jd - 2451545, L = 280.46 + .9856474 * n, g = 357.528 + .9856003 * n; return alHorizonte(...ecl((L + 1.915 * s_(g) + .02 * s_(2 * g)) * G, 0), lstDe(jd)); }
export function luna(seg) { const jd = JD0 + seg / 86400, d = jd - 2451545, L = 218.316 + 13.176396 * d, M = 134.963 + 13.064993 * d, F = 93.272 + 13.22935 * d, D = 297.85 + 12.190749 * d, Ms = 357.529 + .98560028 * d; const lam = L + 6.289 * s_(M) + 1.274 * s_(2 * D - M) + .658 * s_(2 * D) + .214 * s_(2 * M) - .186 * s_(Ms) - .114 * s_(2 * F), bet = 5.128 * s_(F) + .281 * s_(M + F) + .278 * s_(M - F) + .173 * s_(2 * D - F); return alHorizonte(...ecl(lam * G, bet * G), lstDe(jd)); }
/** gira de coordenadas ecuatoriales a las del juego (x este, y arriba, z sur) */
export function giroCielo(seg, m = new THREE.Matrix3()) { const t = lstDe(JD0 + seg / 86400), f = (ra, de) => alHorizonte(ra, de, t).d, x = f(0, 0), y = f(Math.PI / 2, 0), z = f(0, Math.PI / 2); return m.set(x.x, y.x, z.x, x.y, y.y, z.y, x.z, y.z, z.z); }

/** elevacion de la cordillera en el horizonte (radianes) segun azimut; la usa el dibujo de las montañas y la salida y puesta del sol */
export class Tiempo {
  constructor() { this.seg = INICIO; this.vel = 1; this.fijo = false; this.act(); }
  act() { this.s = sol(this.seg); this.l = luna(this.seg); this.elS = this.s.el / G; this.elL = this.l.el / G; this.osc = 1 - suave(-8.5, -2.2, this.elS); this.dia = suave(-6, 6, this.elS); const f = this.s.d.dot(this.l.d); this.fase = (1 - f) / 2; }
  ritmo() { const e = this.elS; if (this.seg % 86400 > 43200) return e > 12 ? lerp(24, 110, suave(12, 22, e)) : e > -10 ? 24 : 16; return e < -9 ? 16 : e < 8 ? 10 : lerp(10, 110, suave(8, 16, e)); } // la tarde cae rapido: noche cerrada en unos 4 minutos
  paso(dt, k = null) { this.seg += dt * (k ?? this.ritmo()); this.act(); }
  /** cuanto tapan la luna las nubes: 0 despejada, 1 tapada */
  tapa() { const t = this.seg / 1500; return suave(-.12, .30, vn(t, 3.3, 5) * .8 + vn(t * 2.7, 8.1, 6) * .35 + .04); }
}
