// Materiales PBR sobre MeshStandardMaterial: normal+rugosidad empaquetadas, triplanar para mallas sin UV, viento y luz que atraviesa hojas
import * as THREE from 'three';
import { azar } from '../util.js';
import { TACTIL } from '../ajustes.js';
// ruido de valor en una textura: una lectura en vez de cuatro cuentas por muestra
const tRu = (() => { const n = 256, d = new Uint16Array(n * n * 2), r = azar(4711), A = Float32Array.from({ length: n * n }, () => r()); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const k = j * n + i; d[k * 2] = THREE.DataUtils.toHalfFloat(A[k]); d[k * 2 + 1] = THREE.DataUtils.toHalfFloat(A[((j + 17) % n) * n + (i + 37) % n]); } const t = new THREE.DataTexture(d, n, n, THREE.RGFormat, THREE.HalfFloatType); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = t.minFilter = THREE.LinearFilter; t.generateMipmaps = false; t.needsUpdate = true; return t; })();
export const U = { tRu: { value: tRu },  uNivel: { value: 1 }, uLimpio: { value: 0 }, uLK: { value: 1 }, uT: { value: 0 }, uRafaga: { value: 1 }, uFalsas: { value: 0 }, uHumedo: { value: 1 }, uOjo: { value: new THREE.Vector3() }, uSolDir: { value: new THREE.Vector3(0, 1, 0) }, uBril: { value: 0 } }; // uniforms globales

// Caida fisica pero con tamaño de fuente: no quema lo que esta pegado a la luz
THREE.ShaderChunk.lights_pars_begin = THREE.ShaderChunk.lights_pars_begin.replace('float distanceFalloff = 1.0 / max( pow( lightDistance, decayExponent ), 0.01 );', 'float distanceFalloff = 1.0 / ( pow( lightDistance, decayExponent ) + 0.32 );');

// una luz apagada o que no llega no se calcula: antes cada hoja pagaba por la fogata aunque no estuviera
THREE.ShaderChunk.lights_fragment_begin = THREE.ShaderChunk.lights_fragment_begin.replace(/(\t\t)(RE_Direct\( directLight, geometryPosition)/g, '$1if ( directLight.visible ) $2');
// las texturas eligen un nivel mas nitido del que tocaria (el suavizado de bordes tapa el titileo)
THREE.ShaderChunk.map_fragment = THREE.ShaderChunk.map_fragment.replace('texture2D( map, vMapUv )', 'texture2D( map, vMapUv, -.75 )');
// mas alla de las sombras del sol, el bosque sigue tapando la luz
THREE.ShaderChunk.shadowmap_pars_fragment = THREE.ShaderChunk.shadowmap_pars_fragment.replace(/(getSunShadow\([\s\S]*?)float shadow = 1\.0;/, '$1float shadow = SOL_LEJOS;').replace('float viewDepth = vSunShadowWorldPosition.w;', 'float viewDepth = distance( vSunShadowWorldPosition.xyz, cameraPosition );'); THREE.ShaderChunk.common = '#ifndef SOL_LEJOS\n#define SOL_LEJOS 1.0\n#endif\n' + THREE.ShaderChunk.common;
const VIENTO = `
uniform float uT; uniform float uRafaga; attribute float aViento;
float rafaga( vec2 p ){ float a = p.x*.055 + p.y*.02 - uT*.55; return uRafaga*(.30 + .45*(.5+.5*sin(a+1.3*sin(a*.43+uT*.11))) + .25*(.5+.5*sin(a*2.7+p.y*.09))); }
vec3 viento( vec3 w, float k ){ float r = rafaga( w.xz ); vec3 d = vec3( .92, 0., .38 )*r*( .13 + .07*sin( uT*1.7 + w.x*.35 + w.z*.27 ) ); d += vec3( sin( uT*5.1+w.x*3.1+w.y*2.3 ), .7*sin( uT*4.3+w.z*2.9+w.x ), cos( uT*4.7+w.z*3.3+w.y*1.9 ) )*.016*( .35+r ); return d*k; }`;
const PROY = `vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_INSTANCING
 mvPosition = instanceMatrix * mvPosition;
#endif
 vec4 _w = modelMatrix * mvPosition; _w.xyz += viento( _w.xyz, aViento ); vMundo = _w.xyz;
 mvPosition = viewMatrix * _w; gl_Position = projectionMatrix * mvPosition;`;
const MUNDO = `#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
 vec4 worldPosition = _w;
#endif`;
// Cambio de detalle sin saltos: cada malla se disuelve de a puntos en una franja de distancia mientras aparece la otra.
// aLod = (empieza a aparecer, aparecio, empieza a irse, se fue) en metros; aLodS lo mismo para las sombras
const lodV = a => `
#ifdef USE_INSTANCING
 vLo = vec2( 1., 0. ); if ( ${a}.w > 1.5 ) { float _ld = distance( instanceMatrix[3].xz, uOjo.xz )*uLK; vLo = vec2( smoothstep( ${a}.x, ${a}.y, _ld ), smoothstep( ${a}.z, ${a}.w, _ld ) ); if ( vLo.x <= 0. || vLo.y >= 1. ) gl_Position = vec4( 2., 2., 2., 1. ); }
#else
 vLo = vec2( 1., 0. );
#endif
#include <clipping_planes_vertex>`;
const TRAMA = 'float trama( vec2 p ){ return fract( 52.9829189*fract( dot( floor( p ), vec2( .06711056, .00583715 ) ) ) ); }';
const conLod = (s, a = 'aLod') => { s.vertexShader = cambiar(cambiar(s.vertexShader, '#include <common>', `#include <common>\nattribute vec4 ${a}; uniform vec3 uOjo; uniform float uLK; varying vec2 vLo;`), '#include <clipping_planes_vertex>', lodV(a)); s.fragmentShader = cambiar(cambiar(s.fragmentShader, '#include <common>', '#include <common>\nvarying vec2 vLo;\n' + TRAMA), '#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n if ( vLo.x < 1. || vLo.y > 0. ) { float _t = trama( gl_FragCoord.xy ); if ( _t >= vLo.x || _t < vLo.y ) discard; }'); };
export const RUIDO = `float hh( vec2 p ){ vec3 q = fract( vec3( p.xyx )*.1031 ); q += dot( q, q.yzx+33.33 ); return fract( (q.x+q.y)*q.z ); }
uniform sampler2D tRu; float nn( vec2 p ){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return texture2D( tRu, ( i+f+.5 )*.00390625 ).r; }
float ff( vec2 p ){ return nn(p)*.55 + nn(p*2.13+7.)*.28 + nn(p*4.37+3.)*.17; }`;
const DETALLE_N = `vec3 mapN; mapN.xy = texture2D( normalMap, vNormalMapUv ).rg*2.-1.; mapN.z = sqrt( max( .02, 1.-dot(mapN.xy,mapN.xy) ) ); mapN.xy *= normalScale; normal = normalize( tbn*mapN );`;
// el terreno fino se acomoda de a poco a la malla mas gruesa antes de que se cambie una por otra
const MORFO = 'attribute vec4 aMo; uniform vec3 uOjo; void morfo( inout vec3 p, inout vec3 n ){ float a = floor( aMo.w ), k = smoothstep( a, a+fract( aMo.w )*32., distance( p.xz, uOjo.xz ) ); p.y = mix( p.y, aMo.x, k ); n = mix( n, vec3( aMo.y, sqrt( max( .05, 1.-aMo.y*aMo.y-aMo.z*aMo.z ) ), aMo.z ), k ); }';
const cambiar = (s, a, b) => { if (!s.includes(a)) console.warn('parche no encontrado:', a.slice(0, 60)); return s.replace(a, b); };

// lo que esta en la mano: un rebote tenue del haz de la linterna, para que se vea el contorno
export const VMLUZ = `outgoingLight += diffuseColor.rgb*vec3( 1., .92, .80 )*uNivel*( .010 + .030*max( dot( normal, normalize( vec3( -.35, .25, -.9 ) ) ), 0. ) + .012*max( dot( normal, normalize( vec3( -.2, .3, .9 ) ) ), 0. ) );
#include <opaque_fragment>`;
export const conVM = f => cambiar(cambiar(f, '#include <common>', '#include <common>\nuniform float uNivel;'), '#include <opaque_fragment>', VMLUZ);
export class Materiales {
  constructor(renderer, calidad) { this.r = renderer; this.cal = calidad; this.t = {}; this.m = {}; this.cargas = []; this.ld = new THREE.TextureLoader(); this.aniso = Math.min(renderer.capabilities.getMaxAnisotropy(), [2, 8, 16][calidad]); }
  tex(n, srgb = false) { if (this.t[n]) return this.t[n]; let ok; this.cargas.push(new Promise(r => ok = r));
    const t = this.t[n] = this.ld.load(`${import.meta.env?.BASE_URL ?? './'}texturas/${n}`, x => { const mx = TACTIL ? (/^(follaje|tormenta|pueblo)/.test(n) ? 2048 : 512) : n.startsWith('follaje') ? [2048, 4096, 4096][this.cal] : [1024, 2048, 4096][this.cal]; if (x.image.width > mx) { const c = document.createElement('canvas'), q = Math.round(x.image.height * mx / x.image.width); c.width = mx; c.height = q; c.getContext('2d').drawImage(x.image, 0, 0, mx, q); x.image = c; x.needsUpdate = true; } ok(); }, undefined, () => { console.warn('falta textura', n); ok(); });
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = this.aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; }
  par(n) { return [this.tex(n + '_c.jpg', true), this.tex(n + '_n.jpg')]; }
  /** material con UV: {n, viento, marca, tinte, rug} */
  std(n, o = {}) {
    const k = 's' + n + JSON.stringify(o); if (this.m[k]) return this.m[k]; const [c, nr] = this.par(n);
    const m = this.m[k] = new THREE.MeshStandardMaterial({ map: c, normalMap: nr, color: o.tinte ?? 0xffffff, side: o.doble ? THREE.DoubleSide : THREE.FrontSide, vertexColors: !!o.vc }); m.normalScale.set(o.ns ?? .8, o.ns ?? .8);
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, U); let f = s.fragmentShader, v = s.vertexShader;
      if (o.viento) { v = cambiar(v, '#include <common>', '#include <common>\nvarying vec3 vMundo;' + VIENTO); v = cambiar(v, '#include <project_vertex>', PROY); v = cambiar(v, '#include <worldpos_vertex>', MUNDO); f = cambiar(f, '#include <common>', '#include <common>\nvarying vec3 vMundo;'); }
      if (o.marca) { v = cambiar(v, '#include <common>', '#include <common>\nattribute vec2 aMarca; varying vec3 vMar; varying vec2 vMa;'); v = cambiar(v, '#include <begin_vertex>', '#include <begin_vertex>\nvMar = position; vMa = aMarca;');
        f = cambiar(f, '#include <common>', '#include <common>\nvarying vec3 vMar; varying vec2 vMa; uniform float uFalsas, uLimpio;' + RUIDO);
        f = cambiar(f, '#include <map_fragment>', `#include <map_fragment>
 float pint = 0.; if ( vMa.x > .5 && uLimpio < .5 && ( vMa.x < 1.5 || uFalsas > .5 ) ) { float an = atan( vMar.x, vMar.z ) - vMa.y; an = abs( mod( an+3.14159, 6.28318 )-3.14159 ); vec2 q = vec2( an*2.0, ( vMar.y-1.62 )*3.6 ); float n = ff( vec2( atan(vMar.x,vMar.z)*9., vMar.y*14. ) ); pint = smoothstep( .10, -.06, length(q)-.78 + ( n-.5 )*.75 ); pint = max( pint, smoothstep(.05,.0,abs(an*2.-.25-n*.2)-.05)*step(vMar.y,1.55)*smoothstep(1.02,1.3,vMar.y+n*.3) );
 vec3 rj = vMa.x < 1.5 ? vec3( .46, .022, .014 ) : vec3( .40, .014, .012 ); diffuseColor.rgb = mix( diffuseColor.rgb, rj*( .65+.7*n ), pint*.93 ); }`); }
      if (o.escala) f = cambiar(f, '#include <map_fragment>', `#include <map_fragment>\n diffuseColor.rgb *= ${o.escala.toFixed(2)};`);
      f = cambiar(f, '#include <roughnessmap_fragment>', `float roughnessFactor = clamp( roughness * texture2D( normalMap, vNormalMapUv ).b * ${(o.rug ?? 1).toFixed(2)}, .12, 1. );` + (o.marca ? 'roughnessFactor = mix( roughnessFactor, .45, pint );' : ''));
      f = cambiar(f, '#include <normal_fragment_maps>', DETALLE_N); if (o.vm) f = conVM(f); s.fragmentShader = f; s.vertexShader = v; if (!o.vm) conLod(s);
    }; m.customProgramCacheKey = () => k.slice(0, 1) + JSON.stringify({ ...o, tinte: 0, ns: 0 }); return m;
  }
  /** hojas: alfa en G, normal en R/B, translucidez */
  hojas(o = {}) {
    const nom = o.n ?? 'follaje', k = 'h' + JSON.stringify(o); if (this.m[k]) return this.m[k]; const [c, nr] = this.par(nom); c.wrapS = c.wrapT = nr.wrapS = nr.wrapT = THREE.ClampToEdgeWrapping;
    const m = this.m[k] = new THREE.MeshStandardMaterial({ map: c, normalMap: nr, alphaMap: nr, alphaTest: .46, side: THREE.DoubleSide, roughness: .72, color: o.tinte ?? 0xffffff }); if (this.cal > 0) { m.alphaToCoverage = true; }
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, U); let f = s.fragmentShader, v = s.vertexShader;
      v = cambiar(v, '#include <common>', '#include <common>\nvarying vec3 vMundo;' + VIENTO); v = cambiar(v, '#include <project_vertex>', PROY); v = cambiar(v, '#include <worldpos_vertex>', MUNDO);
      f = cambiar(f, '#include <common>', '#include <common>\nvarying vec3 vMundo; uniform sampler2D tTi;');
      f = cambiar(f, '#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb = mix( vec3( dot( diffuseColor.rgb, vec3(.3,.6,.1) ) ), diffuseColor.rgb, ' + '1.0' + ' );');
      f = cambiar(f, '#include <alphamap_fragment>', `float _a = texture2D( alphaMap, vAlphaMapUv ).g; vec2 _d = fwidth( vAlphaMapUv*${nom === 'follaje' ? '4096' : '1024'}. ); float _mip = max( 0., .5*log2( max( dot(_d,_d)*.5, 1. ) ) ); diffuseColor.a *= clamp( _a*( 1.+_mip*.085 ), 0., 1. );`);
      f = cambiar(f, '#include <normal_fragment_maps>', `vec3 mapN; mapN.xy = texture2D( normalMap, vNormalMapUv ).rb*2.-1.; mapN.z = sqrt( max( .05, 1.-dot(mapN.xy,mapN.xy) ) ); normal = normalize( tbn*mapN );`);
      f = cambiar(f, '#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
void RE_Direct_Hoja( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
 RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
 float t = saturate( -dot( geometryNormal, directLight.direction )*.8 + .2 ); float haz = pow( saturate( dot( geometryViewDir, -directLight.direction ) ), 3. );
 reflectedLight.directDiffuse += directLight.color * material.diffuseColor * vec3( 1.05, 1.10, .42 ) * t * ( .42 + 1.5*haz ) * ${(1 / Math.PI).toFixed(4)}; }
#undef RE_Direct
#define RE_Direct RE_Direct_Hoja`); f = cambiar(f, '#include <aomap_fragment>', '#include <aomap_fragment>\n reflectedLight.indirectSpecular *= .30; reflectedLight.indirectDiffuse *= mix( 1.32, 1.06, smoothstep( .15, .85, texture2D( tTi, ( vMundo.xz-vec2( -299., -759. ) )/vec2( 540., 940. ) ).a ) )*mix( .80, 1.20, smoothstep( -.5, .8, normalize( ( vec4( normal, 0. )*viewMatrix ).xyz ).y ) );'); // sin el velo gris del cielo; abajo de la hoja, mas oscuro
      s.fragmentShader = cambiar(f, '#include <map_fragment>', '#include <map_fragment>\n { float _c = smoothstep( .40, 1.05, length( vViewPosition ) ); if ( _c < 1. && trama( gl_FragCoord.xy+7. ) >= _c ) discard; }'); s.vertexShader = v; conLod(s); // lo que te roza la cara se desvanece
    }; m.customProgramCacheKey = () => 'hojas' + (nom === 'follaje' ? '' : '1'); return m;
  }
  distHojas(n = 'follaje') { const K = 'dh' + n; if (this[K]) return this[K]; const [, nr] = this.par(n); const m = this[K] = new THREE.MeshDistanceMaterial({ alphaMap: nr, alphaTest: .4, side: THREE.DoubleSide }); m.onBeforeCompile = s => { Object.assign(s.uniforms, U); let v = s.vertexShader; v = cambiar(v, '#include <common>', '#include <common>\nvarying vec3 vMundo;' + VIENTO); v = cambiar(v, '#include <project_vertex>', PROY); v = cambiar(v, '#include <worldpos_vertex>', MUNDO); s.vertexShader = v; }; m.customProgramCacheKey = () => 'dhojas'; return m; }
  distViento() { if (this.dv) return this.dv; const m = this.dv = new THREE.MeshDistanceMaterial(); m.onBeforeCompile = s => { Object.assign(s.uniforms, U); let v = s.vertexShader; v = cambiar(v, '#include <common>', '#include <common>\nvarying vec3 vMundo;' + VIENTO); v = cambiar(v, '#include <project_vertex>', PROY); v = cambiar(v, '#include <worldpos_vertex>', MUNDO); s.vertexShader = v; }; m.customProgramCacheKey = () => 'dviento'; return m; }
  prof(hojas, n = 'follaje') { const k = hojas ? 'ph' : 'pv', K = k + (hojas ? n : ''); if (this[K]) return this[K]; const m = this[K] = new THREE.MeshDepthMaterial(hojas ? { alphaMap: this.par(n)[1], alphaTest: .36, side: THREE.DoubleSide } : {}); m.onBeforeCompile = s => { Object.assign(s.uniforms, U); let v = s.vertexShader; v = cambiar(v, '#include <common>', '#include <common>\nvarying vec3 vMundo;' + VIENTO); v = cambiar(v, '#include <project_vertex>', PROY); s.vertexShader = v; conLod(s, 'aLodS'); }; m.customProgramCacheKey = () => k; return m; }
  /** arbol lejano: un cartel que mira a la camara, con color y normales del arbol real */
  cartel(at) {
    const cuerpo = (som) => `attribute vec4 aI; attribute vec2 aK; uniform vec3 uOjo, uSolDir; uniform float uLK; uniform vec4 uCaja[9]; uniform vec4 uCor;`, armar = som => `vec4 _cj = uCaja[ int( aK.x+.5 ) ]; float _dd = distance( aI.xz, uOjo.xz )*uLK; vec2 _h = ${som ? '( projectionMatrix[2][3] < -.5 ? uOjo.xz-aI.xz : uSolDir.xz )' : 'uOjo.xz-aI.xz'}; _h = normalize( _h+vec2(1e-5,0.) ); vec3 _r = vec3( _h.y, 0., -_h.x ); float _sg = fract( aK.y*7.13 ) > .5 ? 1. : -1.; vec3 transformed = aI.xyz + ( _r*position.x*_cj.x + vec3( 0., position.y*_cj.y-.1, 0. ) )*aI.w; float _ti = aK.x*2. + step( .5, fract( aK.y*3.7 ) ); vec2 _uv = vec2( ( position.x*_sg+.5 )*.98+.01, position.y*.985+.0075 ); vCu = ( vec2( mod( _ti, 6. ), floor( _ti/6. ) ) + _uv )*vec2( 1./6., 1./3. ); vAl = position.y; vLo = smoothstep( ${som ? 'uCor.x, uCor.y' : 'uCor.z, uCor.w'}, _dd ); if ( vLo <= 0. ) transformed = vec3( 0., -9e3, 0. );`;
    const V = 'varying vec2 vCu; varying float vAl, vLo;'; const m = new THREE.MeshStandardMaterial({ roughness: .9 }), u = { tA: { value: at.c }, tB_: { value: at.n }, uCaja: { value: at.cajas }, uCor: this.uCor = { value: new THREE.Vector4(24, 30, 32, 40) } };
    m.onBeforeCompile = s => { Object.assign(s.uniforms, U, u); s.vertexShader = cambiar(cambiar(s.vertexShader, '#include <common>', '#include <common>\n' + cuerpo() + V + 'varying vec3 vR, vF; varying float vTi, vFr;'), '#include <begin_vertex>', armar(false) + ' vR = _r*_sg; vF = vec3( _h.x, 0., _h.y ); vTi = fract( aK.y*5.31 ); vFr = _dd;'); let f = s.fragmentShader; f = cambiar(f, '#include <common>', `#define SOL_LEJOS mix( .22, .95, smoothstep( .25, .95, vAl ) )\n#include <common>\nuniform sampler2D tA, tB_; ${V} varying vec3 vR, vF; varying float vTi, vFr;` + TRAMA + RUIDO);
      f = cambiar(f, '#include <map_fragment>', `vec4 _t = texture2D( tA, vCu ); vec2 _d = fwidth( vCu*2048. ); float _mip = max( 0., .5*log2( max( dot( _d, _d )*.5, 1. ) ) ); if ( _t.a*( 1.+_mip*.22 ) < .42 || trama( gl_FragCoord.xy ) >= vLo ) discard; diffuseColor.rgb = _t.rgb*_t.rgb/max( _t.a*_t.a, .05 )*( .72+.56*vTi )*mix( .45, 1., smoothstep( 0., .75, vAl ) );`);
      f = cambiar(f, '#include <normal_fragment_begin>', `vec3 _n = texture2D( tB_, vCu ).xyz*2.-1.; vec3 normal = normalize( ( viewMatrix*vec4( vR*_n.x + vec3( 0., _n.y+.25, 0. ) + vF*max( _n.z, .15 ), 0. ) ).xyz ); vec3 nonPerturbedNormal = normal;`); s.fragmentShader = f; }; m.customProgramCacheKey = () => 'cartel';
    const p = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }); p.onBeforeCompile = s => { Object.assign(s.uniforms, U, u); s.vertexShader = cambiar(cambiar(s.vertexShader, '#include <common>', '#include <common>\n' + cuerpo() + V), '#include <begin_vertex>', armar(true)); s.fragmentShader = cambiar(cambiar(s.fragmentShader, '#include <common>', '#include <common>\nuniform sampler2D tA; ' + V + TRAMA), '#include <map_fragment>', 'if ( texture2D( tA, vCu ).a < .34 || trama( gl_FragCoord.xy ) >= vLo ) discard;'); }; p.customProgramCacheKey = () => 'cartelp'; return [m, p];
  }
  /** triplanar para mallas SDF. partes: [{s:0|1 (juego), e:escala, c:[r,g,b], r:rug, m:metal, em:emision}] */
  tri(a, b, partes, o = {}) {
    const [ca, na] = this.par(a), [cb, nb] = this.par(b ?? a); const n = 6, P = [...partes]; while (P.length < n) P.push(partes[partes.length - 1]);
    const uP = P.map(p => new THREE.Vector4(p.s ?? 0, p.e ?? 1, p.r ?? 1, p.m ?? 0)), uC = P.map(p => new THREE.Vector4(...(p.c ?? [1, 1, 1]), p.plano ?? 0)), uE = P.map(p => new THREE.Vector3(...(p.em ?? [0, 0, 0])));
    const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }); m.partes = { uP, uC, uE, a, b: b ?? a };
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, U, { tCa: { value: ca }, tNa: { value: na }, tCb: { value: cb }, tNb: { value: nb }, uP: { value: uP }, uC: { value: uC }, uE: { value: uE } }); let f = s.fragmentShader, v = s.vertexShader;
      v = cambiar(v, '#include <common>', `#include <common>\nattribute vec4 aDat; varying vec3 vOb; varying vec3 vOn; varying float vAo; flat varying float vMat; uniform float uT;`);
      v = cambiar(v, '#include <begin_vertex>', `#include <begin_vertex>\n vOb = position; vOn = normal; vAo = aDat.y; vMat = floor( aDat.x*255.+.5 );
 #ifdef USE_INSTANCING
  vOb += instanceMatrix[3].xyz*.37; vOb *= length( instanceMatrix[0].xyz );
 #endif
 ${o.tunica ? 'float _k = smoothstep( 1.15, .1, position.y ); transformed.x += _k*.022*sin( uT*1.5+position.y*3.+position.z*5. ); transformed.z += _k*.020*sin( uT*1.2+position.x*6.+position.y*2. );' : ''}`);
      f = cambiar(f, '#include <common>', `#include <common>\nvarying vec3 vOb; varying vec3 vOn; varying float vAo; flat varying float vMat; uniform sampler2D tCa, tNa, tCb, tNb; uniform vec4 uP[6]; uniform vec4 uC[6]; uniform vec3 uE[6]; uniform float uT;` + RUIDO);
      f = cambiar(f, '#include <map_fragment>', `int mi = int( clamp( vMat, 0., 5. )+.5 ); vec4 pr = uP[mi]; vec3 q = vOb*pr.y; vec3 bw = pow( abs( normalize( vOn ) ), vec3( 5. ) ); bw /= bw.x+bw.y+bw.z; vec3 dxq = dFdx(q), dyq = dFdy(q);
 vec3 col = vec3(0.), nX = vec3(0.), nY = vec3(0.), nZ = vec3(0.);
 if ( pr.x < .5 ) { col = textureGrad( tCa, q.zy, dxq.zy, dyq.zy ).rgb*bw.x + textureGrad( tCa, q.xz, dxq.xz, dyq.xz ).rgb*bw.y + textureGrad( tCa, q.xy, dxq.xy, dyq.xy ).rgb*bw.z; nX = textureGrad( tNa, q.zy, dxq.zy, dyq.zy ).rgb; nY = textureGrad( tNa, q.xz, dxq.xz, dyq.xz ).rgb; nZ = textureGrad( tNa, q.xy, dxq.xy, dyq.xy ).rgb; }
 else { col = textureGrad( tCb, q.zy, dxq.zy, dyq.zy ).rgb*bw.x + textureGrad( tCb, q.xz, dxq.xz, dyq.xz ).rgb*bw.y + textureGrad( tCb, q.xy, dxq.xy, dyq.xy ).rgb*bw.z; nX = textureGrad( tNb, q.zy, dxq.zy, dyq.zy ).rgb; nY = textureGrad( tNb, q.xz, dxq.xz, dyq.xz ).rgb; nZ = textureGrad( tNb, q.xy, dxq.xy, dyq.xy ).rgb; }
 float ao = mix( .18, 1., vAo ); diffuseColor.rgb = mix( col, vec3( 1. ), uC[mi].w )*uC[mi].rgb*ao; ${o.frag ?? ''}`);
      f = cambiar(f, '#include <roughnessmap_fragment>', `float roughnessFactor = clamp( dot( vec3( nX.b, nY.b, nZ.b ), bw )*pr.z, .1, 1. );`); f = cambiar(f, '#include <metalnessmap_fragment>', 'float metalnessFactor = pr.w;');
      f = cambiar(f, '#include <normal_fragment_maps>', `{ vec2 a=nX.rg*2.-1., b=nY.rg*2.-1., c=nZ.rg*2.-1.; vec3 sg = sign( vOn ); vec3 dl = vec3( 0., a.y, a.x )*bw.x + vec3( b.x, 0., b.y )*bw.y + vec3( c.x, c.y, 0. )*bw.z; dl *= ${(o.ns ?? 1).toFixed(2)}*( 1.-uC[mi].w );
 vec3 P1 = dFdx( vOb ), P2 = dFdy( vOb ), V1 = dFdx( -vViewPosition ), V2 = dFdy( -vViewPosition ); float g11 = dot(P1,P1), g12 = dot(P1,P2), g22 = dot(P2,P2), dt = g11*g22-g12*g12; if ( dt > 1e-16 ) { float e1 = dot(dl,P1), e2 = dot(dl,P2); vec3 pv = ( V1*( e1*g22-e2*g12 ) + V2*( e2*g11-e1*g12 ) )/dt; float lp = length( pv ); if ( lp < 2.5 ) normal = normalize( normal + pv ); } }`);
      f = cambiar(f, '#include <emissivemap_fragment>', 'totalEmissiveRadiance += uE[mi];'); if (o.vm) f = conVM(f); s.fragmentShader = f; s.vertexShader = v;
    }; m.customProgramCacheKey = () => 'tri' + (o.id ?? '') + (o.ns ?? '') + (o.vm ?? ''); return m;
  }
  /** pila de texturas en un arreglo: muchas capas de suelo con solo dos unidades */
  pila(noms, suf, srgb) { const S = TACTIL ? 512 : [1024, 2048, 2048][this.cal], N = noms.length, d = new Uint8Array(S * S * 4 * N), t = new THREE.DataArrayTexture(d, S, S, N); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = this.aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    this.cargas.push(Promise.all(noms.map((n, i) => new Promise(ok => { const im = new Image(); im.onload = () => { const c = document.createElement('canvas'); c.width = c.height = S; const x = c.getContext('2d', { willReadFrequently: true, colorSpace: 'srgb' }); x.translate(0, S); x.scale(1, -1); x.drawImage(im, 0, 0, S, S); d.set(x.getImageData(0, 0, S, S).data, i * S * S * 4); ok(); }; im.onerror = () => { console.warn('falta textura', n); ok(); }; { const u = `${import.meta.env?.BASE_URL ?? './'}texturas/${n}${suf}`; im.src = globalThis.__ruta?.(u) ?? u; } }))).then(() => { t.needsUpdate = true; t.onUpdate = () => { t.image.data = null; t.onUpdate = null; }; })); return t; }
  /** terreno: 7 capas mezcladas por mapa de superficies, con altura para que la tierra entre en las grietas */
  terreno(T) {
    const sp = new THREE.DataTexture(T.S, T.NX, T.NZ, THREE.RGBAFormat); sp.magFilter = sp.minFilter = THREE.LinearFilter; sp.needsUpdate = true; T.tipo = new Uint8Array(270 * 470 * 4); const tt = T.tTipo = new THREE.DataTexture(T.tipo, 270, 470, THREE.RGBAFormat); tt.magFilter = tt.minFilter = THREE.LinearFilter; const L = ['bosque', 'musgo', 'sendero', 'laja', 'ripio', 'roca', 'roca2', 'agujas', 'pastizal', 'treboles'], u = { tCb: { value: T.tCubre = (() => { T.cubre = new Uint8Array(540 * 940); const t = new THREE.DataTexture(T.cubre, 540, 940, THREE.RedFormat); t.magFilter = t.minFilter = THREE.LinearFilter; return t; })() }, tSp: { value: sp }, tTi: U.tTi = { value: tt }, uB: { value: new THREE.Vector4(T.X0, T.Z0, 1 / (T.NX * T.RES), 1 / (T.NZ * T.RES)) }, tCo: { value: this.pila(L, '_c.jpg', true) }, tNo: { value: this.pila(L, '_n.jpg', false) } };
    const crear = lej => { const m = new THREE.MeshStandardMaterial({ roughness: 1 }); m.onBeforeCompile = s => {
      Object.assign(s.uniforms, U, u); let f = s.fragmentShader, v = s.vertexShader; v = cambiar(v, '#include <common>', '#include <common>\nvarying vec3 vMu; varying vec3 vNo;' + (lej ? 'attribute float aBaja; uniform vec3 uOjo;' : MORFO)); v = cambiar(v, '#include <begin_vertex>', '#include <begin_vertex>\nvMu = position; vNo = normal;' + (lej ? 'transformed.y -= aBaja*( 1.-smoothstep( 54., 59., distance( position.xz, uOjo.xz ) ) );' : 'morfo( transformed, vNo ); vMu = transformed;'));
      f = cambiar(f, '#include <common>', `#define SOL_LEJOS ( .16+.62*smoothstep( .35, .7, ff( vMu.xz*.09 ) ) )
#include <common>\nvarying vec3 vMu; varying vec3 vNo; uniform sampler2D tSp, tTi, tCb; uniform mediump sampler2DArray tCo, tNo; uniform vec4 uB; uniform float uHumedo; uniform vec3 uOjo;` + RUIDO + `
const mat2 R0 = mat2( 1., 0., 0., 1. ), R1 = mat2( .61, .79, -.79, .61 );
void capa( float i, float me, vec2 uv, vec2 dx, vec2 dy, float w, mat2 R, vec3 ti, inout vec3 c, inout vec3 n, inout float W ){ if ( w > .006 ) { vec3 q = textureGrad( tCo, vec3( uv, i ), dx, dy ).rgb; float k = pow( min( w, 1. )*( .30+.70*clamp( dot( q, vec3( .3, .6, .1 ) )/me, .25, 1.9 ) ), 5. ); c += q*ti*k; vec3 t = textureGrad( tNo, vec3( uv, i ), dx, dy ).rgb; n += vec3( R*( t.rg*2.-1. ), t.b )*k; W += k; } }`);
      f = cambiar(f, '#include <map_fragment>', `${lej ? 'if ( distance( vMu.xz, uOjo.xz ) < 50. ) discard;' : ''} vec2 p = vMu.xz; float n1_ = ff( p*1.7 ), n2_ = ff( p*.33+9. ), n3_ = ff( p*.085+31. ); vec4 sp = texture2D( tSp, ( p-uB.xy )*uB.zw + ( vec2( n1_, nn(p*2.3+4.) )-.5 )*.00065 );
 vec3 no = normalize( vNo ); float pend = smoothstep( .80, .66, no.y + ( n1_-.5 )*.16 );
 float wr = smoothstep( .25, .75, sp.b + ( n1_-.5 )*.5 ), wl = smoothstep( .48, .86, sp.g + ( n1_-.5 )*.4 + ( nn( p*8. )-.5 )*.3 )*( 1.-wr ), n0_ = nn( p*9.+11. )*.6+nn( p*21.+5. )*.4, ws = smoothstep( .10, 1.0, sp.r + ( n1_-.5 )*.62 + ( n0_-.5 )*.70 )*( 1.-wr ), hs = smoothstep( .48, .74, ff( p*1.9+40. )*.7+n0_*.3 ); wl *= 1.-ws*.75; float wk = pend*( 1.-wr*.8 )*( 1.-ws ); wl *= 1.-wk; ws *= 1.-wk; wr *= 1.-wk; float re = max( 0., 1.-wr-wl-ws-wk );
 float bor = smoothstep( .06, .75, sp.a )*( 1.-ws )*( 1.-wr ); vec4 ti = texture2D( tTi, ( p-uB.xy+1. )/vec2( 540., 940. ) ); float hj = .25+.75*smoothstep( .15, .75, ti.b + ( n1_-.5 )*.9 ), gr = max( smoothstep( .38, .62, ti.g + ( n1_-.5 )*.55 )*.92, bor*smoothstep( .28, .56, n2_*.5+n1_*.5+.04 )*.95 ), mu = smoothstep( .40, .70, ti.r + ( n1_-.5 )*.65 + ( n2_-.5 )*.25 + bor*.10 )*.92;
 float cb = texture2D( tCb, ( p-uB.xy+.5 )/vec2( 540., 940. ) ).r, tr = smoothstep( .30, .62, cb + ( n1_-.5 )*.62 + ( n0_-.5 )*.26 ), wt = ( re + ws*.35*smoothstep( .75, .3, sp.r ) )*tr; re = max( 0., re-wt );
 float wg = re*gr, wm = ( re-wg )*mu, wb = re-wg-wm, gv = smoothstep( .50, .68, n2_*.55+n1_*.32+n0_*.13 ); // en la playa y la calle: tierra apisonada con manchones de piedrita
 vec2 r1 = p*.46, r2 = vec2( p.x*.61+p.y*.79, -p.x*.79+p.y*.61 )*.40; vec2 dx1 = dFdx(r1)*.62, dy1 = dFdy(r1)*.62, dx2 = dFdx(r2)*.62, dy2 = dFdy(r2)*.62; vec3 col = vec3(0.), nr = vec3(0.); float W = 0.;
 // hojarasca bajo los arboles de hoja, agujas bajo los cipreses, pasto en los claros, musgo en lo humedo, tierra en el sendero
 capa( 0., .074, r1, dx1, dy1, wb*hj + ( ws*mix( .62, .34, sp.r )+wr*.30 )*hs, R0, vec3( 1. ), col, nr, W ); capa( 7., .068, r2*1.3+.37, dx2*1.3, dy2*1.3, wb*( 1.-hj ), R1, vec3( 1.10, 1.02, .78 ), col, nr, W );
 capa( 1., .072, r1*.9+.13, dx1*.9, dy1*.9, wm, R0, vec3( 1. ), col, nr, W ); capa( 8., .080, r2*.8+.6, dx2*.8, dy2*.8, wg, R1, mix( vec3( .92, 1.06, .74 ), vec3( 1.08, 1.02, .80 ), n2_ ), col, nr, W );
 capa( 2., .056, r2*1.1, dx2*1.1, dy2*1.1, ws*1.05, R1, mix( vec3( 1.10, 1.08, 1.02 ), vec3( 1. ), smoothstep( .4, 1., sp.r ) ), col, nr, W ); capa( 3., .075, r2*.9+.2, dx2*.9, dy2*.9, wl, R1, vec3( .74, .73, .62 ), col, nr, W ); capa( 4., .070, r1*2.1, dx1*2.1, dy1*2.1, wr*mix( .10, .92, gv ), R0, vec3( .98, .95, .92 ), col, nr, W ); capa( 2., .056, r1*1.25+.4, dx1*1.25, dy1*1.25, wr*mix( 1., .62, gv ), R0, vec3( 1.12, 1.09, 1.04 ), col, nr, W );
 capa( 9., .070, r1*1.92, dx1*1.92, dy1*1.92, wt*mix( 1., .72, n2_ ), R0, mix( vec3( .90, 1., .86 ), vec3( 1.06, 1.02, .92 ), n2_ ), col, nr, W ); capa( 9., .070, r2*1.75+.31, dx2*1.75, dy2*1.75, wt*mix( .55, 1., smoothstep( .4, .6, ff( p*.6+21. ) ) ), R1, vec3( .94, 1., .88 ), col, nr, W );
 vec3 dRoca = vec3( 0. ); if ( wk > .006 ) { vec3 b = pow( abs( no ), vec3( 4. ) ); b /= b.x+b.y+b.z; vec3 q = vMu*.36; vec3 dq = dFdx(q), eq = dFdy(q); float cr = smoothstep( .4, .6, n3_*.6+n2_*.4 ) > .5 ? 6. : 5.; vec3 a1 = textureGrad( tNo, vec3( q.zy, cr ), dq.zy, eq.zy ).rgb, a2 = textureGrad( tNo, vec3( q.xz, cr ), dq.xz, eq.xz ).rgb, a3 = textureGrad( tNo, vec3( q.xy, cr ), dq.xy, eq.xy ).rgb; vec3 cq = textureGrad( tCo, vec3( q.zy, cr ), dq.zy, eq.zy ).rgb*b.x + textureGrad( tCo, vec3( q.xz, cr ), dq.xz, eq.xz ).rgb*b.y + textureGrad( tCo, vec3( q.xy, cr ), dq.xy, eq.xy ).rgb*b.z; cq = mix( cq, cq*vec3( .62, .74, .48 ), smoothstep( .55, .75, no.y*.35+n1_*.7+n2_*.2 ) ); cq *= vec3( .92, .88, .74 ); float k = pow( wk*.95, 5. ); col += k*cq; W += k; nr += k*vec3( 0., 0., a1.b*b.x+a2.b*b.y+a3.b*b.z ); dRoca = wk*( vec3( 0., a1.g*2.-1., a1.r*2.-1. )*b.x + vec3( a3.r*2.-1., a3.g*2.-1., 0. )*b.z ); }
 W = max( W, 1e-7 ); col /= W; nr /= W; float mj = max( 0., uHumedo-1. )/1.35; float ch = smoothstep( .52, .66, ff( p*.42+3. )+.10*ws-pend )*mj*( 1.-wl*.5 )*smoothstep( .962, .993, no.y ); float hum = clamp( .45*smoothstep( .30, .85, ff( p*.21+3. ) )*min( uHumedo, 1. )+mj*.75, 0., 1.35 ); col *= 1.-.26*hum*( 1.-ws*.55*( 1.-mj ) ); col *= 1.-.42*ch; col *= .94+.12*n2_; diffuseColor.rgb = col;`);
      f = cambiar(f, '#include <roughnessmap_fragment>', 'float roughnessFactor = mix( clamp( ( .62+.38*nr.b )*( 1.-.34*mj ), .42, 1. ), .07, ch*.92 );');
      f = cambiar(f, '#include <normal_fragment_maps>', `{ vec3 d = vec3( nr.x, 0., nr.y )*.85 + dRoca*.8; d *= 1.-.92*ch; vec3 nw = normalize( no + d - no*dot( no, d )*.5 ); normal = normalize( ( viewMatrix*vec4( nw, 0. ) ).xyz ); }`);
      f = cambiar(f, '#include <aomap_fragment>', '#include <aomap_fragment>\n reflectedLight.indirectSpecular *= mix( .55, .16, ch ); reflectedLight.indirectDiffuse *= mix( 1.38, .96, smoothstep( .15, .85, ti.a ) );'); // en los claros entra cielo; bajo los arboles, mucho menos
      s.fragmentShader = f; s.vertexShader = v; }; m.customProgramCacheKey = () => 'terreno' + (lej ? 'l' : ''); return m; };
    const m = crear(false); m.lejos = crear(true); const p = m.prof = new THREE.MeshDepthMaterial(); p.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.vertexShader = cambiar(cambiar(s.vertexShader, '#include <common>', '#include <common>\n' + MORFO), '#include <begin_vertex>', '#include <begin_vertex>\nvec3 _n = vec3( 0., 1., 0. ); morfo( transformed, _n );'); }; p.customProgramCacheKey = () => 'terrenop'; return m;
  }
  /** agua quieta y oscura con hojas flotando. Refleja el cielo entre los troncos */
  agua() {
    const [ho] = this.par('bosque'), u = this.uAg = { tHo: { value: ho }, uCielo: { value: new THREE.Color(.2, .2, .2) } }, m = this.mAg = new THREE.MeshStandardMaterial({ color: 0x0d0a06, roughness: .09, metalness: 0, transparent: true, depthWrite: true });
    m.onBeforeCompile = s => { Object.assign(s.uniforms, U, u); s.vertexShader = cambiar(cambiar(s.vertexShader, '#include <common>', '#include <common>\nvarying vec3 vMu;'), '#include <begin_vertex>', '#include <begin_vertex>\nvMu = ( modelMatrix*vec4( position, 1. ) ).xyz;'); let f = s.fragmentShader;
      f = cambiar(f, '#include <common>', '#include <common>\nvarying vec3 vMu; uniform sampler2D tHo; uniform vec3 uCielo; uniform float uT;' + RUIDO);
      f = cambiar(f, '#include <map_fragment>', `vec2 p = vMu.xz; float o1 = ff( p*2.6+vec2( uT*.09, uT*.05 ) ), o2 = ff( p*6.5-vec2( uT*.13, uT*.07 ) ), hf = smoothstep( .54, .60, ff( p*.9+4. )*.62 + nn( p*9.+2. )*.42 ); vec3 hc = texture2D( tHo, p*.62 ).rgb; float ho_ = hf*smoothstep( .035, .085, dot( hc, vec3( .33 ) ) ); vec3 vv = normalize( cameraPosition-vMu ); float fr = .025+.975*pow( 1.-clamp( vv.y, 0., 1. ), 4. ); diffuseColor.rgb = mix( vec3( .020, .013, .006 ), hc*vec3( .95, .72, .48 )*.9, ho_ ); diffuseColor.a = mix( clamp( .62+fr, 0., 1. ), 1., ho_ );`);
      f = cambiar(f, '#include <roughnessmap_fragment>', 'float roughnessFactor = mix( .07, .85, ho_ );');
      f = cambiar(f, '#include <normal_fragment_maps>', 'vec3 nw = normalize( vec3( ( o1-.5 )*.05+( o2-.5 )*.028, 1., ( ff( p*2.6+11.+uT*.06 )-.5 )*.05 ) ); normal = normalize( ( viewMatrix*vec4( nw, 0. ) ).xyz );');
      f = cambiar(f, '#include <emissivemap_fragment>', `{ vec3 r = reflect( -vv, nw ); float az = atan( r.x, r.z ), tr = smoothstep( .40, .62, nn( vec2( az*13., 3. ) )*.6+nn( vec2( az*31., r.y*3. ) )*.4 )*smoothstep( .02, .55, r.y+.18*nn( vec2( az*9., 7. ) ) ); totalEmissiveRadiance += uCielo*fr*( .010+.10*tr )*( 1.-ho_ ); }`);
      f = cambiar(f, '#include <aomap_fragment>', '#include <aomap_fragment>\n reflectedLight.indirectSpecular *= mix( .26, .5, ho_ );'); // arriba hay bosque: el cielo casi no llega
      s.fragmentShader = f; }; m.customProgramCacheKey = () => 'agua'; return m;
  }
  listo(aviso) { let n = 0; const N = this.cargas.length; return Promise.all(this.cargas.map(p => p.then(() => aviso?.(++n / N)))); }
}
