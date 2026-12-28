// Capa HTML minima: subtitulos, punto, negro, menu y final
import { acerca } from './util.js';
const $ = q => document.querySelector(q);
export class UI {
  constructor() { this.k = 1; this.obj = 1; this.v = 0; this.cie = 0; this.dom = { neg: $('#negro'), sub: $('#sub'), aviso: $('#aviso'), pun: $('#punto'), ay: $('#ayuda') }; }
  negro(o, dur = 0) { this.obj = o; if (!dur) this.k = o; this.v = dur ? 1 / dur : 0; }
  paso(dt) { if (this.k !== this.obj) { const d = this.obj - this.k, s = this.v * dt; this.k = Math.abs(d) <= s ? this.obj : this.k + Math.sign(d) * s; } if (this.kp !== this.k) { this.kp = this.k; this.dom.neg.style.opacity = this.k; } }
  sub(t, s = 3) { const e = this.dom.sub; e.textContent = t; e.classList.add('si'); clearTimeout(this.ts); this.ts = setTimeout(() => e.classList.remove('si'), s * 1000); this.ultSub = t; (this.subs ??= []).push(t); }
  aviso(t, s = 2.5) { const e = this.dom.aviso; e.textContent = t; e.classList.add('si'); clearTimeout(this.ta); this.ta = setTimeout(() => e.classList.remove('si'), s * 1000); }
  punto(v) { if (v !== this.pv) { this.pv = v; this.dom.pun.classList.toggle('si', v); } }
  ayuda() { const e = this.dom.ay; e.innerHTML = 'Clic izquierdo: sacar una foto<br>E: celular, o usar algo<br>Q: pedirle ayuda a Lucho si te perdés<br>Ctrl: agacharte &nbsp; Shift: correr<br>F: linterna &nbsp; R: cambiar las pilas<br>Clic derecho: tapar la luz'; e.classList.add('si'); setTimeout(() => e.classList.remove('si'), 16000); }
  titulo(fotos) { const f = $('#fin'), t = $('#tira'); t.replaceChildren(...fotos.filter(q => q.d).map(q => { const i = new Image(); i.src = q.d; i.alt = 'Foto: ' + q.n; return i; })); f.hidden = false; document.exitPointerLock?.(); $('#b-fin').focus(); }
}
