"""Trineo base con su piloto. Frente en -Y, apoyado en z=0."""

from common import Builder, at, export_glb, fresh_scene, material

# El juego tiñe este material con el color del piloto elegido: no renombrar.
TEAM = "MAT_Equipo"


def build_sled():
    team = material(TEAM, "D32F2F", 0.45)
    wood = material("MAT_Madera", "7A4A2A", 0.8)
    gold = material("MAT_Dorado", "E8B23A", 0.35, 0.3)
    dark = material("MAT_Interior", "3B2418", 0.9)
    white = material("MAT_Lana", "F5F1E8", 0.95)
    skin = material("MAT_Piel", "E8B48C", 0.8)
    coat = material("MAT_Abrigo", "2F4A6B", 0.9)
    sack = material("MAT_Saco", "B98B55", 0.95)
    green = material("MAT_Cinta", "2E8B57", 0.6)
    lamp = material("MAT_Farol", "FFD27A", 0.4, 0, 3)

    collection = fresh_scene("TrineoBase")

    b = Builder()
    # Patines curvados al frente y sus soportes.
    for x in (-0.52, 0.52):
        b.tube(gold, [(x, 1.35, 0.1), (x, 1.2, 0.05), (x, -0.95, 0.05), (x, -1.3, 0.14), (x, -1.55, 0.36),
                      (x, -1.58, 0.6), (x, -1.42, 0.72), (x, -1.28, 0.64)], 0.05)
        for y in (0.85, 0.05, -0.75):
            b.tube(wood, [(x, y, 0.08), (x * 0.8, y, 0.42)], 0.045, 4)

    # Casco: perfiles (mitad inferior, media, superior) a lo largo del trineo.
    def hull(y, low, half, top, belly):
        return [(-half * 0.7, y, low), (half * 0.7, y, low), (half, y, belly), (half, y, top), (-half, y, top), (-half, y, belly)]

    b.loft(team, [hull(1.25, 0.42, 0.5, 1.0, 0.6), hull(0.75, 0.34, 0.56, 0.86, 0.52), hull(-0.3, 0.34, 0.54, 0.74, 0.5),
                  hull(-0.95, 0.4, 0.42, 0.82, 0.54), hull(-1.35, 0.56, 0.2, 0.92, 0.66)])
    b.box(dark, 0.86, 1.25, 0.02, at(0, 0.1, 0.8, rx=3))
    for x in (-1, 1):
        b.tube(gold, [(x * 0.5, 1.25, 1.02), (x * 0.56, 0.75, 0.88), (x * 0.54, -0.3, 0.76), (x * 0.42, -0.95, 0.84), (x * 0.2, -1.35, 0.94)], 0.035, 4)
        # Rombo decorativo en el costado.
        b.prism(gold, 4, 0.13, 0.13, 0.03, at(x * 0.55, 0.3, 0.62, ry=x * 90))
    # Respaldo.
    b.loft(wood, [[(-0.44, y, 0.8), (0.44, y, 0.8), (0.4, y + 0.08, 1.35), (0, y + 0.1, 1.5), (-0.4, y + 0.08, 1.35)] for y in (0.68, 0.76)])
    # Farol del frente.
    b.tube(wood, [(0, -1.3, 0.9), (0, -1.42, 1.08)], 0.03, 4)
    b.prism(lamp, 6, 0.08, 0.1, 0.16, at(0, -1.44, 1.06))
    b.prism(gold, 6, 0.13, 0, 0.1, at(0, -1.44, 1.22))
    # Saco y regalos.
    b.ball(sack, 0.36, at(-0.12, 1.05, 1.22, scale=(1, 0.8, 1.05)))
    b.prism(sack, 6, 0.1, 0.17, 0.14, at(-0.12, 1.05, 1.55))
    b.box(green, 0.26, 0.26, 0.24, at(0.3, 1.03, 1.0, rz=15))
    b.box(gold, 0.27, 0.06, 0.25, at(0.3, 1.03, 1.0, rz=15))
    b.box(gold, 0.06, 0.27, 0.25, at(0.3, 1.03, 1.0, rz=15))
    b.build("SM_Trineo", collection)

    # Piloto en un objeto aparte: el juego lo inclina en las curvas.
    p = Builder()
    p.prism(coat, 8, 0.3, 0.2, 0.55, at(0, 0.38, 0.8))
    p.prism(white, 8, 0.32, 0.32, 0.08, at(0, 0.38, 0.8))
    p.prism(team, 8, 0.23, 0.21, 0.12, at(0, 0.38, 1.29))  # bufanda
    p.box(team, 0.12, 0.05, 0.34, at(0.12, 0.6, 1.02, rx=-20))
    for x in (-1, 1):
        p.tube(coat, [(x * 0.2, 0.36, 1.24), (x * 0.36, 0.12, 1.06), (x * 0.24, -0.2, 1.02)], 0.075)
        p.ball(white, 0.09, at(x * 0.23, -0.26, 1.02), 6, 4)
        p.ball(dark, 0.032, at(x * 0.09, 0.145, 1.62), 6, 4)
        p.tube(wood, [(x * 0.23, -0.3, 1.02), (x * 0.16, -1.05, 0.9)], 0.018, 3)
    p.ball(skin, 0.25, at(0, 0.38, 1.6))
    p.ball(skin, 0.05, at(0, 0.12, 1.57), 6, 4)
    # Gorro con pompón, vencido hacia atrás.
    p.prism(white, 8, 0.27, 0.27, 0.1, at(0, 0.38, 1.68))
    p.prism(team, 8, 0.25, 0.13, 0.22, at(0, 0.38, 1.78))
    p.prism(team, 8, 0.13, 0.05, 0.2, at(0, 0.39, 1.98, rx=-35))
    p.ball(white, 0.09, at(0, 0.54, 2.16), 6, 4)
    p.build("SM_Piloto", collection)

    export_glb(collection, "trineo-base")
    return collection
