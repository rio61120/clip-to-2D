"""An abstract figure: one simple shape with a face on it, thin dark arms and legs, small white shoes. For what is not a person in a story: an organ, a
fruit, a cloud. It is a Body, so it does all that people do; the shape is trunk and head in one and turns, nods and leans as a whole.
A story describes its own in cast.py:
    @shape((1.4, .9, .8, .8, 0), (2.2, 2., 1.4, 1.4, 0), (3.6, 2.2, 1.5, 1.5, 0), (4.6, 1., .8, .8, 0))      # z, half width, depth in front, behind, y; from below up
    def cloud(b, skin, wear):
        b.face = f = Blob(cloud.rows); inked(f.mesh("skin", mat(skin, 1), b.h, line=.1), "#445566"); eyes(b, .6, 3.3, .45, skin)
        b.brow([(.3, 4.), (.6, 4.1), (.9, 4.)], (.05, .08, .04)); b.mouth = Mouth(f.front, 2.4, .4, b.h, .1, 1.)
    def person(who, wear=None): return Figure(who, cloud, dict(skin="#e8f0f8", hip=1.7, ends=(1.4, 4.6)), wear)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from acts import *
LIMBS = "#2b2a40"
def shape(*rows):
    """the outline rows go with the function that draws the shape"""
    return lambda f: (setattr(f, "rows", list(rows)), f)[1]

class Blob(Shape):
    """a round shape from its outline rows (as Shape); shift(z): how far its middle lies to a side there; warp(points): moves the finished surface"""
    def __init__(s, rows, p=2.1, warp=None, shift=None): super().__init__(rows, p, (.12, .07)); s.warp, s.shift = warp, shift or (lambda z: 0.*np.asarray(z))
    def at(s, t, z, d=0.): V = super().at(t, z, d); V[..., 0] += s.shift(V[..., 2]); return s.warp(V) if s.warp else V
    def front(s, x, z): return super().front(x-float(s.shift(z)), z)
def inked(o, colour):
    """its outline in a colour of its own instead of black"""
    if len(o.data.materials) > 1: o.data.materials[1] = mat(colour, 1, None, True)
    return o
def patch(b, name, c, r, colour, turn=0., d=.02, half=False, n=28):
    """a flat spot of colour on the face; half: only its lower part"""
    a = np.linspace(0, 2*np.pi, n, endpoint=False); x, z = r[0]*np.cos(a), r[1]*np.sin(a); z = np.where(z > 0, z*.2, z) if half else z; X, Z = c[0]+x*math.cos(turn)-z*math.sin(turn), c[1]+x*math.sin(turn)+z*math.cos(turn); m = 2*n
    P = [(c[0]+(u-c[0])*g, c[1]+(v-c[1])*g) for g in (1, .66, .33) for u, v in zip(X, Z)]+[tuple(c)]
    return obj(name, [(u, b.face.front(u, v)-d, v) for u, v in P], [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in (0, 1) for j in range(n)]+[(m+j, m+(j+1) % n, 3*n) for j in range(n)], mat(colour, 1), None, 0, True, b.h, False)
def pipe(b, name, P, r, colour, edge, hole, n=21):
    """an open tube, thick as r (one number, or one for each of n points), with a rim and a dark mouth"""
    Q = smooth(P, n); r = np.broadcast_to(np.asarray(r, float), n); inked(tube(name, Q, r, mat(colour, 1), 24, (.2, .9, .3), cap=(0, 0), line=.09, parent=b.h), edge); e = empty(name, b.h); e.location = Q[-1]; e.rotation_mode = "QUATERNION"; e.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(unit(Q[-1]-Q[-2]))); a = np.linspace(0, 2*np.pi, 33)
    inked(tube(name+" rim", np.stack([r[-1]*np.cos(a), r[-1]*np.sin(a), 0*a], 1), .12, mat(colour, 1), 10, (0, 0, 1), cap=(0, 0), line=.07, parent=e), edge); lathe(name+" hole", [(r[-1]*.97, 0), (r[-1]*.5, .04), (.01, .04)], mat(hole, 1), n=24, line=0, parent=e)
def eyes(b, x, z, r, skin, pupil=.27, bulge=.22, colour=None):
    """two round eyes with big pupils and a glint; r: half width, or (half width, half height)"""
    w, h = r if np.ndim(r) else (r, r); b.eyes = []
    for q in (-1, 1):
        y = [b.face.front(q*x+d, z) for d in (-w*.8, 0, w*.8)]; e = Eye("eye", (q*x, min(y[1]+.02, (y[0]+y[2])/2-.03), z), (w, bulge, h), skin, b.h, pupil, math.atan2(y[2]-y[0], 1.6*w), .03); e.lid, e.lift, e.far = 1.7, .09, min(.55, 1.02-1.12*pupil/h); e.white.scale = (.955, 1, .955); e.glint = ball("glint", (-pupil*.34, -.075, pupil*.42), (pupil*.34, .02, pupil*.36), mat("#ffffff", 1), 14, 8, 0, e.o); b.eyes.append(e)

class Figure(Body):
    """d: k (size), skin (its main colour), hip (z where its legs come out), ends (z of its lower and upper end), legs_up (how much longer its legs are than the drawing leaves room for), arms_at (share of its half width, z), and whatever of cast.py it wants otherwise"""
    def __init__(s, id, shape, d, wear=None):
        z0, z1 = d["ends"]; probe = shape.rows; R = Shape(probe, 2.1); top = z0+.62*(z1-z0); zs = np.linspace(z0+.12, top, 7); rows = [(z, *(.93*v for v in R.row(z)[:3]), R.row(z)[3]) for z in zs]; w = max(r[1] for r in rows); up = d.get("legs_up", .55); hip = d["hip"]+up; x, za = d.get("arms_at", (.8, z0+.42*(z1-z0))); wide = R.row(za)[0]
        base = dict(k=1., stiff=True, limbs=LIMBS, hip=hip, hx=.62, stance=.66, seat=(.12, .2), legs_up=up, torso=[(q[0]+up, *q[1:]) for q in rows], shoulder=(x*wide, za+up), arm=(1.35, 1.3), arm_r=(.15, .14, .14), sleeve_r=(.2, .2, .2), leg=(.85, .85), leg_r=(.16, .15, .15), foot=1.12, foot_fat=1.1, hand=.72, neck=(.1, .1), pivot=(0, 0, d["hip"]), out=.5, chin=z0, eye={}, head=lambda b, skin: shape(b, skin, wear),
                    hat=(0, z1-.5, w*.8, R.row(z1-.6)[1]*.8, z1), hood=[(z, *R.row(z)[:4]) for z in np.linspace(z0+.1, z1-.1, 7)], hood_brow=z1-.8, wear={"top": {"colour": d["skin"], "sleeve": "none", "collar": "round"}, "bottom": {"kind": "trousers", "colour": LIMBS, "cut_at": .02, "r": (.16, .16, .16)}, "shoes": {"kind": "sneakers", "colour": "#fdfcfa"}})
        super().__init__(id, {**base, **{k: v for k, v in d.items() if k not in ("ends", "hip")}}, None)
        for o in [s.torso, s.hem, s.seat, s.neck, s.collar, *([s.vneck] if s.vneck else []), *s.legs, *s.cuffs]: o.hide_render = True
        for f in s.feet:      # plain little shoes
            for o in f.o.children:
                if o.name.split(".")[0] in ("foot lace", "foot cap", "foot rim"): o.hide_render = True
        if d.get("blush"): [o.data.materials.__setitem__(0, mat(d["blush"], 1)) for o in s.signs["blush"]]
        s.pose()
    def rest(s, i): q = (-1, 1)[i]; return A(q*(s.sh[0]+.62), -.25, s.sh[1]-.8*sum(s.al))      # arms hang in a bow
    def pose(s, root=(0, 0, 0), R=None, hips=(0, 0, 0), lean=0., twist=0., side=0., head=(0, 0, 0), neck=(0, 0, 0), arms=None, *a, **k):
        nd, tn, tl = head; arms = [m or {"pole": (q, .15, .1)} for q, m in zip((-1, 1), arms or (None, None))]; super().pose(root, R, hips, lean+nd, float(np.clip(twist+tn, -1.4, 1.4)), side+tl, (0, 0, 0), neck, arms, *a, **k)
        E = k.get("eyes") or (a[4] if len(a) > 4 else None) or [{}, {}]; E = [E, E] if isinstance(E, dict) else E
        for e, v in zip(s.eyes, E):
            if hasattr(e, "glint"): e.glint.location = tuple(np.array(e.pupil.location)+A(-.34, 0, .42)*(e.pupil.dimensions[0]/2 if e.pupil.dimensions[0] else .2)+A(0, -.075, 0)); e.glint.scale = (max(.45, e.pupil.scale[0]),)*3; top = (1-1.12*((v or {}).get("up", s.d["eye"].get("up", 0))))*e.r[2]; e.glint.hide_render = bool(e.pupil.hide_render or e.glint.location[2]+.08 > top)
        return s
