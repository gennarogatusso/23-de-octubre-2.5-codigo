// Sombras del sol y la luna en dos cascadas centradas en el jugador: no cambian al girar la cabeza ni "caminan" al avanzar
import * as THREE from 'three';
import { SunLightShadow } from 'three/addons/lights/SunLightShadow.js';
const D = new THREE.Vector3(), C = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0), O = new THREE.Vector3(), M = new THREE.Matrix4(), I = new THREE.Matrix4();
export class SombraSol extends SunLightShadow {
  constructor(cerca = 26, lejos = 92) { super(); this.radios = [cerca, lejos]; this.ancla = new THREE.Vector3(1e9, 0, 0); this.techo = 120; }
  updateMatrices(luz, cam) {
    if (!cam) return; const bx = Math.min(.25, (Math.ceil(this.radius) + 1) / this.mapSize.x), res = this.mapSize.x * (1 - 2 * bx); D.setFromMatrixPosition(luz.matrixWorld).negate().normalize(); M.lookAt(O, D, Y); I.copy(M).transpose();
    // la grilla de la sombra se cuenta desde un ancla cercana: con el sol moviendose, contarla desde el centro del mapa la hacia temblar
    C.setFromMatrixPosition(cam.matrixWorld); if (C.distanceToSquared(this.ancla) > 1600) this.ancla.set(Math.round(C.x / 8) * 8, Math.round(C.y / 8) * 8, Math.round(C.z / 8) * 8); const c = C.sub(this.ancla).applyMatrix4(I), x = c.x, y = c.y, z = c.z;
    for (let i = 0; i < 2; i++) {
      this._viewports[i].set(i + bx, bx, 1 - 2 * bx, 1 - 2 * bx); const r = this.radios[i], R = (r + .4) / (1 - 1 / res), t = 2 * R / res, k = this._cameras[i]; k.esLejos = i === 1; this._cascadeData[i].set(-1e10, r, i ? r * .78 : r * .82, 0);
      k.position.set(Math.round(x / t) * t, Math.round(y / t) * t, z + r + this.techo).applyMatrix4(M).add(this.ancla); k.quaternion.setFromRotationMatrix(M); k.left = k.bottom = -R; k.right = k.top = R; k.near = .5; k.far = 2 * r + this.techo + 1; k.coordinateSystem = this.camera.coordinateSystem; k._reversedDepth = this.camera.reversedDepth; k.updateProjectionMatrix(); k.updateMatrixWorld(); this._updateMatrix(k, this._matrices[i], this._frustums[i], this._viewports[i]);
    }
  }
}
