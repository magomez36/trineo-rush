"""Circuitos: de unos pocos puntos salen la malla y los datos de la física.

El juego no recalcula la curva: lee las muestras que se escriben aquí. Así lo
que se ve y lo que frena al trineo no pueden separarse.

Las posiciones se piensan en coordenadas del juego (x, z en el suelo, y arriba).
"""

import json
import math
import random

from common import TRACKS, Builder, at, export_glb, fresh_scene, material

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


def write_data(course, track_id):
    TRACKS.mkdir(parents=True, exist_ok=True)
    data = {
        "id": track_id,
        "length": round(course.length, 3),
        "halfWidth": HALF_WIDTH,
        "wall": WALL,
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

    def __init__(self, course):
        self.course = course
        self.cache = {}

    def height(self, x, z):
        d = self.course.distance(x, z)
        # El margen supera la diagonal de una celda: el suelo no asoma en la pista.
        rise = min(max((d - WALL - 22) / 60, 0), 1)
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


def pine(b, m, green, snow, trunk, star=None):
    b.prism(trunk, 5, 0.3, 0.25, 1.2, m)
    for z, r, h in ((1.0, 2.2, 2.6), (2.6, 1.7, 2.3), (4.1, 1.15, 2.1)):
        b.prism(green, 7, r, 0, h, m @ at(z=z, rz=z * 40))
        b.prism(snow, 7, r * 0.5, 0, h * 0.5 + 0.06, m @ at(z=z + h * 0.5, rz=z * 40))
    if star:
        b.ball(star, 0.32, m @ at(z=6.35), 4, 3)


def house(b, m, wall, roof, wood, window, snow, w=7, d=6, h=3.6):
    """La puerta mira a -Y."""
    b.box(wall, w, d, h, m)
    ridge = h + 3.2
    x, y = w / 2 + 0.6, d / 2 + 0.6
    b.solid(wall, [(-w / 2, -d / 2, h), (w / 2, -d / 2, h), (0, -d / 2, ridge - 0.5), (-w / 2, d / 2, h), (w / 2, d / 2, h), (0, d / 2, ridge - 0.5)],
            [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], m)
    for s in (-1, 1):
        eave, top = (s * x, h - 0.5), (0, ridge)
        for mat, lift, thick in ((roof, 0, 0.25), (snow, 0.25, 0.35)):
            pts = [(eave[0], eave[1] + lift), (top[0], top[1] + lift), (top[0], top[1] + lift + thick), (eave[0], eave[1] + lift + thick)]
            b.solid(mat, [(px, yy, pz) for yy in (-y, y) for px, pz in pts],
                    [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m)
    b.box(wood, 1.2, 0.15, 2.2, m @ at(0, -d / 2, 0))
    for wx in (-w * 0.3, w * 0.3):
        b.box(wood, 1.4, 0.12, 1.4, m @ at(wx, -d / 2, 1.3))
        b.box(window, 1.1, 0.2, 1.1, m @ at(wx, -d / 2, 1.45))
    for wy in (-d * 0.2, d * 0.2):
        for s in (-1, 1):
            b.box(window, 0.2, 1.1, 1.1, m @ at(s * w / 2, wy, 1.45))
    b.box(wood, 0.9, 0.9, 2.4, m @ at(w * 0.25, d * 0.2, h + 1.2))
    b.box(snow, 1.1, 1.1, 0.25, m @ at(w * 0.25, d * 0.2, h + 3.6))


def lamp_post(b, m, wood, light, snow):
    b.prism(wood, 6, 0.14, 0.1, 3.6, m)
    b.prism(light, 6, 0.22, 0.3, 0.55, m @ at(z=3.6))
    b.prism(snow, 6, 0.42, 0, 0.4, m @ at(z=4.15))


def snowman(b, m, snow, dark, orange, scarf):
    for z, r in ((0.6, 0.75), (1.6, 0.55), (2.4, 0.38)):
        b.ball(snow, r, m @ at(z=z))
    b.prism(scarf, 8, 0.45, 0.42, 0.18, m @ at(z=1.98))
    b.prism(orange, 5, 0.08, 0, 0.45, m @ at(0, -0.34, 2.4, rx=90))
    for x in (-0.14, 0.14):
        b.ball(dark, 0.06, m @ at(x, -0.33, 2.52), 5, 3)
    b.prism(dark, 8, 0.45, 0.45, 0.06, m @ at(z=2.68))
    b.prism(dark, 8, 0.28, 0.28, 0.42, m @ at(z=2.7))


def gift(b, m, box, tie, s=1.4):
    b.box(box, s, s, s, m)
    b.box(tie, s * 1.02, s * 0.2, s * 1.02, m)
    b.box(tie, s * 0.2, s * 1.02, s * 1.02, m)


def build_track(track_id, control_points, seed=24):
    """Aldea Nevada. La fase 5 separará la decoración propia de cada circuito."""
    rng = random.Random(seed)
    course = Course(control_points)
    course.check()
    write_data(course, track_id)

    snow = material("MAT_Nieve", "E9F1F8", 0.95)
    ice = material("MAT_Pista", "9FC3DC", 0.55)
    bank = material("MAT_Muro", "FFFFFF", 0.95)
    red = material("MAT_Rojo", "C62828", 0.6)
    white = material("MAT_Blanco", "FAFAFA", 0.7)
    dark = material("MAT_Oscuro", "26303C", 0.8)
    green = material("MAT_Pino", "1F5B41", 0.9)
    trunk = material("MAT_Tronco", "5A3A26", 0.9)
    wall_a = material("MAT_Fachada1", "D98E4A", 0.85)
    wall_b = material("MAT_Fachada2", "B5533C", 0.85)
    wall_c = material("MAT_Fachada3", "6C8EAD", 0.85)
    roof = material("MAT_Tejado", "5B2E2E", 0.85)
    gold = material("MAT_Oro", "F2B632", 0.4)
    light = material("MAT_Luz", "FFC766", 0.5, 0, 2)

    collection = fresh_scene("Pista_" + track_id)

    ground = Builder()
    terrain = Terrain(course)
    terrain.build(ground, snow)
    ribbon(ground, course, ice, [(-HALF_WIDTH, 0), (HALF_WIDTH, 0)])
    for s in (-1, 1):
        # Bordillo rojo y blanco: el límite se lee a toda velocidad.
        profile = [(s * HALF_WIDTH, 0.0), (s * (HALF_WIDTH + 0.15), 0.12), (s * (HALF_WIDTH + 0.9), 0.12), (s * (HALF_WIDTH + 1.05), -0.06)]
        ribbon(ground, course, red, profile, lambda i: i // 2 % 2 == 0)
        ribbon(ground, course, white, profile, lambda i: i // 2 % 2 == 1)
        # Muro de nieve justo donde la física detiene al trineo.
        ribbon(ground, course, bank, [(s * WALL, -0.06), (s * (WALL + 0.5), 1.0), (s * (WALL + 1.8), 1.3), (s * (WALL + 3.5), -0.06)])
    # Línea de meta a cuadros.
    cells = 16
    for row in range(2):
        for c in range(cells):
            a = -HALF_WIDTH + 2 * HALF_WIDTH * c / cells
            w = 2 * HALF_WIDTH / cells
            (x, z), (fx, fz) = course.p[0], course.dir[0]
            quad = [(x - fz * s + fx * f, z + fx * s + fz * f) for s, f in ((a, row - 1), (a + w, row - 1), (a + w, row), (a, row))]
            ground.sheet(dark if (row + c) % 2 else white, [(px, -pz, 0.02) for px, pz in quad], [(0, 1, 2, 3)])
    ground.build("SM_Terreno", collection)

    props = Builder()

    def place(i, side, extra_angle=0, scale=1.0):
        x, z = course.offset(i, side)
        return at(x, -z, terrain.height(x, z) - 0.06, rz=course.angle(i) + extra_angle, scale=(scale,) * 3)

    # Arco de meta: dos bastones de caramelo y un cartel.
    gate = place(0, 0)
    for s in (-1, 1):
        for k in range(7):
            props.prism(red if k % 2 else white, 8, 0.5, 0.5, 1.0, gate @ at(s * (HALF_WIDTH + 2), 0, k))
        props.ball(gold, 0.75, gate @ at(s * (HALF_WIDTH + 2), 0, 7.5))
    props.box(red, 2 * HALF_WIDTH + 4, 0.5, 1.8, gate @ at(0, 0, 5.2))
    for k in range(10):
        props.box(white if k % 2 else dark, 1.6, 0.56, 0.6, gate @ at(-7.2 + 1.6 * k, 0, 5.4))
        props.box(dark if k % 2 else white, 1.6, 0.56, 0.6, gate @ at(-7.2 + 1.6 * k, 0, 6.0))
    props.box(bank, 2 * HALF_WIDTH + 4.2, 0.8, 0.3, gate @ at(0, 0, 7.0))

    taken = []

    def free(x, z, r):
        if course.distance(x, z) < WALL + 4 + r:
            return False
        if any(math.hypot(x - a, z - c) < r + q for a, c, q in taken):
            return False
        taken.append((x, z, r))
        return True

    # Flechas en el exterior de las curvas cerradas.
    last = -99
    for i in range(course.n):
        turn = course.turn(i)
        if abs(turn) > 0.016 and i - last >= 7:
            last = i
            side = -math.copysign(WALL + 2, turn)
            sign = place(i, side)
            props.box(trunk, 0.2, 0.2, 2.2, sign)
            props.box(red, 2.6, 0.2, 1.5, sign @ at(z=1.6))
            # Visto por quien llega, su derecha es +X en este marco girado.
            d = -math.copysign(1, turn)
            for y in (0.12, -0.12):
                for dx in (-0.6, 0.35):
                    tip, back = d * (dx + 0.55), d * dx
                    props.solid(white, [(px, y + t, pz) for t in (-0.03, 0.03) for px, pz in ((back, 1.75), (tip, 2.35), (back, 2.95), (back - d * 0.35, 2.95), (tip - d * 0.35, 2.35), (back - d * 0.35, 1.75))],
                                [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6), *[(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)]], sign)

    # Aldea: casas que miran a la pista, más densas cerca de la meta.
    walls = (wall_a, wall_b, wall_c)
    i = 6
    count = 0
    while i < course.n:
        village = i < 110 or i > course.n - 70
        for s in (-1, 1):
            if village or rng.random() < 0.3:
                side = s * (WALL + 11 + rng.uniform(0, 4))
                x, z = course.offset(i, side)
                if free(x, z, 5.5):
                    house(props, place(i, side, 90 * s), walls[count % 3], roof, trunk, light, bank, w=rng.uniform(6, 8.5), h=rng.uniform(3.2, 4.6))
                    count += 1
        i += 9 if village else 22

    for i in range(10, course.n, 26):
        s = 1 if i // 26 % 2 else -1
        x, z = course.offset(i, s * (WALL + 5))
        if free(x, z, 0.6):
            lamp_post(props, place(i, s * (WALL + 5)), trunk, light, bank)

    for i in range(18, course.n, 61):
        s = rng.choice((-1, 1))
        x, z = course.offset(i, s * (WALL + 6))
        if free(x, z, 1.2):
            snowman(props, place(i, s * (WALL + 6), 90 * s), bank, dark, wall_a, red)
    for i in range(40, course.n, 47):
        s = rng.choice((-1, 1))
        x, z = course.offset(i, s * (WALL + 6))
        if free(x, z, 1.5):
            gift(props, place(i, s * (WALL + 6), rng.uniform(0, 90)), rng.choice((red, wall_c, green)), gold)

    # Bosque: más tupido junto a la pista, disperso en las lomas.
    x0, x1, z0, z1 = terrain.bounds
    planted = 0
    for _ in range(4000):
        if planted == 360:
            break
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        if course.distance(x, z) > 45 and rng.random() < 0.8:
            continue
        if free(x, z, 2.6):
            planted += 1
            k = rng.uniform(0.8, 1.7)
            pine(props, at(x, -z, terrain.height(x, z) - 0.2, rz=rng.uniform(0, 360), scale=(k, k, k * rng.uniform(0.9, 1.25))), green, bank, trunk, light if planted % 5 == 0 else None)
    props.build("SM_Decorado", collection)
    print(f"{count} casas, {planted} pinos")

    export_glb(collection, track_id)
    return collection


TRACK_POINTS = {
    "aldea-nevada": [
        (0, -60), (0, 40), (18, 135), (90, 185), (165, 155), (185, 80), (165, 10), (205, -50), (285, -45),
        (330, 25), (335, 115), (385, 185), (460, 175), (492, 90), (475, -20), (420, -120), (320, -165),
        (215, -160), (120, -195), (35, -165),
    ],
}
