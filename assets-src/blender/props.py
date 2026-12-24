"""Objetos de decoración. Todos se apoyan en z=0 y su frente mira a -Y."""

import math

from common import at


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


def arrow_sign(b, m, post, board, mark, d):
    """`d`: hacia dónde apunta en X, 1 o -1. Se lee por ambas caras."""
    b.box(post, 0.2, 0.2, 2.2, m)
    b.box(board, 2.6, 0.2, 1.5, m @ at(z=1.6))
    for y in (0.12, -0.12):
        for dx in (-0.6, 0.35):
            tip, back = d * (dx + 0.55), d * dx
            shape = ((back, 1.75), (tip, 2.35), (back, 2.95), (back - d * 0.35, 2.95), (tip - d * 0.35, 2.35), (back - d * 0.35, 1.75))
            b.solid(mark, [(px, y + t, pz) for t in (-0.03, 0.03) for px, pz in shape],
                    [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6), *[(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)]], m)


def log_pile(b, m, bark, cut, snow):
    for row, z in ((3, 0.45), (2, 1.2), (1, 1.95)):
        for k in range(row):
            x = (k - (row - 1) / 2) * 0.9
            b.prism(bark, 7, 0.45, 0.45, 4, m @ at(x, 2, z, rx=90))
            b.prism(cut, 7, 0.36, 0.36, 4.06, m @ at(x, 2.03, z, rx=90))
    b.box(snow, 0.7, 3.9, 0.18, m @ at(z=2.32))


def reindeer(b, m, fur, light_fur, antler, nose):
    b.loft(fur, [[(-w, y, lo), (w, y, lo), (w, y, hi), (-w, y, hi)] for y, w, lo, hi in ((0.9, 0.22, 1.05, 1.5), (0.5, 0.32, 0.95, 1.65), (-0.6, 0.3, 0.95, 1.7), (-0.85, 0.2, 1.15, 1.75))], m)
    for x in (-0.22, 0.22):
        for y in (0.65, -0.6):
            b.prism(fur, 4, 0.08, 0.12, 1.1, m @ at(x, y))
    b.tube(light_fur, [(0, -0.7, 1.5), (0, -1.0, 2.05)], 0.2, 5, m)
    b.loft(fur, [[(-w, y, z - h), (w, y, z - h), (w, y, z + h), (-w, y, z + h)] for y, w, z, h in ((-0.8, 0.17, 2.2, 0.18), (-1.2, 0.15, 2.15, 0.16), (-1.55, 0.09, 2.05, 0.1))], m)
    b.ball(nose, 0.1, m @ at(0, -1.58, 2.08), 5, 4)
    b.ball(light_fur, 0.14, m @ at(0, 0.98, 1.5), 5, 4)
    for s in (-1, 1):
        b.tube(antler, [(s * 0.1, -0.85, 2.35), (s * 0.4, -0.7, 2.8), (s * 0.35, -0.85, 3.3)], 0.05, 4, m)
        b.tube(antler, [(s * 0.38, -0.72, 2.75), (s * 0.7, -0.95, 3.0)], 0.04, 4, m)


def tent(b, m, cloth, trim, light, pole):
    """Tienda cónica con entrada iluminada."""
    b.prism(cloth, 8, 2.6, 0.25, 4, m)
    b.prism(trim, 8, 2.68, 2.45, 0.35, m)
    b.solid(light, [(-0.75, -2.62, 0.05), (0.75, -2.62, 0.05), (0, -1.2, 2.3), (-0.75, -1.8, 0.05), (0.75, -1.8, 0.05)],
            [(0, 1, 2), (0, 3, 4, 1), (3, 0, 2), (1, 4, 2), (4, 3, 2)], m)
    for rz in (0, 120, 240):
        b.prism(pole, 4, 0.06, 0.05, 1.1, m @ at(z=3.8, rz=rz) @ at(rx=18))


def crystal(b, m, mats, rng):
    """Racimo de cristales de hielo."""
    for k in range(5):
        r, h = (0.75, 4.6) if k == 0 else (rng.uniform(0.3, 0.55), rng.uniform(1.6, 3.2))
        lean = at() if k == 0 else at(rz=k * 90 + rng.uniform(-20, 20)) @ at(0, -0.6, 0, rx=rng.uniform(14, 32))
        b.prism(mats[k % len(mats)], 5, r * 0.8, r, h * 0.75, m @ lean)
        b.prism(mats[k % len(mats)], 5, r, 0, h * 0.25, m @ lean @ at(z=h * 0.75))


def igloo(b, m, ice, joint, dark):
    b.ball(ice, 2.7, m, 12, 8)
    for z, r in ((0.95, 2.6), (1.8, 2.13)):
        b.prism(joint, 12, r, r - 0.06, 0.1, m @ at(z=z))
    arch = [(1.1 * math.cos(a), 1.7 * math.sin(a)) for a in [math.pi * k / 6 for k in range(7)]]
    b.loft(ice, [[(x, y, z) for x, z in arch] for y in (-3.7, -2)], m)
    b.loft(dark, [[(x * 0.72, y, z * 0.75) for x, z in arch] for y in (-3.74, -3.6)], m)


def penguin(b, m, dark, white, orange, scarf):
    b.ball(dark, 0.5, m @ at(z=0.72, scale=(1, 0.9, 1.35)), 8, 6)
    b.ball(white, 0.42, m @ at(0, -0.14, 0.66, scale=(0.9, 0.85, 1.3)), 8, 6)
    b.ball(dark, 0.33, m @ at(z=1.5), 8, 5)
    b.prism(orange, 4, 0.1, 0, 0.3, m @ at(0, -0.28, 1.5, rx=90))
    b.prism(scarf, 8, 0.4, 0.36, 0.16, m @ at(z=1.17))
    for s in (-1, 1):
        b.ball(white, 0.07, m @ at(s * 0.13, -0.28, 1.6), 5, 4)
        b.box(orange, 0.26, 0.42, 0.08, m @ at(s * 0.2, -0.2))
        b.box(dark, 0.1, 0.3, 0.75, m @ at(s * 0.52, 0, 0.5, ry=-s * 14))


def ice_boat(b, m, hull, trim, sail, mast):
    """Velero atrapado en el hielo."""
    b.loft(hull, [[(-w * 0.6, y, 0), (w * 0.6, y, 0), (w, y, h), (-w, y, h)] for y, w, h in ((3.4, 1.1, 1.7), (0, 1.5, 1.5), (-2.6, 1.0, 1.8), (-4.2, 0.12, 2.3))], m)
    b.box(trim, 2.0, 2.0, 1.0, m @ at(0, 1.7, 1.5))
    b.prism(mast, 6, 0.14, 0.09, 8, m @ at(0, -0.4, 1))
    for y0, y1, x in ((-0.2, 3.2, 0.05), (-0.7, -3.6, -0.05)):
        b.solid(sail, [(x - 0.04, y0, 2.9), (x - 0.04, y1, 2.9), (x - 0.04, y0, 8.4), (x + 0.04, y0, 2.9), (x + 0.04, y1, 2.9), (x + 0.04, y0, 8.4)],
                [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], m)


def toy_blocks(b, m, colors, frame, rng):
    """Torre de cubos de madera, cada uno girado."""
    z = 0
    for k, s in enumerate((2.6, 2.1, 1.6)):
        t = m @ at(z=z, rz=rng.uniform(-20, 20))
        b.box(colors[(k + rng.randrange(3)) % len(colors)], s, s, s, t)
        for face in range(4):
            f = t @ at(rz=face * 90)
            b.box(frame, s * 0.62, 0.06, s * 0.62, f @ at(0, -s / 2, s * 0.19))
            b.box(colors[(k + face) % len(colors)], s * 0.34, 0.1, s * 0.34, f @ at(0, -s / 2, s * 0.33, ry=0))
        z += s


def candy_cane(b, m, a, c, h=4.5):
    path = [(0, 0, h * k / 6) for k in range(7)]
    path += [(0.8 - 0.8 * math.cos(t), 0, h + 0.8 * math.sin(t)) for t in [math.pi * k / 5 for k in range(1, 6)]]
    path.append((1.6, 0, h - 0.4))
    for k in range(len(path) - 1):
        b.tube(c if k % 2 else a, path[k : k + 2], 0.24, 6, m)


def toy_soldier(b, m, coat, trousers, white, skin, dark, gold):
    for s in (-1, 1):
        b.prism(dark, 6, 0.3, 0.26, 0.6, m @ at(s * 0.34))
        b.prism(trousers, 6, 0.26, 0.26, 1.0, m @ at(s * 0.34, 0, 0.6))
        b.prism(coat, 6, 0.2, 0.22, 1.4, m @ at(s * 0.88, 0, 1.75))
        b.ball(white, 0.23, m @ at(s * 0.88, 0, 1.7), 6, 4)
        b.prism(gold, 6, 0.34, 0.26, 0.16, m @ at(s * 0.82, 0, 3.12))
        b.tube(white, [(s * 0.55, -0.62, 3.05), (-s * 0.5, -0.66, 1.9)], 0.07, 4, m)
        b.ball(dark, 0.07, m @ at(s * 0.17, -0.45, 3.95), 5, 4)
    b.prism(coat, 8, 0.7, 0.64, 1.7, m @ at(z=1.5))
    b.prism(gold, 8, 0.74, 0.74, 0.18, m @ at(z=1.75))
    b.prism(skin, 8, 0.48, 0.48, 0.85, m @ at(z=3.3))
    b.box(white, 0.6, 0.12, 0.16, m @ at(0, -0.48, 3.55))
    b.prism(dark, 8, 0.56, 0.66, 1.3, m @ at(z=4.15))
    b.prism(gold, 8, 0.6, 0.6, 0.14, m @ at(z=4.15))
    b.ball(coat, 0.22, m @ at(0, -0.55, 5.1), 6, 4)


def toy_train(b, m, colors, dark, gold):
    """Locomotora y dos vagones a lo largo de X."""
    def wheels(x):
        for wx in (-1.1, 1.1):
            for y in (-1, 1):
                b.prism(dark, 8, 0.55, 0.55, 0.2, m @ at(x + wx, y * 1.0 + 0.1, 0.55, rx=90))
    b.box(colors[0], 4.2, 1.7, 0.5, m @ at(0, 0, 0.7))
    b.prism(colors[1], 10, 0.85, 0.85, 2.6, m @ at(-2.1, 0, 2.0, ry=90))
    b.box(colors[0], 1.6, 1.9, 2.4, m @ at(1.2, 0, 1.2))
    b.box(gold, 2.0, 2.3, 0.25, m @ at(1.2, 0, 3.6))
    b.prism(dark, 8, 0.25, 0.42, 1.3, m @ at(-1.4, 0, 2.7))
    b.ball(gold, 0.36, m @ at(-0.3, 0, 2.9), 6, 4)
    wheels(0)
    for k, x in enumerate((4.9, 9.4)):
        b.box(colors[(k + 2) % len(colors)], 3.8, 1.8, 1.5, m @ at(x, 0, 0.8))
        b.ball(colors[k % 2], 0.85, m @ at(x - 0.8, 0, 2.5), 8, 5)
        b.box(gold, 1.2, 1.2, 1.1, m @ at(x + 0.9, 0, 2.3, rz=20))
        b.box(dark, 0.9, 0.25, 0.2, m @ at(x - 2.2, 0, 0.9))
        wheels(x)


def factory(b, m, wall, roof, window, stripe_a, stripe_b, gear, snow, w=17, d=11):
    b.box(wall, w, d, 6, m)
    # Cubierta en diente de sierra: se reconoce de lejos.
    for k in range(3):
        x0, s = -w / 2 + k * w / 3, w / 3
        for mat, z in ((roof, 6), (snow, 6.3)):
            b.solid(mat, [(x, y, h) for y in (-d / 2 - 0.2, d / 2 + 0.2) for x, h in ((x0, z), (x0 + s, z), (x0 + s, z + 2.4))],
                    [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], m)
    for x in (-w * 0.36, -w * 0.18, w * 0.18, w * 0.36):
        b.box(window, 1.7, 0.25, 2.2, m @ at(x, -d / 2, 2.4))
    b.box(roof, 3, 0.3, 3.4, m @ at(0, -d / 2))
    b.prism(gear, 10, 1.05, 1.05, 0.4, m @ at(0, -d / 2 + 0.1, 5.1, rx=90))
    for k in range(8):
        b.box(gear, 0.4, 0.36, 1.45, m @ at(0, -d / 2 - 0.12, 5.1) @ at(ry=k * 45))
    b.prism(window, 8, 0.45, 0.45, 0.5, m @ at(0, -d / 2 + 0.1, 5.1, rx=90))
    for x in (-w * 0.3, w * 0.2):
        for k in range(6):
            b.prism(stripe_a if k % 2 else stripe_b, 8, 0.8, 0.8, 1.2, m @ at(x, d * 0.25, 6 + k * 1.2))


def observatory(b, m, wall, dome, slit, trim):
    b.prism(wall, 12, 4.4, 4.0, 5, m)
    b.prism(trim, 12, 4.4, 4.4, 0.5, m @ at(z=5))
    b.ball(dome, 4.1, m @ at(z=5.3), 12, 8)
    b.box(slit, 1.2, 3.8, 0.5, m @ at(0, -2.3, 7.7, rx=48))
    b.tube(trim, [(0, -1.4, 7.2), (0, -4.4, 10)], 0.55, 7, m)
    b.box(slit, 1.3, 0.3, 2.3, m @ at(0, -4.2))
