"""Mận in his bedroom: scenes 1, 5, the end of 7, and what the office window shows. Run by beds.sh: acts1.py -- WHAT [preview|t,t,t]"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from room import *
import kit; ease = kit.ease
ARG = sys.argv[sys.argv.index("--")+1:]; WHAT = ARG[0]; MODE = ARG[1] if len(ARG) > 1 else ""
T = json.loads((HERE/"timing.json").read_text()); say = lambda t: (lambda m: tuple(m) if m else None)(T["mouth"]["man"][min(1199, int(t*30))])
VIEW = WHAT.startswith("view"); SIZE = (1000, 640) if VIEW else (1080, 1920)
if MODE: SIZE = tuple(x//2 for x in SIZE)
sc, b, pil, bl, fan = build(SIZE, 6 if MODE else 12)
light("#c9d4f6", [((-1, -4, 11), "#ffffff", 13, .75)])
HAIR = [o for o in b.objects() if o.type == "MESH" and "hair" in o.name]; HBASE = {o.name: o.matrix_basis.copy() for o in HAIR}
SKIN = [m for k, m in kit._mats.items() if isinstance(k, tuple) and k[0] == "#fccea8"]
def skin(u):
    c = np.array(lin("#fccea8"))*(1-u)+np.array(lin("#ef5a4c"))*u
    for m in SKIN: [setattr(n.outputs[0], "default_value", tuple(c)) for n in m.node_tree.nodes if n.type == "RGB"]
def hair(u):
    for o in HAIR: o.matrix_basis = HBASE[o.name] @ Matrix.Translation((0, 0, 7.2)) @ Matrix.Diagonal((1-.1*u, 1-.1*u, 1+.42*u, 1)) @ Matrix.Translation((0, 0, -7.2))
_S = {}
def S(**p):
    key = repr(p)
    if key not in _S:
        s = State(b, p)
        if p.get("do") == "sit": s.v["lie"] = 1.; s.v["root"] = s.v["root"]+A(0, 0, b.hip*b.k)      # so that lying down and sitting up turn about the hips
        _S[key] = s
    return _S[key]
REST = {"right": {"to": [-1.75, .35, 2.5], "shape": "flat", "dir": [-.3, -1, -.1], "back": [0, 0, 1]}, "left": {"to": [1.75, .35, 2.5], "shape": "flat", "dir": [.3, -1, -.1], "back": [0, 0, 1]}}
LIE = dict(do="lie", at=[0, 0, MT], nod=20)
SIT = dict(do="sit", at=[0, 0, 0], seat=MT, legs=[{"to": [-.85, -2.25, 4.15], "foot": [-.25, -1.0]}, {"to": [.85, -2.25, 4.15], "foot": [.25, -1.0]}], **REST)
KICK = [{"to": [-1.0, -2.9, .9]}, {"to": [1.05, -1.5, .75]}]
sleep = lambda **k: S(**{**LIE, "face": "asleep", **k})
sit = lambda **k: S(**{**SIT, **k, "nod": k.get("nod", 0)-17})      # the camera looks down on him
def go(t, *K, lip=None, blink=0., add=None):
    """K: (time, seconds it takes, state): each pose is reached and held; quick ones overshoot a little"""
    i = max([0]+[k for k, (a, _, _) in enumerate(K) if t >= a]); a, d, s = K[i]
    if i == 0 or t >= a+d*1.6: mix(s, s, 1., lip, blink, add)
    else:
        u = (t-a)/d; e = u*u*(3-2*u) if u < 1 else 1+.05*math.sin((u-1)/.6*math.pi); mix(K[i-1][2], s, e, lip, blink, add)
    bpy.context.view_layer.update()
def under(*parts):
    P = [o for o in b.objects() if o.type == "MESH" and not o.hide_render]; H = {o for h in b.hands for o in under_(h.palm.parent or h.palm)}
    skip = ("hair", "skin", "ear", "eye", "nose", "brow", "mouth", "lid", "pupil", "sleeve", "arm", "neck", "teeth", "tongue", "top", "fringe")
    return [o for o in P if o not in H and not o.name.startswith(skip)]
def under_(o): return [o]+[c for c in o.children_recursive]
def drape(top, bunch=1., slack=0., high=None): return bl.drape(under(), top, slack, bunch, high or (2.1 if bunch < .8 else 99))
def hold(V):      # hands on the upper edge of the blanket
    return {w: {"to": {"world": [round(float(x), 2) for x in V[0, j]+A(0, .1, .28)]}, "shape": "fist", "wdir": [-q*.5, -.8, .1], "wback": [0, 0, 1]} for w, j, q in (("right", 14, -1), ("left", 26, 1))}
def breathe(t): return .10*math.sin(t*2*math.pi/2.6)
PILLOW = Matrix.Translation((0, 5.0, 3.8)) @ Matrix.Rotation(.5, 4, "X")
R3 = lambda x=0, y=0, z=0: np.array((Matrix.Rotation(z, 3, "Z") @ Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X")))
cam = dict(CAM); state = {}

def flyer(t, p0, up, dur, spin=1.):
    """how a kicked sheet goes up: from p0, by `up`, in `dur` seconds"""
    u = min(1, max(0, t/dur)); e = 1-(1-u)**2.2; return np.asarray(p0)+np.asarray(up)*e, R3(.5+1.1*spin*e, .35*math.sin(e*3), .5*spin*e)
mixv = lambda a, c, u: a*(1-u)+c*u

def scene1(t):
    if "grip" not in state: go(0, (0, .1, sleep())); state["grip"] = hold(drape(1.7))
    GRIP = state["grip"]
    look_l, look_r = dict(face="startle", turn_head=38, twist=16, look=[.6, 0]), dict(face="doubt", turn_head=-38, twist=-16, look=[-.6, 0])
    j = .10*math.sin(t*70)*(.27 < t < .8)
    K = [(0, .1, sleep(**GRIP)), (.17, .10, S(**{**LIE, "face": "startle", "right": "up", "left": "up", "legs": KICK})), (.62, .16, sit(face="startle")), (1.18, .16, sit(**look_l)), (1.62, .2, sit(**look_r)),
         (2.12, .22, sit(face="doubt", right={"to": "head", "shape": "grab"}, turn_head=8, tilt=-7)), (3.05, .22, sit(face="sleepy", right={"to": [-.7, -1.55, 3.3], "shape": "fist"}, left={"to": [.7, -1.55, 3.3], "shape": "fist"}, nod=14, lean=14)), (3.4, .4, sleep(face="sleepy", **GRIP)), (3.92, .2, sleep(**GRIP))]
    scratch = None
    if 2.3 < t < 3.05: s_ = .22*math.sin(t*28); K[5] = (2.12, .22, sit(face="doubt", right={"to": "head", "shape": "grab", "move": [round(s_, 2), 0, round(-abs(s_)*.5, 2)]}, turn_head=8, tilt=-7))
    go(t, *K, lip=say(t), blink=1. if 1.52 < t < 1.62 or 2.62 < t < 2.72 else 0, add={"dz": 0} if False else ({"side": j} if j else None))
    if t < .17: V = drape(1.7)+A(0, 0, breathe(t))*1.
    elif t < 1.05:
        D = state.setdefault("d1", drape(1.7)); c, R = flyer(t-.17, (0, -2.6, 6.6), (0, -.9, 9.6), .34, .7); F = bl.fly(c, R, t*9, .9); u = min(1, (t-.17)/.16)
        if t < .7: V = mixv(D, F, u*u*(3-2*u))
        else: G = drape(-.35, .62); w = min(1, (t-.7)/.28); V = mixv(F+A(0, -3.5*w, 0), G, w*w)
    elif t < 3.05: V = state.setdefault("d2", drape(-.35, .62))
    elif t < 3.9: w = ease(t, 3.05, 3.75); V = mixv(drape(-.35, .62), drape(1.7, high=2.9), w)+A(0, 0, .8*math.sin(w*math.pi))*np.exp(-((bl.V-.1)/.35)**2)[..., None]
    else: V = state.setdefault("d3", drape(1.7))+A(0, 0, breathe(t))
    bl.set(V); fan.set(t*4.2); pil.matrix_basis = PILLOW
    if t >= 4: u = ease(t, 4., 5.)**1.6; look(tuple(np.array(NEAR["eye"])*(1-u*.35)+A(.0, 5.8, 22)*u*.35), tuple(np.array(NEAR["at"])*(1-min(1, u*1.7))+state["brow"]*min(1, u*1.7)), NEAR["fov"]*(1-u)+2.2*u)
    else:
        look(**NEAR)
        if t > 3.92 and "brow" not in state: state["brow"] = np.array((HAIR[0].parent.matrix_world @ Vector((0, -1.25, 9.0))))

def scene5(t):
    j = .12*math.sin(t*70)*(.12 < t < .65); pant = .5+.5*math.sin(t*2*math.pi*2.1)
    kick = S(**{**LIE, "face": "startle", "right": "up", "left": "up", "legs": [{"to": [-1.0, -3.1, 1.2]}, {"to": [1.05, -1.7, .8]}]})
    pants = lambda k: sit(face="panic" if k else "startle", lean=8, mouth=["gape", .45], nod=4)
    up = sit(face="gasp", nod=-20, look=[0, .9], mouth=["o", .5]); tired = sit(face="bored", nod=2, look=[0, 0], lean=6)
    go(t, (0, .1, sleep()), (.06, .09, kick), (.75, .18, sit(face="startle", mouth=["gape", .7])), (1.15, .2, pants(0)), (2.0, .22, up), (3.0, .2, tired), lip=say(22+t), blink=1. if 2.95 < t < 3.08 or 3.72 < t < 3.86 else 0, add={"side": j} if j else {"lean": .09*pant, "neck": A(0, 0, -.12*pant)} if .95 < t < 2.0 else {"look": np.array([.75*math.cos(t*5.2), 0])} if 2.2 < t < 2.95 else {"nod": 0} if False else None)
    hair(ease(t, .06, .16)*(1-.25*ease(t, 2.6, 3.0))); a = .3+4.2*22+t*5.2; fan.set(a); blade = a+2*math.pi/3*0
    c, R = flyer(t-.06, (0, -2.2, 6.2), (.4, 1.0, 8.2), .5, 1.6); F = bl.fly(c, R, t*9, .9, 1-.25*ease(t, .2, .6)); H = bl.hang(blade, t)
    if t < .06: V = drape(1.7)
    elif t < .5: D = state.setdefault("d5", drape(1.7)); u = ease(t, .06, .22); V = mixv(D, F, u)
    else: V = mixv(F, H, ease(t, .5, .8))
    bl.set(V); pil.matrix_basis = PILLOW; look(**CAM)

def scene7(t):      # 0-2: 38 to 40 s
    red = ease(t, .1, .5); skin(red); th = max(0, t-1.0)
    lie = S(**{**LIE, "face": "asleep"}); wide = S(**{**LIE, "face": "startle", "curve": -.1, "mouth": ["grit", .55], "small": .7})
    if t < 1: go(t, (0, .05, lie), (.07, .07, wide), lip=None if t < .1 else ("grit", .55), add={"side": .05*math.sin(t*60)} if .3 < t else None); pil.matrix_basis = PILLOW; V = drape(1.7)
    else:
        f = min(th, .82); a = math.sin(f*2*math.pi*4.5); L = [{"to": [-.95, round(-1.0-1.1*a, 2), 1.0]}, {"to": [.95, round(-1.0+1.1*a, 2), 1.0]}]
        hands = {w: {"to": [q*1.05, -2.5, 6.9], "shape": "grab", "dir": [-q*.6, .2, .8], "back": [0, -1, 0]} for w, q in (("right", -1), ("left", 1))}
        face = np.array(HAIR[0].parent.matrix_world @ Vector((0, -2.6, 7.2))) if "face" not in state else state["face"]; state["face"] = face
        hands = {w: {"to": {"world": [round(float(face[0]+q*1.75), 2), round(float(face[1]-1.0), 2), round(float(face[2]+1.5), 2)]}, "shape": "grab", "wdir": [-q*.75, .25, .3], "wback": [0, -.6, .8]} for w, q in (("right", -1), ("left", 1))}
        K = S(**{**LIE, "face": "panic", "legs": L, **hands}); mix(wide, K, min(1, th/.12), None, 0., {"side": .1*math.sin(f*40)}); bpy.context.view_layer.update()
        u = ease(th, 0, .14); p = A(0, 5.0, 3.8)*(1-u)+face*u+A(0, 0, 1.8*math.sin(u*math.pi)); pil.matrix_basis = Matrix.Translation(tuple(p)) @ Matrix.Rotation(.5+.35*u+.06*math.sin(f*40), 4, "X") @ Matrix.Scale(1-.1*u, 4)
        V = drape(-.3, .85)+A(0, 0, .35*abs(a))*np.exp(-((bl.V-.85)/.3)**2)[..., None]
    bl.set(V); fan.set((38+t)*4.2); look(**FACE)

def view(t, kind):
    """through the window of the office"""
    if kind == "sleep": go(0, (0, .1, sleep())); V = state.setdefault("dv", drape(1.7))+A(0, 0, .16*math.sin(t*2*math.pi/2.0))
    elif kind == "drowsy": go(0, (0, .1, sleep(face="sleepy"))); V = state.setdefault("dv", drape(1.7))+A(0, 0, .16*math.sin(t*2*math.pi/2.0))
    else: hair(.75); go(0, (0, .1, sit(face="bored", nod=4+0*t, lean=6)), add=None, blink=1. if .8 < t < 1. else 0); V = state.setdefault("dv", drape(-.35, .62))
    bl.set(V); fan.set(t*math.pi/3*1.0); pil.matrix_basis = PILLOW; look((2.6, -34, 20), (-.05, 2.4, 6.5 if kind == "awake" else 5.6), 14.5 if kind == "awake" else 12.5)

SC = {"s1": (scene1, 5., 15), "s5": (scene5, 4., 15), "s7": (scene7, 2., 15), "view-sleep": (lambda t: view(t, "sleep"), 2., 8), "view-drowsy": (lambda t: view(t, "drowsy"), 2., 8), "view-awake": (lambda t: view(t, "awake"), 2., 8)}
f, dur, fps = SC[WHAT]; out = HERE/"bed"/WHAT; out.mkdir(parents=True, exist_ok=True)
if MODE and MODE != "preview": ts = [float(x) for x in MODE.split(",")]
elif MODE: ts = list(np.arange(0, dur, .2))
else: ts = [k/fps for k in range(int(dur*fps))]
if WHAT == "s1" and MODE:
    f(3.97)
for k, t in enumerate(ts): f(t+1e-4); shot((HERE/f"pv-{WHAT}-{k:02}.png") if MODE else out/f"{k:03}.png")
