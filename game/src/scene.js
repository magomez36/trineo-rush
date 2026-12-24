import {
  BufferAttribute, BufferGeometry, CircleGeometry, Color, DirectionalLight, Fog, HemisphereLight, Mesh,
  MeshBasicMaterial, PerspectiveCamera, Points, PointsMaterial, Scene, Vector3, WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const SKY = 0x8fb0d6;
const TEAM_MATERIAL = 'MAT_Equipo'; // definido en assets-src/blender/sled.py
const FLAKES = 500;
const BOX = 40; // la nieve cae en un cubo que acompaña a la cámara

/** Todo lo visible. Lee el estado de la física, nunca lo modifica. */
export class RaceScene {
  constructor(canvas) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    // Más píxeles casi no se notan en low-poly y cuestan batería.
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
    this.scene = new Scene();
    this.scene.background = new Color(SKY);
    this.scene.fog = new Fog(SKY, 90, 420);
    this.camera = new PerspectiveCamera(62, 1, 0.5, 600);
    this.scene.add(new HemisphereLight(0xdbe9ff, 0x8a93ad, 1.7));
    const sun = new DirectionalLight(0xffe0b8, 2.2);
    sun.position.set(-60, 70, 40);
    this.scene.add(sun);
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

  async load(trackId, sledId, teamColor) {
    const loader = new GLTFLoader();
    const [world, sled] = await Promise.all([
      loader.loadAsync(`models/${trackId}.glb`),
      loader.loadAsync(`models/${sledId}.glb`),
    ]);
    world.scene.traverse((node) => {
      node.matrixAutoUpdate = false;
      node.updateMatrix();
    });
    this.scene.add(world.scene);

    this.sled = sled.scene;
    this.sled.rotation.order = 'YXZ';
    this.pilot = this.sled.getObjectByName('SM_Piloto');
    if (teamColor) {
      this.sled.traverse((node) => {
        if (node.material?.name === TEAM_MATERIAL) node.material.color.set(teamColor);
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
