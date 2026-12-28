// Geometria de cipreses vivos y muertos, arbolitos de hoja ancha y matorral (todo por codigo)
import * as THREE from 'three';
import { azar, clamp, TAU, vn } from '../util.js';

export class Malla { // acumulador de geometria con uv y peso de viento
  constructor() { this.p = []; this.n = []; this.u = []; this.w = []; this.i = []; }
  v(x, y, z, nx, ny, nz, u, v, w = 0) { this.p.push(x, y, z); this.n.push(nx, ny, nz); this.u.push(u, v); this.w.push(w); return this.p.length / 3 - 1; }
  geo() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.u, 2)); g.setAttribute('aViento', new THREE.Float32BufferAttribute(this.w, 1)); g.setIndex(this.p.length / 3 > 65535 ? new THREE.Uint32BufferAttribute(this.i, 1) : new THREE.Uint16BufferAttribute(this.i, 1)); return g; }
}
const V = (x, y, z) => new THREE.Vector3(x, y, z), _a = V(), _b = V(), _c = V();
/** tubo a lo largo de puntos [{p:Vector3,r}] */
export function tubo(m, pts, seg, { rep = 1, esc = 1.2, w0 = 0, w1 = 0, v0 = 0, tapa = false, lob = null } = {}) {
  const n = pts.length, base = m.p.length / 3; let d = V(), x = V(1, 0, 0), y = V(), v = v0;
  for (let j = 0; j < n; j++) {
    d.copy(pts[Math.min(n - 1, j + 1)].p).sub(pts[Math.max(0, j - 1)].p).normalize(); if (Math.abs(d.dot(x)) > .9) x.set(0, 0, 1); x.addScaledVector(d, -x.dot(d)).normalize(); y.crossVectors(d, x); if (j) v += pts[j].p.distanceTo(pts[j - 1].p) / esc; const w = w0 + (w1 - w0) * (j / (n - 1)) ** 1.5;
    for (let i = 0; i <= seg; i++) { const a = i / seg * TAU, k = lob ? lob(a, j / (n - 1), pts[j].p.y) : 1, c = Math.cos(a), s = Math.sin(a), r = pts[j].r * k; const nx = x.x * c + y.x * s, ny = x.y * c + y.y * s, nz = x.z * c + y.z * s; m.v(pts[j].p.x + nx * r, pts[j].p.y + ny * r, pts[j].p.z + nz * r, nx, ny, nz, i / seg * rep, v, w); }
  }
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < seg; i++) { const a = base + j * (seg + 1) + i, b = a + seg + 1; m.i.push(a, a + 1, b, a + 1, b + 1, b); }
  if (tapa) for (const e of [0, n - 1]) { const q = pts[e], o = e ? 1 : -1; d.copy(pts[e ? n - 1 : 1].p).sub(pts[e ? n - 2 : 0].p).normalize().multiplyScalar(o); const c = m.v(q.p.x, q.p.y, q.p.z, d.x, d.y, d.z, .5, .5, 0), r0 = base + e * (seg + 1), s0 = m.p.length / 3; for (let i = 0; i <= seg; i++) { const k = (r0 + i) * 3; m.v(m.p[k], m.p[k + 1], m.p[k + 2], d.x, d.y, d.z, .5 + .45 * Math.cos(i / seg * TAU), .5 + .45 * Math.sin(i / seg * TAU), 0); } for (let i = 0; i < seg; i++) e ? m.i.push(c, s0 + i, s0 + i + 1) : m.i.push(c, s0 + i + 1, s0 + i); }
}
/** tarjeta de follaje doblada. cel = celda del atlas [col,fila] */
export function hoja(m, o, d, arr, L, A, cel, { dob = .15, vol = null, w0 = .3, w1 = 1, seg = 2 } = {}) {
  const lado = V().crossVectors(d, arr).normalize(), nor = V().crossVectors(lado, d).normalize(), b = m.p.length / 3, e = .004, u0 = cel[0] / 4 + e, u1 = (cel[0] + 1) / 4 - e, vb = 1 - (cel[1] + 1) / 4 + e, vt = 1 - cel[1] / 4 - e;
  for (let j = 0; j <= seg; j++) { const t = j / seg, c = o.clone().addScaledVector(d, L * t).addScaledVector(nor, -dob * L * t * t); const n = nor.clone().addScaledVector(d, dob * 2 * t).normalize(); if (vol) { _a.copy(c).sub(vol).normalize(); n.lerp(_a, .55).normalize(); }
    for (let i = 0; i < 2; i++) { const s = i ? .5 : -.5; m.v(c.x + lado.x * s * A, c.y + lado.y * s * A, c.z + lado.z * s * A, n.x, n.y, n.z, i ? u1 : u0, vb + (vt - vb) * t, w0 + (w1 - w0) * t); } }
  for (let j = 0; j < seg; j++) { const a = b + j * 2; m.i.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
}
const perfil = (y, h, r0) => r0 * (Math.max(0, 1 - y / h) ** .85 * .97 + .03) + r0 * .75 * Math.exp(-y / .3) + r0 * .25 * Math.exp(-y / 1.1);

const DE_COSTADO = [[0, 2], [2, 2], [3, 2]];
/** ciprés. o: {h, r0, desde (altura de copa), hasta, ramas, muerto, punta (seca), lod} */
export function cipres(sem, o) {
  const r = azar(sem), M = new Malla(), F = new Malla(), alto = o.lod === 0, H = o.h, f1 = r() * 6, f2 = r() * 6, f3 = r() * 6, cur = r.r(-.25, .25), cur2 = r.r(-.25, .25);
  const eje = y => V(cur * Math.sin(y / H * 2.6) * (y / H) * 1.6 + vn(y * .5, sem) * .05, y, cur2 * Math.sin(y / H * 2.1 + 1) * (y / H) * 1.6 + vn(y * .5, sem + 9) * .05), rad = y => perfil(y, H, o.r0), top = o.corte ?? H;
  const seg = alto ? 18 : 7, nh = alto ? 26 : 9, pts = []; for (let j = 0; j <= nh; j++) { const y = -.35 + (top + .35) * (j / nh) ** 1.45; pts.push({ p: eje(y), r: rad(Math.max(0, y)) * (o.corte && j === nh ? .5 : 1) }); }
  const lob = (a, t, y) => { const k = .20 * Math.exp(-Math.max(0, y) / 1.3) + .055; return 1 + k * (Math.sin(a * 3 + f1 + y * .12) * .55 + Math.sin(a * 5 + f2 - y * .2) * .35 + Math.sin(a * 9 + f3 + y * .3) * .22) + (alto ? .03 * vn(a * 5, y * 2, sem) : 0); };
  tubo(M, pts, seg, { rep: Math.max(1, Math.round(TAU * o.r0 / .62)), esc: 1.15, w0: 0, w1: o.muerto ? .25 : .5, lob });
  if (alto) for (let i = 0; i < 5; i++) { // raices que asoman
    const a = i * 1.26 + r() * .8, L = r.r(.5, 1.25), q = []; for (let k = 0; k <= 5; k++) { const t = k / 5, d = o.r0 * .8 + L * t; q.push({ p: V(Math.cos(a + t * r.r(-.4, .4)) * d, .08 - t ** 1.35 * .66 + .02 * Math.sin(k * 2), Math.sin(a + t * .3) * d), r: o.r0 * .34 * (1 - t * .75) }); } tubo(M, q, 6, { rep: 1, esc: 1.1 }); }
  if (o.corte && alto) for (let i = 0; i < 9; i++) { const a = i / 9 * TAU, p = eje(top), k = rad(top) * .42; tubo(M, [{ p: p.clone().add(V(Math.cos(a) * k, -.25, Math.sin(a) * k)), r: k * .5 }, { p: p.clone().add(V(Math.cos(a) * k * .8, r.r(.15, .75), Math.sin(a) * k * .8)), r: .004 }], 4, { esc: 1 }); }
  const rama = (y, a, L, el, rr, frondas, seca) => {
    const o0 = eje(y), d = V(Math.cos(a) * Math.cos(el), Math.sin(el), Math.sin(a) * Math.cos(el)), n = alto ? 5 : 3, q = [], cae = seca ? r.r(-.1, .12) : r.r(.05, .22); for (let k = 0; k < n; k++) { const t = k / (n - 1); q.push({ p: o0.clone().addScaledVector(d, rad(y) * .6 + L * t).add(V(0, -cae * L * t * t + (seca ? 0 : .10 * L * t ** 3), 0)).add(V(vn(t * 3, y, 5) * .08 * L * t, 0, vn(t * 3, y, 6) * .08 * L * t)), r: Math.max(.004, rr * (1 - t * .85)) }); }
    if (alto || rr > .012) tubo(M, q, alto ? 5 : 3, { rep: 1, esc: 1.1, w0: .02, w1: seca ? .35 : .8 });
    const en = t => { const f = t * (n - 1), k = Math.min(n - 2, f | 0); return q[k].p.clone().lerp(q[k + 1].p, f - k); }, vol = eje(y - .4);
    for (let k = 0; k < frondas; k++) {
      const t = seca ? r.r(.25, 1) : .22 + .78 * (k + r() * .8) / frondas, lado = k % 2 ? 1 : -1, a2 = a + lado * (seca ? r.r(.2, 1.1) : r.r(.25, .95) * (1.15 - t * .7)), e2 = el * .4 + (seca ? r.r(-.5, .6) : r.r(-.34, .16) - .05), dd = V(Math.cos(a2) * Math.cos(e2), Math.sin(e2), Math.sin(a2) * Math.cos(e2)), g = seca ? r.r(.35, .8) : (alto ? r.r(.66, 1.02) : r.r(.95, 1.4)) * (.75 + .35 * (1 - t)) * (o.fr ?? 1);
      const up = V(r.r(-.45, .45), 1, r.r(-.45, .45)).normalize(); if (seca) up.set(r.r(-1, 1), r.r(-.4, 1), r.r(-1, 1)).normalize();
      hoja(F, en(clamp(t)), dd, up, g, g * (seca ? .95 : .92), seca ? [3, 0] : r() < .035 ? [2, 3] : r() < .25 ? [1, 3] : [r.i(3), 0], { dob: seca ? .05 : r.r(.10, .34), vol: seca ? null : vol, w0: .4 + t * .5, w1: 1.1 + t * .5, seg: alto ? 2 : 1 });
      if (!seca && r() < (alto ? .62 : .5)) { const la = V().crossVectors(dd, up).normalize().multiplyScalar(r() < .5 ? 1 : -1).addScaledVector(up, r.r(-.35, .35)).normalize(); hoja(F, en(clamp(t * .96)), dd, la, g * r.r(.8, 1), g * .74, DE_COSTADO[r.i(3)], { dob: r.r(-.12, .12), vol, w0: .4 + t * .5, w1: 1.1 + t * .5, seg: 1 }); } // la misma rama vista de costado: da cuerpo a la copa
    }
    if (alto && r() < (seca ? .5 : .22)) { const p = en(r.r(.2, .85)), g = r.r(.25, .7); for (let k = 0; k < 2; k++) { const b = r() * 6; hoja(F, p.clone().add(V(0, -g, 0)), V(0, 1, 0), V(Math.cos(b), 0, Math.sin(b)), g, g * .55, [0, 3], { dob: 0, w0: 1.6, w1: .5, seg: 1 }); } } // barba de monte
  };
  const n = alto ? o.ramas : Math.round(o.ramas * .45); let a = r() * 6;
  for (let i = 0; i < n; i++) { a += 2.399 + r.r(-.35, .35); const t = (i + r() * .7) / n, y = o.desde + ((o.hasta ?? H * .97) - o.desde) * t; if (y > top - .1) continue; const forma = o.muerto ? 1 : Math.sin(clamp(.18 + t * .95) * Math.PI) ** .7; const L = (o.muerto ? r.r(.35, 1.5) * (1 - t * .55) : (o.L ?? 1.7) * (1 - t * .78) * (.55 + .45 * forma) * r.r(.7, 1.2)); const seca = o.muerto || (o.punta && t > o.punta); rama(y, a, L * (seca && !o.muerto ? .6 : 1), o.muerto ? r.r(-.35, .5) : r.r(-.12, .38) + t * .35, (o.muerto ? .016 : .021) * (1 - t * .6) * (o.r0 / .2) ** .5, seca ? r.i(3) + 1 : Math.round((alto ? 7 : 4) * (o.den ?? 1) * (.6 + .4 * L / 1.7)), seca); }
  if (o.desde > 1.4 && !o.muerto) for (let i = 0; i < (alto ? 16 : 5); i++) rama(r.r(.9, o.desde), r() * 6, r.r(.25, 1.0), r.r(-.3, .3), .011, r.i(3), true); // ramas bajas secas
  return { tronco: M.geo(), hojas: F.geo(), radio: o.r0 * 1.25, alto: H };
}
/** arbolito de hoja ancha con varios pies */
export function arbolito(sem, cel, lod, h = 4.2) {
  const r = azar(sem), M = new Malla(), F = new Malla(), alto = lod === 0;
  for (let s = 0; s < 3; s++) { const a = s * 2.1 + r(), q = [], n = alto ? 8 : 4, inc = r.r(.12, .32), hh = h * r.r(.7, 1); for (let k = 0; k <= n; k++) { const t = k / n; q.push({ p: V(Math.cos(a) * (.05 + inc * hh * t) + vn(t * 4, s, sem) * .16, -.2 + (hh + .2) * t, Math.sin(a) * (.05 + inc * hh * t) + vn(t * 4, s + 5, sem) * .16), r: .062 * (1 - t * .85) }); } tubo(M, q, alto ? 7 : 4, { rep: 1, esc: 1, w0: 0, w1: .7 });
    const m = alto ? 34 : 9; for (let k = 0; k < m; k++) { const t = r.r(.28, 1), f = t * n, i = Math.min(n - 1, f | 0), p = q[i].p.clone().lerp(q[i + 1].p, f - i), b = r() * 6.28, e = r.r(-.15, .8), d = V(Math.cos(b) * Math.cos(e), Math.sin(e), Math.sin(b) * Math.cos(e)), L = (alto ? r.r(.5, .95) : 1.5); if (alto && k % 2) tubo(M, [{ p, r: .011 }, { p: p.clone().addScaledVector(d, L * .5), r: .005 }], 3, { w0: .3, w1: .9 }); hoja(F, p.clone().addScaledVector(d, L * .3 * (k % 2)), d, V(r.r(-.6, .6), 1, r.r(-.6, .6)).normalize(), L, L * .8, cel, { dob: r.r(.05, .3), vol: p, w0: .5, w1: 1.2, seg: alto ? 2 : 1 }); } }
  return { tronco: M.geo(), hojas: F.geo(), radio: .16, alto: h };
}
/** arrayan: varios troncos canela que salen juntos, se tuercen y se abren arriba. hj: ramitas con hoja (celda del atlas) */
export function arrayan(sem, lod, h = 7) {
  const r = azar(sem), M = new Malla(), F = new Malla(), alto = lod === 0, pies = 4 + r.i(3), a0 = r() * 6.28;
  for (let s = 0; s < pies; s++) {
    const a = a0 + s * TAU / pies + r.r(-.4, .4), hh = h * r.r(.72, 1.05), inc = r.r(.10, .30), r0 = r.r(.075, .15), q = [], n = alto ? 14 : 6, gi = r.r(-1.2, 1.2); for (let k = 0; k <= n; k++) { const t = k / n, d = .10 + r0 * .8 + inc * hh * t ** 1.25, b = a + gi * t * .55; q.push({ p: V(Math.cos(b) * d + vn(t * 4.5, s, sem) * .20 * t ** .5, -.25 + (hh + .25) * t, Math.sin(b) * d + vn(t * 4.5, s + 5, sem) * .20 * t ** .5), r: r0 * (1 - t * .86) * (1 + .5 * Math.exp(-t * 14)) }); }
    tubo(M, q, alto ? 11 : 5, { rep: 1, esc: 2.0, w0: 0, w1: .6, lob: alto ? (x, t, y) => 1 + .10 * Math.sin(x * 2 + s) + .07 * vn(x * 1.6, y * 2.2, sem) : null });
    const ra = alto ? 13 : 5; for (let k = 0; k < ra; k++) { const t = .30 + .68 * (k + r() * .7) / ra, f = t * n, i = Math.min(n - 1, f | 0), p = q[i].p.clone().lerp(q[i + 1].p, f - i), b = a + r.r(-1.9, 1.9), e = r.r(.05, .85), L = h * r.r(.12, .24) * (1.25 - t * .5), d = V(Math.cos(b) * Math.cos(e), Math.sin(e), Math.sin(b) * Math.cos(e)), rq = []; for (let j = 0; j <= 3; j++) { const u = j / 3; rq.push({ p: p.clone().addScaledVector(d, L * u).add(V(0, .12 * L * u * u, 0)), r: Math.max(.004, r0 * .30 * (1 - t * .6) * (1 - u * .85)) }); } if (alto) tubo(M, rq, 5, { rep: 1, esc: 2, w0: .3, w1: .9 });
      const m = alto ? 10 : 4; for (let j = 0; j < m; j++) { const u = .2 + .8 * j / (m - 1), o = p.clone().addScaledVector(d, L * u), b2 = b + r.r(-1.3, 1.3), e2 = r.r(-.35, .7), dd = V(Math.cos(b2) * Math.cos(e2), Math.sin(e2), Math.sin(b2) * Math.cos(e2)), g = (alto ? r.r(.55, .9) : r.r(1.1, 1.5)); hoja(F, o, dd, V(r.r(-.7, .7), 1, r.r(-.7, .7)).normalize(), g, g * .95, [3, 1], { dob: r.r(.02, .3), vol: p, w0: .5, w1: 1.2, seg: alto ? 2 : 1 }); } }
  }
  return { tronco: M.geo(), hojas: F.geo(), radio: .42, alto: h };
}
/** mata: tarjetas desde la base */
export function mata(sem, cel, { n = 16, alto = 1.1, ancho = .8, ab = .7, seg = 2, tallos = 5, ras = false } = {}) {
  const r = azar(sem), M = new Malla(), F = new Malla();
  for (let k = 0; k < tallos; k++) { const a = r() * 6.28, e = r.r(.9, 1.45), L = alto * r.r(.5, .9); tubo(M, [{ p: V(0, -.08, 0), r: .012 }, { p: V(Math.cos(a) * Math.cos(e) * L * .5, Math.sin(e) * L * .5, Math.sin(a) * Math.cos(e) * L * .5), r: .008 }, { p: V(Math.cos(a) * Math.cos(e) * L, Math.sin(e) * L * .95, Math.sin(a) * Math.cos(e) * L), r: .003 }], 4, { w0: 0, w1: .8 }); }
  for (let k = 0; k < n; k++) { const a = k * 2.4 + r() * .7, piso = ras ? 0 : k % 3 === 0 ? r.r(0, .35) : k < n * .45 ? 0 : r.r(.2, .6), e = k % 3 === 0 && !ras ? r.r(.02, .5) : Math.PI / 2 - ab * r.r(.1, 1.15), d = V(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e)), L = alto * r.r(.65, 1.05) * (1 - piso * .35), o = V(Math.cos(a) * ancho * .30 * (r() + piso), piso * alto * .7 - .04, Math.sin(a) * ancho * .30 * (r() + piso)); hoja(F, o, d, V(-Math.cos(a) + r.r(-.3, .3), .35, -Math.sin(a) + r.r(-.3, .3)).normalize(), L, L * r.r(.75, 1), cel, { dob: -r.r(.02, .22), vol: V(0, alto * .15, 0), w0: piso, w1: .9 + piso, seg }); }
  return { tronco: M.geo(), hojas: F.geo() };
}
export function piedra(sem) { const g = new THREE.IcosahedronGeometry(1, 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { _a.fromBufferAttribute(p, i); const k = 1 + .28 * vn(_a.x * 1.7 + sem * 7, _a.y * 1.7 + _a.z * 1.3, sem) + .10 * vn(_a.x * 4 + _a.z * 3, _a.y * 4 + sem, sem + 3); p.setXYZ(i, _a.x * k, _a.y * k * .62, _a.z * k * .86); } g.deleteAttribute('uv'); g.computeVertexNormals(); g.setAttribute('aDat', new THREE.Uint8BufferAttribute(new Uint8Array(p.count * 4).map((_, i) => i % 4 === 1 ? 255 : 0), 4, true)); return g; }
