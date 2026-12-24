import * as bridge from './bridge.js';
import { Controls } from './controls.js';
import { Lap, STEP } from './physics.js';
import { RaceScene } from './scene.js';
import { Track } from './track.js';

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const trackId = params.get('track') ?? 'aldea-nevada';

const game = { phase: 'loading', lap: null, count: 0 };
// Solo lectura para diagnóstico: las vueltas se validan en el servidor.
globalThis.trineo = game;

function formatTime(ms) {
  const minutes = Math.floor(ms / 60000);
  const seconds = String(Math.floor(ms / 1000) % 60).padStart(2, '0');
  return `${minutes}:${seconds}.${String(ms % 1000).padStart(3, '0')}`;
}

function panel(title, detail = '', actions = []) {
  $('panel').hidden = false;
  $('title').textContent = title;
  $('detail').textContent = detail;
  $('actions').replaceChildren(...actions.map(([label, onClick], index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = label;
    if (index) button.className = 'secondary';
    button.addEventListener('click', onClick);
    return button;
  }));
}

function startLap(track, scene) {
  game.lap = new Lap(track);
  game.phase = 'countdown';
  game.count = 3;
  scene.resetCamera();
  $('panel').hidden = true;
  $('hud').hidden = $('controls').hidden = $('count').hidden = false;
}

async function finishLap(restart) {
  const { resultMs } = game.lap;
  $('controls').hidden = $('hud').hidden = true;
  const title = formatTime(resultMs);
  const done = [['Otra vuelta', restart], ['Salir', bridge.exit]];
  if (!bridge.insideApp) return panel(title, 'Fuera de la app no se guarda', done.slice(0, 1));
  panel(title, 'Guardando…');
  try {
    await bridge.saveLap(resultMs);
    panel(title, 'Vuelta guardada en el celular', done);
  } catch {
    panel(title, 'No se pudo guardar', [['Reintentar', () => finishLap(restart)], ['Salir', bridge.exit]]);
  }
}

async function main() {
  $('exit').addEventListener('click', bridge.exit);
  $('exit').hidden = !bridge.insideApp;

  const scene = new RaceScene($('scene'));
  const response = await fetch(`tracks/${trackId}.json`);
  if (!response.ok) throw new Error(`circuito ${trackId} no disponible`);
  const data = await response.json();
  const track = new Track(data);
  const color = params.get('color');
  await scene.load(trackId, data.look, params.get('pilot') ?? 'nilo', /^[0-9a-f]{6}$/i.test(color ?? '') ? `#${color}` : null);

  const controls = new Controls(document);
  const restart = () => startLap(track, scene);
  // Espera al jugador: la primera vez, Android tapa la pantalla con un aviso.
  game.lap = new Lap(track);
  game.phase = 'ready';
  panel('¿Listo?', 'Gira con el joystick y mantén pulsado Acelerar', [['Empezar', restart]]);

  let last = performance.now();
  let pending = 0;
  const frame = (now) => {
    requestAnimationFrame(frame);
    // Tope por fotograma: al volver del segundo plano no se simulan minutos.
    const dt = Math.min((now - last) / 1000, 0.1);
    last = now;

    if (game.phase === 'countdown') {
      game.count -= dt;
      $('count').textContent = Math.ceil(game.count);
      if (game.count <= 0) {
        game.phase = 'racing';
        pending = 0;
        $('count').textContent = '¡Ya!';
        setTimeout(() => ($('count').hidden = game.phase !== 'countdown'), 700);
      }
    }
    const { lap } = game;
    if (game.phase === 'racing') {
      const input = controls.read();
      for (pending += dt; pending >= STEP; pending -= STEP) lap.step(input);
      if (lap.resultMs !== null) {
        game.phase = 'finished';
        finishLap(restart);
      }
      $('time').textContent = formatTime(lap.elapsedMs);
      $('speed').firstElementChild.textContent = Math.round(Math.abs(lap.sled.speed) * 3.6);
      $('fill').style.transform = `scaleX(${Math.min(Math.max(lap.sled.progress / track.length, 0), 1)})`;
      $('warning').hidden = !lap.sled.wrongWay;
    } else if (game.phase === 'countdown') {
      $('time').textContent = formatTime(0);
      $('fill').style.transform = 'scaleX(0)';
    }
    scene.update(lap.sled, dt, now / 1000);
    scene.render();
  };
  requestAnimationFrame(frame);
}

main().catch((error) => {
  console.error(error);
  game.phase = 'error';
  panel('No se pudo cargar el juego', error.message, [
    ['Reintentar', () => location.reload()],
    ...(bridge.insideApp ? [['Salir', bridge.exit]] : []),
  ]);
});
