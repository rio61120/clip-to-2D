"""Cơm Nguội, the family's white cat: one yellow eye, one blue, a green collar. It looks to -y like everybody, stands on z = 0."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from people import *
FUR, FURSHADE, PINK = "#ffffff", "#dfe3ee", "#f3a9a6"
P = lambda *q: np.array(q, float)
# spine from the rump to the neck, its half widths, legs (hip, knee, paw: hind left of the picture, hind right, fore, fore), tail, how thick, middle of the head
POSES = {
 "sit": dict(spine=P((0, 1.05, .75), (0, .85, 1.0), (0, .5, 1.6), (0, .1, 2.25), (0, -.15, 2.75)), r=P(1.1, 1.18, 1.0, .74, .5), legs=P(((-.7, .7, .8), (-1.05, .1, .75), (-.85, -.62, .16)), ((.7, .7, .8), (1.05, .1, .75), (.85, -.62, .16)), ((-.36, -.35, 1.75), (-.38, -.75, .95), (-.33, -.95, .15)), ((.36, -.35, 1.75), (.38, -.75, .95), (.33, -.95, .15))), tail=P((0, 1.9, .35), (.9, 2.1, .28), (1.75, 1.5, .3), (2.0, .6, .5), (1.95, .1, 1.1), (1.6, 0, 1.4)), fat=.24, head=P(0, -.42, 3.55)),
 "lie": dict(spine=P((0, 1.7, .75), (0, 1.1, .95), (0, .3, 1.0), (0, -.5, 1.0), (0, -1.0, 1.25)), r=P(.8, 1.1, 1.12, .95, .6), legs=P(((-.7, 1.1, .6), (-1.05, .5, .5), (-.95, .0, .16)), ((.7, 1.1, .6), (1.05, .5, .5), (.95, .0, .16)), ((-.45, -.6, .6), (-.5, -1.0, .3), (-.42, -1.5, .16)), ((.45, -.6, .6), (.5, -1.0, .3), (.42, -1.5, .16))), tail=P((0, 2.4, .4), (.8, 2.6, .25), (1.6, 2.0, .24), (1.75, 1.1, .24), (1.6, .3, .24), (1.3, -.2, .26)), fat=.22, head=P(0, -1.35, 1.85)),
 "walk": dict(spine=P((0, 1.6, 2.0), (0, .9, 2.1), (0, 0, 2.02), (0, -.9, 2.1), (0, -1.45, 2.45)), r=P(.72, .85, .82, .8, .52), legs=P(((-.5, 1.3, 1.7), (-.55, 1.45, .9), (-.5, 1.3, .15)), ((.5, 1.3, 1.7), (.55, 1.45, .9), (.5, 1.3, .15)), ((-.45, -.8, 1.7), (-.48, -.75, .9), (-.45, -.95, .15)), ((.45, -.8, 1.7), (.48, -.75, .9), (.45, -.95, .15))), tail=P((0, 2.2, 2.2), (0, 2.9, 2.5), (0, 3.2, 3.3), (0, 3.0, 4.1), (0, 2.5, 4.4), (0, 2.1, 4.2)), fat=.24, head=P(0, -1.95, 3.05)),
 "scared": dict(spine=P((0, 1.2, 1.9), (0, .8, 2.7), (0, 0, 3.1), (0, -.8, 2.6), (0, -1.2, 2.3)), r=P(.66, .74, .74, .7, .5), legs=P(((-.55, 1.1, 1.7), (-.62, 1.3, .9), (-.65, 1.35, .15)), ((.55, 1.1, 1.7), (.62, 1.3, .9), (.65, 1.35, .15)), ((-.45, -.9, 1.7), (-.55, -1.05, .9), (-.6, -1.2, .15)), ((.45, -.9, 1.7), (.55, -1.05, .9), (.6, -1.2, .15))), tail=P((0, 1.7, 2.2), (0, 2.1, 3.0), (0, 1.9, 3.9), (.1, 1.5, 4.7), (0, 1.6, 5.4), (0, 1.9, 5.9)), fat=.42, head=P(0, -1.6, 2.75))}
class Cat:
    def __init__(s, k=.92):
        s.k = k; s.late = P(0, 0, 0); s.id = "comnguoi"; s.root = o = empty("comnguoi"); w = mat(FUR, .88); L = lambda name, n, m: tube(name, P(*[(0, 0, i*.1) for i in range(n)]), .3, w, m, line=.075, parent=o); s.body = L("body", 21, 30); s.legs = [L("leg", 11, 16) for _ in range(4)]; s.tail = L("tail", 21, 14); s.collar = tube("collar", P(*[(0, 0, i*.1) for i in range(29)]), .1, mat("#3f8f5a"), 10, line=.05, parent=o, cap=(0, 0)); s.toes = [line_("toe", 3, o) for _ in range(8)]; s.spikes = [tuft("spike", [(0, 0, 0), (0, 0, .3), (0, 0, .6)], .3, w, o, line=.06) for _ in range(5)]
        s.head = h = empty("cat head", o); s.skull = ball("skull", (0, 0, 0), (1.3, 1.1, 1.03), w, 40, 24, .08, h); s.ears = []
        for q in (-1, 1):
            e = empty("ear", h); e.location = (q*.68, .08, .62); V = P((-.42, 0, 0), (.42, 0, 0), (q*.42, .05, 1.02), (0, .36, .05)); prism("ear", V, [(0, 1, 2), (1, 3, 2), (3, 0, 2), (0, 3, 1)], w, .07, e); I = P((-.26, -.05, .12), (.26, -.05, .12), (q*.34, -.02, .76)); obj("ear in", I, [(0, 1, 2)], mat(PINK, 1), None, 0, False, e, False); s.ears.append(e)
        f = lambda x, z: -1.1*math.sqrt(max(0, 1-(x/1.3)**2-(z/1.03)**2)); s.eyes = []
        for q, c in ((-1, "#f6cf45"), (1, "#7cc7ee")): e = Eye("eye", (q*.5, f(.5, .1)+.1, .1), (.36, .16, .4), FURSHADE, h, .13, q*.42); e.iris = e.white.data.materials[0] = mat(c, 1, lit=False); s.eyes.append(e)
        ball("nose", (0, f(0, -.28)-.05, -.28), (.13, .09, .09), mat(PINK, 1), 12, 8, .035, h); s.f = f; s.lip = line_("lip", 17, h); s.gape = ball("gape", (0, f(0, -.56)+.02, -.56), (.17, .08, .24), mat("#a63b3b", 1), 16, 10, .045, h)
        for x in (-.2, 0, .2): stroke("mark", [(x, f(x, z)-.02, z) for z in np.linspace(.72, .98, 5)], .04, h)
        for q in (-1, 1): [lines("whisker", [((q*.95, f(.95, -.35)-.02, -.3+a), (q*1.75, f(.95, -.35)-.1, -.22+a*2.4))], .045, h) for a in (0, -.14)]
        s.pose()
    def pose(s, at=(0, 0, 0), turn=0., pose="sit", to=None, u=0., look=(0, 0), lid=.35, mouth="flat", nod=0., turn_head=0., tilt=0., phase=None, squash=1., wag=0.):
        """to, u: on the way from one pose to the next; phase: of its walk, 1 = one full step of all legs; degrees"""
        a = POSES[pose]; b = POSES[to or pose]; m = {k: a[k]*(1-u)+b[k]*u for k in a}; scare = min(1., max(0., (pose == "scared")*(1-u)+((to or pose) == "scared")*u)); place(s.root, at, rot("Z", math.radians(turn)), s.k); s.at_ = P(*at); s.R = rot("Z", math.radians(turn))
        sp = m["spine"].copy(); bob = 0 if phase is None else .05*math.sin(phase*4*math.pi); sp[:, 2] = sp[:, 2]*squash+bob; Q = smooth(sp, 21); r = np.interp(np.linspace(0, 1, 21), np.linspace(0, 1, 5), m["r"]); move(s.body, sweep(Q, r, 30, (0, 0, 1) if abs(sp[-1, 1]-sp[0, 1]) > 1.5 else (0, -1, 0)))
        for i, (hip, knee, paw) in enumerate(m["legs"]):
            hip, knee, paw = hip.copy(), knee.copy(), paw.copy(); hip[2] = hip[2]*squash+bob; knee[2] *= squash
            if phase is not None: t = 2*math.pi*(phase+(0, .5, .5, 0)[i]); d = .62*math.sin(t); paw += P(0, d, max(0, math.cos(t))*.35); knee += P(0, d*.45+(.12 if i < 2 else -.12), max(0, math.cos(t))*.18)
            S = smooth([hip, knee, paw], 9); toe = paw+P(0, -.24, -.0); S = np.vstack([S, toe-P(0, .08, 0), toe]); w = np.array([.46, .45, .4, .34, .29, .26, .24, .23, .23, .22, .18]) if i > 1 else np.array([.62, .62, .56, .45, .34, .27, .24, .23, .23, .22, .18]); S[-3:, 2] = np.maximum(S[-3:, 2], .2); move(s.legs[i], sweep(S, w, 16, (0, -1, .3)))
            for j, x in enumerate((-.08, .08)): move(s.toes[2*i+j], sweep([toe+P(x, -.17, .1), toe+P(x, -.21, .02), toe+P(x, -.2, -.06)], [.022]*3, 6, (.3, -.5, .81)))
        T = m["tail"].copy(); T[:, 2] *= .5+.5*squash; T[2:, 0] += np.array([.2, .45, .7, .8])*wag; T[1:] += np.array([.1, .3, .55, .8, 1])[:, None]*s.late; T[:, 2] = np.maximum(T[:, 2], .24); w = m["fat"]*np.interp(np.linspace(0, 1, 21), [0, .7, 1], [1.05, 1, .85]); move(s.tail, sweep(smooth(T, 21), w, 14, (.3, .2, .9)))
        c, n = Q[-2], unit(Q[-1]-Q[-4]); e1 = unit(np.cross(n, P(0, 1, 0))) if abs(n[1]) < .9 else P(1, 0, 0); e2 = np.cross(n, e1); g = np.linspace(0, 2*np.pi, 29); q = r[-2]+.06; move(s.collar, sweep([c+n*.12+q*(math.cos(t)*e1+math.sin(t)*e2) for t in g], [.1]*29, 10, n))
        for i, o in enumerate(s.spikes): j = 5+i*3; o.hide_render = scare < .3; d = unit(np.cross(Q[j+1]-Q[j-1], P(1, 0, 0))); d = d if d[2] > 0 else -d; place(o, Q[j]+d*r[j]*.86, np.stack([P(1, 0, 0), np.cross(d, P(1, 0, 0)), d], 1), .9*scare+.1)
        hp = m["head"].copy(); hp[2] = hp[2]*(.35+.65*squash)+bob; place(s.head, hp, rot("Z", math.radians(turn_head)) @ rot("X", math.radians(nod)) @ rot("Y", math.radians(tilt)), 1)
        for q, e in zip((-1, 1), s.ears): e.rotation_euler = (math.radians(-38*scare)-.35*float(np.clip(s.late[1], -1.2, 1.2)), math.radians(q*(6+42*scare))+.3*float(np.clip(s.late[0], -1, 1)), 0)
        for q, e in zip((1, -1), s.eyes): v = max(0., lid*(1-scare)); e.pose(look, v if v < .97 else 1, 0, .22*(v > .42 and v < .9), 1); e.pupil.scale = (1-.45*scare, 1, 1.75); e.ring.hide_render = v > .9; e.white.data.materials[0] = mat(FUR, .955) if v > .9 else e.iris; [o.data.materials.__setitem__(0, mat(FUR if v > .9 else FURSHADE, .955)) for o in (e.up, e.lo)]
        k = "open" if scare > .5 else mouth; s.gape.hide_render = k != "open"; s.lip.hide_render = k == "open"; x = np.linspace(-.24, .24, 17); z = {"flat": -.42-.07*np.abs(np.sin(x/.24*np.pi)), "smile": -.38-.12*np.abs(np.sin(x/.24*np.pi))+.05*(np.abs(x)/.24)**2, "down": -.5+.08*np.cos(x/.24*np.pi*.5)}.get(k, x*0-.42); move(s.lip, sweep([(a, s.f(a, b)-.03, b) for a, b in zip(x, z)], [.035]*17, 6, (.3, -.5, .81)))
    def world(s, p): return s.at_+s.R @ np.asarray(p, float)*s.k
    def objects(s): return [c for c in s.root.children_recursive if c.type == "MESH"]
if __name__ == "__main__":
    from sheet import plain
    out = sys.argv[sys.argv.index("--")+1]; reset(); s = stage(size=(420, 420), samples=8); plain(s, "#bfe6c8"); c = Cat(); n = 0
    for p in (dict(), dict(lid=.5, look=(-1, 0), turn_head=-20), dict(pose="lie", lid=1), dict(pose="walk", phase=.15), dict(pose="scared"), dict(pose="sit", mouth="smile", lid=0, look=(.6, .4)), dict(pose="lie", to="sit", u=.5, lid=.2), dict(pose="walk", phase=.6, mouth="down")):
        for t in (20, -70, 160): c.pose(turn=t, **p); look((0, -40, 9), (0, 0, 2.5), 10.5); shot(f"{out}/{n:02d}.png"); n += 1
