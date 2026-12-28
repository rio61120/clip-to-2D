"""Drawing kit of the 3D cartoon, run by Blender: meshes made of plain numbers, flat colours with one step of shade, black ink
round everything, so that the picture looks drawn. 1 unit = 15 cm: a grown-up is about 10.5 tall. z is up, a person looks to -y."""
import bpy, bmesh, math, importlib.util, numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
INK = "#17151b"
A = lambda *q: np.array(q, float)

def own_program(path):
    """the names in a program that a story or a job brings along"""
    spec = importlib.util.spec_from_file_location(f"{Path(path).parent.name}_{Path(path).stem}", path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return vars(m)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear(); _tiles.clear(); BEFORE.clear()
_mats, _tiles = {}, {}
def lin(h):
    c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]

def tile(kind, base, a, b=None, px=256):
    """a cloth pattern that repeats, drawn from numbers: flowers, dots, stripes, pinstripes, check, swirls"""
    key = (kind, base, a, b)
    if key in _tiles: return _tiles[key]
    y, x = (np.mgrid[0:px, 0:px] + .5) / px; out = np.empty((px, px, 4), np.float32); rgb = lambda h: [int(h[i:i+2], 16)/255 for i in (1, 3, 5)] + [1]
    out[:] = rgb(base); soft = 1.2/px
    def put(d, h):   # d < 0 inside
        k = np.clip(.5 - d/soft, 0, 1)[..., None]; out[:] = out*(1-k) + np.array(rgb(h), np.float32)*k
    near = lambda c: (c+.5) % 1 - .5
    if kind == "flowers":
        for cx, cy, r, t in ((.27, .27, .125, .2), (.77, .75, .125, .9)):
            dx, dy = near(x-cx), near(y-cy); q = np.arctan2(dy, dx)+t; put(np.hypot(dx, dy) - r*(.72+.3*np.abs(np.cos(q*2.5))), a); put(np.hypot(dx, dy) - r*.32, b or base)
        for cx, cy, t in ((.72, .22, .5), (.22, .72, -.4)):
            dx, dy = near(x-cx), near(y-cy); u, v = dx*math.cos(t)+dy*math.sin(t), dy*math.cos(t)-dx*math.sin(t); put(np.hypot(u/.055, v/.022)*.03-.03, a if not b else "#" + "".join(f"{int(int(base[i:i+2], 16)*.72):02x}" for i in (1, 3, 5)))
    elif kind == "dots":
        for cx, cy in ((.25, .25), (.75, .75)): put(np.hypot(near(x-cx), near(y-cy)) - .1, a)
    elif kind == "stripes": put(np.abs(near(x*3-.5))/3 - .07, a)
    elif kind == "pinstripes": put(np.abs(near(x*5-.5))/5 - .014, a)
    elif kind == "check":
        k = .5*((np.abs(near(x*2-.5)) < .25).astype(float) + (np.abs(near(y*2-.5)) < .25)); out[:] = out*(1-k[..., None]) + np.array(rgb(a), np.float32)*k[..., None]
    elif kind == "swirls":
        for cx, cy, w in ((.27, .27, 1), (.77, .77, -1)):
            dx, dy = near(x-cx)*w, near(y-cy); r, q = np.hypot(dx, dy), np.arctan2(dy, dx); put(np.where(r < .2, np.abs(near((r*11 - q/(2*np.pi)))/11) - .014, 1), a)
    im = bpy.data.images.new(str(key), px, px); im.pixels.foreach_set(out.ravel()); im.pack(); _tiles[key] = im; return im

SUN = A(.5, .5, -.9)      # the way the light falls
def mat(colour, shade=.86, tex=None, cull=False, cast=False, lit=False):
    """flat colour, darker by `shade` on the side away from the sun; shade=1: the same everywhere; tex: what tile() takes; cast: shadows of
    others fall on it (the ground, walls), else its own side alone, which keeps people clean; lit: burns by itself, whatever the hour"""
    key = (colour, shade, tex, cull, cast, lit)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(str(key)); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); L = t.links.new
    out = t.nodes.new("ShaderNodeOutputMaterial"); em = t.nodes.new("ShaderNodeEmission"); L(em.outputs[0], out.inputs[0])
    if tex:
        im = t.nodes.new("ShaderNodeTexImage"); im.image = tile(*tex); src = im.outputs[0]
    else:
        rgb = t.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value = lin(colour); src = rgb.outputs[0]
    end = em.inputs[0]
    if not lit: a = t.nodes.new("ShaderNodeGroup"); a.node_tree = air(); L(a.outputs[0], end); end = a.inputs[0]
    if shade == 1: L(src, end)
    else:
        s = t.nodes.new("ShaderNodeMath"); s.operation = "GREATER_THAN"
        if cast: d = t.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); r = t.nodes.new("ShaderNodeShaderToRGB"); L(d.outputs[0], r.inputs[0]); s.inputs[1].default_value = .12; L(r.outputs[0], s.inputs[0])
        else: g = t.nodes.new("ShaderNodeNewGeometry"); d = t.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = tuple(-SUN/np.linalg.norm(SUN)); L(g.outputs["Normal"], d.inputs[0]); s.inputs[1].default_value = -.22; L(d.outputs["Value"], s.inputs[0])
        v = t.nodes.new("ShaderNodeMapRange"); v.inputs[3].default_value = shade ** 2.2; v.inputs[4].default_value = 1; L(s.outputs[0], v.inputs[0])
        q = t.nodes.new("ShaderNodeVectorMath"); q.operation = "MULTIPLY"; L(src, q.inputs[0]); L(v.outputs[0], q.inputs[1]); L(q.outputs[0], end)
    m.use_backface_culling = cull; m.use_backface_culling_shadow = cull
    _mats[key] = m; return m
LAMPS = 3
def air():
    """the light of the hour, one for all colours: a tint, and round each lamp the lamp's own; set by light()"""
    g = bpy.data.node_groups.get("air")
    if g: return g
    g = bpy.data.node_groups.new("air", "ShaderNodeTree"); g.interface.new_socket("in", in_out="INPUT", socket_type="NodeSocketColor"); g.interface.new_socket("out", in_out="OUTPUT", socket_type="NodeSocketColor")
    N = lambda k, n="": (lambda q: (setattr(q, "name", n) if n else None, q)[1])(g.nodes.new(k)); L = g.links.new; i, o, geo = N("NodeGroupInput"), N("NodeGroupOutput"), N("ShaderNodeNewGeometry")
    c = N("ShaderNodeRGB", "tint"); c.outputs[0].default_value = (1, 1, 1, 1); c = c.outputs[0]
    for k in range(LAMPS):
        d = N("ShaderNodeVectorMath", f"at {k}"); d.operation = "DISTANCE"; L(geo.outputs["Position"], d.inputs[0]); m = N("ShaderNodeMapRange", f"far {k}"); m.interpolation_type = "SMOOTHSTEP"; m.inputs[1].default_value = 0; m.inputs[2].default_value = 1; m.inputs[3].default_value = 0; m.inputs[4].default_value = 0; L(d.outputs["Value"], m.inputs[0])
        x = N("ShaderNodeMix", f"lamp {k}"); x.data_type = "RGBA"; L(m.outputs[0], x.inputs[0]); L(c, x.inputs[6]); x.inputs[7].default_value = (1, 1, 1, 1); c = x.outputs[2]
    q = N("ShaderNodeVectorMath"); q.operation = "MULTIPLY"; L(i.outputs[0], q.inputs[0]); L(c, q.inputs[1]); L(q.outputs[0], o.inputs[0]); return g
def light(tint="#ffffff", lamps=(), sky=None):
    """tint: colour of everything out of the lamps' reach; lamps: (where, colour, reach, how strong 0-1); sky: colour at the horizon, high up"""
    n = air().nodes; n["tint"].outputs[0].default_value = lin(tint); q = list(lamps)[:LAMPS]+[((0, 0, 0), "#ffffff", 1, 0)]*LAMPS
    for k in range(LAMPS): p, c, r, a = q[k]; n[f"at {k}"].inputs[1].default_value = tuple(p); n[f"far {k}"].inputs[2].default_value = r; n[f"far {k}"].inputs[1].default_value = r*.25; n[f"far {k}"].inputs[3].default_value = a; n[f"lamp {k}"].inputs[7].default_value = lin(c)
    if sky:
        e = next(x for x in bpy.context.scene.world.node_tree.nodes if x.type == "VALTORGB").color_ramp.elements; e[0].color, e[1].color = lin(sky[0]), lin(sky[1])
ink = lambda: mat(INK, 1, None, True)
def open_ink():
    """ink that leaves out what points up more than the red of the object's colour says: a nose seen from the front has no line above"""
    if "open ink" in _mats: return _mats["open ink"]
    m = bpy.data.materials.new("open ink"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); L = t.links.new; N = lambda k: t.nodes.new("ShaderNode"+k)
    out, em, tr, mx, g, x, oi, c, s = N("OutputMaterial"), N("Emission"), N("BsdfTransparent"), N("MixShader"), N("NewGeometry"), N("SeparateXYZ"), N("ObjectInfo"), N("SeparateColor"), N("Math"); em.inputs[0].default_value = lin(INK); s.operation = "GREATER_THAN"
    n = N("VectorMath"); n.operation = "SCALE"; n.inputs[3].default_value = -1; L(g.outputs["Normal"], n.inputs[0]); L(n.outputs[0], x.inputs[0]); L(oi.outputs["Color"], c.inputs[0]); L(x.outputs[2], s.inputs[0]); L(c.outputs[0], s.inputs[1]); L(s.outputs[0], mx.inputs[0]); L(em.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
    m.use_backface_culling = True; m.surface_render_method = "DITHERED"; _mats["open ink"] = m; return m

def obj(name, V, F, material, uv=None, line=.085, smooth=True, parent=None, outward=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    if uv is not None:
        l = me.uv_layers.new(); idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx); l.data.foreach_set("uv", np.asarray(uv, float)[idx].ravel())
    if outward:
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons)); me.materials.append(material); me.materials.append(ink())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if line: outline(o, line)
    if parent: o.parent = parent
    return o
def outline(o, w):
    if len(o.data.materials) < 2: o.data.materials.append(ink())
    s = o.modifiers.new("ink", "SOLIDIFY"); s.thickness = w; s.offset = 1; s.use_flip_normals = True; s.material_offset = 1; s.use_rim = False; s.use_even_offset = False
def move(o, V):
    o.data.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); o.data.update()
def empty(name, parent=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.parent = parent; return e

# ---------- shapes ----------
def grid_faces(m, n):
    """m rings of n points, closed round, with a pole at each end (the last two vertices)"""
    F = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m-1) for j in range(n)]
    return F + [(m*n, (j+1) % n, j) for j in range(n)] + [(m*n+1, (m-1)*n+j, (m-1)*n+(j+1) % n) for j in range(n)]
def unit(v): return v / max(1e-9, np.linalg.norm(v))
def frames(P, ref):
    T = np.gradient(P, axis=0); T /= np.maximum(1e-9, np.linalg.norm(T, axis=1))[:, None]
    N = np.empty_like(P); r = np.asarray(ref, float)
    for i, t in enumerate(T):
        q = r - t * (r @ t); N[i] = unit(q) if np.linalg.norm(q) > 1e-4 else N[i-1]; r = N[i]
    return T, N, np.cross(T, N)
def sweep(P, R, n=20, ref=(0, -1, 0), cap=(1, 1), k=6):
    """tube along P; R: (width across, depth towards ref) at each point; cap: how round each end is, 0 = flat"""
    P = np.asarray(P, float); R = np.asarray(R, float); R = np.stack([R, R], 1) if R.ndim == 1 else R
    T, N, B = frames(P, ref); a = np.linspace(0, 2*np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); rings = []
    def ring(p, i, q, d): return p + d * T[i] + q * (R[i, 0]*c[:, None]*B[i] + R[i, 1]*s[:, None]*N[i])
    r0, r1 = R[0].min() * cap[0], R[-1].min() * cap[1]
    for j in range(k): u = np.pi/2 * j / k; rings.append(ring(P[0], 0, max(.02, np.sin(u)) if cap[0] else (j+1)/(k+1), -r0*np.cos(u)))
    for i in range(len(P)): rings.append(ring(P[i], i, 1, 0))
    for j in range(k-1, -1, -1): u = np.pi/2 * j / k; rings.append(ring(P[-1], len(P)-1, max(.02, np.sin(u)) if cap[1] else (j+1)/(k+1), r1*np.cos(u)))
    return np.concatenate(rings + [[P[0] - r0*T[0]], [P[-1] + r1*T[-1]]])
def sweep_uv(P, R, tile, n=20, k=6):
    P = np.asarray(P, float); R = np.asarray(R, float); m = len(P) + 2*k; q = max(1, round(np.pi*R.mean()/tile))
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); c = np.cos(np.pi/2*np.arange(k)/k); d = np.concatenate([d[0]-R[0].min()*c, d, d[-1]+R[-1].min()*c[::-1]]) / tile
    a = 1 - np.abs(np.linspace(-1, 1, n, endpoint=False)); return np.concatenate([np.stack([a*q, np.full(n, x)], 1) for x in d] + [[[0, d[0]]], [[0, d[-1]]]])
def rings(C, X, F, w, f, b, y=0., p=2., n=40, a=None):
    """closed rings round the points C: half width w along X, f towards F and b away from it, the middle moved back by y; p > 2: boxier"""
    a = np.linspace(0, 2*np.pi, n, endpoint=False) if a is None else a; c, s = np.cos(a), np.sin(a); c, s = np.sign(c)*np.abs(c)**(2/p), np.sign(s)*np.abs(s)**(2/p)
    C, X, F = (np.atleast_2d(np.asarray(q, float)) for q in (C, X, F)); w, f, b, y = (np.broadcast_to(np.asarray(q, float), len(C))[:, None] for q in (w, f, b, y))
    d = -y + np.where(s > 0, f, b)*s; return C[:, None] + (w*c)[..., None]*X[:, None] + d[..., None]*F[:, None]
def loft(R):
    """rings -> vertices of a closed body, for grid_faces"""
    return np.concatenate([R.reshape(-1, 3), [R[0].mean(0)], [R[-1].mean(0)]])
def tube(name, P, R, material, n=28, ref=(0, -1, 0), cap=(1, 1), line=.085, tile=None, parent=None, k=6):
    P = np.asarray(P, float); R = np.full(len(P), R) if np.ndim(R) == 0 else np.asarray(R, float)
    return obj(name, sweep(P, R, n, ref, cap, k), grid_faces(len(P)+2*k, n), material, sweep_uv(P, R, tile, n, k) if tile else None, line, parent=parent)
def stroke(name, P, w, parent=None, colour=None):
    """a pen line in space; w: one width, or one for each point"""
    return tube(name, P, w, mat(colour or INK, 1), 6, (.3, -.5, .81), line=0, parent=parent)
def smooth(P, n=24):
    """a curve through P (Catmull-Rom); n: how many points, or where they lie, 0 to 1"""
    P = np.asarray(P, float); Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); out = []
    for u in (np.linspace(0, 1, n) if np.ndim(n) == 0 else np.asarray(n))*(len(P)-1):
        i = min(int(u), len(P)-2); t = u - i; a, b, c, d = Q[i:i+4]
        out.append(.5*((2*b) + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3))
    return np.array(out)
def bend(S, E, W, soft=.42, n=13):
    """a limb S-E-W with a round joint"""
    S, E, W = map(np.asarray, (S, E, W)); a = E + (S-E)*soft; b = E + (W-E)*soft; k = n // 3
    return np.vstack([S + (a-S)*np.linspace(0, 1, k, endpoint=False)[:, None], *[[(1-t)**2*a + 2*t*(1-t)*E + t*t*b] for t in np.linspace(0, 1, n-2*k)], b + (W-b)*np.linspace(0, 1, k+1)[1:, None]])
def ball(name, c, r, material, n=36, m=18, line=.085, parent=None):
    r = np.broadcast_to(np.asarray(r, float), 3); u = np.linspace(0, np.pi, m+2)[1:-1]; a = np.linspace(0, 2*np.pi, n, endpoint=False)
    V = np.concatenate([np.stack([np.sin(p)*np.cos(a), np.sin(p)*np.sin(a), np.full(n, np.cos(p))], 1) for p in u] + [[[0, 0, 1]], [[0, 0, -1]]])
    return obj(name, V*r + c, grid_faces(m, n), material, None, line, parent=parent)
def lathe(name, prof, material, c=(0, 0, 0), n=28, line=.085, parent=None):
    prof = np.asarray(prof, float); a = np.linspace(0, 2*np.pi, n, endpoint=False)
    V = np.concatenate([np.stack([r*np.cos(a), r*np.sin(a), np.full(n, z)], 1) for r, z in prof] + [[[0, 0, prof[0, 1]]], [[0, 0, prof[-1, 1]]]])
    return obj(name, V + np.asarray(c), grid_faces(len(prof), n), material, None, line, parent=parent)
def box(name, a, b, material, w=.06, parent=None, m=None):
    """box between two corners, ink along its edges"""
    a, b = np.asarray(a, float), np.asarray(b, float); V = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
    if m is not None: V = np.array([m @ Vector(v) for v in V])
    return prism(name, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], material, w, parent)
def prism(name, V, F, material, w=.06, parent=None):
    o = obj(name, V, F, material, None, 0, False, parent)
    if w:
        E = {tuple(sorted((f[i], f[(i+1) % len(f)]))) for f in F for i in range(len(f))}
        lines(name + " ink", [(V[i], V[j]) for i, j in E], w, parent)
    return o
def lines(name, segs, w, parent=None, colour=None):
    """many straight pen lines as one mesh"""
    VV, FF = [], []
    f = grid_faces(2+4, 5)
    for a, b in segs:
        s = sweep([a, b], [w/2]*2, 5, (.31, .47, .83), k=2); FF += [tuple(i+len(VV) for i in q) for q in f]; VV += list(s)
    return obj(name, VV, FF, mat(colour or INK, 1), None, 0, True, parent)
def puff(name, poly, thick, material, soft=.08, line=.085, parent=None, warp=None, m=None, smooth_poly=True):
    """a flat shape (x, z) with a rounded edge; warp(x, z) -> how far back (y) each point lies"""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = thick/2; c.bevel_depth = soft; c.bevel_resolution = 2
    s = c.splines.new("POLY"); s.points.add(len(poly)-1); s.use_cyclic_u = True
    for p, (x, z) in zip(s.points, poly): p.co = (x, z, 0, 1)
    o = bpy.data.objects.new("tmp", c); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh()
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
    if warp: bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > .35], cuts=2, use_grid_fill=True); bmesh.ops.triangulate(b, faces=b.faces)
    b.verts.index_update()
    V = np.array([v.co for v in b.verts]); F = [[v.index for v in f.verts] for f in b.faces]; b.free(); bpy.data.objects.remove(o)
    V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
    if warp: V[:, 1] += [warp(x, z) for x, z in zip(V[:, 0], V[:, 2])]
    if m is not None: V = np.array([m @ Vector(v) for v in V])
    return obj(name, V, F, material, None, line, False, parent)
def wavy(poly, k=4):
    """the same outline with its corners rounded"""
    P = np.asarray(poly, float); n = len(P); out = []
    for i in range(n):
        a, b, c, d = P[i-1], P[i], P[(i+1) % n], P[(i+2) % n]
        for t in np.linspace(0, 1, k, endpoint=False): out.append(.5*((2*b) + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3))
    return [tuple(q) for q in out]
def strip(name, x, top, bot, y, bulge, material, w=.075, parent=None, rows=9):
    """a tuft lying on a face, between two edges given along x; y: how far back each column lies; ink on its edge"""
    x, top, bot, y = map(np.asarray, (x, top, bot, y)); n = len(x); V = []
    for i in range(rows): u = i/(rows-1); V.append(np.stack([x, y - bulge*np.sqrt(max(0, 1-(2*u-1)**2)), bot+(top-bot)*u], 1))
    o = obj(name, np.concatenate(V), [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(rows-1) for j in range(n-1)], material, None, 0, True, parent)
    P = np.concatenate([V[0], V[-1][::-1], V[0][:1]]); stroke(name+" ink", P + A(0, -.02, 0), w/2, parent); return o
def lens(name, poly, c, thick, material, w=.08, parent=None, k=7, hull=True):
    """a flat tuft, round on both faces, star-shaped about c"""
    P = np.asarray(poly, float); n = len(P); V = []
    for r in np.linspace(0, 1, 2*k+1): a = math.pi*(.02+.96*r); f = math.sin(a); V.append(np.stack([c[0]+(P[:, 0]-c[0])*f, np.full(n, -thick*math.cos(a)), c[1]+(P[:, 1]-c[1])*f], 1))
    V = np.concatenate(V+[[[c[0], -thick, c[1]]], [[c[0], thick, c[1]]]]); o = obj(name, V, grid_faces(2*k+1, n), material, None, w if hull else 0, True, parent)
    stroke(name+" ink", np.stack([np.append(P[:, 0], P[0, 0]), np.zeros(n+1), np.append(P[:, 1], P[0, 1])], 1), w*.6, parent); return o
def ease(t, a, b, x=0., y=1.):
    u = min(1, max(0, (t-a)/max(1e-6, b-a))); return x + (y-x)*u*u*(3-2*u)
def keys(t, *K):
    """K: (time, value); values may be arrays; eased in between"""
    if t <= K[0][0]: return np.asarray(K[0][1], float)
    for (a, x), (b, y) in zip(K, K[1:]):
        if t < b: return np.asarray(x, float) + (np.asarray(y, float)-np.asarray(x, float))*ease(t, a, b)
    return np.asarray(K[-1][1], float)
def ik(S, T, l1, l2, pole):
    """the joint between S and T, bent towards `pole`; returns joint and the reachable end"""
    S, T = np.asarray(S, float), np.asarray(T, float); d = T - S; n = np.linalg.norm(d); D = min(n, (l1+l2)*.999); u = d/max(1e-9, n)
    a = (l1*l1 - l2*l2 + D*D)/(2*D); h = math.sqrt(max(0, l1*l1-a*a)); p = np.asarray(pole, float); p = unit(p - u*(p @ u)); return S + u*a + p*h, S + u*D
def words(text, size, colour, parent=None, at=(0, 0, 0), width=None, font="Baloo2-ExtraBold.ttf", tilt=0.):
    """letters on something that looks to -y, their middle at `at`; width: made to fit"""
    f = str(Path(__file__).parents[2]/"assets/fonts"/font); f = bpy.data.fonts.load(f, check_existing=True); c = bpy.data.curves.new("words", "FONT"); c.body = text; c.size = size; c.font = f; c.align_x = "CENTER"; c.align_y = "CENTER"; c.space_line = .8
    o = bpy.data.objects.new("words", c); bpy.context.scene.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); V = np.array([v.co for v in me.vertices]); F = [tuple(q.vertices) for q in me.polygons]; bpy.data.meshes.remove(me)
    V[:, :2] -= (V[:, :2].min(0)+V[:, :2].max(0))/2; k = min(1, width/np.ptp(V[:, 0])) if width else 1; t = math.radians(tilt); x, z = V[:, 0]*k, V[:, 1]*k
    return obj("words", np.stack([x*math.cos(t)-z*math.sin(t)+at[0], np.full(len(x), at[1]), x*math.sin(t)+z*math.cos(t)+at[2]], 1), F, mat(colour, 1), None, 0, False, parent, False)
def frame3(fwd, up):
    """rotation whose -z points along fwd and whose -y leans to `up`"""
    z = -unit(np.asarray(fwd, float)); y = -np.asarray(up, float); y = unit(y - z*(y @ z)); x = np.cross(y, z)
    return np.stack([x, y, z], 1)
def place(o, p, R=None, s=1):
    M = np.eye(4); M[:3, :3] = (np.eye(3) if R is None else R)*s; M[:3, 3] = p; o.matrix_basis = Matrix(M.tolist())   # in the parent's space

# ---------- stage ----------
def stage(sun=None, samples=16, size=(1080, 1920)):
    s = bpy.context.scene; s.render.engine = "BLENDER_EEVEE"; s.eevee.taa_render_samples = samples
    s.render.resolution_x, s.render.resolution_y = size; s.render.resolution_percentage = 100; s.render.fps = 30
    s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.render.image_settings.file_format = "PNG"; s.render.image_settings.compression = 15
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    for n in w.node_tree.nodes:
        if n.type == "BACKGROUND": bg = n
    t = w.node_tree; g = t.nodes.new("ShaderNodeTexCoord"); x = t.nodes.new("ShaderNodeSeparateXYZ"); r = t.nodes.new("ShaderNodeValToRGB"); lp = t.nodes.new("ShaderNodeLightPath")
    t.links.new(g.outputs["Generated"], x.inputs[0]); t.links.new(x.outputs[2], r.inputs[0]); t.links.new(r.outputs[0], bg.inputs[0]); t.links.new(lp.outputs["Is Camera Ray"], bg.inputs[1])
    r.color_ramp.elements[0].color = lin("#d8f1fb"); r.color_ramp.elements[1].color = lin("#5cc0f2"); r.color_ramp.elements[1].position = .75
    l = bpy.data.lights.new("sun", "SUN"); l.energy = 3.14; l.angle = .004; o = bpy.data.objects.new("sun", l); s.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector(SUN if sun is None else sun).to_track_quat("-Z", "Y"); l.shadow_maximum_resolution = .004 if hasattr(l, "shadow_maximum_resolution") else 0
    c = bpy.data.cameras.new("cam"); q = bpy.data.objects.new("cam", c); s.collection.objects.link(q); s.camera = q; c.sensor_fit = "VERTICAL"; c.clip_end = 400
    return s
def look(eye, at, fov=35, roll=0):
    c = bpy.context.scene.camera; d = Vector(at) - Vector(eye); R = d.to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z")
    c.matrix_world = Matrix.Translation(Vector(eye)) @ R; c.data.angle_y = math.radians(fov)
BEFORE = []      # what has to know the camera (noses)
def shot(path):
    bpy.context.view_layer.update(); [f() for f in BEFORE]; s = bpy.context.scene; s.render.filepath = str(path); bpy.ops.render.render(write_still=True)
