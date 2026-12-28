"""Blender: what a film.json can name, as catalogue.json beside this file, and a picture of every thing (or those named).
catalogue.py -- names [FILE] | story FOLDER FILE | OUT [THING ...]; story: the places of a story's places.py"""
import sys, inspect, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sheet import plain; import things; from things import *
OUT_OF_IT = ("leaf", "shutter", "cushion", "room", "floor", "ground", "blossoms", "branch", "patches")      # parts of other things, or of a place
def bounds(o):
    P = [np.array(c.matrix_world) @ np.append(np.array(v), 1) for c in o.children_recursive if c.type == "MESH" for v in c.bound_box]; P = np.array(P)[:, :3]; return P.min(0), P.max(0)
def simple(v): return v if isinstance(v, (bool, int, float, str, type(None))) else [simple(x) for x in v] if isinstance(v, (list, tuple)) else str(v)
NAMES = [n for n, f in vars(things).items() if inspect.isfunction(f) and f.__module__ == "things" and list(inspect.signature(f).parameters)[:1] == ["o"] and all(p.default is not p.empty for p in list(inspect.signature(f).parameters.values())[1:]) and not n.endswith("_") and n not in OUT_OF_IT]
def place_of(n):
    import places; reset(); stage(); p = places.build(n); return {"inside": p.inside, "free": [round(float(v), 1) for v in p.bounds], "spots": {k: [round(float(x), 1) for x in v] for k, v in p.spots.items()}}
def names(to):
    import acts, folk, fx, places
    from cast import CAST
    out = {"places": {}, "things": {}, "faces": list(acts.FACES), "hands": list(acts.HANDS), "hands_at": [], "neighbours": list(folk.NEIGHBOURS), "fx": list(fx.LIFE), "moods": list(places.MOODS)}
    for n in places.PLACES: out["places"][n] = place_of(n)
    src = inspect.getsource(acts.spot); import re; out["hands_at"] = list(dict.fromkeys(re.findall(r'if name == "([a-z]+)"', src))); reset()
    for n in NAMES:
        reset(); o = add(n); bpy.context.view_layer.update(); a, b = bounds(o); f = getattr(things, n); out["things"][n] = {"size": [round(float(v), 1) for v in b-a], "make": {k: simple(p.default) for k, p in list(inspect.signature(f).parameters.items())[1:]}, **({"what": " ".join(f.__doc__.split())} if f.__doc__ else {})}
    rows = lambda d: "{\n"+",\n".join(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in d.items())+"\n }"
    to.write_text("{\n"+",\n".join(f" {json.dumps(k)}: {rows(v) if isinstance(v, dict) else json.dumps(v)}" for k, v in out.items())+"\n}\n", encoding="utf-8")
def pictures(out, which):
    out.mkdir(parents=True, exist_ok=True)
    for i, n in enumerate(which):
        reset(); s = stage(size=(420, 420), samples=8); plain(s); o = add(n); bpy.context.view_layer.update(); a, b = bounds(o); c = (a+b)/2; r = np.linalg.norm(b-a)/2; d = unit(A(.45, -1, .32)); look(c+d*r*6.2, c, 20); shot(out/f"{i:03d}.png")
    print("NAMES", *which)
if __name__ == "__main__":
    v = sys.argv[sys.argv.index("--")+1:]
    if v[0] == "names": names(Path(v[1]) if v[1:] else Path(__file__).parent/"catalogue.json")
    elif v[0] == "story": import places; own = own_program(Path(v[1])/"places.py")["PLACES"]; places.PLACES.update(own); Path(v[2]).write_text(json.dumps({"places": {n: place_of(n) for n in own}}), encoding="utf-8")
    else: pictures(Path(v[0]), v[1:] or NAMES)
