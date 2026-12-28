// Utilidades: azar con semilla, ruido y matematica corta
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const lerp = (a, b, t) => a + (b - a) * t;
export const suave = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const acerca = (a, b, vel, dt) => lerp(a, b, 1 - Math.exp(-vel * dt));
export const TAU = Math.PI * 2;
export const angDif = (a, b) => { let d = (a - b) % TAU; if (d > Math.PI) d -= TAU; if (d < -Math.PI) d += TAU; return d; };

export function azar(semilla) {
  let s = semilla >>> 0;
  const f = () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  f.r = (a, b) => a + (b - a) * f();
  f.i = n => (f() * n) | 0;
  f.de = l => l[(f() * l.length) | 0];
  return f;
}
export function h2(x, y, s = 0) {
  let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(s, 1274126177)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
export function vn(x, y, s = 0) { // ruido de valor -1..1
  const ix = Math.floor(x), iy = Math.floor(y), fx = x - ix, fy = y - iy, u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  const a = h2(ix, iy, s), b = h2(ix + 1, iy, s), c = h2(ix, iy + 1, s), d = h2(ix + 1, iy + 1, s);
  return (a + (b - a) * u + ((c + (d - c) * u) - (a + (b - a) * u)) * v) * 2 - 1;
}
export function fbm(x, y, o = 3, s = 0) { let r = 0, a = .5; for (let i = 0; i < o; i++) { r += vn(x, y, s + i) * a; x *= 2.03; y *= 2.03; a *= .5; } return r; }

/** Suaviza una polilinea con Catmull-Rom centripeta y la muestrea cada `paso` metros */
export function curva(pts, paso = .5) {
  const P = [pts[0], ...pts, pts[pts.length - 1]].map(p => [...p]);
  P[0] = [2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1]]; const n = pts.length; P[n + 1] = [2 * pts[n - 1][0] - pts[n - 2][0], 2 * pts[n - 1][1] - pts[n - 2][1]];
  const r = [];
  for (let i = 1; i < P.length - 2; i++) {
    const [p0, p1, p2, p3] = [P[i - 1], P[i], P[i + 1], P[i + 2]], d = (a, b) => Math.max(1e-3, Math.sqrt(Math.hypot(a[0] - b[0], a[1] - b[1])));
    const t0 = 0, t1 = d(p0, p1), t2 = t1 + d(p1, p2), t3 = t2 + d(p2, p3), L = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]), m = Math.max(1, Math.ceil(L / (paso * .5)));
    for (let k = 0; k < m; k++) {
      const t = t1 + (t2 - t1) * k / m, q = c => {
        const A1 = (t1 - t) / (t1 - t0) * p0[c] + (t - t0) / (t1 - t0) * p1[c], A2 = (t2 - t) / (t2 - t1) * p1[c] + (t - t1) / (t2 - t1) * p2[c], A3 = (t3 - t) / (t3 - t2) * p2[c] + (t - t2) / (t3 - t2) * p3[c];
        const B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2, B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3; return (t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2;
      }; r.push([q(0), q(1)]);
    }
  }
  r.push([...pts[n - 1]]);
  // remuestreo uniforme
  const o = [[...r[0], 0]]; let ac = 0, s = 0;
  for (let i = 1; i < r.length; i++) {
    let [ax, az] = r[i - 1]; const [bx, bz] = r[i]; let L = Math.hypot(bx - ax, bz - az);
    while (ac + L >= paso) { const f = (paso - ac) / L; ax += (bx - ax) * f; az += (bz - az) * f; s += paso; o.push([ax, az, s]); L = Math.hypot(bx - ax, bz - az); ac = 0; }
    ac += L;
  }
  return o;
}
/** distancia punto-segmento 2D */
export function dSeg(px, pz, a, b) { const vx = b[0] - a[0], vz = b[1] - a[1], t = clamp(((px - a[0]) * vx + (pz - a[1]) * vz) / (vx * vx + vz * vz + 1e-9)); return Math.hypot(px - a[0] - vx * t, pz - a[1] - vz * t); }
