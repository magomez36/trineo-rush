"""Geometría de los circuitos: de unos pocos puntos salen la malla y los datos
de la física. Lo que distingue a cada uno está en themes.py.

El juego no recalcula la curva: lee las muestras que se escriben aquí. Así lo
que se ve y lo que frena al trineo no pueden separarse.

Las posiciones se piensan en coordenadas del juego (x, z en el suelo, y arriba).
"""

import json
import math
import random

from common import TRACKS, Builder, at, export_glb, fresh_scene, material
from props import arrow_sign, pine

SPACING = 2.0  # metros entre muestras
HALF_WIDTH = 8.0
WALL = 14.0  # del centro al muro de nieve


def catmull_rom(points, steps=60):
    out = []
    n = len(points)
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        for k in range(steps):
            t = k / steps
            out.append(tuple(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
                for a, b, c, d in zip(p0, p1, p2, p3)
            ))
    return out


def resample(points):
    """Muestras equidistantes: el avance es índice por distancia."""
    loop = points + points[:1]
    dist = [0.0]
    for a, b in zip(loop, loop[1:]):
        dist.append(dist[-1] + math.dist(a, b))
    count = round(dist[-1] / SPACING)
    out, j = [], 0
    for i in range(count):
        s = dist[-1] * i / count
        while dist[j + 1] < s:
            j += 1
        t = (s - dist[j]) / (dist[j + 1] - dist[j])
        out.append(tuple(a + (b - a) * t for a, b in zip(loop[j], loop[j + 1])))
    return out, dist[-1]


class Course:
    def __init__(self, control_points):
        self.p, self.length = resample(catmull_rom(control_points))
        self.n = len(self.p)
        self.dir = []
        for i in range(self.n):
            (ax, az), (bx, bz) = self.p[i - 1], self.p[(i + 1) % self.n]
            d = math.hypot(bx - ax, bz - az)
            self.dir.append(((bx - ax) / d, (bz - az) / d))

    def offset(self, i, side):
        """Punto a `side` metros a la derecha de la muestra i."""
        (x, z), (fx, fz) = self.p[i % self.n], self.dir[i % self.n]
        return x - fz * side, z + fx * side

    def turn(self, i, span=4):
        """Giro en radianes por metro; positivo hacia la derecha."""
        (ax, az), (bx, bz) = self.dir[(i - span) % self.n], self.dir[(i + span) % self.n]
        return math.atan2(ax * bz - az * bx, ax * bx + az * bz) / (2 * span * SPACING)

    def distance(self, x, z):
        return min(math.hypot(x - a, z - b) for a, b in self.p)

    def angle(self, i):
        """Rotación en Blender para que el frente (-Y) mire hacia la meta."""
        fx, fz = self.dir[i % self.n]
        return math.degrees(math.atan2(fx, fz))

    def check(self):
        radius = 1 / max(abs(self.turn(i)) for i in range(self.n))
        assert radius > HALF_WIDTH * 1.5, f"curva demasiado cerrada: radio {radius:.1f} m"
        gap = min(
            math.dist(self.p[i], self.p[j])
            for i in range(0, self.n, 3)
            for j in range(0, self.n, 3)
            if min(abs(i - j), self.n - abs(i - j)) * SPACING > 80
        )
        assert gap > 2 * WALL + 6, f"dos tramos demasiado juntos: {gap:.1f} m"
        print(f"longitud {self.length:.0f} m, radio mínimo {radius:.0f} m, separación mínima {gap:.0f} m")


def write_data(course, track_id, look):
    TRACKS.mkdir(parents=True, exist_ok=True)
    data = {
        "id": track_id,
        "length": round(course.length, 3),
        "halfWidth": HALF_WIDTH,
        "wall": WALL,
        "look": look,
        "samples": [[round(x, 3), round(z, 3)] for x, z in course.p],
    }
    (TRACKS / f"{track_id}.json").write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def ribbon(b, course, mat, profile, pick=lambda i: True):
    """Cinta que sigue la pista. `profile`: pares (lado, altura)."""
    for i in range(course.n):
        if not pick(i):
            continue
        verts = []
        for k in (i, i + 1):
            for side, height in profile:
                x, z = course.offset(k, side)
                verts.append((x, -z, height))
        m = len(profile)
        b.sheet(mat, verts, [(j, j + 1, m + j + 1, m + j) for j in range(m - 1)])


class Terrain:
    """Llano junto a la pista, con lomas a lo lejos."""

    CELL = 14

    def __init__(self, course, flat):
        self.course = course
        self.flat = flat  # metros llanos junto al muro; mínimo 22

    def height(self, x, z):
        d = self.course.distance(x, z)
        # El margen supera la diagonal de una celda: el suelo no asoma en la pista.
        rise = min(max((d - WALL - self.flat) / 60, 0), 1)
        wave = 0.5 + 0.5 * math.sin(x * 0.031 + 1.3) * math.cos(z * 0.027)
        return rise * rise * (3 + 14 * wave)

    def build(self, b, mat, margin=170):
        xs, zs = [p[0] for p in self.course.p], [p[1] for p in self.course.p]
        x0, z0 = min(xs) - margin, min(zs) - margin
        nx = math.ceil((max(xs) + margin - x0) / self.CELL)
        nz = math.ceil((max(zs) + margin - z0) / self.CELL)
        verts = []
        for j in range(nz + 1):
            for i in range(nx + 1):
                x, z = x0 + i * self.CELL, z0 + j * self.CELL
                verts.append((x, -z, self.height(x, z) - 0.06))
        w = nx + 1
        faces = []
        for j in range(nz):
            for i in range(nx):
                a = j * w + i
                faces += [(a, a + 1, a + w + 1), (a, a + w + 1, a + w)]
        b.sheet(mat, verts, faces)
        self.bounds = (x0 + 30, x0 + nx * self.CELL - 30, z0 + 30, z0 + nz * self.CELL - 30)


# Colores comunes; cada tema cambia los que necesite.
BASE = {
    "snow": ("E9F1F8", 0.95), "ice": ("9FC3DC", 0.55), "bank": ("FFFFFF", 0.95), "curb": ("C62828", 0.6),
    "white": ("FAFAFA", 0.7), "dark": ("26303C", 0.8), "green": ("1F5B41", 0.9), "trunk": ("5A3A26", 0.9),
    "gold": ("F2B632", 0.4), "light": ("FFC766", 0.5, 0, 2),
}


class Kit:
    """Lo que necesita un tema para decorar sin invadir la pista."""

    def __init__(self, course, terrain, mats, rng):
        self.course, self.terrain, self.m, self.rng = course, terrain, mats, rng
        self.b = Builder()
        self.taken = []

    def place(self, i, side, angle=0, scale=1.0):
        """A `side` metros del centro en la muestra i; con 90 * signo mira a la pista."""
        x, z = self.course.offset(i, side)
        return self.spot(x, z, self.course.angle(i) + angle, scale)

    def spot(self, x, z, angle=0, scale=1.0, sink=0.06):
        return at(x, -z, self.terrain.height(x, z) - sink, rz=angle, scale=(scale,) * 3)

    def free(self, x, z, r):
        if self.course.distance(x, z) < WALL + 4 + r:
            return False
        if any(math.hypot(x - a, z - c) < r + q for a, c, q in self.taken):
            return False
        self.taken.append((x, z, r))
        return True

    def along(self, start, step, away, r, draw, sides=None):
        """Repite `draw(matriz, lado)` cada `step` muestras, a `away` m del muro."""
        for k, i in enumerate(range(start, self.course.n, step)):
            s = sides(k) if sides else self.rng.choice((-1, 1))
            if self.free(*self.course.offset(i, s * (WALL + away)), r):
                draw(self.place(i, s * (WALL + away), 90 * s), s)

    def scatter(self, count, r, draw, near=45, keep_far=0.2, tries=4000):
        """Reparte por el terreno, más denso a menos de `near` m de la pista."""
        rng = self.rng
        x0, x1, z0, z1 = self.terrain.bounds
        done = 0
        for _ in range(tries):
            if done == count:
                break
            x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
            if self.course.distance(x, z) > near and rng.random() < 1 - keep_far:
                continue
            if self.free(x, z, r):
                done += 1
                draw(x, z, done)
        return done

    def forest(self, count, smallest=0.8, biggest=1.7, star_every=5, **kw):
        rng, m = self.rng, self.m

        def tree(x, z, n):
            k = rng.uniform(smallest, biggest)
            lit = m["light"] if star_every and n % star_every == 0 else None
            pine(self.b, at(x, -z, self.terrain.height(x, z) - 0.2, rz=rng.uniform(0, 360), scale=(k, k, k * rng.uniform(0.9, 1.25))),
                 m["green"], m["bank"], m["trunk"], lit)

        return self.scatter(count, 2.6, tree, **kw)

    def gate(self, a, b, top, sides=8, radius=0.5):
        """Arco de meta: dos columnas por tramos y un cartel a cuadros."""
        m, gate = self.m, self.place(0, 0)
        for s in (-1, 1):
            for k in range(7):
                self.b.prism(m[b] if k % 2 else m[a], sides, radius, radius, 1.0, gate @ at(s * (HALF_WIDTH + 2), 0, k, rz=45 if sides == 4 else 0))
            self.b.ball(m[top], 0.75, gate @ at(s * (HALF_WIDTH + 2), 0, 7.5))
        self.b.box(m["curb"], 2 * HALF_WIDTH + 4, 0.5, 1.8, gate @ at(0, 0, 5.2))
        for k in range(10):
            for z, flip in ((5.4, 0), (6.0, 1)):
                self.b.box(m["dark"] if (k + flip) % 2 == 0 else m["white"], 1.6, 0.56, 0.6, gate @ at(-7.2 + 1.6 * k, 0, z))
        self.b.box(m["bank"], 2 * HALF_WIDTH + 4.2, 0.8, 0.3, gate @ at(0, 0, 7.0))

    def signs(self):
        """Flechas en el exterior de las curvas cerradas."""
        last = -99
        for i in range(self.course.n):
            turn = self.course.turn(i)
            if abs(turn) > 0.016 and i - last >= 7:
                last = i
                # Visto por quien llega, su derecha es +X en este marco girado.
                arrow_sign(self.b, self.place(i, -math.copysign(WALL + 2, turn)), self.m["trunk"], self.m["curb"], self.m["white"], -math.copysign(1, turn))


def build_ground(course, terrain, m, collection):
    ground = Builder()
    terrain.build(ground, m["snow"])
    ribbon(ground, course, m["ice"], [(-HALF_WIDTH, 0), (HALF_WIDTH, 0)])
    for s in (-1, 1):
        # Bordillo de dos colores: el límite se lee a toda velocidad.
        profile = [(s * HALF_WIDTH, 0.0), (s * (HALF_WIDTH + 0.15), 0.12), (s * (HALF_WIDTH + 0.9), 0.12), (s * (HALF_WIDTH + 1.05), -0.06)]
        ribbon(ground, course, m["curb"], profile, lambda i: i // 2 % 2 == 0)
        ribbon(ground, course, m["white"], profile, lambda i: i // 2 % 2 == 1)
        # Muro justo donde la física detiene al trineo.
        ribbon(ground, course, m["bank"], [(s * WALL, -0.06), (s * (WALL + 0.5), 1.0), (s * (WALL + 1.8), 1.3), (s * (WALL + 3.5), -0.06)])
    # Línea de meta a cuadros.
    cells = 16
    w = 2 * HALF_WIDTH / cells
    (x, z), (fx, fz) = course.p[0], course.dir[0]
    for row in range(2):
        for c in range(cells):
            a = -HALF_WIDTH + w * c
            quad = [(x - fz * s + fx * f, z + fx * s + fz * f) for s, f in ((a, row - 1), (a + w, row - 1), (a + w, row), (a, row))]
            ground.sheet(m["dark"] if (row + c) % 2 else m["white"], [(px, -pz, 0.02) for px, pz in quad], [(0, 1, 2, 3)])
    ground.build("SM_Terreno_" + collection.name.removeprefix("COL_Pista_"), collection)


def build_track(track_id, theme, seed=24):
    course = Course(theme.points)
    course.check()
    write_data(course, track_id, theme.look)
    # Con el circuito en el nombre: en el .blend conviven los cinco.
    mats = {key: material(f"MAT_{key}_{track_id}", *spec) for key, spec in {**BASE, **theme.colors}.items()}
    collection = fresh_scene("Pista_" + track_id)
    terrain = Terrain(course, theme.flat)
    build_ground(course, terrain, mats, collection)
    kit = Kit(course, terrain, mats, random.Random(seed))
    theme.decorate(kit)
    kit.signs()
    kit.b.build("SM_Decorado_" + track_id, collection)
    export_glb(collection, track_id)
    return collection
