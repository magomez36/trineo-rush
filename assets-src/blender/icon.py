"""Genera el icono de la app para Android e iOS con el trineo y Nilo.

    blender --background --factory-startup --python assets-src/blender/icon.py

Todos los tamaños salen de la misma escena. Se renderizan uno a uno, sin
reescalar, para que los pequeños queden nítidos.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "mobile/assets/game/models"
ANDROID = ROOT / "mobile/android/app/src/main/res"
IOS = ROOT / "mobile/ios/Runner/Assets.xcassets/AppIcon.appiconset"
DENSITIES = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}

# Android recorta el icono con un círculo: el trineo ocupa este diámetro.
FILL = 0.90
VIEW = Vector((-0.62, -1.0, 0.42)).normalized()

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
for name in ("trineo-base", "piloto-nilo"):
    bpy.ops.import_scene.gltf(filepath=str(MODELS / f"{name}.glb"))
subject = [o for o in scene.objects if o.type == "MESH"]
bpy.context.view_layer.update()

camera = bpy.data.objects.new("Camara", bpy.data.cameras.new("Camara"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = "ORTHO"
camera.rotation_euler = (-VIEW).to_track_quat("-Z", "Y").to_euler()
right, up = (camera.rotation_euler.to_matrix() @ Vector(v) for v in ((1, 0, 0), (0, 1, 0)))

points = [o.matrix_world @ v.co for o in subject for v in o.data.vertices]
us, vs = [p.dot(right) for p in points], [p.dot(up) for p in points]
cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
radius = max(math.hypot(u - cu, v - cv) for u, v in zip(us, vs))
size = 2 * radius / FILL  # lado del icono visible, en metros
center = right * cu + up * cv
camera.location = center + VIEW * 50


def flat_disc(name, color, x, y, r, depth):
    """Disco de color plano detrás del trineo; x, y y r en lados de icono."""
    bpy.ops.mesh.primitive_circle_add(
        vertices=96, radius=r * size, fill_type="NGON",
        location=center + right * x * size + up * y * size - VIEW * depth,
        rotation=camera.rotation_euler,
    )
    disc = bpy.context.object
    disc.name = name
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*color, 1)
    output = nodes.new("ShaderNodeOutputMaterial")
    material.node_tree.links.new(emission.outputs[0], output.inputs[0])
    disc.data.materials.append(material)
    return disc


background = [
    flat_disc("Cielo", (0.012, 0.055, 0.20), 0, 0, 3, 30),
    flat_disc("Luna", (1.0, 0.80, 0.42), 0.10, 0.13, 0.31, 28),
    flat_disc("Nieve", (0.78, 0.89, 1.0), -0.15, -1.62, 1.42, 26),
]
for i, (x, y, r) in enumerate(((-0.33, 0.27, 0.018), (-0.20, 0.38, 0.013), (-0.40, 0.08, 0.013),
                               (0.43, 0.05, 0.014), (0.02, 0.47, 0.013), (0.36, 0.42, 0.011))):
    background.append(flat_disc(f"Copo{i}", (1, 1, 1), x, y, r, 25))

sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
sun.data.energy = 3.6
sun.rotation_euler = (math.radians(42), math.radians(-18), math.radians(-25))
scene.collection.objects.link(sun)
world = bpy.data.worlds.new("Ambiente")
scene.world = world
world.use_nodes = True
node = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
node.inputs[0].default_value = (0.62, 0.74, 0.95, 1)
node.inputs[1].default_value = 0.75
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"


def render(path, pixels, layer="todo", canvas=1.0):
    """canvas: lado de la imagen respecto al icono visible (1.5 en adaptables)."""
    for o in subject:
        o.hide_render = layer == "fondo"
    for o in background:
        o.hide_render = layer == "trineo"
    alpha = layer == "trineo"
    scene.render.film_transparent = alpha
    # App Store rechaza iconos con canal alfa.
    scene.render.image_settings.color_mode = "RGBA" if alpha else "RGB"
    camera.data.ortho_scale = size * canvas
    scene.render.resolution_x = scene.render.resolution_y = round(pixels)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if args:  # vista previa: ruta de salida
    render(args[0], 1024)
else:
    for density, k in DENSITIES.items():
        folder = ANDROID / f"mipmap-{density}"
        render(folder / "ic_launcher.png", 48 * k)
        # Iconos adaptables: lienzo de 108 dp, del que se ven 72.
        render(folder / "ic_launcher_foreground.png", 108 * k, "trineo", 1.5)
        render(folder / "ic_launcher_background.png", 108 * k, "fondo", 1.5)
    images = json.loads((IOS / "Contents.json").read_text(encoding="utf-8"))["images"]
    for name, pixels in {
        i["filename"]: float(i["size"].split("x")[0]) * int(i["scale"][0]) for i in images
    }.items():
        render(IOS / name, pixels)
