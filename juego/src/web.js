// Solo para la version que se juega en el navegador: baja todo en pocos paquetes y lo sirve desde la memoria
import * as THREE from 'three';
// en la version de un solo archivo los datos vienen escritos dentro del propio HTML
const adentro = f => document.getElementById('dato:' + f);
const abre = e => { const s = e.textContent, n = s.length, fin = n / 4 * 3 - (s.endsWith('==') ? 2 : s.endsWith('=') ? 1 : 0), o = new Uint8Array(fin); let k = 0; for (let i = 0; i < n; i += 1 << 20) { const b = atob(s.slice(i, i + (1 << 20))); for (let j = 0; j < b.length; j++) o[k++] = b.charCodeAt(j); } e.remove(); return o; };
const resp = () => new Promise(r => setTimeout(r, 0));
export async function paquetes(aviso) {
  const uno = adentro('paquetes.json'), J = uno ? JSON.parse(new TextDecoder().decode(abre(uno))) : await (await fetch('./paquetes.json')).json(), L = J.datos, tot = L.reduce((a, p) => a + p.t, 0), M = new Map(), limpia = u => { const m = /(?:^|\/)((?:audio|mallas|texturas|models)\/[^?#]+)/.exec(u); return m ? m[1] : null; }; let n = 0;
  const mete = (p, C) => { const b = new Blob(C); for (const [k, i, l] of p.i) M.set(k, URL.createObjectURL(b.slice(i, i + l, 'application/octet-stream'))); };
  if (uno) for (const p of L) { mete(p, [abre(adentro(p.f))]); n += p.t; aviso(n / tot * .7); await resp(); }
  else await Promise.all(L.map(async p => { const r = await fetch('./' + p.f); if (!r.ok) throw new Error('No se pudo bajar ' + p.f + ' (' + r.status + ')'); const d = r.body.getReader(), C = []; for (;;) { const { done, value } = await d.read(); if (done) break; C.push(value); n += value.length; aviso(n / tot * .7); } const b = new Blob(C); for (const [k, i, l] of p.i) M.set(k, URL.createObjectURL(b.slice(i, i + l, k.endsWith('.png') ? 'image/png' : k.endsWith('.jpg') ? 'image/jpeg' : 'application/octet-stream'))); }));
  // texturas: vienen varias por lamina; se recortan al llegar
  let h = 0; for (const l of J.laminas) { const e = adentro(l.f), b = await createImageBitmap(e ? new Blob([abre(e)], { type: 'image/jpeg' }) : await (await fetch('./' + l.f)).blob(), { colorSpaceConversion: 'none' }); for (const [k, x, y, w, a] of l.i) { const c = document.createElement('canvas'); c.width = w; c.height = a; c.getContext('2d').drawImage(b, x, y, w, a, 0, 0, w, a); M.set(k, URL.createObjectURL(await new Promise(r => c.toBlob(r, 'image/jpeg', .93)))); c.width = 0; } b.close(); aviso(.7 + .3 * ++h / J.laminas.length); }
  const real = window.fetch.bind(window); window.__ruta = u => { const k = limpia(String(u)); return k ? M.get(k) : undefined; }; window.fetch = (u, o) => { const k = typeof u === 'string' ? limpia(u) : null; if (!k) return real(u, o); return M.has(k) ? real(M.get(k)) : Promise.resolve(new Response('', { status: 404 })); }; THREE.DefaultLoadingManager.setURLModifier(u => window.__ruta(u) ?? u);
}
