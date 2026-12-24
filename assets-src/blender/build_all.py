"""Regenera todos los .glb y los datos de los circuitos.

En Blender (consola de Python o MCP):
    import runpy; runpy.run_path(RUTA)
O sin interfaz:
    blender --background --factory-startup --python assets-src/blender/build_all.py
"""

import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import common
import sled
import track

# Con Blender abierto, los módulos quedan en memoria entre ejecuciones.
for module in (common, sled, track):
    importlib.reload(module)

sled.build_sled()
for track_id, points in track.TRACK_POINTS.items():
    track.build_track(track_id, points)
