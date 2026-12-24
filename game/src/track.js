/** Geometría del circuito a partir de las muestras que exporta Blender. */
export class Track {
  constructor(data) {
    this.length = data.length;
    this.halfWidth = data.halfWidth;
    this.wall = data.wall;
    this.points = data.samples;
    this.count = data.samples.length;
    this.spacing = data.length / this.count;
  }

  /** Posición y dirección en el metro `s`. */
  at(s) {
    const u = (((s / this.spacing) % this.count) + this.count) % this.count;
    const i = Math.floor(u);
    const [ax, az] = this.points[i];
    const [bx, bz] = this.points[(i + 1) % this.count];
    const t = u - i;
    const d = Math.hypot(bx - ax, bz - az);
    return {
      x: ax + (bx - ax) * t,
      z: az + (bz - az) * t,
      fx: (bx - ax) / d,
      fz: (bz - az) / d,
    };
  }

  /**
   * Punto de la pista más cercano, buscando solo alrededor de `nearS`. Una
   * búsqueda global podría saltar a otro tramo y regalar parte de la vuelta.
   */
  project(x, z, nearS) {
    const center = Math.floor(nearS / this.spacing);
    let best = null;
    for (let k = center - 6; k <= center + 6; k++) {
      const i = ((k % this.count) + this.count) % this.count;
      const [ax, az] = this.points[i];
      const [bx, bz] = this.points[(i + 1) % this.count];
      const dx = bx - ax;
      const dz = bz - az;
      const len2 = dx * dx + dz * dz;
      const t = Math.min(Math.max(((x - ax) * dx + (z - az) * dz) / len2, 0), 1);
      const px = ax + dx * t;
      const pz = az + dz * t;
      const dist2 = (x - px) ** 2 + (z - pz) ** 2;
      if (!best || dist2 < best.dist2) {
        const len = Math.sqrt(len2);
        const fx = dx / len;
        const fz = dz / len;
        best = {
          dist2,
          s: (i + t) * this.spacing,
          fx,
          fz,
          // Positivo a la derecha del sentido de la carrera.
          side: (x - px) * -fz + (z - pz) * fx,
          px,
          pz,
        };
      }
    }
    return best;
  }
}
