import {
  AdditiveBlending, BufferAttribute, BufferGeometry, CircleGeometry, Color, DirectionalLight, DoubleSide, Fog, HemisphereLight, Mesh,
  MeshBasicMaterial, PerspectiveCamera, Points, PointsMaterial, Scene, Vector3, WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const TEAM_MATERIAL = 'MAT_Equipo'; // prefijo definido en assets-src/blender/sled.py
const FLAKES = 500;
const BOX = 40; // la nieve cae en un cubo que acompaña a la cámara

/** Cortinas de luz y estrellas que acompañan a la cámara, sin niebla. */
function createAurora() {
  const steps = 48;
  const position = [];
  const color = [];
  const index = [];
  const low = new Color(0x35ffb4);
  const high = new Color(0x7a4dff);
  for (let c = 0; c < 4; c++) {
    const base = position.length / 3;
    for (let i = 0; i <= steps; i++) {
      const a = c * 1.6 + (i / steps) * 2.1;
      const r = 400 + 45 * Math.sin(i * 0.42 + c * 2);
      const y = 70 + c * 14 + 16 * Math.sin(i * 0.3 + c);
      // Se desvanece en los extremos y hacia arriba.
      const glow = Math.sin((Math.PI * i) / steps) * (0.75 + 0.25 * Math.sin(i * 1.7 + c));
      for (const [h, tint, k] of [[0, low, 0], [22, low, 0.62], [75, high, 0.34], [150, high, 0]]) {
        position.push(Math.sin(a) * r, y + h, Math.cos(a) * r);
        color.push(tint.r * k * glow, tint.g * k * glow, tint.b * k * glow);
      }
      if (i === steps) continue;
      for (let k = 0; k < 3; k++) {
        const p = base + i * 4 + k;
        index.push(p, p + 4, p + 1, p + 1, p + 4, p + 5);
      }
    }
  }
  const sky = { fog: false, transparent: true, depthWrite: false };
  const curtains = new Mesh(
    new BufferGeometry()
      .setAttribute('position', new BufferAttribute(new Float32Array(position), 3))
      .setAttribute('color', new BufferAttribute(new Float32Array(color), 3))
      .setIndex(index),
    new MeshBasicMaterial({ ...sky, vertexColors: true, blending: AdditiveBlending, side: DoubleSide }),
  );
  const dots = new Float32Array(350 * 3);
  for (let i = 0; i < dots.length; i += 3) {
    const a = Math.random() * Math.PI * 2;
    const h = 0.12 + Math.random() * 0.85;
    const flat = Math.sqrt(1 - h * h);
    dots.set([Math.sin(a) * flat * 520, h * 520, Math.cos(a) * flat * 520], i);
  }
  const stars = new Points(
    new BufferGeometry().setAttribute('position', new BufferAttribute(dots, 3)),
    new PointsMaterial({ ...sky, color: 0xdfe8ff, size: 2.4, sizeAttenuation: false }),
  );
  curtains.frustumCulled = stars.frustumCulled = false;
  curtains.add(stars);
  return curtains;
}

/** Todo lo visible. Lee el estado de la física, nunca lo modifica. */
export class RaceScene {
  constructor(canvas) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    // Más píxeles casi no se notan en low-poly y cuestan batería.
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
    this.scene = new Scene();
    this.camera = new PerspectiveCamera(62, 1, 0.5, 600);
    this.look = new Vector3();
    this.cameraReady = false;

    const flakes = new Float32Array(FLAKES * 3).map(() => Math.random() * BOX);
    this.snow = new Points(
      new BufferGeometry().setAttribute('position', new BufferAttribute(flakes, 3)),
      new PointsMaterial({ color: 0xffffff, size: 0.11, transparent: true, opacity: 0.85 }),
    );
    this.snow.frustumCulled = false;
    this.scene.add(this.snow);
  }

  async load(trackId, look, pilotId, teamColor) {
    this.#light(look);
    const loader = new GLTFLoader();
    const [world, sled, pilot] = await Promise.all(
      [trackId, 'trineo-base', `piloto-${pilotId}`].map((name) => loader.loadAsync(`models/${name}.glb`)),
    );
    world.scene.traverse((node) => {
      node.matrixAutoUpdate = false;
      node.updateMatrix();
    });
    this.scene.add(world.scene);

    this.sled = sled.scene;
    this.sled.rotation.order = 'YXZ';
    this.pilot = pilot.scene.children.find((node) => node.name.startsWith('SM_Piloto'));
    this.sled.add(pilot.scene);
    if (teamColor) {
      this.sled.traverse((node) => {
        if (node.material?.name.startsWith(TEAM_MATERIAL)) node.material.color.set(teamColor);
      });
    }
    this.scene.add(this.sled);

    // Sombra simple: una sombra real duplicaría el trabajo de la GPU.
    this.shadow = new Mesh(
      new CircleGeometry(1, 20),
      new MeshBasicMaterial({ color: 0x1b2a44, transparent: true, opacity: 0.32, depthWrite: false }),
    );
    this.shadow.rotation.order = 'YXZ';
    this.shadow.scale.set(0.85, 1.75, 1);
    this.scene.add(this.shadow);
  }

  /** Cielo y luz de cada circuito: vienen de themes.py con sus datos. */
  #light({ sky, fog, hemi, sun, aurora }) {
    const color = (hex) => new Color(`#${hex}`);
    this.scene.background = color(sky);
    this.scene.fog = new Fog(color(sky), ...fog);
    this.scene.add(new HemisphereLight(color(hemi[0]), color(hemi[1]), hemi[2]));
    const light = new DirectionalLight(color(sun[0]), sun[1]);
    light.position.set(-60, 70, 40);
    this.scene.add(light);
    if (aurora) {
      this.aurora = createAurora();
      this.scene.add(this.aurora);
    }
  }

  resetCamera() {
    this.cameraReady = false;
  }

  update(state, dt, time) {
    const fx = Math.sin(state.heading);
    const fz = Math.cos(state.heading);
    const rush = Math.max(state.speed, 0) / 32;

    const bump = state.offTrack ? Math.sin(time * 38) * 0.05 * Math.min(rush * 3, 1) : 0;
    this.sled.position.set(state.x, 0.02 + Math.abs(bump), state.z);
    this.sled.rotation.set(bump * 0.6, state.heading, state.steer * 0.14 * Math.min(rush * 2, 1));
    if (this.pilot) this.pilot.rotation.z = state.steer * 0.12;
    this.shadow.position.set(state.x, 0.04, state.z);
    this.shadow.rotation.set(-Math.PI / 2, state.heading, 0);

    // La cámara sigue el avance real, así el derrape se ve de costado.
    const back = 7.2 + rush * 1.6;
    const target = new Vector3(state.x - fx * back, 3.7 + rush * 0.3, state.z - fz * back);
    const look = new Vector3(state.x + fx * 7, 1.2, state.z + fz * 7);
    const follow = this.cameraReady ? 1 - Math.exp(-7 * dt) : 1;
    this.camera.position.lerp(target, follow);
    this.look.lerp(look, this.cameraReady ? 1 - Math.exp(-10 * dt) : 1);
    this.camera.lookAt(this.look);
    this.cameraReady = true;

    const fov = 62 + rush * 12;
    if (Math.abs(fov - this.camera.fov) > 0.05) {
      this.camera.fov = fov;
      this.camera.updateProjectionMatrix();
    }
    if (this.aurora) {
      this.aurora.position.set(this.camera.position.x, 0, this.camera.position.z);
      this.aurora.rotation.y = Math.sin(time * 0.05) * 0.12;
    }
    this.#snowfall(dt);
  }

  #snowfall(dt) {
    const { x: cx, y: cy, z: cz } = this.camera.position;
    const p = this.snow.geometry.attributes.position;
    const wrap = (v, c) => c + ((((v - c + BOX / 2) % BOX) + BOX) % BOX) - BOX / 2;
    for (let i = 0; i < FLAKES; i++) {
      p.setXYZ(i, wrap(p.getX(i) + 0.8 * dt, cx), wrap(p.getY(i) - 3 * dt, cy), wrap(p.getZ(i), cz));
    }
    p.needsUpdate = true;
  }

  render() {
    const { clientWidth: w, clientHeight: h } = this.renderer.domElement;
    if (w !== this.width || h !== this.height) {
      this.width = w;
      this.height = h;
      this.renderer.setSize(w, h, false);
      this.camera.aspect = w / Math.max(h, 1);
      this.camera.updateProjectionMatrix();
    }
    this.renderer.render(this.scene, this.camera);
  }
}
