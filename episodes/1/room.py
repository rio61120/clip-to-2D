"""Mận's bedroom at night: bed seen from its foot, fan above, moon in the window. Everything he does there."""
from pathlib import Path
import sys, math, json
sys.path.insert(0, str(Path.cwd()/'scripts/toon3d'))
from film import *
from check import world
HERE = Path(__file__).resolve().parent
WALL, WALL2 = "#3f6fa3", "#355f92"
WD, WK = "#6a4a4a", "#573b3e"
BY, BL, BW, MT = 1.2, 12.6, 6.8, 3.2      # bed: middle, length, width, top of the mattress
FAN = (0, -1.0, 16.6)

def night_room():
    box("wall back", (-30, 9, -1), (30, 9.4, 40), mat(WALL), 0)
    box("ceiling", (-30, -30, 34), (30, 9, 34.5), mat("#2c4a80"), 0)
    lines("corner", [((-30, 8.95, 33.9), (30, 8.95, 33.9))], .16)
    box("floor", (-30, -40, -.4), (30, 9, 0), mat("#35588c"), 0)
    for x in np.arange(-29, 30, 4.2): lines("tile", [((x, -40, .02), (x, 9, .02))], .05, None, "#27436f")
    for y in np.arange(-38, 9, 4.2): lines("tile", [((-30, y, .02), (30, y, .02))], .05, None, "#27436f")
    box("skirting", (-30, 8.8, 0), (30, 9, .8), mat("#2d5082"), .07)
    # window with the moon
    wx, wz = 4.7, 12.6
    box("window frame", (wx-2.7, 8.5, wz-3.1), (wx+2.7, 9, wz+3.1), mat("#2f7d86"), .09)
    box("sky", (wx-2.25, 8.4, wz-2.65), (wx+2.25, 8.5, wz+2.65), mat("#1c3a86", 1), .07)
    ball("moon", (wx+.7, 8.3, wz+1.15), (.72, .05, .72), mat("#fdf0b8", 1), 30, 12, .05)
    for x, z, r in ((-1.5, 1.9, .06), (-.7, .4, .05), (1.8, -.2, .06), (-1.7, -.6, .05), (.1, 2.2, .05)): ball("star", (wx+x, 8.35, wz+z), (r, .03, r), mat("#fdf0b8", 1), 8, 6, 0)
    roof = [(-2.2, -2.6), (-2.2, -1.5), (-1.0, -.7), (.5, -1.5), (.5, -2.6)]; puff("roof", [(wx+a, wz+b) for a, b in roof], .02, mat("#243f73", 1), .01, .04, m=Matrix.Translation((0, 8.36, 0)))
    ball("lit window", (wx-.9, 8.3, wz-1.95), (.26, .03, .26), mat("#ffd36b", 1), 4, 6, .03)
    for x in (-.75, .75): box("bar", (wx+x-.09, 8.2, wz-2.65), (wx+x+.09, 8.35, wz+2.65), mat("#2f7d86"), .05)
    box("sill", (wx-3.1, 7.9, wz-3.5), (wx+3.1, 9, wz-3.05), mat("#2f7d86"), .08)
    for q in (-1, 1): box("shutter", (wx+q*2.7, 8.3, wz-3), (wx+q*4.3, 8.6, wz+3), mat("#27707a"), .09); lines("slat", [((wx+q*2.95, 8.25, z), (wx+q*4.05, 8.25, z)) for z in np.arange(wz-2.6, wz+2.7, .52)], .07, None, "#174a55")
    # picture, hat on the wall
    box("picture", (-6.3, 8.7, 12.4), (-2.3, 9, 15.4), mat(WD), .09); box("sky", (-5.95, 8.6, 12.75), (-2.65, 8.7, 15.05), mat("#7fb3c9", 1), .05); box("field", (-5.95, 8.5, 12.75), (-2.65, 8.6, 13.6), mat("#5f9a5b", 1), .03); box("house", (-5.3, 8.4, 13.4), (-4.2, 8.5, 14.0), mat("#e2d6b8", 1), .04); puff("roof", [(-5.5, 13.95), (-4.75, 14.5), (-4.0, 13.95)], .02, mat("#b85a45", 1), .01, .04, m=Matrix.Translation((0, 8.38, 0)))
    import things; h = things.add('leafhat', -7.9, 8.9, 10.4)
    # bedside table with an alarm clock
    tx, ty = -6.2, 5.2
    box("table", (tx-1.6, ty-1.4, 0), (tx+1.6, ty+1.4, 4.4), mat(WD), .09); box("table top", (tx-1.8, ty-1.6, 4.4), (tx+1.8, ty+1.5, 4.75), mat(WK), .08)
    box("drawer", (tx-1.3, ty-1.5, 3.0), (tx+1.3, ty-1.4, 4.1), mat("#775555"), .06); ball("knob", (tx, ty-1.6, 3.55), .15, mat("#caa66a"), 12, 8, .04); box("cupboard", (tx-1.3, ty-1.5, .5), (tx+1.3, ty-1.4, 2.7), mat("#775555"), .06); ball("knob", (tx+.9, ty-1.6, 1.7), .15, mat("#caa66a"), 12, 8, .04)
    cx, cy, cz = tx+.1, ty-.5, 5.95
    ball("clock", (cx, cy, cz), (1, .35, 1), mat("#a83f4d"), 30, 14, .08); ball("clock face", (cx, cy-.3, cz), (.76, .12, .76), mat("#f7efd2", 1), 30, 12, .05); lines("hands", [((cx, cy-.5, cz), (cx+.02, cy-.5, cz+.5)), ((cx, cy-.5, cz), (cx-.34, cy-.5, cz+.24))], .1)
    for q in (-1, 1): ball("bell", (cx+q*.6, cy, cz+1.0), (.38, .3, .28), mat("#a83f4d"), 18, 10, .06); tube("clock leg", [(cx+q*.5, cy, cz-.75), (cx+q*.75, cy, cz-1.15)], .1, mat(WK), 10, line=.04)

def bed_():
    m, dk = mat(WD), mat(WK); y0, y1 = BY-BL/2, BY+BL/2; w = BW/2
    box("frame", (-w, y0, 1.3), (w, y1, 2.3), m, .09)
    for x in (-w, w):
        box("post", (x-.32, y1-.3, 0), (x+.32, y1+.3, 7.4), dk, .08); box("post", (x-.32, y0-.3, 0), (x+.32, y0+.3, 3.5), dk, .08)
    box("head board", (-w, y1-.12, 2.4), (w, y1+.12, 6.9), m, .08); lines("grain", [((x, y1-.16, 2.6), (x, y1-.16, 6.7)) for x in np.arange(-w+1.1, w-.5, 1.15)], .05, None, WK)
    box("foot board", (-w, y0-.12, 1.3), (w, y0+.12, 3.0), m, .08)
    box("mattress", (-w+.12, y0+.2, 2.1), (w-.12, y1-.2, MT), mat("#c9d6ea"), .08)

def pillow_():
    o = empty("pillow"); n = 48; a = np.linspace(0, 2*np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); f = lambda v: np.sign(v)*np.abs(v)**.62
    R = [np.stack([2.35*k*f(c), 1.35*k*f(s), np.full(n, z)], 1) for k, z in ((.55, -.46), (.86, -.36), (1, 0), (.9, .3), (.62, .52), (.3, .6))]
    obj("pillow", loft(np.array(R)), grid_faces(6, n), mat("#e9eef8"), None, .085, parent=o); lines("crease", [((-1.7, -.5, .5), (-1.1, -.3, .6)), ((1.7, -.55, .48), (1.2, -.3, .6))], .05, o); return o

NU, NV = 41, 45
STRIPES = 9
class Blanket:
    """a striped sheet: lies on whatever is under it, or flies"""
    W, L = 9.2, 9.6
    def __init__(s):
        a, b = mat("#6f9fd4", .9), mat("#2f62a6", .9); F = [(i*NU+j, i*NU+j+1, (i+1)*NU+j+1, (i+1)*NU+j) for i in range(NV-1) for j in range(NU-1)]
        s.o = obj("blanket", np.random.rand(NU*NV, 3), F, a, None, 0, True, None, False); s.o.data.materials[1] = b
        s.o.data.polygons.foreach_set("material_index", [int((i*STRIPES)//(NV-1)) % 2 for i in range(NV-1) for j in range(NU-1)])
        s.edge = None; s.u = np.linspace(-1, 1, NU); s.v = np.linspace(0, 1, NV)       # v 0: the edge at his chest, 1: at his feet
        U, V = np.meshgrid(s.u, s.v); s.U, s.V = U, V
    def drape(s, objs, top, slack=0., bunch=1., high=99.):
        """on the bed over the body; top: y of its upper edge; bunch: how much of its length is spread out"""
        x = s.U*s.W/2; y = top - s.V*s.L*bunch; w = BW/2+.12
        P = np.concatenate([world(o) for o in objs]); P = P[(P[:, 2] > MT-.2) & (P[:, 2] < MT+high)]
        H = np.full(x.shape, MT)
        for i in range(NV):
            for j in range(NU):
                d = (P[:, 0]-x[i, j])**2+(P[:, 1]-y[i, j])**2; k = d < .42
                if k.any(): H[i, j] = max(MT, P[k, 2].max())
        for _ in range(5):
            q = np.pad(H, 1, mode="edge"); H = np.maximum(H, (q[:-2, 1:-1]+q[2:, 1:-1]+q[1:-1, :-2]+q[1:-1, 2:])/4)
        q = np.pad(H, 1, mode="edge"); H = np.maximum(H-.05, (q[:-2, 1:-1]+q[2:, 1:-1]+q[1:-1, :-2]+q[1:-1, 2:]+2*H)/6)
        z = H+.22+.07*np.sin(s.V*17+s.U*3)*(1.6-bunch); out = np.abs(x) > w
        z = np.where(out, np.minimum(z, MT+.2-(np.abs(x)-w)*1.0), z); xx = np.where(out, np.sign(x)*(w+.12+.12*np.sin(s.V*20)), x)
        end = BY-BL/2-.35; over = np.maximum(0, end-y); y = np.maximum(y, end); z = z-np.where(over > 0, over, 0)
        return np.stack([xx, y, z+slack], -1)
    def fly(s, c, R, wave, amp=.8, size=1.):
        """a sheet in the air; c middle, R rotation"""
        x, y = s.U*s.W/2*.85*size, (s.V-.5)*s.L*.85*size; z = amp*np.sin(s.V*5+wave)+amp*.6*np.sin(s.U*2.6+wave*1.3)-.12*x*x*.35
        return np.stack([x, y, z], -1) @ np.asarray(R).T + np.asarray(c)
    def hang(s, a, t):
        """over a blade of the fan that stands at the angle a"""
        r = 3.4+s.U*2.0; q = (s.V-.5)*2; d = np.abs(q)*4.0; sway = .35*np.sin(t*9+s.U*2+q*2)
        off = np.sign(q)*(.42+.12*d)+sway*d*.12-.32*d*.5; r = r+.13*d; z = FAN[2]-.05+.18*(1-np.minimum(1, np.abs(q)*8))-d*.93
        c, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        return np.stack([FAN[0]+r*c[0]+off*n[0], FAN[1]+r*c[1]+off*n[1], z], -1)
    def set(s, V):
        move(s.o, V.reshape(-1, 3)); [bpy.data.objects.remove(e) for e in s.edge or []]
        E = np.vstack([V[0], V[1:, -1], V[-1][::-1][1:], V[1:-1, 0][::-1]]); s.edge = [stroke("blanket edge", np.vstack([E, E[:1]]), .075)]
        s.edge += [stroke("blanket fold", V[8:30, j]+A(0, 0, .03), .035, None, "#1f4478") for j in (13, 27)]

class Fan:
    def __init__(s):
        s.o = empty("fan"); s.o.location = FAN; m = mat("#7fc4b8")
        for k in range(3):
            g = empty("blade", s.o); g.rotation_euler = (0, 0, k*2*math.pi/3)
            P = [(1.0, -.35), (2.0, -.62), (5.6, -.72), (6.2, -.3), (6.2, .3), (5.6, .72), (2.0, .62), (1.0, .35)]
            o = puff("blade", wavy(P, 3), .1, m, .03, .08, g); o.rotation_euler = (math.radians(-90+9), 0, 0)
        lathe("hub", [(.4, -.62), (1.15, -.5), (1.35, 0), (1.1, .5), (.5, .8)], m, line=.08, parent=s.o)
        tube("rod", [(FAN[0], FAN[1], FAN[2]+.7), (FAN[0], FAN[1], 30)], .2, m, 14); lathe("cup", [(1.0, 0), (.75, -.7), (.3, -.9)], m, (FAN[0], FAN[1], 30))
    def set(s, a): s.o.rotation_euler = (0, 0, a)

def build(size, samples=8):
    reset(); sc = stage(size=size, samples=samples); light("#aab8ea"); night_room(); bed_()
    b = cast.person("man", {"shoes": {"kind": "barefoot"}}); return sc, b, pillow_(), Blanket(), Fan()
def body(b): return [o for o in b.objects() if o.type == "MESH" and not o.hide_render and o.name.split(".")[0].split(" ")[0] not in LINES]
from check import LINES
CAM = dict(eye=(3.2, -40, 22), at=(-.15, 0, 9.0), fov=27.5)
NEAR = dict(eye=(3.2, -40, 22), at=(-.1, 0, 6.2), fov=20.5)
FACE = dict(eye=(3.2, -40, 22), at=(-.05, 2, 5.9), fov=16.5)
