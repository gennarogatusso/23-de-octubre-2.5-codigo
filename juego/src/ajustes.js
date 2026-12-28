// Opciones graficas. Las de "vivo" cambian al instante; las otras se aplican al volver a cargar el bosque
const P = new URLSearchParams(typeof location === 'undefined' ? '' : location.search), lee = (k, d) => { try { return localStorage.getItem('23oct-' + k) ?? d; } catch { return d; } };
export const pon = (k, v) => { try { localStorage.setItem('23oct-' + k, v); } catch {} };
export const TACTIL = typeof __WEB__ !== 'undefined' && __WEB__ && typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches; // celular o tablet
export const nivel = Math.max(0, Math.min(3, +(P.get('calidad') ?? lee('calidad', TACTIL ? 0 : 2))));       // 0 baja, 1 media, 2 alta, 3 ultra
const DEF = { res: [72, 88, 100, 100], auto: [1, 1, 1, 0], veg: [70, 85, 100, 145], som: [0, 1, 2, 3], msaa: [0, 2, 4, 8], luz: [0, 1, 2, 3], niebla: [100, 100, 100, 100], nit: [55, 55, 55, 55], brillo: [100, 100, 100, 100], fov: [70, 70, 70, 70], grano: [1, 1, 1, 1], obj: [60, 60, 60, 60], est: [0, 0, 0, 0] };
if (TACTIL) { DEF.res[0] = 60; DEF.veg[0] = 55; DEF.obj = [30, 30, 30, 30]; DEF.grano = [0, 0, 0, 0]; }
export const VIVO = ['res', 'auto', 'niebla', 'nit', 'brillo', 'fov', 'grano', 'obj', 'est'];
export const A = Object.fromEntries(Object.entries(DEF).map(([k, v]) => [k, P.has('calidad') ? v[nivel] : +lee('g-' + k, v[nivel])]));
/** elegir un nivel general borra los cambios sueltos de esa calidad, salvo gustos (brillo, vision, niebla) */
export function elegirNivel(n) { pon('calidad', n); for (const k of ['res', 'auto', 'veg', 'som', 'msaa', 'luz']) try { localStorage.removeItem('23oct-g-' + k); } catch {} }
export const cambiar = (k, v) => { A[k] = v; pon('g-' + k, v); };
export const dv = A.veg / 100;
