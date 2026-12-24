"""Los cinco circuitos: trazado, colores, luz y decorado.

`look` viaja en el JSON del circuito: el cielo y la luz los pone el juego, no
el modelo, y así cada circuito se ajusta en un solo sitio.
"""

from dataclasses import dataclass, field
from typing import Callable

import props as p
from track import WALL


@dataclass
class Theme:
    points: list
    look: dict
    decorate: Callable
    colors: dict = field(default_factory=dict)
    flat: float = 22


def look(sky, hemi, sun, fog=(90, 420), aurora=False):
    """hemi: (cielo, suelo, intensidad); sun: (color, intensidad)."""
    return {"sky": sky, "fog": list(fog), "hemi": list(hemi), "sun": list(sun), "aurora": aurora}


def alternate(k):
    return 1 if k % 2 else -1


def lamps(kit, step=26):
    m = kit.m
    kit.along(10, step, 5, 0.6, lambda at_, s: p.lamp_post(kit.b, at_, m["trunk"], m["light"], m["bank"]), alternate)


def village(kit):
    """Casas que miran a la pista, más densas cerca de la meta."""
    b, m, rng, course = kit.b, kit.m, kit.rng, kit.course
    kit.gate("white", "curb", "gold")
    walls = [m["wall_a"], m["wall_b"], m["wall_c"]]
    i = 6
    count = 0
    while i < course.n:
        crowded = i < 110 or i > course.n - 70
        for s in (-1, 1):
            if crowded or rng.random() < 0.3:
                side = s * (WALL + 11 + rng.uniform(0, 4))
                if kit.free(*course.offset(i, side), 5.5):
                    p.house(b, kit.place(i, side, 90 * s), walls[count % 3], m["roof"], m["trunk"], m["light"], m["bank"], w=rng.uniform(6, 8.5), h=rng.uniform(3.2, 4.6))
                    count += 1
        i += 9 if crowded else 22
    lamps(kit)
    kit.along(18, 61, 6, 1.2, lambda at_, s: p.snowman(b, at_, m["bank"], m["dark"], m["wall_a"], m["curb"]))
    kit.along(40, 47, 6, 1.5, lambda at_, s: p.gift(b, at_, rng.choice((m["curb"], m["wall_c"], m["green"])), m["gold"]))
    kit.forest(360)


def woods(kit):
    b, m, rng = kit.b, kit.m, kit.rng
    kit.gate("trunk", "wood", "green", sides=7, radius=0.7)
    kit.along(12, 120, 11, 5.5, lambda at_, s: p.house(b, at_, m["wood"], m["trunk"], m["dark"], m["light"], m["bank"], w=8, h=3.4))
    kit.along(30, 52, 7, 2.6, lambda at_, s: p.log_pile(b, at_, m["trunk"], m["wood"], m["bank"]))
    kit.along(22, 44, 6, 1.6, lambda at_, s: p.reindeer(b, at_, m["fur"], m["pale"], m["trunk"], m["dark"]))
    lamps(kit, 48)
    # Dos pasadas: primero gigantes junto a la pista, luego el resto.
    kit.forest(110, 2.0, 2.9, star_every=0, near=34, keep_far=0.03, tries=9000)
    kit.forest(430, 0.9, 1.8, star_every=9, near=40, keep_far=0.08, tries=9000)


def lake(kit):
    b, m, rng = kit.b, kit.m, kit.rng
    ices = [m["ice_a"], m["ice_b"]]
    kit.gate("ice_a", "ice_b", "bank", sides=6, radius=0.75)
    kit.along(14, 66, 10, 4, lambda at_, s: p.igloo(b, at_, m["bank"], m["ice_a"], m["dark"]))
    kit.along(36, 110, 12, 5, lambda at_, s: p.ice_boat(b, at_, m["boat"], m["wood"], m["white"], m["trunk"]))

    def colony(at_, s):
        for x, y, turn in ((0, 0, 0), (1.5, 0.8, 25), (-1.4, 0.5, -20), (0.4, 1.9, 10)):
            p.penguin(b, at_ @ p.at(x, y, rz=turn), m["dark"], m["white"], m["orange"], m["boat"])

    kit.along(26, 38, 6, 2.6, colony)
    kit.along(8, 17, 6, 1.7, lambda at_, s: p.crystal(b, at_, ices, rng))
    lamps(kit, 40)
    kit.scatter(150, 3, lambda x, z, n: p.crystal(b, kit.spot(x, z, rng.uniform(0, 360), rng.uniform(1, 2.6)), ices, rng), near=60)
    kit.forest(110, near=20, keep_far=0.4)


def toys(kit):
    b, m, rng = kit.b, kit.m, kit.rng
    paints = [m["curb"], m["blue"], m["gold"], m["mint"]]
    kit.gate("curb", "gold", "blue", sides=4, radius=0.95)
    kit.along(12, 74, 17, 10, lambda at_, s: p.factory(b, at_, rng.choice((m["brick"], m["mint"], m["blue"])), m["roof"], m["light"], m["curb"], m["white"], m["gold"], m["white"]), alternate)
    kit.along(44, 74, 14, 8, lambda at_, s: p.toy_train(b, at_ @ p.at(-3), paints, m["dark"], m["gold"]))
    kit.along(20, 41, 7, 2.4, lambda at_, s: p.toy_blocks(b, at_, paints, m["white"], rng))
    kit.along(6, 19, 5, 1.2, lambda at_, s: p.toy_soldier(b, at_, rng.choice((m["curb"], m["blue"])), m["white"], m["white"], m["skin"], m["dark"], m["gold"]))
    kit.along(9, 13, 5, 0.9, lambda at_, s: p.candy_cane(b, at_, m["white"], m["curb"]), alternate)
    kit.scatter(90, 2.4, lambda x, z, n: p.gift(b, kit.spot(x, z, rng.uniform(0, 90)), rng.choice(paints[:2] + paints[3:]), m["gold"], rng.uniform(1.6, 3.4)), near=60)
    kit.forest(170)


def polar_night(kit):
    b, m, rng = kit.b, kit.m, kit.rng
    glow = [m["glow_a"], m["glow_b"], m["frost"]]
    kit.gate("glow_a", "glow_b", "light", sides=6, radius=0.7)
    kit.along(30, 260, 17, 7, lambda at_, s: p.observatory(b, at_, m["wall"], m["frost"], m["light"], m["dark"]))
    kit.along(16, 58, 9, 3.4, lambda at_, s: p.tent(b, at_, rng.choice((m["cloth_a"], m["cloth_b"])), m["bank"], m["light"], m["trunk"]))
    kit.along(34, 58, 6, 1.6, lambda at_, s: p.reindeer(b, at_, m["fur"], m["bank"], m["glow_a"], m["light"]))
    kit.along(8, 15, 6, 1.7, lambda at_, s: p.crystal(b, at_, glow, rng))
    lamps(kit, 20)
    kit.scatter(90, 3, lambda x, z, n: p.crystal(b, kit.spot(x, z, rng.uniform(0, 360), rng.uniform(1, 2.8)), glow, rng), near=60)
    kit.forest(260, star_every=6)


THEMES = {
    "aldea-nevada": Theme(
        points=[
            (0, -60), (0, 40), (18, 135), (90, 185), (165, 155), (185, 80), (165, 10), (205, -50), (285, -45),
            (330, 25), (335, 115), (385, 185), (460, 175), (492, 90), (475, -20), (420, -120), (320, -165),
            (215, -160), (120, -195), (35, -165),
        ],
        look=look("8FB0D6", ("DBE9FF", "8A93AD", 1.7), ("FFE0B8", 2.2)),
        colors={"wall_a": ("D98E4A", 0.85), "wall_b": ("B5533C", 0.85), "wall_c": ("6C8EAD", 0.85), "roof": ("5B2E2E", 0.85)},
        decorate=village,
    ),
    # Atardecer entre abetos gigantes; el trazado es el más revirado.
    "bosque-abetos": Theme(
        points=[
            (0, -60), (0, 40), (-25, 120), (-85, 165), (-90, 240), (-20, 285), (60, 255), (85, 175), (110, 95),
            (185, 75), (235, 135), (225, 225), (275, 290), (360, 270), (385, 190), (345, 115), (330, 30),
            (375, -45), (350, -130), (265, -150), (215, -85), (145, -50), (90, -110), (40, -165), (-5, -130),
        ],
        look=look("EDBE9C", ("F1E6F2", "8C93A8", 1.7), ("FFBE88", 2.1), fog=(70, 340)),
        colors={"snow": ("EAF0EC", 0.95), "ice": ("7DB4DA", 0.55), "curb": ("D9691E", 0.6), "green": ("1D4F3A", 0.9),
                "wood": ("A8703F", 0.85), "fur": ("7A5236", 0.9), "pale": ("D9BE9C", 0.9)},
        decorate=woods,
    ),
    # Curvas largas y rápidas sobre el lago, a pleno día.
    "lago-helado": Theme(
        points=[
            (0, -60), (0, 60), (35, 180), (130, 260), (255, 270), (350, 205), (365, 105), (300, 40), (235, -10),
            (260, -85), (345, -125), (370, -215), (290, -285), (170, -280), (60, -235), (10, -155),
        ],
        look=look("A6DDEE", ("EAF8FF", "7FA6BC", 1.7), ("FFF6E0", 2.3), fog=(110, 480)),
        colors={"snow": ("D3EAF4", 0.6), "ice": ("5FA9D3", 0.4), "curb": ("1F4E8C", 0.6), "ice_a": ("8FD3EE", 0.35),
                "ice_b": ("C8EEFA", 0.35), "boat": ("C9483A", 0.7), "wood": ("B07A48", 0.85), "orange": ("F08A24", 0.7)},
        decorate=lake,
        flat=60,
    ),
    # Rectas y esquinas de juguete, en colores de caramelo.
    "fabrica-juguetes": Theme(
        points=[
            (0, -60), (0, 60), (0, 160), (30, 205), (100, 215), (150, 190), (160, 130), (165, 70), (205, 40),
            (265, 50), (290, 95), (295, 170), (325, 215), (400, 215), (435, 175), (435, 80), (435, -40),
            (410, -90), (345, -100), (300, -75), (240, -65), (190, -95), (180, -155), (140, -200), (60, -205),
            (12, -165),
        ],
        look=look("CDB8E6", ("FFF0FA", "9A8AB0", 1.7), ("FFE6C4", 2.2)),
        colors={"snow": ("F5ECF6", 0.95), "ice": ("8E7FBC", 0.6), "bank": ("F9C6D4", 0.8), "blue": ("2F74C0", 0.6),
                "mint": ("4DB6A0", 0.7), "brick": ("C4553F", 0.85), "roof": ("5A3A5E", 0.85), "skin": ("F0C3A0", 0.8)},
        decorate=toys,
    ),
    # Noche polar: los bordillos y cristales brillan para que se lea la pista.
    "aurora-polar": Theme(
        points=[
            (0, -60), (0, 60), (-20, 170), (20, 260), (105, 270), (145, 200), (130, 110), (165, 45), (235, 70),
            (255, 160), (300, 240), (390, 235), (425, 150), (385, 70), (330, 0), (370, -75), (460, -110),
            (465, -195), (380, -235), (290, -190), (220, -110), (140, -110), (100, -190), (25, -195), (0, -130),
        ],
        look=look("101C40", ("9FB6FF", "3A3F78", 1.25), ("B8C8FF", 1.1), fog=(90, 400), aurora=True),
        colors={"snow": ("AEBFE6", 0.95), "ice": ("4C7FC4", 0.45), "bank": ("CBD8F7", 0.9), "curb": ("22C7A9", 0.5, 0, 0.7),
                "green": ("1C4A50", 0.9), "glow_a": ("3FE0C0", 0.4, 0, 0.8), "glow_b": ("9A6BF0", 0.4, 0, 0.8), "frost": ("BFD6FF", 0.4),
                "wall": ("7F8CB8", 0.85), "cloth_a": ("C0503F", 0.85), "cloth_b": ("D98E3A", 0.85), "fur": ("6E5648", 0.9)},
        decorate=polar_night,
    ),
}
