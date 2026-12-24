"""Geometría low-poly y exportación compartidas por trineos y circuitos.

Las mallas se calculan en Python puro y se crean de una vez, sin operadores de
la interfaz: el resultado no depende de lo que haya seleccionado en Blender.
"""

import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

REPO = Path(__file__).resolve().parents[2]
MODELS = REPO / "mobile/assets/game/models"
TRACKS = REPO / "mobile/assets/game/tracks"


def at(x=0, y=0, z=0, rz=0, rx=0, ry=0, scale=(1, 1, 1)):
    """Matriz de colocación. Ángulos en grados."""
    return (
        Matrix.Translation((x, y, z))
        @ Matrix.Rotation(math.radians(rz), 4, "Z")
        @ Matrix.Rotation(math.radians(ry), 4, "Y")
        @ Matrix.Rotation(math.radians(rx), 4, "X")
        @ Matrix.Diagonal((*scale, 1))
    )


def _linear(channel):
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def material(name, color, roughness=0.8, metallic=0.0, glow=0.0):
    """`color` en hexadecimal sRGB."""
    rgb = [_linear(int(color[i : i + 2], 16) / 255) for i in (0, 2, 4)]
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    # Sin esto glTF la marca de doble cara y la GPU dibuja el doble.
    mat.use_backface_culling = True
    mat.diffuse_color = (*rgb, 1)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
    bsdf.inputs["Emission Strength"].default_value = glow
    return mat


class Builder:
    """Acumula caras y produce un solo objeto con un slot por material."""

    def __init__(self):
        self.verts, self.faces, self.slots, self.mats = [], [], [], []

    def _emit(self, mat, verts, faces):
        if mat not in self.mats:
            self.mats.append(mat)
        base = len(self.verts)
        self.verts += verts
        self.faces += [tuple(base + i for i in face) for face in faces]
        self.slots += [self.mats.index(mat)] * len(faces)

    def solid(self, mat, verts, faces, m=Matrix()):
        """Forma cerrada. El signo del volumen dice si las caras miran adentro."""
        verts = [m @ Vector(v) for v in verts]
        volume = sum(
            verts[f[0]].dot(verts[f[i]].cross(verts[f[i + 1]]))
            for f in faces
            for i in range(1, len(f) - 1)
        )
        self._emit(mat, verts, [f if volume > 0 else f[::-1] for f in faces])

    def sheet(self, mat, verts, faces):
        """Superficie abierta que debe verse desde arriba."""
        verts = [Vector(v) for v in verts]

        def faces_up(f):
            a, b, c = (verts[i] for i in f[:3])
            return (b - a).cross(c - a).z > 0

        self._emit(mat, verts, [f if faces_up(f) else f[::-1] for f in faces])

    def box(self, mat, sx, sy, sz, m=Matrix()):
        """Apoyada en z=0 y centrada en x, y."""
        x, y = sx / 2, sy / 2
        verts = [(i * x, j * y, k * sz) for k in (0, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.solid(mat, verts, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)

    def prism(self, mat, n, r0, r1, h, m=Matrix()):
        """Cilindro, cono truncado o, con r1=0, cono."""
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        verts = [(r0 * c, r0 * s, 0) for c, s in ring]
        faces = [tuple(range(n))[::-1]]
        if r1 == 0:
            verts.append((0, 0, h))
            faces += [(i, (i + 1) % n, n) for i in range(n)]
        else:
            verts += [(r1 * c, r1 * s, h) for c, s in ring]
            faces.append(tuple(range(n, 2 * n)))
            faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self.solid(mat, verts, faces, m)

    def ball(self, mat, r, m=Matrix(), n=8, rings=5):
        """Esfera centrada en el origen."""
        loops = []
        for k in range(1, rings):
            a = math.pi * k / rings
            loops.append([
                (r * math.sin(a) * math.cos(2 * math.pi * i / n), r * math.sin(a) * math.sin(2 * math.pi * i / n), r * math.cos(a))
                for i in range(n)
            ])
        verts = [(0, 0, r), *[v for loop in loops for v in loop], (0, 0, -r)]
        last = len(verts) - 1
        faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
        for k in range(rings - 2):
            a, b = 1 + k * n, 1 + (k + 1) * n
            faces += [(a + i, b + i, b + (i + 1) % n, a + (i + 1) % n) for i in range(n)]
        b = 1 + (rings - 2) * n
        faces += [(last, b + (i + 1) % n, b + i) for i in range(n)]
        self.solid(mat, verts, faces, m)

    def loft(self, mat, sections, m=Matrix()):
        """Une perfiles con el mismo número de puntos y tapa los extremos."""
        n = len(sections[0])
        faces = [tuple(range(n))[::-1], tuple(range((len(sections) - 1) * n, len(sections) * n))]
        for k in range(len(sections) - 1):
            a, b = k * n, (k + 1) * n
            faces += [(a + i, a + (i + 1) % n, b + (i + 1) % n, b + i) for i in range(n)]
        self.solid(mat, [v for s in sections for v in s], faces, m)

    def tube(self, mat, path, r, n=5, m=Matrix()):
        """Tubo a lo largo de una línea quebrada."""
        points = [Vector(p) for p in path]
        sections = []
        for i, p in enumerate(points):
            d = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            side = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            up = side.cross(d)
            sections.append([
                p + r * (math.cos(2 * math.pi * k / n) * side + math.sin(2 * math.pi * k / n) * up) for k in range(n)
            ])
        self.loft(mat, sections, m)

    def build(self, name, collection):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.validate()
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        return obj


def fresh_scene(name):
    """Escena propia: no toca lo que el usuario tenga en las demás."""
    old = bpy.data.scenes.get(name)
    if old:
        for obj in list(old.collection.all_objects):
            mesh = obj.data
            bpy.data.objects.remove(obj)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        for child in list(old.collection.children):
            bpy.data.collections.remove(child)
    scene = old or bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    collection = bpy.data.collections.new(f"COL_{name}")
    scene.collection.children.link(collection)
    return collection


def export_glb(collection, name):
    """1 unidad = 1 m. En Blender el frente es -Y, que en glTF queda en +Z."""
    MODELS.mkdir(parents=True, exist_ok=True)
    path = MODELS / f"{name}.glb"
    scene = next(s for s in bpy.data.scenes if collection.name in s.collection.children)
    layer = scene.view_layers[0]
    layer.update()
    for obj in layer.objects:
        obj.select_set(obj.name in collection.all_objects, view_layer=layer)
    # Escena explícita: dentro de un script, el contexto sigue siendo el de la
    # escena anterior y el exportador escribiría un archivo vacío.
    with bpy.context.temp_override(scene=scene, view_layer=layer):
        bpy.ops.export_scene.gltf(
            filepath=str(path),
            export_format="GLB",
            use_selection=True,
            use_active_scene=True,
            export_apply=True,
            export_yup=True,
            export_animations=False,
            export_texcoords=False,  # sin texturas: las UV solo pesarían
            export_cameras=False,
            export_lights=False,
        )
    assert path.stat().st_size > 5_000, f"{path.name} salió vacío"
    tris = sum(len(p.vertices) - 2 for o in collection.all_objects for p in o.data.polygons)
    print(f"{name}.glb: {tris} triángulos, {path.stat().st_size / 1024:.0f} KB")
