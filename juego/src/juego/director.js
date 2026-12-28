// Director de miedo: alterna calma, sospecha y golpe; nunca dos sustos en menos de 25 s; cada partida es distinta
import { angDif, clamp, lerp } from '../util.js';
const R = (a, b) => a + Math.random() * (b - a);
export class Director {
  constructor(j) { this.j = j; this.reset(); }
  reset() { this.ult = -99; this.t = 0; this.est = 'calma'; this.prox = R(16, 30); this.hist = []; this.eco = 0; this.ecos = []; this.sombra = null; this.quietos = []; this.reg = []; }
  desde() { return this.t - this.ult; }
  marca(n) { this.ult = this.t; this.hist.push(n); this.reg.push([+this.t.toFixed(1), n]); if (this.hist.length > 4) this.hist.shift(); }
  atras(d0, d1, ab = .7) { const J = this.j.jug, a = J.yaw + Math.PI + R(-ab, ab), d = R(d0, d1), x = J.p.x - Math.sin(a) * d, z = J.p.z - Math.cos(a) * d; return { x, y: this.j.T.altura(x, z) + .1, z }; }
  // ---------- sospechas ----------
  rama() { const p = this.atras(6, 13); this.j.audio.suena('rama_', { pos: p, vol: .95, ref: 3.2, rate: R(.8, 1.05), rev: .5 }); if (Math.random() < .5) setTimeout(() => this.j.audio.suena('matorral_', { pos: p, vol: .5, ref: 2.5 }), 500); }
  susurro() { const p = this.atras(2.2, 4.5, 1.1); p.y += 1.6; this.j.audio.suena(Math.random() < .5 ? 'voz_susurro_hermano' : 'voz_susurro_hermano2', { pos: p, vol: .85, ref: 1.5, ocl: false, rev: .3, rate: R(.92, 1.03) }); this.j.ui.sub('(un susurro) hermano…', 2.4); }
  nuca() { const p = this.atras(.5, .7, .3); p.y = this.j.jug.p.y + 1.66; this.j.audio.suena('nuca_', { pos: p, vol: .75, ref: .8, ocl: false, rev: .05 }); }
  pasosAjenos() { const p = this.atras(9, 12), J = this.j.jug.p, n = 5 + (Math.random() * 4 | 0), v = [(J.x - p.x) * .05, (J.z - p.z) * .05]; for (let i = 0; i < n; i++) this.j.en(i * R(.44, .52), () => { p.x += v[0]; p.z += v[1]; p.y = this.j.T.altura(p.x, p.z); this.j.audio.pisada(this.j.T.superficie(p.x, p.z), .9, p, { ref: 2.2, rate: .85 }); }); }
  farol() { this.j.jug.parpadear(R(.5, 1.1)); this.j.audio.suena('linterna_', { vol: .12, rate: .7 }); }
  /** una silueta cruza el borde de la luz */
  cruza() { const e = this.j.encap; if (e.l[8].on || this.j.jug.tapado > .3) return this.rama(); const J = this.j.jug, s = Math.random() < .5 ? 1 : -1, a = J.yaw + s * .75, d = R(10, 11.5), x = J.p.x - Math.sin(a) * d, z = J.p.z - Math.cos(a) * d; const q = e.poner(8, x, z, J.yaw + s * Math.PI / 2 + Math.PI, false); q.modo = 'cruza'; q.vel = 3.4; this.sombra = { q, t: 0, yaw: J.yaw - s * Math.PI / 2 }; q.yaw = Math.atan2(-Math.sin(this.sombra.yaw), -Math.cos(this.sombra.yaw)); this.j.audio.suena('matorral_', { pos: { x, y: q.y + .8, z }, vol: .8, ref: 3 }); }
  // ---------- golpes ----------
  vigia() { return this.j.vigia.aparecer(...(this.j.fotos >= 3 ? [7, 10.5] : [7.5, 11.5]), Math.random() < .7); }
  teros() { const p = this.atras(4, 7, 2.4); this.j.audio.suena('teros_', { pos: { ...p, y: p.y + 1 }, vol: 1.25, ref: 4.5, rev: .5, ocl: false }); const h = this.j.audio.suena('teros_', { pos: { x: p.x + 8, y: p.y + 9, z: p.z }, vol: .7, ref: 5, rev: .7, en: 1.8, rate: 1.05 }); }
  bordeados(n = 1 + (Math.random() * 3 | 0)) { const e = this.j.encap, J = this.j.jug, L = []; for (let i = 0; i < n; i++) { const a = J.yaw + R(-.6, .6) + (i ? R(-.5, .5) : 0), d = R(9.6, 11.2), x = J.p.x - Math.sin(a) * d, z = J.p.z - Math.cos(a) * d; let lim = false; for (const k of this.j.veg.cerca_(x, z, .7)) lim = true; if (lim) continue; const q = e.poner(i, x, z, Math.atan2(J.p.x - x, J.p.z - z), false); q.modo = 'quieto'; L.push(i); } this.quietos = L; this.qt = 0; return L.length > 0; }
  paso(dt) {
    const j = this.j, J = j.jug, f = j.fotos; this.t += dt; const perd = clamp((j.T.lejania(J.p.x, J.p.z) - 14) / 40);
    if (this.sombra) { const s = this.sombra, q = s.q; s.t += dt; q.x += Math.sin(q.yaw) * 3.6 * dt; q.z += Math.cos(q.yaw) * 3.6 * dt; q.fase += dt * 3; j.encap.colocar(q, dt); if (s.t > 1.7) { j.encap.quitar(8); this.sombra = null; } }
    if (this.quietos.length) { this.qt += dt; let cerca = 99; for (const i of this.quietos) { const q = j.encap.l[i]; q.vel = 0; j.encap.colocar(q, dt); cerca = Math.min(cerca, Math.hypot(q.x - J.p.x, q.z - J.p.z)); } if (cerca < 7.6 || this.qt > 16 || cerca > 20 || J.tapado > .8) { J.parpadear(.45); const L = this.quietos; this.quietos = []; j.en(.12, () => L.forEach(i => j.encap.quitar(i))); j.audio.suena('linterna_', { vol: .14, rate: .7 }); } }
    // pasos que copian los tuyos
    if (f >= 2 && j.fase === 'explora') { this.eco -= dt; if (this.eco < -45 - 40 * (1 - perd)) this.eco = R(9, 20); }
    if (j.fase !== 'explora' && j.fase !== 'subir') return; if (j.ocupado || j.lugarCruz() && j.fase === 'subir') { this.prox = Math.max(this.prox, this.t + 6); return; }
    if (f >= 3 && !j.jovenVisto && f < 5 && Math.hypot(J.p.x - 75, J.p.z + 231) < 52) this.prox = Math.max(this.prox, this.t + 3); // deja el silencio para el joven
    if (this.t < this.prox || j.vigia.on || this.quietos.length) return;
    if (j.tiempo.osc < .62) { if (this.est === 'calma' && f > 0 && Math.random() < .5) { Math.random() < .5 ? this.rama() : this.pasosAjenos(); this.marca('dia'); } this.prox = this.t + R(34, 60); return; } if (f === 0) { if (this.est === 'calma') { this.rama(); this.marca('rama'); } this.prox = this.t + R(28, 48); return; }
    if (this.desde() < 25) { this.prox = this.t + 25 - this.desde() + R(0, 4); return; }
    const pasa = { calma: 'sospecha', sospecha: Math.random() < .72 ? 'golpe' : 'calma', golpe: 'calma' }[this.est]; this.est = pasa; if (pasa === 'calma') { this.prox = this.t + R(14, 30) * lerp(1, .6, perd) * lerp(1.1, .7, f / 5); return; }
    const el = L => { const M = L.filter(q => !this.hist.includes(q[0]) || L.length < 3); let s = 0; for (const q of M) s += q[1]; let r = Math.random() * s; for (const q of M) if ((r -= q[1]) <= 0) return q[0]; return L[0][0]; };
    let n; if (pasa === 'sospecha') n = el([['rama', 1.5], ['nuca', f >= 1 ? .7 : 0], ['pasosAjenos', 1], ['farol', .6], ['susurro', f >= 2 ? 1.1 : .2], ['cruza', f >= 3 ? 1 : 0]]); else n = el([['vigia', 2 + perd * 3], ['teros', f >= 2 && Math.random() < .5 ? .5 : 0], ['bordeados', f >= 4 ? 2 : 0]]);
    if (this[n]() === false) { n = 'rama'; this.rama(); } this.marca(n); this.prox = this.t + 25 + R(0, 9) * lerp(1.3, .4, f / 5);
  }
  /** eco de tus pisadas: detras, con retraso */
  alPisar(sup, corre) { if (this.eco <= 0 || this.j.fase !== 'explora') return; this.andando = true; this.j.en(corre ? .30 : .37, () => { const p = this.atras(4.5, 6.5, .25); this.j.audio.pisada(sup, .62, p, { ref: 2, rate: .88 }); }); }
  alParar(sup) { if (this.eco > 0 && this.andando && this.j.fase === 'explora') { this.andando = false; this.j.en(.75, () => { const p = this.atras(3.6, 4.6, .2); this.j.audio.pisada(sup, .85, p, { ref: 2, rate: .84 }); }); this.eco = Math.min(this.eco, 3); } }
}
