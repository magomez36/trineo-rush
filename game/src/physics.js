/**
 * Simulación del trineo. No conoce Three.js ni el DOM: se prueba con Node y da
 * el mismo resultado en cualquier celular porque siempre avanza en pasos fijos.
 */
export const STEP = 1 / 120;

export const TUNING = {
  maxSpeed: 32, // m/s; con 1866 m, ni la vuelta perfecta baja de 40 s
  acceleration: 13,
  brake: 26,
  reverseSpeed: 6,
  drag: 2.5, // al soltar el acelerador
  snowMaxSpeed: 11, // fuera del hielo
  snowDrag: 22,
  steerRate: 1.75, // rad/s
  grip: 3.6, // cuánto tarda en dejar de deslizar de lado
  wallBounce: 0.25,
};

export function createSled(track) {
  const start = track.at(0);
  return {
    x: start.x,
    z: start.z,
    heading: Math.atan2(start.fx, start.fz),
    vx: 0,
    vz: 0,
    steer: 0,
    speed: 0,
    slip: 0,
    side: 0,
    offTrack: false,
    hitWall: false,
    s: 0,
    /** Metros avanzados en la vuelta. Retroceder resta. */
    progress: 0,
  };
}

/** `input`: steer de -1 (izquierda) a 1 (derecha), throttle y brake booleanos. */
export function stepSled(sled, input, track, dt = STEP) {
  const T = TUNING;
  // El volante responde rápido, pero sin saltos.
  sled.steer += (input.steer - sled.steer) * Math.min(1, 9 * dt);

  let fx = Math.sin(sled.heading);
  let fz = Math.cos(sled.heading);
  let forward = sled.vx * fx + sled.vz * fz;

  // Gira poco parado y algo menos a fondo, para poder corregir en recta.
  const pace = Math.min(Math.abs(forward) / 8, 1);
  const calm = 1 - 0.35 * Math.min(Math.abs(forward) / T.maxSpeed, 1);
  sled.heading -= sled.steer * T.steerRate * pace * calm * Math.sign(forward || 1) * dt;

  fx = Math.sin(sled.heading);
  fz = Math.cos(sled.heading);
  forward = sled.vx * fx + sled.vz * fz;
  let lateral = sled.vx * -fz + sled.vz * fx;

  const limit = sled.offTrack ? T.snowMaxSpeed : T.maxSpeed;
  if (input.brake) {
    forward = Math.max(forward - (forward > 0 ? T.brake : T.acceleration * 0.5) * dt, -T.reverseSpeed);
  } else if (input.throttle && forward < limit) {
    const push = T.acceleration * (1 - 0.6 * Math.max(forward, 0) / T.maxSpeed);
    forward = Math.min(forward + push * dt, limit);
  } else if (!input.throttle) {
    forward -= Math.sign(forward) * Math.min(Math.abs(forward), T.drag * dt);
  }
  if (forward > limit) forward = Math.max(forward - T.snowDrag * dt, limit);
  lateral *= Math.exp(-T.grip * dt);

  sled.vx = fx * forward - fz * lateral;
  sled.vz = fz * forward + fx * lateral;
  sled.x += sled.vx * dt;
  sled.z += sled.vz * dt;

  let p = track.project(sled.x, sled.z, sled.s);
  const maxSide = track.wall - 0.7;
  sled.hitWall = Math.abs(p.side) > maxSide;
  if (sled.hitWall) {
    // El muro impide salir del recorrido: no existen atajos por el campo.
    const sign = Math.sign(p.side);
    const rx = -p.fz * sign;
    const rz = p.fx * sign;
    sled.x = p.px + rx * maxSide;
    sled.z = p.pz + rz * maxSide;
    const out = sled.vx * rx + sled.vz * rz;
    if (out > 0) {
      sled.vx -= rx * out * (1 + T.wallBounce);
      sled.vz -= rz * out * (1 + T.wallBounce);
    }
    p = track.project(sled.x, sled.z, sled.s);
  }

  // Diferencia por el camino corto: cruzar la meta pasa de `length` a 0.
  let delta = p.s - sled.s;
  if (delta > track.length / 2) delta -= track.length;
  if (delta < -track.length / 2) delta += track.length;
  sled.progress += delta;
  sled.s = p.s;
  sled.side = p.side;
  sled.offTrack = Math.abs(p.side) > track.halfWidth + 0.5;
  sled.speed = forward;
  sled.slip = lateral;
  sled.wrongWay = sled.vx * p.fx + sled.vz * p.fz < -2;
}

/**
 * Una vuelta. El tiempo se cuenta en pasos simulados: si el celular va lento o
 * la app pasa a segundo plano, el reloj se detiene junto con la carrera.
 */
export class Lap {
  constructor(track) {
    this.track = track;
    this.sled = createSled(track);
    this.steps = 0;
    this.resultMs = null;
  }

  get elapsedMs() {
    return this.resultMs ?? Math.floor(this.steps * STEP * 1000);
  }

  step(input) {
    if (this.resultMs !== null) return;
    const before = this.sled.progress;
    stepSled(this.sled, input, this.track);
    this.steps++;
    // Hace falta recorrer la pista entera: cruzar la meta marcha atrás o dar
    // media vuelta no suma, porque `progress` acumula cada metro con su signo.
    if (this.sled.progress >= this.track.length) {
      const part = (this.track.length - before) / (this.sled.progress - before);
      this.resultMs = Math.round((this.steps - 1 + part) * STEP * 1000);
    }
  }
}
