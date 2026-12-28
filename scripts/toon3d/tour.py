"""Blender: a place from several sides, with two people for the size. tour.py -- OUT PLACE [WHEN ...] [--story FOLDER]"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sheet import asked; from acts import *; from cast import person; import places
VIEW = [((0, -36, 9.5), (0, 4, 8.6), 32), ((-9, -26, 9), (5, 8, 7.6), 32), ((9, -26, 9), (-5, 8, 7.6), 32), ((0, 26, 9), (0, -8, 7.6), 36)]
def tour(out, name, when, size=(540, 960)):
    t = time.time(); reset(); stage(size=size, samples=8); p = places.build(name, when); a, b = person("man"), person("meman")
    for q, k in ((a, "left"), (b, "right")): x, y, w = p.spots[k][:3]; State(q, dict(at=(x, y), turn=w)).apply()
    print("BUILT", name, round(time.time()-t, 1), len(bpy.data.objects)); 
    for i, (e, l, f) in enumerate(VIEW): t = time.time(); look(e if p.inside or i else (0, -34, 9), l if p.inside or i else (0, 6, 9.4), f if p.inside or i else 44); shot(f"{out}/{name}-{'-'.join(when) or 'ngay'}-{i}.png")
if __name__ == "__main__": v = asked(); Path(v[0]).mkdir(parents=True, exist_ok=True); tour(v[0], v[1], v[2:])
