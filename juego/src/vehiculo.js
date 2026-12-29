// Conducción del único Beetle del escenario. No crea ni duplica el vehículo.
import * as THREE from 'three';
import { acerca, clamp } from './util.js';
import { LIM } from './mundo/terreno.js';

const DURACION_CINEMATICA = 4;
const DISTANCIA_EJES = 2.27;
const V = (x, y, z) => new THREE.Vector3(x, y, z);

export class Vehiculo {
  constructor(w, juego) {
    Object.assign(this, w);
    this.juego = juego;
    this.auto = this.lug.auto;
    this.colInicial = this.lug.autoCol || [];
    this.colActual = this.colInicial;
    this.inicial = {
      posicion: this.auto.position.clone(),
      rotacion: this.auto.rotation.clone()
    };
    this.ocupado = false;
    this.modo = 'apagado';
    this.pausado = false;
    this.ultimo = null;
    this.tiempoCine = 0;
    this.velocidad = 0;
    this.volante = 0;
    this._refs();
  }

  reset() {
    if (this.colActual && this.colActual !== this.colInicial) {
      for (const q of this.colActual) q.on = false;
    }
    for (const q of this.colInicial) q.on = true;
    this.colActual = this.colInicial;
    this.lug.autoCol = this.colInicial;
    this.auto.position.copy(this.inicial.posicion);
    this.auto.rotation.copy(this.inicial.rotacion);
    this.auto.updateMatrixWorld(true);
    this.ocupado = false;
    this.modo = 'apagado';
    this.pausado = false;
    this.ultimo = null;
    this.tiempoCine = 0;
    this.velocidad = 0;
    this.volante = 0;
    if (this.juego?.faros) this.juego.faros.intensity = 0;
    this._refs();
  }

  iniciarCinematica() {
    this.reset();
    this.ocupado = true;
    this.modo = 'cinematica';
    this.pausado = false;
    this.ultimo = performance.now();
    this.tiempoCine = 0;
    this.velocidad = 1.15;
    this.volante = 0;
    for (const q of this.colActual) q.on = false;
    this.jug.libre = false;
    this.jug.manosVisibles = false;
    this.jug.prendido = false;
    this.jug.fl = 0;
    this.jug.tecla = {};
    if (this.juego?.faros) this.juego.faros.intensity = this.juego.tiempo.osc > .25 ? 48 : 0;
    this._refs();
  }

  pausar() {
    if (!this.ocupado || this.pausado) return;
    this.pausado = true;
    this.ultimo = null;
  }

  reanudar() {
    if (!this.ocupado || !this.pausado) return;
    this.pausado = false;
    this.ultimo = performance.now();
  }

  paso() {
    if (!this.ocupado || this.pausado) return;
    const ahora = performance.now();
    const delta = Math.max(0, Math.min(4, (ahora - (this.ultimo ?? ahora)) / 1000));
    this.ultimo = ahora;

    if (this.modo === 'cinematica') {
      const usado = Math.min(delta, DURACION_CINEMATICA - this.tiempoCine);
      this._simular(usado, false, true);
      this.tiempoCine = Math.min(DURACION_CINEMATICA, this.tiempoCine + usado);
      if (this.tiempoCine >= DURACION_CINEMATICA - 1e-4) {
        this.tiempoCine = DURACION_CINEMATICA;
        this.modo = 'jugador';
        this.ultimo = ahora;
      }
      return;
    }

    if (this.modo === 'jugador') this._simular(Math.min(delta, .2), true, false);
  }

  _simular(delta, recibeControles, cinematica) {
    let restante = delta;
    while (restante > 1e-6) {
      const dt = Math.min(1 / 60, restante);
      this._pasoFisico(dt, recibeControles, cinematica);
      restante -= dt;
    }
  }

  _pasoFisico(dt, recibeControles, cinematica) {
    const k = this.jug.tecla || {};
    if (cinematica) {
      this.velocidad = Math.min(3.25, this.velocidad + .52 * dt);
      this.volante = 0;
    } else if (recibeControles) {
      const acelera = !!(k.KeyW || k.ArrowUp);
      const frena = !!(k.KeyS || k.ArrowDown);
      const frenoMano = !!k.Space;
      if (acelera) this.velocidad = Math.min(13.5, this.velocidad + 4.2 * dt);
      if (frena) {
        if (this.velocidad > .12) this.velocidad = Math.max(0, this.velocidad - 9.5 * dt);
        else this.velocidad = Math.max(-4.2, this.velocidad - 2.4 * dt);
      }
      if (frenoMano) this.velocidad = acerca(this.velocidad, 0, 14, dt);
      if (!acelera && !frena && !frenoMano) this.velocidad *= Math.exp(-.42 * dt);
      this.velocidad = clamp(this.velocidad, -4.2, 13.5);
      const giro = (k.KeyD || k.ArrowRight ? 1 : 0) - (k.KeyA || k.ArrowLeft ? 1 : 0);
      this.volante = acerca(this.volante, giro, 5, dt);
    }

    const yaw0 = this.auto.rotation.y;
    const giro = this.volante * (this.velocidad / DISTANCIA_EJES) * Math.tan(.42);
    const yaw = yaw0 + giro * dt;
    const yawMedio = yaw0 + giro * dt * .5;
    const x = this.auto.position.x + Math.sin(yawMedio) * this.velocidad * dt;
    const z = this.auto.position.z + Math.cos(yawMedio) * this.velocidad * dt;

    if (Math.abs(this.velocidad) > .015 && !this._puedeAvanzar(x, z, yaw)) {
      this.velocidad = acerca(this.velocidad, 0, 12, dt);
      this.volante = acerca(this.volante, 0, 5, dt);
      this._aplicarTerreno(this.auto.position.x, this.auto.position.z, yaw0);
    } else {
      this.auto.position.x = x;
      this.auto.position.z = z;
      this._aplicarTerreno(x, z, yaw);
    }

    this._refs();
  }

  _ruedas(x, z, yaw) {
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const altura = (u, v) => {
      const wx = x + u * c + v * s;
      const wz = z - u * s + v * c;
      return this.T.suelo(wx, wz, this.auto.position.y)[0];
    };
    const derF = altura(.62, 1.52), izqF = altura(-.62, 1.52);
    const derT = altura(.62, -.75), izqT = altura(-.62, -.75);
    return {
      frente: (derF + izqF) * .5,
      atras: (derT + izqT) * .5,
      derecha: (derF + derT) * .5,
      izquierda: (izqF + izqT) * .5,
      minimo: Math.min(derF, izqF, derT, izqT),
      maximo: Math.max(derF, izqF, derT, izqT)
    };
  }

  _puedeAvanzar(x, z, yaw) {
    if (x < LIM.x0 + 2 || x > LIM.x1 - 2 || z < LIM.z0 + 2 || z > LIM.z1 - 2) return false;
    const ruedas = this._ruedas(x, z, yaw);
    if (ruedas.maximo - ruedas.minimo > 1.45) return false;

    const c = Math.cos(yaw), s = Math.sin(yaw);
    const esquinas = [[-.66, -1.78], [.66, -1.78], [-.66, 1.78], [.66, 1.78]];
    for (const [u, v] of esquinas) {
      const wx = x + u * c + v * s;
      const wz = z - u * s + v * c;
      const suelo = this.T.suelo(wx, wz, this.auto.position.y)[0];
      const prueba = { x: wx, z: wz };
      this.col.bajo = null;
      this.col.resolver(prueba, .32, suelo, 1.35);
      if (Math.hypot(prueba.x - wx, prueba.z - wz) > .07) return false;
    }

    for (const i of this.veg.cerca_(x, z, 3.1)) {
      const t = this.veg.X[i], radio = this.veg.radioDe(t);
      if (radio < .72) continue;
      if ((x - t[0]) ** 2 + (z - t[2]) ** 2 < (radio + .92) ** 2) return false;
    }
    return true;
  }

  _aplicarTerreno(x, z, yaw) {
    const h = this._ruedas(x, z, yaw);
    this.auto.position.set(x, h.frente * .33 + h.atras * .67 - .022, z);
    this.auto.rotation.order = 'YXZ';
    this.auto.rotation.set(-Math.atan2(h.frente - h.atras, 2.27), yaw, Math.atan2(h.derecha - h.izquierda, 1.24));
  }

  _refs() {
    this.auto.updateMatrixWorld(true);
    const mundo = (x, y, z) => this.auto.localToWorld(V(x, y, z));
    const asiento = mundo(.32, 1.17, .12);
    const puerta = mundo(1.35, 0, .15);
    const luces = [mundo(.53, .72, 2.02), mundo(-.53, .72, 2.02)];
    if (this.lug.asiento?.copy) this.lug.asiento.copy(asiento); else this.lug.asiento = asiento;
    if (this.lug.puerta?.copy) this.lug.puerta.copy(puerta); else this.lug.puerta = puerta;
    for (let i = 0; i < 2; i++) {
      if (this.lug.luces?.[i]?.copy) this.lug.luces[i].copy(luces[i]);
      else this.lug.luces[i] = luces[i];
    }
    this.lug.adelante.set(0, 0, 1).applyQuaternion(this.auto.quaternion);
    this.lug.adelante.y = 0;
    this.lug.adelante.normalize();
    this.lug.autoAng = this.auto.rotation.y;

    const faros = this.juego?.faros;
    if (faros) {
      const centro = this.lug.luces[0].clone().lerp(this.lug.luces[1], .5).addScaledVector(this.lug.adelante, .1);
      faros.position.copy(centro);
      faros.target.position.copy(centro).addScaledVector(this.lug.adelante, 10).add(V(0, -.9, 0));
      faros.target.updateMatrixWorld(true);
      if (this.ocupado) faros.intensity = this.juego.tiempo.osc > .25 ? 48 : 0;
    }
    this.juego?.motorS?.mover?.({ x: this.auto.position.x, y: this.auto.position.y + .6, z: this.auto.position.z });
  }

  vista() {
    if (!this.ocupado) return;
    this.auto.updateMatrixWorld(true);

    // El cuerpo ya existente se coloca en el asiento y se acomoda en postura de conducción.
    const cuerpo = this.jug.cu;
    if (cuerpo) {
      const pelvisY = this.jug.pierDatos?.pelvis?.y ?? .95;
      cuerpo.position.copy(this.auto.localToWorld(V(.32, 1.17 - pelvisY, .12)));
      cuerpo.rotation.order = 'YXZ';
      cuerpo.rotation.set(0, this.auto.rotation.y, 0);
      cuerpo.visible = true;
      for (const p of this.jug.pier || []) {
        const h = p.h, b = p.base;
        if (h.pelvis && b.pelvis) h.pelvis.position.copy(b.pelvis);
        if (h.torso) h.torso.rotation.x = -.08;
        for (const l of ['L', 'R']) {
          if (h['muslo' + l]) h['muslo' + l].rotation.x = -.62;
          if (h['pierna' + l]) h['pierna' + l].rotation.x = 1.05;
          if (h['pie' + l]) h['pie' + l].rotation.x = -.35;
        }
      }
      cuerpo.updateMatrixWorld(true);
    }

    if (this.modo === 'cinematica') {
      const t = clamp(this.tiempoCine / DURACION_CINEMATICA);
      const e = t * t * (3 - 2 * t);
      const camaraLocal = V(
        THREE.MathUtils.lerp(2.8, .32, e),
        THREE.MathUtils.lerp(2.25, 1.52, e),
        THREE.MathUtils.lerp(3.65, .42, e)
      );
      const mirarLocal = V(
        .32,
        THREE.MathUtils.lerp(1.28, 1.45, e),
        THREE.MathUtils.lerp(.12, 8, e)
      );
      this.cam.position.copy(this.auto.localToWorld(camaraLocal));
      this.cam.lookAt(this.auto.localToWorld(mirarLocal));
    } else {
      this.cam.position.copy(this.auto.localToWorld(V(.32, 1.52, .42)));
      this.cam.lookAt(this.auto.localToWorld(V(.32, 1.45, 8)));
    }
    this.cam.updateMatrixWorld(true);

    this.jug.p.set(this.auto.position.x, this.auto.position.y, this.auto.position.z);
    this.jug.yaw = Math.atan2(-this.lug.adelante.x, -this.lug.adelante.z);
    this.jug.pitch = 0;
    this.jug.vx = this.lug.adelante.x * this.velocidad;
    this.jug.vz = this.lug.adelante.z * this.velocidad;
    this.jug.velo = Math.abs(this.velocidad);
  }

  salir() {
    if (!this.ocupado || this.modo !== 'jugador' || Math.abs(this.velocidad) > .38) return false;
    const salida = this.auto.localToWorld(V(1.35, 0, .15));
    const yaw = Math.atan2(-this.lug.adelante.x, -this.lug.adelante.z);
    this.jug.ponerEn(salida.x, salida.z, yaw);
    this.jug.libre = true;
    this.jug.manosVisibles = true;
    this.jug.prendido = this.juego.tiempo.osc > .4;
    this.jug.fl = 0;
    this.jug.tecla = {};
    this.jug.piernasOk = true;

    for (const q of this.colActual) q.on = false;
    this.colActual = this.col.caja(this.auto.position.x, this.auto.position.z, .86, 2.15, this.auto.rotation.y, 1.4);
    this.lug.autoCol = this.colActual;
    this.ocupado = false;
    this.modo = 'apagado';
    this.pausado = false;
    this.ultimo = null;
    this.velocidad = 0;
    this.volante = 0;
    if (this.juego?.faros) this.juego.faros.intensity = 0;
    this._refs();
    this.juego?.listoMundo?.();
    return true;
  }

  snapshot() {
    return {
      x: this.auto.position.x, y: this.auto.position.y, z: this.auto.position.z,
      rx: this.auto.rotation.x, ry: this.auto.rotation.y, rz: this.auto.rotation.z
    };
  }

  restaurar(s) {
    this.reset();
    if (!s || !Number.isFinite(s.x) || !Number.isFinite(s.z)) return;
    for (const q of this.colInicial) q.on = false;
    this.auto.position.set(s.x, Number.isFinite(s.y) ? s.y : this.inicial.posicion.y, s.z);
    this.auto.rotation.set(
      Number.isFinite(s.rx) ? s.rx : 0,
      Number.isFinite(s.ry) ? s.ry : this.inicial.rotacion.y,
      Number.isFinite(s.rz) ? s.rz : 0
    );
    this.colActual = this.col.caja(this.auto.position.x, this.auto.position.z, .86, 2.15, this.auto.rotation.y, 1.4);
    this.lug.autoCol = this.colActual;
    this._refs();
  }
}
