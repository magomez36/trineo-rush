/** Joystick y botones táctiles, más el teclado para probar en computadora. */
export class Controls {
  constructor(root) {
    this.stick = root.querySelector('#stick');
    this.knob = root.querySelector('#knob');
    this.axis = 0;
    this.keys = new Set();
    this.gas = holdButton(root.querySelector('#gas'));
    this.brake = holdButton(root.querySelector('#brake'));

    let pointer = null;
    const move = (e) => {
      const box = this.stick.getBoundingClientRect();
      const reach = box.width / 2 - 20;
      let dx = e.clientX - box.left - box.width / 2;
      let dy = e.clientY - box.top - box.height / 2;
      const far = Math.hypot(dx, dy) / reach;
      if (far > 1) [dx, dy] = [dx / far, dy / far];
      this.knob.style.transform = `translate(${dx}px, ${dy}px)`;
      // Zona muerta y curva suave: correcciones finas cerca del centro.
      const raw = dx / reach;
      const amount = Math.max(Math.abs(raw) - 0.08, 0) / 0.92;
      this.axis = Math.sign(raw) * amount ** 1.4;
    };
    // Cada control sigue a su propio dedo: se puede girar y acelerar a la vez.
    this.stick.addEventListener('pointerdown', (e) => {
      if (pointer !== null) return;
      pointer = e.pointerId;
      this.stick.setPointerCapture(pointer);
      move(e);
    });
    this.stick.addEventListener('pointermove', (e) => e.pointerId === pointer && move(e));
    const center = () => {
      pointer = null;
      this.axis = 0;
      this.knob.style.transform = '';
    };
    const release = (e) => e.pointerId === pointer && center();
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      this.stick.addEventListener(type, release);
    }

    addEventListener('keydown', (e) => this.keys.add(e.code));
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => this.keys.clear());
    // Si la app pasa a segundo plano, el dedo puede levantarse sin que la página
    // se entere, y el trineo seguiría acelerando solo al volver.
    document.addEventListener('visibilitychange', () => {
      center();
      this.gas.release();
      this.brake.release();
    });
  }

  read() {
    const key = (...codes) => codes.some((code) => this.keys.has(code));
    const keyAxis = (key('ArrowRight', 'KeyD') ? 1 : 0) - (key('ArrowLeft', 'KeyA') ? 1 : 0);
    return {
      steer: keyAxis || this.axis,
      throttle: this.gas.held || key('ArrowUp', 'KeyW'),
      brake: this.brake.held || key('ArrowDown', 'KeyS', 'Space'),
    };
  }
}

function holdButton(element) {
  const state = { held: false, release: () => set(false) };
  const set = (held) => {
    state.held = held;
    element.classList.toggle('on', held);
  };
  element.addEventListener('pointerdown', (e) => {
    element.setPointerCapture(e.pointerId);
    set(true);
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    element.addEventListener(type, () => set(false));
  }
  return state;
}
