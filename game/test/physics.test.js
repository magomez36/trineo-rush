import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';

import { Lap, STEP, TUNING, createSled, stepSled } from '../src/physics.js';
import { Track } from '../src/track.js';

const dir = new URL('../../mobile/assets/game/tracks/', import.meta.url);
const tracks = readdirSync(dir).map((name) => [
  name,
  new Track(JSON.parse(readFileSync(new URL(name, dir), 'utf8'))),
]);
const track = tracks[0][1];
const gas = { steer: 0, throttle: true, brake: false };

/** Conductor simple: apunta a un punto más adelante, a `lane(s)` metros del centro. */
function drive(track, sled, lane = () => 0) {
  const look = 9 + Math.max(sled.speed, 0) * 0.45;
  const t = track.at(sled.s + look);
  const side = lane(sled.s + look);
  const want = Math.atan2(t.x - t.fz * side - sled.x, t.z + t.fx * side - sled.z);
  const error = Math.atan2(Math.sin(sled.heading - want), Math.cos(sled.heading - want));
  return { steer: Math.max(-1, Math.min(1, error * 3)), throttle: true, brake: false };
}

function runLap(track, lane) {
  const lap = new Lap(track);
  for (let i = 0; i < 300 / STEP && lap.resultMs === null; i++) lap.step(drive(track, lap.sled, lane));
  return lap;
}

/** Trazada ideal: pegado al interior de cada curva. */
function innerLane(track) {
  return (s) => {
    const a = track.at(s - 12);
    const b = track.at(s + 12);
    const turn = Math.atan2(a.fx * b.fz - a.fz * b.fx, a.fx * b.fx + a.fz * b.fz);
    return Math.max(-1, Math.min(1, turn * 6)) * (track.halfWidth - 1);
  };
}

for (const [name, track] of tracks) {
  test(`${name}: se puede completar y ni la mejor trazada baja de 40 s`, () => {
    const center = runLap(track);
    const inner = runLap(track, innerLane(track));
    console.log(`  centro ${center.resultMs} ms, interior ${inner.resultMs} ms`);
    for (const lap of [center, inner]) {
      assert.ok(lap.resultMs > 45_000, 'debe quedar margen sobre el mínimo del servidor');
      assert.ok(lap.resultMs < 120_000);
    }
  });
}

test('acelera hasta su máximo y frena hasta detenerse', () => {
  const straight = new Track({
    length: 4000, halfWidth: 8, wall: 14,
    samples: Array.from({ length: 2000 }, (_, i) => [0, i * 2]),
  });
  const sled = createSled(straight);
  for (let i = 0; i < 12 / STEP; i++) stepSled(sled, gas, straight);
  assert.ok(Math.abs(sled.speed - TUNING.maxSpeed) < 0.5, `llegó a ${sled.speed}`);
  let steps = 0;
  while (sled.speed > 0) {
    stepSled(sled, { steer: 0, throttle: false, brake: true }, straight);
    steps++;
  }
  assert.ok(steps * STEP < 1.5);
});

test('el volante a la derecha lleva a la derecha', () => {
  const sled = createSled(track);
  for (let i = 0; i < 1.5 / STEP; i++) stepSled(sled, { ...gas, steer: 1 }, track);
  assert.ok(sled.side > 0.5, `lado ${sled.side}`);
});

test('el muro contiene al trineo y la nieve lo frena', () => {
  const sled = createSled(track);
  let hit = false;
  for (let i = 0; i < 20 / STEP; i++) {
    stepSled(sled, { ...gas, steer: 0.4 }, track);
    hit ||= sled.hitWall;
    assert.ok(Math.abs(sled.side) <= track.wall);
  }
  assert.ok(hit);

  const slow = createSled(track);
  slow.x += 11; // sobre la nieve, a un lado de la recta inicial
  for (let i = 0; i < 2 / STEP; i++) stepSled(slow, gas, track);
  assert.ok(slow.speed <= TUNING.snowMaxSpeed + 0.01);
});

test('cruzar la meta hacia atrás y volver no cuenta como vuelta', () => {
  const lap = new Lap(track);
  for (let i = 0; i < 8 / STEP; i++) lap.step({ steer: 0, throttle: false, brake: true });
  assert.ok(lap.sled.progress < -20);
  for (let i = 0; i < 8 / STEP; i++) lap.step(gas);
  assert.ok(lap.sled.progress > 0);
  assert.equal(lap.resultMs, null);
});

test('la simulación es determinista', () => {
  assert.equal(runLap(track).resultMs, runLap(track).resultMs);
});
