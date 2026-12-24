"""Los seis competidores: cada uno con su personaje y su carga.

Se exportan sin trineo, que es común: el juego los monta sobre trineo-base.
En carrera se ven de espaldas, así que se distinguen por orejas, gorros, cola
y carga, además del color.
"""

import math

import props
from common import Builder, at, export_glb, fresh_scene, material
from sled import TEAM

HEAD = (0, 0.38, 1.6)

# Solo para verlos en Blender: el juego usa los colores de catalog.dart.
COLORS = {"nilo": "D32F2F", "bruma": "1976D2", "tizon": "F57C00", "copo": "00ACC1", "abeto": "388E3C", "lumi": "8E24AA"}


def palette(pilot_id):
    return {
        "team": material(f"{TEAM}_{pilot_id}", COLORS[pilot_id], 0.45),
        "wood": material("MAT_Madera", "7A4A2A", 0.8),
        "gold": material("MAT_Dorado", "E8B23A", 0.35, 0.3),
        "dark": material("MAT_Interior", "3B2418", 0.9),
        "white": material("MAT_Lana", "F5F1E8", 0.95),
        "skin": material("MAT_Piel", "E8B48C", 0.8),
        "coat": material("MAT_Abrigo", "2F4A6B", 0.9),
        "sack": material("MAT_Saco", "B98B55", 0.95),
        "green": material("MAT_Cinta", "2E8B57", 0.6),
        "lamp": material("MAT_Farol", "FFD27A", 0.4, 0, 3),
        "fur": material("MAT_Zorro", "C8642B", 0.9),
        "ice": material("MAT_Hielo", "A9DDF0", 0.35),
        "carrot": material("MAT_Zanahoria", "EF7D22", 0.8),
        "hair": material("MAT_Pelo", "F0D28A", 0.85),
        "brown": material("MAT_Capa", "6B4A3A", 0.9),
    }


def body(b, m, coat, glove, wide=1.0):
    b.prism(coat, 8, 0.3 * wide, 0.2 * wide, 0.55, at(0, 0.38, 0.8))
    b.prism(m["white"], 8, 0.32 * wide, 0.32 * wide, 0.08, at(0, 0.38, 0.8))
    b.prism(m["team"], 8, 0.23 * wide, 0.21 * wide, 0.12, at(0, 0.38, 1.29))  # bufanda
    b.box(m["team"], 0.12, 0.05, 0.34, at(0.12, 0.6 * wide, 1.02, rx=-20))
    for x in (-1, 1):
        b.tube(coat, [(x * 0.2 * wide, 0.36, 1.24), (x * 0.36 * wide, 0.12, 1.06), (x * 0.24, -0.2, 1.02)], 0.075)
        b.ball(glove, 0.09, at(x * 0.23, -0.26, 1.02), 6, 4)
        b.tube(m["wood"], [(x * 0.23, -0.3, 1.02), (x * 0.16, -1.05, 0.9)], 0.018, 3)  # riendas


def face(b, m, skin, r=0.25, eyes=0.145):
    b.ball(skin, r, at(*HEAD))
    for x in (-1, 1):
        b.ball(m["dark"], 0.032, at(x * 0.09, eyes, 1.62), 6, 4)


def nilo(b, c, m):
    """Niño repartidor con gorro de pompón y saco de regalos."""
    body(b, m, m["coat"], m["white"])
    face(b, m, m["skin"])
    b.ball(m["skin"], 0.05, at(0, 0.12, 1.57), 6, 4)
    b.prism(m["white"], 8, 0.27, 0.27, 0.1, at(0, 0.38, 1.68))
    b.prism(m["team"], 8, 0.25, 0.13, 0.22, at(0, 0.38, 1.78))
    b.prism(m["team"], 8, 0.13, 0.05, 0.2, at(0, 0.39, 1.98, rx=-35))
    b.ball(m["white"], 0.09, at(0, 0.54, 2.16), 6, 4)
    c.ball(m["sack"], 0.36, at(-0.12, 1.05, 1.22, scale=(1, 0.8, 1.05)))
    c.prism(m["sack"], 6, 0.1, 0.17, 0.14, at(-0.12, 1.05, 1.55))
    props.gift(c, at(0.3, 1.03, 1.0, rz=15), m["green"], m["gold"], 0.26)


def bruma(b, c, m):
    """Osa polar aviadora con gafas; lleva mantas y raquetas de nieve."""
    body(b, m, m["brown"], m["white"], 1.25)
    face(b, m, m["white"], 0.31, 0.085)
    b.ball(m["white"], 0.15, at(0, 0.12, 1.54, scale=(1, 0.9, 0.8)), 7, 4)
    b.ball(m["dark"], 0.055, at(0, -0.01, 1.58), 6, 4)
    for x in (-1, 1):
        b.ball(m["white"], 0.12, at(x * 0.24, 0.42, 1.87, scale=(1, 0.6, 1)), 7, 4)
        b.prism(m["ice"], 8, 0.1, 0.1, 0.08, at(x * 0.12, 0.2, 1.8, rx=70))
    b.prism(m["team"], 8, 0.325, 0.31, 0.1, at(0, 0.38, 1.7))  # cinta de las gafas
    for k, mat in enumerate((m["team"], m["white"])):
        c.prism(mat, 8, 0.17, 0.17, 0.84, at(-0.42, 1.0, 1.1 + 0.26 * k, ry=90))
    for x in (-0.24, 0.24):
        c.prism(m["wood"], 8, 0.2, 0.2, 0.05, at(x, 1.24, 1.26, rx=90, scale=(1, 1.7, 1)))
        c.prism(m["sack"], 8, 0.14, 0.14, 0.07, at(x, 1.25, 1.26, rx=90, scale=(1, 1.7, 1)))


def tizon(b, c, m):
    """Zorro fogonero: orejas en punta, cola espesa y leña."""
    body(b, m, m["coat"], m["dark"])
    face(b, m, m["fur"])
    b.prism(m["white"], 6, 0.13, 0.03, 0.27, at(0, 0.2, 1.53, rx=90))
    b.ball(m["dark"], 0.045, at(0, -0.08, 1.54), 6, 4)
    for x in (-1, 1):
        b.prism(m["fur"], 4, 0.13, 0, 0.36, at(x * 0.16, 0.4, 1.76, ry=x * 12))
        b.prism(m["dark"], 4, 0.06, 0, 0.16, at(x * 0.2, 0.4, 1.97, ry=x * 12))
    b.prism(m["team"], 8, 0.262, 0.25, 0.09, at(0, 0.38, 1.66))
    # La cola asoma por encima del respaldo.
    b.tube(m["fur"], [(0.3, 0.62, 0.95), (0.42, 0.82, 1.25), (0.5, 0.86, 1.55)], 0.13, 6)
    b.prism(m["fur"], 6, 0.13, 0.17, 0.2, at(0.5, 0.86, 1.52))
    b.prism(m["white"], 6, 0.17, 0, 0.32, at(0.5, 0.86, 1.72))
    for x, z in ((-0.36, 1.1), (-0.12, 1.1), (0.12, 1.1), (-0.24, 1.31), (0.0, 1.31), (-0.12, 1.52)):
        c.prism(m["wood"], 7, 0.12, 0.12, 0.55, at(x, 1.28, z, rx=90))
        c.prism(m["sack"], 7, 0.085, 0.085, 0.57, at(x, 1.29, z, rx=90))


def copo(b, c, m):
    """Muñeco de nieve con chistera; transporta bloques de hielo."""
    b.ball(m["white"], 0.36, at(0, 0.38, 0.98))
    b.prism(m["team"], 8, 0.27, 0.25, 0.13, at(0, 0.38, 1.27))
    b.box(m["team"], 0.13, 0.05, 0.4, at(0.14, 0.7, 0.98, rx=-14))
    for x in (-1, 1):
        b.tube(m["wood"], [(x * 0.28, 0.32, 1.1), (x * 0.4, 0.05, 1.12), (x * 0.23, -0.26, 1.02)], 0.03, 4)
        b.tube(m["wood"], [(x * 0.23, -0.3, 1.02), (x * 0.16, -1.05, 0.9)], 0.018, 3)
    face(b, m, m["white"], 0.27, 0.12)
    b.prism(m["carrot"], 6, 0.055, 0, 0.32, at(0, 0.13, 1.58, rx=90))
    b.prism(m["dark"], 10, 0.38, 0.38, 0.05, at(0, 0.38, 1.79))
    b.prism(m["team"], 10, 0.25, 0.25, 0.11, at(0, 0.38, 1.84))
    b.prism(m["dark"], 10, 0.24, 0.27, 0.32, at(0, 0.38, 1.95))
    for x, y, z, s, rz in ((-0.22, 1.02, 1.0, 0.4, 8), (0.23, 1.0, 1.0, 0.36, -12), (-0.02, 1.02, 1.38, 0.34, 25)):
        c.box(m["ice"], s, s, s, at(x, y, z, rz=rz))


def abeto(b, c, m):
    """Gnomo leñador de barba larga y sombrero enorme; lleva un abeto."""
    body(b, m, m["brown"], m["dark"], 1.15)
    face(b, m, m["skin"])
    b.ball(m["skin"], 0.08, at(0, 0.11, 1.56), 6, 4)
    b.solid(m["white"], [(-0.24, 0.22, 1.55), (0.24, 0.22, 1.55), (0, -0.02, 0.98), (-0.22, 0.4, 1.5), (0.22, 0.4, 1.5), (0, 0.2, 1.02)],
            [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    b.prism(m["team"], 9, 0.42, 0.3, 0.1, at(0, 0.38, 1.68))
    b.prism(m["team"], 9, 0.3, 0.17, 0.35, at(0, 0.38, 1.78))
    b.prism(m["team"], 9, 0.17, 0, 0.45, at(0, 0.38, 2.12, rx=-18))
    b.prism(m["gold"], 9, 0.31, 0.29, 0.07, at(0, 0.38, 1.79))
    c.prism(m["wood"], 7, 0.22, 0.27, 0.3, at(0, 1.05, 0.95))
    k = 0.155
    props.pine(c, at(0, 1.05, 1.12, scale=(k, k, k)), m["green"], m["white"], m["wood"], m["lamp"])


def lumi(b, c, m):
    """Elfa farolera con trenzas, capa y una estrella encendida en el gorro."""
    body(b, m, m["coat"], m["white"], 0.95)
    b.loft(m["team"], [[(-w, y, z), (w, y, z), (w, y + 0.06, z), (-w, y + 0.06, z)] for w, y, z in ((0.42, 0.72, 0.86), (0.32, 0.62, 1.1), (0.2, 0.54, 1.34))])
    face(b, m, m["skin"], 0.24, 0.155)
    b.ball(m["hair"], 0.27, at(0, 0.44, 1.64, scale=(1, 0.85, 1)))
    for x in (-1, 1):
        b.prism(m["skin"], 4, 0.07, 0, 0.26, at(x * 0.2, 0.36, 1.6, ry=x * 70))
        for k in range(4):
            b.ball(m["hair"], 0.095 - k * 0.012, at(x * (0.25 + 0.02 * k), 0.52 + 0.05 * k, 1.5 - 0.13 * k), 6, 4)
        b.ball(m["team"], 0.06, at(x * 0.32, 0.7, 1.0), 5, 4)
    b.prism(m["white"], 8, 0.28, 0.27, 0.08, at(0, 0.4, 1.72))
    b.prism(m["team"], 8, 0.26, 0.05, 0.42, at(0, 0.4, 1.8))
    star(b, m["lamp"], at(0, 0.4, 2.32), 0.17)
    for x in (-0.24, 0.24):
        c.prism(m["wood"], 6, 0.17, 0.17, 0.06, at(x, 1.05, 1.0))
        c.prism(m["lamp"], 6, 0.12, 0.15, 0.3, at(x, 1.05, 1.06))
        c.prism(m["gold"], 6, 0.2, 0, 0.18, at(x, 1.05, 1.36))
    star(c, m["gold"], at(0, 1.2, 1.55), 0.2)


def star(b, mat, m, r):
    ring = [(math.sin(math.pi * k / 5) * (r if k % 2 == 0 else r * 0.45), math.cos(math.pi * k / 5) * (r if k % 2 == 0 else r * 0.45)) for k in range(10)]
    verts = [(x, 0, z) for x, z in ring] + [(0, -r * 0.35, 0), (0, r * 0.35, 0)]
    b.solid(mat, verts, [f for k in range(10) for f in ((k, (k + 1) % 10, 10), ((k + 1) % 10, k, 11))], m)


PILOTS = {"nilo": nilo, "bruma": bruma, "tizon": tizon, "copo": copo, "abeto": abeto, "lumi": lumi}


def build_pilot(pilot_id):
    collection = fresh_scene("Piloto_" + pilot_id)
    pilot, cargo = Builder(), Builder()
    PILOTS[pilot_id](pilot, cargo, palette(pilot_id))
    # Objetos aparte: el juego inclina al piloto en las curvas, no la carga.
    pilot.build("SM_Piloto_" + pilot_id, collection)
    cargo.build("SM_Carga_" + pilot_id, collection)
    export_glb(collection, "piloto-" + pilot_id)
    return collection
