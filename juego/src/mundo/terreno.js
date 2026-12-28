// Terreno: grilla real bicubica x escala vertical + relieve a mano, peñones, senderos tallados y mapa de superficies
import { ALTURAS, SUBIDA, PASARELA, ESCALONES_TIERRA, ESCAPE, SENDERO_NORTE, SENDERO_SUR, PICADAS, CALLE, CRUZ, DECK_MIRADOR, MIRADOR_NORTE, MIRADOR_SUR } from '../datos/mapa.js';
import { clamp, lerp, suave, fbm, vn, curva } from '../util.js';

export const ESCALA_VERTICAL = 1.25;
export const LIM = { x0: -252, x1: 196, z0: -712, z1: 122 };       // alambrados y tranquera
const X0 = -300, Z0 = -760, RES = .5, NX = 1081, NZ = 1881;          // 540 x 940 m a 0,5 m (el borde es decorado)
export const SUP = { bosque: 0, sendero: 1, laja: 2, ripio: 3, roca: 4, madera: 5 };

// ---------- caminos ----------
export const CAMINOS = [
  { id: 'subida', pts: curva(SUBIDA), ancho: 2.1, real: true },
  { id: 'escape', pts: curva(ESCAPE), ancho: 1.3, real: true },
  { id: 'norte', pts: curva(SENDERO_NORTE), ancho: 1.6, real: true },
  { id: 'sur', pts: curva(SENDERO_SUR), ancho: 1.3, real: true },
  ...PICADAS.map((p, i) => ({ id: 'picada' + i, pts: curva(p), ancho: .55, real: false })),
  { id: 'calle', pts: curva(CALLE), ancho: 5.2, real: false, calle: true },
];
export const camino = id => CAMINOS.find(c => c.id === id);
/** playa de estacionamiento : se aplana al final, cuando ya estan los caminos */
export const PLAYA = { x: 6, z: -3.2, r: 13.5 };
// Claros: x, z, radio, aplanado, superficie
export const CLAROS = [
  { x: PLAYA.x, z: PLAYA.z, r: 13.5, pl: .85, s: 'ripio' }, { x: CRUZ[0] + 1, z: CRUZ[1] + 1, r: 11, pl: .8, s: 'sendero', laja: .55 }, { x: DECK_MIRADOR[0] + 2, z: DECK_MIRADOR[1] + 1, r: 5, pl: .7, s: 'sendero' },
  { x: 20, z: -63, r: 2.6, pl: .3, s: 'sendero' }, { x: 60, z: -130.2, r: 2.6, pl: .85, s: 'sendero' }, { x: MIRADOR_SUR[0] + 2, z: MIRADOR_SUR[1] - 2, r: 5.5, pl: .7, s: 'sendero' },
  { x: 53, z: -430, r: 4.5, pl: .5, s: 'bosque' }, { x: MIRADOR_NORTE[0], z: MIRADOR_NORTE[1] + 2, r: 7, pl: .7, s: 'laja' }, { x: 118, z: -470, r: 5.5, pl: .85, s: 'sendero' }, { x: -222, z: -535, r: 9, pl: .9, s: 'bosque' },
  { x: -99, z: -139, r: 5, pl: .5, s: 'laja' }, { x: -24, z: -6, r: 4, pl: .6, s: 'bosque' }, { x: -23, z: -203, r: 4, pl: .6, s: 'sendero' },
];

function base(x, z) { // bicubica Catmull-Rom sobre la grilla real
  const A = ALTURAS, fx = clamp((x - A.x0) / A.paso, 0, A.columnas - 1.0001), fz = clamp((z - A.z0) / A.paso, 0, A.filas - 1.0001), ix = fx | 0, iz = fz | 0, tx = fx - ix, tz = fz - iz;
  const g = (i, j) => A.datos[clamp(j, 0, A.filas - 1)][clamp(i, 0, A.columnas - 1)], cr = (a, b, c, d, t) => b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)));
  const f = j => cr(g(ix - 1, j), g(ix, j), g(ix + 1, j), g(ix + 2, j), tx);
  return cr(f(iz - 1), f(iz), f(iz + 1), f(iz + 2), tz) * ESCALA_VERTICAL;
}
export const bordeNorte = x => -702 + vn(x * .06, 3, 91) * 5 + 14 * Math.exp(-(((x - 44) / 13) ** 2));   // linea del precipicio norte
export const bordeCruz = z => -60.5 + vn(z * .16, 7, 92) * 1.6;

export class Terreno {
  constructor(aviso) { this.aviso = aviso || (() => {}); }
  generar() {
    const H = this.H = new Float32Array(NX * NZ), S = this.S = new Uint8Array(NX * NZ * 4), D = this.D = new Float32Array(NX * NZ).fill(99);
    this.X0 = X0; this.Z0 = Z0; this.RES = RES; this.NX = NX; this.NZ = NZ;
    // 1) grilla + relieve + peñones. base a 2 m y despues lineal (la bicubica es suave)
    const bw = 271, bh = 471, B = new Float32Array(bw * bh); for (let j = 0; j < bh; j++) for (let i = 0; i < bw; i++) B[j * bw + i] = base(X0 + i * 2, Z0 + j * 2);
    for (let j = 0; j < NZ; j++) {
      const z = Z0 + j * RES, bj = Math.min(bh - 2, j >> 2), tj = (j - bj * 4) / 4, cz = bordeCruz(z), ez = suave(-236, -229, z) * (1 - suave(-196, -189, z));
      for (let i = 0; i < NX; i++) {
        const x = X0 + i * RES, bi = Math.min(bw - 2, i >> 2), ti = (i - bi * 4) / 4, k = bj * bw + bi;
        let h = (B[k] * (1 - ti) + B[k + 1] * ti) * (1 - tj) + (B[k + bw] * (1 - ti) + B[k + bw + 1] * ti) * tj;
        const n1 = vn(x * .085, z * .085, 11), n2 = vn(x * .27, z * .27, 12), n3 = vn(x * .8, z * .8, 13);
        h += n1 * .42 + n2 * .15 + n3 * .045;
        let laja = suave(.34, .5, fbm(x * .055, z * .055, 3, 21) + n2 * .10); // lajas pulidas que asoman
        h += laja * (.22 + .05 * n2) - laja * n3 * .035;
        if (ez > 0) { const d = cz - x; if (d > -1) { const c = suave(-.3, 1.9, d) * ez * (1 - suave(10, 58, d)); h -= c * 8.5; laja = Math.max(laja, suave(-2.5, -.5, d) * ez * (1 - suave(5, 9, d))); } }
        if (z < -678) { const d = bordeNorte(x) - z; if (d > -3) { h -= suave(-.2, 2.6, d) * 17 + suave(2, 40, d) * 14; laja = Math.max(laja, suave(-3, -1, d)); h += Math.max(0, 1 - Math.abs(d + 1.4) / 1.6) * (.25 + .5 * vn(x * .7, 5, 33)) * (1 - Math.exp(-(((x - 44) / 5) ** 2))); } }
        const q = j * NX + i; H[q] = h; S[q * 4 + 1] = laja * 255;
      }
    }
    this.aviso(.3);
    // 2) claros
    for (const c of CLAROS) { const h0 = this.altura(c.x, c.z), R = c.r + 5; this.cada(c.x, c.z, R, (q, x, z) => {
      const d = Math.hypot(x - c.x, z - c.z) + vn(x * .5, z * .5, 41) * .9, w = 1 - suave(c.r * .72, R, d); if (w <= 0) return;
      let obj = h0; if (c.x === 9 || c.r === 13) obj = h0; H[q] = lerp(H[q], lerp(H[q], obj, c.pl), w); const s = 1 - suave(c.r * .8, c.r * 1.08, d), v = s * 255;
      if (c.s === 'ripio') { S[q * 4 + 2] = Math.max(S[q * 4 + 2], v); S[q * 4 + 1] *= 1 - s; } else if (c.s === 'sendero') { S[q * 4] = Math.max(S[q * 4], v); if (c.laja) { const l = suave(.0, .3, fbm(x * .22, z * .22, 3, 43)) * c.laja * s; S[q * 4 + 1] = Math.max(S[q * 4 + 1] * (1 - s * .6), l * 255); } else S[q * 4 + 1] *= 1 - s * .7; } else if (c.s === 'laja') S[q * 4 + 1] = Math.max(S[q * 4 + 1], v * (.65 + .35 * vn(x * .6, z * .6, 44)));
      S[q * 4 + 3] = Math.max(S[q * 4 + 3], v); }); }
    // la zanja de la pasarela
    const pas = this.pasarela = curva(PASARELA, .25); const orden = [...CAMINOS].sort((a, b) => (a.calle ? -1 : 0) - (b.calle ? -1 : 0) || (a.real ? 1 : 0) - (b.real ? 1 : 0));
    // 3) tallado de senderos: banquina a nivel con la altura suavizada del eje
    const W = new Float32Array(NX * NZ), W1 = new Float32Array(NX * NZ);
    let hp = 0; for (let k = 0; k < 24; k++) hp += this.altura(PLAYA.x + Math.cos(k * .2618) * 6, PLAYA.z + Math.sin(k * .2618) * 6) / 24; this.playaY = hp; const enPlaya = p => Math.hypot((p[0] - PLAYA.x) * .96, p[1] - PLAYA.z) < PLAYA.r - 1.5 ? hp - (p[1] - PLAYA.z) * .022 - (p[0] - PLAYA.x) * .010 : null, hechos = []; // los cruces: el sendero que llega respeta la altura del que ya esta
    const enCruce = p => { let m = 1.4, h = null; for (const q of hechos) { const d = Math.hypot(q[0] - p[0], q[1] - p[1]); if (d < m) { m = d; h = q[2]; } } return h; };
    /** ninguna subida pasa de la pendiente s: se promedia entre lo mas alto y lo mas bajo que la cumple, saliendo a nivel de la playa */
    const suaviza = (c, h, s) => { const n = h.length, fij = c.pts.map((p, i) => enPlaya(p) ?? (c.calle ? null : enCruce(p))); for (let i = 0; i < n; i++) if (fij[i] !== null) h[i] = fij[i]; const paso = i => Math.hypot(c.pts[i][0] - c.pts[i - 1][0], c.pts[i][1] - c.pts[i - 1][1]) * s; for (const v of [1, -1]) { let a = null; for (let k = 0; k < n; k++) { const i = v > 0 ? k : n - 1 - k, d = k ? paso(v > 0 ? i : i + 1) : 0; if (fij[i] !== null) a = [fij[i], fij[i]]; else if (a) { a[0] -= d; a[1] += d; h[i] = clamp(h[i], a[0], a[1]); } } } const lo = Float32Array.from(h), up = Float32Array.from(h); for (let i = 1; i < n; i++) { lo[i] = Math.max(lo[i], lo[i - 1] - paso(i)); up[i] = Math.min(up[i], up[i - 1] + paso(i)); } for (let i = n - 2; i >= 0; i--) { lo[i] = Math.max(lo[i], lo[i + 1] - paso(i + 1)); up[i] = Math.min(up[i], up[i + 1] + paso(i + 1)); } for (let i = 0; i < n; i++) h[i] = fij[i] !== null ? fij[i] : (lo[i] + up[i]) / 2; };
    for (const c of orden) {
      const n = c.pts.length, h0 = c.pts.map(p => this.altura(p[0], p[1])), hs = new Float32Array(n), v = c.calle ? 14 : c.real ? 5 : 8;
      for (let i = 0; i < n; i++) { let a = 0, b = 0; for (let k = -v; k <= v; k++) { const m = clamp(i + k, 0, n - 1), w = v + 1 - Math.abs(k); a += h0[m] * w; b += w; } hs[i] = a / b; }
      if (c.real || c.calle) suaviza(c, hs, c.calle ? .16 : .17);
      if (c.id === 'subida') { // escalones de tierra: alturas en saltos de 18 cm, con un tronquito en cada uno
        this.troncosEscalon = []; let q = null; for (let i = 0; i < n; i++) { const p = c.pts[i], d = Math.min(...[0, 1].map(k => { const a = ESCALONES_TIERRA[k], b = ESCALONES_TIERRA[k + 1], vx = b[0] - a[0], vz = b[1] - a[1], t = clamp(((p[0] - a[0]) * vx + (p[1] - a[1]) * vz) / (vx * vx + vz * vz)); return Math.hypot(p[0] - a[0] - vx * t, p[1] - a[1] - vz * t); }));
          if (d < 1.2) { const e = Math.round(hs[i] / .18); if (q !== null && e !== q) this.troncosEscalon.push([p[0], p[1], Math.max(e, q) * .18, i]); q = e; hs[i] = lerp(hs[i], e * .18, .85); } else q = null; } }
      if (c.real) for (let i = 0; i < n; i += 2) hechos.push([c.pts[i][0], c.pts[i][1], hs[i]]);
      c.h = hs; const fz = c.real || c.calle ? 1 : .85;
      for (let i = 0; i < n; i++) { const [px, pz] = c.pts[i], ct = Math.abs(h0[i] - hs[i]), R = c.ancho / 2 + (c.calle ? 3.5 : c.real ? 2.1 : 1.1) + (c.real || c.calle ? Math.min(17, Math.max(0, ct - .25) * 3.4) : 0); this.cada(px, pz, R, (q, x, z) => {
        const d = Math.hypot(x - px, z - pz); if (d < D[q] - (c.real || c.calle ? 0 : 0)) D[q] = d;
        const w = (1 - suave(c.ancho * .45, R, d)) * fz; if (w > W[q]) { const a = W[q] > 0 && w < 1 ? (w - W[q]) / Math.max(1e-3, 1 - W[q]) : w; H[q] = lerp(H[q], hs[i] - (c.calle ? 0 : .05), clamp(a)); W[q] = w; if (ct > .6) S[q * 4 + 1] *= 1 - w * .8; }
        const borde = d + vn(x * 1.9, z * 1.9, 51) * .22 + vn(x * .6, z * .6, 52) * .18, s = 1 - suave(c.ancho * .38, c.ancho * .5 + .32, borde);
        if (s > 0) { if (c.calle) { S[q * 4 + 2] = Math.max(S[q * 4 + 2], s * 255); S[q * 4 + 1] *= 1 - s; } else { const k = c.real ? 1 : .62 * suave(-.55, .2, vn(px * .35, pz * .35, 53)); S[q * 4] = Math.max(S[q * 4], s * k * 255); if (c.real) S[q * 4 + 1] *= 1 - s * .55; } }
        S[q * 4 + 3] = Math.max(S[q * 4 + 3], (1 - suave(c.ancho * .5, c.ancho * .5 + 1.2, d)) * (c.real || c.calle ? 255 : 120)); }); }
    }
    // 3b) la playa queda pareja (apenas inclinada para que escurra) y los caminos entran a nivel
    { const { x: cx, z: cz, r } = PLAYA, h0 = hp;
      const al = (x, z) => h0 - (z - cz) * .022 - (x - cx) * .010 + vn(x * .22, z * .22, 47) * .035 + vn(x * .9, z * .9, 48) * .012; this.cada(cx, cz, r + 9, (q, x, z) => { const d = Math.hypot((x - cx) * .96, z - cz) + vn(x * .3, z * .3, 46) * .9, w = (1 - suave(r - .8, r + 7.5, d)) * (1 - W[q] * suave(r - 2.5, r - 1, d)); if (w > 0) H[q] = lerp(H[q], al(x, z), w); const s = 1 - suave(r - 3.4, r - .2, d + vn(x * .8, z * .8, 49) * .8 + vn(x * .23, z * .23, 50) * 1.2); if (S[q * 4 + 2] / 255 > s && d < r + 1 && d > r - 4 && this.calleD(x, z) > 2.6) S[q * 4 + 2] = s * 255; S[q * 4 + 1] *= 1 - w; if (d < r) { const ca = this.calleD(x, z), an = Math.min(Math.hypot(x - 1, z + 15), Math.hypot(x - 2.6, z + 8.4) * 1.1, Math.hypot(x - 6.5, z + 4.5) * .9, Math.hypot(x + 1, z - 1.8) * 1.3), v = suave(-.06, .14, fbm(x * .17 + 5, z * .17, 3, 67) + suave(5, 12, d) * .12 - .02) * suave(2.7, 4.2, ca) * suave(1.8, 3.6, an); S[q * 4 + 2] *= 1 - v; } }); }
    // 4) pasarela: tablero sobre una hondonada
    const yp = pas.map(p => this.altura(p[0], p[1])), np = pas.length; for (let k = 0; k < 60; k++) for (let i = 1; i < np - 1; i++) yp[i] = (yp[i - 1] + yp[i] * 2 + yp[i + 1]) / 4;
    this.pasH = yp.map((y, i) => y + .16); for (let i = 0; i < np; i++) { const s = pas[i][2], w = suave(.6, 3, s) * (1 - suave(pas[np - 1][2] - 3, pas[np - 1][2] - .6, s)); this.cada(pas[i][0], pas[i][1], 2.6, (q, x, z) => { const d = Math.hypot(x - pas[i][0], z - pas[i][1]), o = yp[i] - (1.05 + .25 * vn(x, z, 61)) * w * (1 - suave(1.1, 2.6, d)); if (o < H[q]) H[q] = lerp(H[q], o, .75); S[q * 4] *= 1 - .3 * w * (1 - suave(.8, 1.6, d)); }); }
    this.aviso(.55); this.platillos = [];
    // distancia gruesa al sendero real mas cercano (para saber si estas perdido)
    const cw = this.cw = 136, ch = this.ch = 236; this.L = new Float32Array(cw * ch); const pr = []; for (const c of CAMINOS) if (c.real || c.calle) for (let i = 0; i < c.pts.length; i += 8) pr.push(c.pts[i]);
    for (let j = 0; j < ch; j++) for (let i = 0; i < cw; i++) { let m = 1e9; const x = X0 + i * 4, z = Z0 + j * 4; for (const p of pr) { const d = (p[0] - x) ** 2 + (p[1] - z) ** 2; if (d < m) m = d; } this.L[j * cw + i] = Math.sqrt(m); }
    return this;
  }
  calleD(x, z) { const P = this._ca ??= CAMINOS.find(c => c.calle).pts.filter(p => Math.abs(p[1]) < 60); let m = 1e9; for (const p of P) { const d = (p[0] - x) ** 2 + (p[1] - z) ** 2; if (d < m) m = d; } return Math.sqrt(m); }
  enBanado() { return false; } // el Cerro Amigo es seco: el agua era de otro bosque
  cada(cx, cz, R, f) { const i0 = Math.max(0, Math.ceil((cx - R - X0) / RES)), i1 = Math.min(NX - 1, Math.floor((cx + R - X0) / RES)), j0 = Math.max(0, Math.ceil((cz - R - Z0) / RES)), j1 = Math.min(NZ - 1, Math.floor((cz + R - Z0) / RES)); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) f(j * NX + i, X0 + i * RES, Z0 + j * RES); }
  altura(x, z) { const fx = clamp((x - X0) / RES, 0, NX - 1.001), fz = clamp((z - Z0) / RES, 0, NZ - 1.001), i = fx | 0, j = fz | 0, u = fx - i, v = fz - j, q = j * NX + i, H = this.H; return (H[q] * (1 - u) + H[q + 1] * u) * (1 - v) + (H[q + NX] * (1 - u) + H[q + NX + 1] * u) * v; }
  normal(x, z, e = .5) { const a = this.altura(x - e, z) - this.altura(x + e, z), b = this.altura(x, z - e) - this.altura(x, z + e), l = 1 / Math.hypot(a, 2 * e, b); return [a * l, 2 * e * l, b * l]; }
  distCamino(x, z) { const i = Math.round((x - X0) / RES), j = Math.round((z - Z0) / RES); return i < 0 || j < 0 || i >= NX || j >= NZ ? 99 : this.D[j * NX + i]; }      // hasta ~5 m, cualquier huella
  lejania(x, z) { const i = clamp(Math.round((x - X0) / 4), 0, this.cw - 1), j = clamp(Math.round((z - Z0) / 4), 0, this.ch - 1); return this.L[j * this.cw + i]; }           // metros al sendero real
  /** que hay en el piso: 0 humedad (musgo y helechos), 1 pasto (claros), 2 hojas (1) o agujas de cipres (0), 3 sombra de arboles. Lo usan el suelo y las plantas */
  tip(x, z, c) { const i = clamp(Math.round((x - X0) / 2), 0, 269), j = clamp(Math.round((z - Z0) / 2), 0, 469); return this.tipo[(j * 270 + i) * 4 + c] / 255; }
  splat(x, z, c) { const i = clamp(Math.round((x - X0) / RES), 0, NX - 1), j = clamp(Math.round((z - Z0) / RES), 0, NZ - 1); return this.S[(j * NX + i) * 4 + c] / 255; }
  superficie(x, z) { const r = this.splat(x, z, 2), l = this.splat(x, z, 1), s = this.splat(x, z, 0); if (r > .5) return SUP.ripio; if (l > .5 || this.normal(x, z)[1] < .72) return SUP.roca; return s > .45 ? SUP.sendero : SUP.bosque; }
  // ---- plataformas (tablones) ----
  plataforma(p) { this.platillos.push(p); }  // {x,z,ax,az,(eje) l,w, y0,y1}
  yPasarela(x, z) { const P = this.pasarela; if (x < 71 || x > 79 || z > -214.5 || z < -247.5) return null; let m = 1e9, k = 0; for (let i = 0; i < P.length; i++) { const d = (P[i][0] - x) ** 2 + (P[i][1] - z) ** 2; if (d < m) { m = d; k = i; } } return m < .8 * .8 ? this.pasH[k] : null; }
  suelo(x, z, y = 1e9) { // altura pisable y material
    let h = this.altura(x, z), m = -1; const p = this.yPasarela(x, z); if (p !== null && p <= y + .6 && p > h) { h = p; m = SUP.madera; }
    for (const q of this.platillos) { const dx = x - q.x, dz = z - q.z, u = dx * q.ax + dz * q.az, v = -dx * q.az + dz * q.ax; if (Math.abs(u) < q.l && Math.abs(v) < q.w) { const yy = lerp(q.y0, q.y1, (u + q.l) / (2 * q.l)); if (yy <= y + .6 && yy > h) { h = yy; m = q.m ?? SUP.madera; } } }
    return [h, m < 0 ? this.superficie(x, z) : m];
  }
}
