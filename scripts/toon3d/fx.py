"""What a drawn film adds to the movement: dust under running feet, lines behind them, a mark beside a startled head, stars, sleep. Each has
a short life in frames and is gone. Pictures of them are made once and used again wherever they are needed."""
from people import *
AUTO = {"startle": "shock", "panic": "drops", "furious": "steam", "asleep": "sleep"}      # what a new face brings along
LIFE = {"shock": 24, "question": 34, "stars": 46, "drops": 26, "steam": 26, "sleep": None}      # frames; None: as long as the pose
DUST = 12

def _bang(o): m = mat("#f0483a", 1, lit=True); tube("fx bang", [(0, 0, .55), (0, 0, 1.2), (0, 0, 2.2)], [.15, .25, .36], m, 18, line=.1, parent=o); ball("fx bang", (0, 0, 0), .25, m, 18, 10, .1, o)
def _query(o):
    m = mat("#3f8fe0", 1, lit=True); a = np.linspace(math.pi*1.05, -math.pi*.42, 16); P = [(.52*math.cos(t), 0, 1.95+.52*math.sin(t)) for t in a]+[(.03, 0, 1.12), (0, 0, .72)]
    tube("fx query", P, .19, m, 14, line=.1, parent=o); ball("fx query", (0, 0, 0), .24, m, 18, 10, .1, o)
def _star(o): a = np.arange(10)*math.pi/5+math.pi/2; r = np.where(np.arange(10) % 2, .24, .55); puff("fx star", [(x*math.cos(t), x*math.sin(t)) for x, t in zip(r, a)], .12, mat("#ffd23e", 1, lit=True), .05, .08, o)
def _zed(o):
    m = mat("#eef4ff", 1, lit=True); P = [(-.4, .5), (.4, .5), (-.4, -.5), (.4, -.5)]
    for i, (a, b) in enumerate(zip(P, P[1:])): tube("fx zed", [(a[0], -.02*i, a[1]), (b[0], -.02*i, b[1])], .1, m, 10, line=.07, parent=o)
def _puff(o, colour="#fbf4e6"): m = mat(colour, .9); [ball("fx puff", c, r, m, 16, 10, .07, o) for c, r in (((-.42, 0, 0), .4), ((.05, -.12, .2), .52), ((.5, 0, -.02), .36))]
def _drop(o): tube("fx drop", [(0, 0, .42), (0, 0, .25), (0, 0, 0), (0, 0, -.12)], [.01, .08, .17, .13], mat("#9bd3f0", 1, lit=True), 14, line=.05, parent=o)
def _dash(o): tube("fx dash", [(x, 0, 0) for x in np.linspace(-.5, .5, 7)], np.array([.004, .03, .045, .05, .045, .03, .004]), mat(INK, 1), 6, (0, 0, 1), line=0, parent=o)
MAKE = {"bang": _bang, "query": _query, "star": _star, "zed": _zed, "puff": _puff, "splash": lambda o: _puff(o, "#cfe2ec"), "drop": _drop, "dash": _dash}

def pop(t, life):
    """how big something is that jumps out, stays and goes"""
    return float(np.interp(t, [-1, 2, 4, life-4, life], [0, 1.3, 1, 1, 0]))

class Fx:
    def __init__(s): s.pool, s.want = {}, []
    def objects(s): return [c for Q in s.pool.values() for o in Q for c in o.children_recursive if not c.hide_render]
    def clear(s):
        for Q in s.pool.values():
            for o in Q: place(o, (0, 0, -900), np.eye(3), 1); [setattr(c, "hide_render", True) for c in o.children_recursive]
    def put(s, kind, p, size=1., roll=0., R=None, wide=None):
        """a picture that looks at the camera, or lies as R says"""
        if size > .02: s.want.append((kind, np.asarray(p, float), size, roll, R, wide))
    def show(s):
        """what was put on this frame, now that the camera stands"""
        M = np.array(bpy.context.scene.camera.matrix_world)[:3, :3]; C = np.stack([M[:, 0], -M[:, 2], M[:, 1]], 1); n = {}
        for kind, p, size, roll, R, wide in s.want:
            Q = s.pool.setdefault(kind, []); i = n.get(kind, 0); n[kind] = i+1
            if i == len(Q): o = empty("fx"); MAKE[kind](o); Q.append(o)
            place(Q[i], p, (C if R is None else R) @ rot("Y", -roll), size if wide is None else size*np.asarray(wide, float))
        for kind, Q in s.pool.items():
            for i, o in enumerate(Q):
                for c in o.children_recursive: c.hide_render = i >= n.get(kind, 0)
        s.want = []; bpy.context.view_layer.update()
    # ---------- what each looks like, t frames after it began ----------
    def by_head(s, name, t, c, r, up, right, side, ears, room):
        """round a head: its middle c, how big it is (r), up and right in the picture, side: +1 the right one is free; ears: from ear to ear; room: from the head's middle to the edge of the picture above it"""
        life = LIFE[name] or 10**6; away = np.cross(up, right)
        if not 0 <= t < life: return
        k = r*.62; q = right*side
        if name in ("shock", "question"):
            k = min(k, room*.42); s.put("bang" if name == "shock" else "query", c+q*r*1.4+up*min(r*.55, room-3*k), k*pop(t, life), .22*side)
            if name == "shock" and t < 12:
                for a in (.5, .95, 1.4): d = -q*math.sin(a)+up*math.cos(a); s.put("dash", c+d*r*(1.45+.05*t), 1., 0, np.stack([d, away, np.cross(d, away)], 1), (r*.55*(1-t/12), 2., 2.))
        elif name == "stars":
            t = t//2*2
            for i in range(4): a = t*.2+i*math.pi/2; s.put("star", c+right*r*1.15*math.cos(a)+away*r*.8*math.sin(a)+up*r*(1.05+.1*math.sin(a)), k*.62*pop(t, life), a*.6)
        elif name == "drops":
            for i in range(6):
                u = (t-i % 3*4) % 13
                if t >= i % 3*4 and t-u+13 <= life+4: e = u/13; w = (-1, 1)[i % 2]; s.put("drop", c+right*w*r*(1.05+.75*e)+up*r*(.75+.25*(i % 3)*.6+1.1*e-1.5*e*e), k*.8*min(1, 3*(1-e)), w*(.9-1.4*e)*-1)
        elif name == "steam":
            for i in range(4):
                u = (t-i//2*9)/16; w = (-1, 1)[i % 2]
                if 0 <= u < 1: s.put("puff", c+ears*w*r*(1.15+.8*u)+up*r*(.1+.7*u), k*.62*math.sin(math.pi*min(1, u*1.1+.05)))
        elif name == "sleep":
            t = t//4*4
            for i in range(3):
                u = ((t+i*20) % 60)/60
                if t+i*20 >= 40: s.put("zed", c+q*r*(.75+.9*u)+up*r*(.7+1.5*u), k*(.45+.6*u)*min(1, 5*u, 6*(1-u)), .2*math.sin(u*6))
    def dust(s, t, p, back, size=1., wet=False):
        """a puff on the ground t frames old, drifting back"""
        if 0 <= t < DUST: u = t/DUST; s.put("splash" if wet else "puff", p+back*1.4*u+A(0, 0, .25+.9*u)*size, size*float(np.interp(u, [0, .3, .55, 1], [.35, 1, .9, 0])))
    def rush(s, f, p, way, tall, wide, speed):
        """lines behind somebody fast"""
        g = np.random.default_rng(f//2); d = -way
        for z in (.2, .42, .62, .82): l = (1.6+1.6*g.uniform())*min(1.3, speed/.6); s.put("dash", p+d*(wide+l*.5+.5*g.uniform())+A(0, 0, tall*(z+.05*g.uniform(-1, 1))), 1., 0, np.stack([d, np.cross(A(0, 0, 1), d), A(0, 0, 1)], 1), (l, 1.5, 1.5))
