"""Blender: a character from all sides, for the eye. sheet.py -- OUT ID [ID ...] [--wear OCCASION] [--story FOLDER]"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from cast import *

def asked():
    """what stands after --; with --story FOLDER the people and places of that story are there too"""
    v = sys.argv[sys.argv.index("--")+1:]
    if "--story" in v:
        import cast, places; i = v.index("--story"); d = Path(v[i+1]).resolve(); v = v[:i]+v[i+2:]
        if (d/"cast.py").is_file(): cast.GUESTS[:] = [own_program(d/"cast.py")["person"]]
        if (d/"places.py").is_file(): places.PLACES.update(own_program(d/"places.py")["PLACES"])
    return v
def plain(s, colour="#dddddd"):
    t = s.world.node_tree; t.nodes["Background"].inputs[0].default_value = lin(colour); [t.links.remove(l) for l in list(t.links) if l.to_node.type == "BACKGROUND" and l.to_socket.name == "Color"]
def sheet(out, id, wear=None, size=(820, 1000)):
    reset(); s = stage(size=size, samples=12); b = person(id, wear)
    plain(s)
    k = b.k; q = 1/math.sqrt(2); arms = [{"to": (i*(b.sh[0]+sum(b.al)*q), -.05, b.sh[1]-sum(b.al)*q), "pole": (0, 1, -.3)} for i in (-1, 1)]; hands = [{"curl": .05, "spread": .7, "back": (0, 1, 0)} for _ in (0, 1)]; files = []
    for name, a, up in (("front", 0, 1), ("front34", .65, 1), ("side", math.pi/2, 0), ("back34", math.pi-.65, 0), ("back", math.pi, 1)):
        b.pose((0, 0, 0), a, arms=arms if up else None, hands=hands if up else None); look((0, -60, 5.9*k), (0, 0, 5.9*k), 13.2*k); f = f"{out}/{id}-{name}.png"; shot(f); files.append(f)
if __name__ == "__main__":
    v = asked(); wear = None
    if "--wear" in v: i = v.index("--wear"); occ = v[i+1]; v = v[:i]; wear = {**{q: occ for q in v[1:] if q not in CAST}, **json.loads((Path(__file__).parents[2]/"assets/wardrobe.json").read_text()).get(occ, {}).get("who", {})}
    Path(v[0]).mkdir(parents=True, exist_ok=True)
    for id in v[1:]: sheet(v[0], id, (wear or {}).get(id))
