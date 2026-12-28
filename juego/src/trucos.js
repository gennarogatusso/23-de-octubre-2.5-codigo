// Panel de trucos: modo creativo para volar y revisar el mapa, con la hora y el clima a mano
import { A, cambiar } from './ajustes.js';
import * as D from './datos/mapa.js';
const CLI = [['Despejado', 'despejado'], ['Algunas nubes', 'nubes'], ['Nublado', 'nublado'], ['Niebla', 'niebla'], ['Viento', 'viento'], ['Llovizna', 'llovizna'], ['Lluvia', 'lluvia']];
const IR = [['Entrada', [4, 1], -1.57], ['La Cruz', [D.CRUZ[0] + 9, D.CRUZ[1] + 2], 1.45], ['Mirador sur', D.MIRADOR_SUR, 1.6], ['Mirador norte', D.MIRADOR_NORTE, 1.6]];
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x) e.textContent = x; return e; };
export class Trucos {
  /** f: { vivo, listo, suelta, agarra } funciones de la ventana */
  constructor(j, f) {
    this.j = j; this.f = f; this.abierto = false; j.tr = { hora: 1, clima: false, limpio: false }; const p = this.p = el('aside'); p.id = 'trucos'; p.hidden = true; p.setAttribute('aria-label', 'Trucos'); document.body.append(p); p.append(el('h2', '', 'Trucos')); this.ref = [];
    this.ops('Modo creativo', [['No', false], ['Sí', true]], () => j.fase === 'creativo', v => this.creativo(v)); this.ops('Volar (G)', [['No', false], ['Sí', true]], () => !!j.jug.vuela, v => this.volar(v));
    this.desliza('Velocidad de vuelo', 2, 60, 1, () => j.jug.velV, v => { j.jug.velV = v; }, v => v + ' m/s');
    const h = this.fila('Hora'), i = el('input'), w = el('div', 'hora'), s = el('input'); i.type = 'time'; i.setAttribute('aria-label', 'Hora y minutos'); s.type = 'range'; s.min = 0; s.max = 1439; s.step = 1; s.setAttribute('aria-label', 'Hora del día'); w.append(i, s); h.append(w); const min = () => Math.floor(j.tiempo.seg / 60) % 1440, pone = () => { const m = min(); if (document.activeElement !== i) i.value = String(m / 60 | 0).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0'); s.value = m; }; i.oninput = () => { const [a, b] = i.value.split(':').map(Number); if (a >= 0 && b >= 0) { this.hora(a * 60 + b); s.value = a * 60 + b; } }; s.oninput = () => { this.hora(+s.value); i.blur(); pone(); }; this.ref.push(pone);
    this.ops('Tiempo', [['Frenado', 0], ['Real', 2], ['Del juego', 1]], () => j.tr.hora, v => { j.tr.hora = v; });
    this.ops('Clima', [['Automático', 'solo'], ...CLI], () => j.tr.clima ? j.clima.e : 'solo', v => this.clima(v), true);
    this.desliza('Niebla', 0, 200, 5, () => A.niebla, v => cambiar('niebla', v), v => v + ' %'); this.desliza('Brillo', 60, 180, 5, () => A.brillo, v => { cambiar('brillo', v); f.vivo(); }, v => v + ' %');
    this.ops('Mapa limpio', [['No', false], ['Sí', true]], () => j.tr.limpio, v => this.limpio(v)); { const q = this.fila('Ir a'), o = el('div', 'ops varias'); for (const [n, [x, z], y] of IR) { const b = el('button', '', n); b.onclick = () => { j.jug.ponerEn(x, z, y); f.listo(); }; o.append(b); } q.append(o); }
    { const c = el('button', 'cerrar', 'Cerrar'); c.onclick = () => this.cerrar(); p.append(c); }
    p.append(el('p', '', 'Volando: W A S D para moverte, Espacio sube, Ctrl baja, Shift va más rápido. Mapa limpio saca la lana, los muñecos y las marcas rojas. T o clic en el juego cierra este panel.'));
  }
  fila(n) { const d = el('div', 'fila'); d.append(el('span', '', n)); this.p.append(d); return d; }
  ops(n, L, lee, usa, varias) { const d = this.fila(n), o = el('div', 'ops' + (varias ? ' varias' : '')); o.setAttribute('role', 'radiogroup'); o.setAttribute('aria-label', n); const B = L.map(([t, v]) => { const b = el('button', '', t); b.setAttribute('role', 'radio'); b.onclick = () => { usa(v); this.refresca(); b.blur(); }; o.append(b); return [b, v]; }); d.append(o); this.ref.push(() => { const a = lee(); B.forEach(([b, v]) => b.setAttribute('aria-checked', v === a)); }); }
  desliza(n, a, b, s, lee, usa, tx) { const d = this.fila(n), c = el('div', 'desliza'), i = el('input'), t = el('output'); i.type = 'range'; i.min = a; i.max = b; i.step = s; i.setAttribute('aria-label', n); i.oninput = () => { usa(+i.value); t.textContent = tx(+i.value); }; c.append(i, t); d.append(c); this.ref.push(() => { i.value = lee(); t.textContent = tx(lee()); }); }
  refresca() { this.ref.forEach(f => f()); }
  abrir() { if (this.abierto) return; this.abierto = true; this.p.hidden = false; this.j.jug.tecla = {}; this.refresca(); this.f.suelta(); this.t = setInterval(() => this.refresca(), 500); }
  cerrar(agarra = true) { if (!this.abierto) return; this.abierto = false; this.p.hidden = true; clearInterval(this.t); document.activeElement?.blur(); if (agarra) this.f.agarra(); }
  hora(m) { const t = this.j.tiempo; t.seg = m * 60; t.act(); this.j.cielo.med = -99; this.j.jug.prendido = this.j.jug.prendido || false; }
  clima(e) { const j = this.j; if (e === 'solo') { j.tr.clima = false; j.clima.t = 1e9; return; } j.tr.clima = true; j.clima.e = e; j.clima.t = 0; }
  volar(v) { const g = this.j.jug; if (v && this.j.fase !== 'creativo') this.creativo(true); if (this.j.fase !== 'creativo') return; g.vuela = v; g.manosVisibles = !v; g.vx = g.vz = g.vy = 0; if (v) g.p.y += .6; }
  creativo(v) { const j = this.j; if (v === (j.fase === 'creativo')) return; if (v) { if (!['explora', 'subir'].includes(j.fase)) return; j.faseAnt = j.fase; j.tranquilo(); j.fase = 'creativo'; } else if (j.faseAnt) { this.volar(false); j.jug.ponerEn(j.jug.p.x, j.jug.p.z, j.jug.yaw); j.fase = j.faseAnt; j.dir.prox = j.dir.t + 20; } }
  limpio(v) { this.j.tr.limpio = v; this.j.lug.limpio(v); }
}
