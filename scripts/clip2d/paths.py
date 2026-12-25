"""Where the skill's own files live."""
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
ASSETS = SKILL / "assets"
TOON = ASSETS / "toon"
# the jointed toon rig, in load order; everything that decides how a character looks
TOON_RUNTIME = (TOON / "rig" / "rig.js", *(TOON / "rig" / "chars" / f"{c}.js" for c in ("teo", "beou", "milem", "batam", "ongcoc", "metro")),
                TOON / "rig" / "clothes.js", TOON / "rig" / "anims.js", TOON / "toon.js")
