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
import props
import sled
import pilots
import track
import themes

# Con Blender abierto, los módulos quedan en memoria entre ejecuciones.
for module in (common, props, sled, pilots, track, themes):
    importlib.reload(module)

sled.build_sled()
for pilot_id in pilots.PILOTS:
    pilots.build_pilot(pilot_id)
for track_id, theme in themes.THEMES.items():
    track.build_track(track_id, theme)
