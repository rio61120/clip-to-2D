"""What must not happen in a picture, measured on the models themselves: a body or a thing through another, somebody under the ground or
floating, a hand that does not reach what it should hold."""
from mathutils.bvhtree import BVHTree
from kit import *
LINES = {"hem", "placket", "fold", "back", "pocket", "flap", "collar", "mouth", "lips", "tear", "blush", "sweat", "vein", "strand", "lash", "wrinkle", "chin", "glasses", "trouser", "sleeve"}
def solid(o): return o.type == "MESH" and not o.hide_render and any(m.type == "SOLIDIFY" for m in o.modifiers)
def world(o): n = len(o.data.vertices); V = np.empty(n*3, np.float32); o.data.vertices.foreach_get("co", V); M = np.array(o.matrix_world); return V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
def tree(objs):
    V, F, n = [], [], 0
    for o in objs: w = world(o); V += [tuple(v) for v in w]; F += [tuple(i+n for i in p.vertices) for p in o.data.polygons]; n += len(w)
    return BVHTree.FromPolygons(V, F) if F else None
def place_tree(objs):
    """what is solid in a place, without its ink lines: they are shells turned inside out"""
    V, F, n = [], [], 0
    for o in objs:
        ink = {i for i, m in enumerate(o.data.materials) if m and INK in m.name}; w = world(o); V += [tuple(v) for v in w]; F += [tuple(i+n for i in (p.vertices[::-1] if p.normal[2] < -.9 and w[p.vertices[0], 2] < .1 else p.vertices)) for p in o.data.polygons if p.material_index not in ink]; n += len(w)      # what lies on the ground looks up
    return BVHTree.FromPolygons(V, F) if F else None
def lowest(b, ground=0.):
    """(how far the lowest point of a person is above the ground, whose part it is)"""
    r = [(float(world(o)[:, 2].min())-ground, o.name.split(".")[0]) for o in b.objects() if solid(o)]; return min(r)
def through(A_, B_):
    """names of the parts of A_ that go through B_ (lists of objects)"""
    t = tree(B_); out = {}
    if t is None: return out
    for o in A_:
        q = tree([o]); n = len(q.overlap(t)) if q else 0
        if n: out[o.name.split(".")[0]] = out.get(o.name.split(".")[0], 0)+n
    return out
def own(b):
    """does an arm go through its own body or head?"""
    P = {}; [P.setdefault(o.name.split(".")[0].split(" ")[0], []).append(o) for o in b.objects() if solid(o)]
    trunk = P.get("shirt", [])+P.get("skin", [])+P.get("nose", []); far = [f for f in b.hands]; H = [o for h in far for o in ([h.palm]+h.f)]; return through(H, trunk)
def inside(objs, t, least=.45):
    """how deep a body is in the solid things of a tree, in units; 0 when it only touches. Clothes and soles rest on things"""
    if t is None: return 0.
    deep = 0.
    for o in objs:
        V = world(o)[::9]
        for v in V:
            p, n, _, d = t.find_nearest(Vector(v), 3.)
            if p is not None and d > least and (Vector(v)-p).normalized().dot(n) < -.7: deep = max(deep, d)
    return deep
