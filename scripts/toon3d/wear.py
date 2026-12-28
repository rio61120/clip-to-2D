"""Blender: everybody in the clothes of an occasion. wear.py -- OUT OCCASION [...]"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sheet import *; from acts import *
def closet(): return json.loads((Path(__file__).parents[2]/"assets/wardrobe.json").read_text())
if __name__ == "__main__":
    v = sys.argv[sys.argv.index("--")+1:]; Path(v[0]).mkdir(parents=True, exist_ok=True)
    for occ in v[1:]:
        n = 0
        for id, w in closet()[occ]["who"].items():
            reset(); s = stage(size=(420, 560), samples=8); plain(s); b = person(id, w)
            for p in (dict(turn=20), dict(turn=-75), dict(do="sit", seat=2.6, turn=35), dict(turn=160)): State(b, p).apply(); look((0, -60, 14), (0, 0, 5.9*b.k), 13.6*b.k); shot(f"{v[0]}/{occ}-{n:02d}.png"); n += 1
