"""A person of the cartoon: a body whose every part is worked out anew from the joints in each picture, so that a limb bends round
and never comes off. Measures are those of the owner's model sheets (cast.py), in the person's own space: feet at 0, z up, they
look to -y, their left hand is at +x (index 1), their right at -x (index 0)."""
from kit import *

DARK = "#0b0a0d"
rot = lambda axis, a: np.array(Matrix.Rotation(a, 3, axis))
line_ = lambda name, n, parent, colour=None: stroke(name, np.zeros((n, 3)) + A(.1, 0, 0)*np.arange(n)[:, None], .05, parent, colour)
limb = lambda name, n, sides, material, parent, tile=None, cap=(1, 0), line=.085, long=2.4, r=.4: tube(name, np.zeros((n, 3)) + A(0, 0, long/(n-1))*np.arange(n)[:, None], r, material, sides, tile=tile, cap=cap, line=line, parent=parent)

class Hand:
    """palm and five fingers; -z towards the finger tips, -y the back of the hand, the thumb to +x (side 1, their right one; mirrored for the left)"""
    F = [(-.27, .60), (-.09, .70), (.09, .68), (.27, .56)]
    def __init__(s, name, colour, side, k=1, parent=None, fine=1):
        s.k, s.side, s.n = k, side, fine; s.o = empty(name, parent); m = mat(colour)
        s.palm = ball(name+" palm", (0, 0, -.36*k), A(.40, .20, .42)*k, m, 18*fine, 10*fine, parent=s.o)
        s.f = [tube(name+f" finger {i}", np.zeros((8*fine+1, 3))+A(0, 0, 1)*np.arange(8*fine+1)[:, None], .13*k, m, 10*fine, parent=s.o, line=.07 if fine == 1 else .05) for i in range(5)]
        s.g = [line_(name+" line", 8, s.o) for _ in range(6)]
        s.grip = empty(name+" grip", s.o); s.grip.location = (0, .3*k, -.62*k)     # what they hold hangs here
    def pose(s, p, R, curl=.2, spread=.3, thumb=None):
        """curl: 0 flat, 1 a fist; one number, or one for each finger from the little one on"""
        place(s.o, p, R); k, q = s.k, s.side; C = np.broadcast_to(np.asarray(curl, float), 4); row = []
        for i, (x, l) in enumerate(s.F):
            a = (x/.27)*spread*.55; d = A(math.sin(a), 0, -math.cos(a)); P = [A(x*1.05, 0, -.52)]; th = 0
            for j in range(3): th += C[i]*(1.35, 1.6, .9)[j]; P.append(P[-1] + l*(.46, .32, .24)[j]*(d*math.cos(th) + A(0, 1, 0)*math.sin(th)))
            P = smooth(np.array(P)*k*A(q, 1, 1), 8*s.n+1); mid = P[::s.n]; s.pts = (s.pts if i else [A(0, 0, -.3)*k, A(.3*q, 0, -.4)*k, A(-.3*q, 0, -.4)*k]) + [mid[2], mid[4], mid[6], mid[8]]; move(s.f[i], sweep(P, [.135*k]*len(P), 10*s.n, (.9, .3, .2))); T = np.gradient(mid, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; row.append((mid, np.cross(T, A(q, 0, 0))*q))
        for i in range(3):
            (a, u), (b, v) = row[i], row[i+1]; c_, n_ = (a+b)/2, (u+v)/2
            for d in (0, 1): move(s.g[i*2+d], sweep((c_ + n_*(.105 if d else -.105)*k)[1:], [.026 if d or np.mean(C) < .5 else .001]*7+[.001], 6, (.9, .3, .2)))
        c = float(np.mean(C)) if thumb is None else thumb; b = .95*(1-c) + .25*c
        P = np.array([A(.24, .02, -.2), A(.24+.36*math.sin(b), .06+.12*c, -.2-.3*math.cos(b)), A(.24+.36*math.sin(b)-.16*c+.22*math.sin(b)*(1-c), .1+.3*c, -.2-.3*math.cos(b)-.22)])*k*A(q, 1, 1)
        P = smooth(P, 8*s.n+1); s.pts += [P[3*s.n], P[6*s.n], P[-1]]; move(s.f[4], sweep(P, [.15*k]*len(P), 10*s.n, (.2, -.9, .3)))

class Foot:
    """the ankle at 0, toes to -y, the ground at -.62; wear: sandals, sneakers, shoes, barefoot"""
    def __init__(s, name, skin, wear, L=2.0, parent=None, fat=1., fine=1):
        s.o = empty(name, parent); N = 28*fine; k = L/2.0; f = k*fat; kind, colour = wear.get("kind", "sandals"), wear.get("colour", "#2e2927"); sole = wear.get("sole", colour); base = -.62
        def slab(z0, z1, c, g=1.):
            a = np.linspace(0, 2*np.pi, N, endpoint=False); Y = -.62*k + 1.08*k*g*np.cos(a); X = (.42+.12*np.cos(a))*np.sin(a)*f*g; h = z1-z0
            V = np.concatenate([np.stack([X*q, (Y+.62*k)*q-.62*k, np.full(N, z)], 1) for z, q in ((z0, .9), (z0+.1*h, .97), (z0+.5*h, 1), (z0+.9*h, .97), (z1, .9))] + [[[0, -.5*k, z0]], [[0, -.5*k, z1]]]); obj(name+" sole", V, grid_faces(5, N), mat(c), parent=s.o)
        if kind == "sandals" and fine > 1:      # as on the owner's sheet: a round sole, a foot that comes straight out of the leg, straps that lie on it
            a = np.linspace(0, 2*np.pi, 72, endpoint=False); v = np.linspace(-np.pi/2, np.pi/2, 11); V = np.concatenate([np.stack([(.43+.11*np.cos(a))*np.sin(a)*f*g, -.62*k+1.06*k*g*np.cos(a), np.full(72, base+.13+.13*math.sin(t))], 1) for t in v for g in [.88+.12*math.cos(t)]]+[[[0, -.5*k, base]], [[0, -.5*k, base+.26]]]); obj(name+" sole", V, grid_faces(11, 72), mat(sole), parent=s.o)
            u = np.linspace(0, 1, 41); C = smooth([(0, .06*k, -.16), (0, -.22*k, -.1), (0, -.72*k, -.17), (0, -1.22*k, -.2)], 41); w = np.interp(u, [0, .3, .7, 1], [.25, .3, .4, .39])*f; h = np.interp(u, [0, .3, .7, 1], [.25, .28, .26, .24])*k; w, h = (np.convolve(np.pad(q, 6, mode="edge"), np.full(13, 1/13), "valid") for q in (w, h)); tube(name+" foot", C, np.stack([w, h], 1), mat(skin), 48, (0, 0, 1), k=12, parent=s.o)
            for x in (-.25, -.09, .07, .23): r = math.sqrt(1-(x*f/w[-1])**2); stroke(name+" toe", [(x*f*(1+.12*math.cos(g)), C[-1, 1]-(h[-1]*math.cos(g)+.012)*r, C[-1, 2]+(h[-1]*math.sin(g)+.012)*r) for g in np.radians(np.linspace(100, 28, 11))], .021, s.o)
            for q in (-1, 1):
                g = np.linspace(0, 1, 25); i = 36-17*g; at = lambda c, i=i: np.interp(i, np.arange(41), c); t = q*np.radians(132)*g; N = np.stack([np.sin(t), 0*t, np.cos(t)], 1); P = np.stack([1.03*at(w)*np.sin(t), at(C[:, 1]), at(C[:, 2])+1.03*at(h)*np.cos(t)], 1); T = np.gradient(P, axis=0); W = np.cross(T, N); W /= np.linalg.norm(W, axis=1)[:, None]
                obj(name+" strap", loft(rings(P, W, N, .17*k, .05*k, .05*k, 0, 2.6, 20)), grid_faces(25, 20), mat(colour), None, .05, parent=s.o)
        elif kind in ("sandals", "barefoot"):
            m = mat(skin); d = 0 if kind == "sandals" else -.2
            if kind == "sandals": slab(base, base+.24, sole)
            top = smooth([(0, .28*k, -.14+d*.6), (0, -.1*k, -.05+d*.6), (0, -.7*k, -.18+d), (0, -1.38*k, -.25+d)], 10*fine+1); u = np.linspace(0, 1, 10*fine+1)
            tube(name+" foot", top, np.stack([np.interp(u, [0, .3, .75, 1], [.25, .29, .42, .32])*f, np.interp(u, [0, .3, .75, 1], [.24, .3, .2, .13])*k], 1), m, 14*fine, (0, 0, 1), parent=s.o)
            for x in (-.24, -.08, .08, .24): stroke(name+" toe", [(x*f, (-1.32-.06*math.cos(x*4))*k, -.11+d), (x*f, -1.5*k, -.18+d), (x*f, -1.6*k, -.33+d)], .02, s.o)
            if kind == "sandals":
                for q in (-1, 1): tube(name+" strap", smooth([(0, -1.18*k, -.01), (q*.24*f, -.86*k, .02), (q*.45*f, -.42*k, -.3)], 8*fine+1), np.stack([np.full(8*fine+1, .15), np.full(8*fine+1, .06)], 1)*k, mat(colour), 8*fine, (0, 0, 1), line=.05, parent=s.o)
        else:
            low = kind == "shoes"; slab(base, base+(.14 if low else .26), sole, 1.04); z0 = base+(.1 if low else .2)
            y = np.linspace(.34, -1.52, 15); top = np.interp(y, [-1.52, -1.3, -.9, -.45, -.1, .2, .34], [z0+.2, z0+.36, z0+.42, z0+.6, z0+.84, z0+.82, z0+.6]); w = np.interp(y, [-1.52, -1.2, -.8, -.2, .34], [.26, .42, .44, .34, .26])
            up = A(0, 0, 1); C = np.stack([0*y, y*k, (z0+top)/2], 1); obj(name+" shoe", loft(rings(C, A(1, 0, 0), up, w*f, (top-z0)/2, (top-z0)/2, 0, 2.6, 24)), grid_faces(15, 24), mat(colour), parent=s.o)
            on = lambda x, yy: (x*f, yy*k, np.interp(yy, y[::-1], top[::-1]) - .22*abs(x)**2 + .015)
            if not low:
                stroke(name+" cap", [on(x, -1.16+.25*x*x) for x in np.linspace(-.36, .36, 9)], .024, s.o)
                for yy in (-.42, -.62, -.8): stroke(name+" lace", [on(x, yy) for x in np.linspace(-.2, .2, 5)], .028, s.o)
            stroke(name+" rim", smooth([on(-.2, -.35), on(0, -.42), on(.2, -.35)], 7), .024, s.o)

class Eye:
    """white, ring, pupil and lids; c: its middle on the face, r: (half width, bulge, half height); one that hardly sinks into the face has no back"""
    def __init__(s, name, c, r, skin, parent, pupil=.115, yaw=0., sink=.1):
        s.off = -math.tan(yaw)*r[1]/r[0]; s.lid, s.lift, s.far = 1.25, 0., .55; s.place, s.r = np.asarray(c, float), np.asarray(r, float); o = empty(name, parent); o.location = c; o.rotation_euler = (0, 0, yaw); s.o = parent = o; c = s.c = A(0, 0, 0); n = 40; a = np.linspace(0, 2*np.pi, n+1)
        s.white = ball(name+" white", c, r, mat("#fdfcfa", 1), 28, 16, .05, parent); s.white.data.vertices.foreach_set("co", (np.array([v.co for v in s.white.data.vertices])*[[1, .12 if v.co[1] > 0 and sink < .05 else 1, 1] for v in s.white.data.vertices]).ravel()); s.ring = stroke(name+" ring", np.stack([r[0]*np.cos(a), np.full(n+1, -.03), r[2]*np.sin(a)], 1), .045, parent)
        s.pupil = ball(name+" pupil", (0, 0, 0), (pupil, .05, pupil*1.12), mat(DARK, 1), 14, 8, 0, parent)
        f = [(i*15+j, i*15+j+1, (i+1)*15+j+1, (i+1)*15+j) for i in range(7) for j in range(14)]
        s.up, s.lo = [obj(name+q, np.random.rand(120, 3), f, mat(skin, .955), None, 0, True, parent, False) for q in (" upper lid", " lower lid")]
        s.eu, s.el = [line_(name+q, 15, parent) for q in (" upper edge", " lower edge")]; s.parts = [s.white, s.ring, s.pupil, s.up, s.lo, s.eu, s.el]
    def at(s, x, z, k=1.): return s.c + s.r*k*A(x, -math.sqrt(max(0, 1-x*x-z*z)), z)
    def pose(s, look=(0, 0), up=.0, lo=.0, slope=0., small=1.):
        """up, lo: how much each lid covers, 0 to 1; slope: the inner end of the upper lid lower, below 0 the outer; small: size of the pupil"""
        x, z = np.clip(np.asarray(look, float), -1, 1)*s.far; x = float(np.clip(x+s.off, -.72, .72)); s.pupil.location = tuple(s.at(x, z, 1.0)); s.pupil.scale = (small, 1, small); up, lo = float(up), float(lo); s.pupil.hide_render = up > .93 or lo > .93
        shut = up > .9 or lo > .9; arc = lambda x: (.12-.62*(1-x*x))*(1 if up >= lo else -1)      # shut: both lids meet in an arc, hanging or laughing
        for o, e, v, d in ((s.up, s.eu, up, 1), (s.lo, s.el, lo, -1)):
            h = arc if shut else lambda x: np.clip(d*(1.0 - v*1.12 - .5*v**4) + slope*x*(d > 0), -.97, .97); V, E = [], []
            for i in range(8):
                for j in range(15):
                    x = (j/7-1)*.985; r = math.sqrt(1-x*x); a = np.clip(h(x), -r, r); V.append(s.at(x, a+(d*r-a)*i/7, A(1, s.lid, 1))-A(0, s.lift, 0))
                    if i == 0: E.append(s.at(x, a, A(1, s.lid+.05, 1))-A(0, s.lift, 0))
            move(o, V); move(e, sweep(E, [.045]*15, 6, (.3, -.5, .81))); o.hide_render = v <= .01 and not shut; e.hide_render = v <= .01 or shut and v < .9
    def hide(s, on=True):
        for o in s.parts: o.hide_render = on

class Dot:
    """the small dark eye of a neighbour"""
    def __init__(s, name, c, r, skin, parent):
        s.c = s.place = np.asarray(c, float); s.r = r; s.o = ball(name, (0, 0, 0), (r, .06, r*1.35), mat(DARK, 1), 12, 8, 0, parent); s.l = stroke(name+" shut", [(x*r*1.7, -.05, -.35*r*(1-(x*x))) for x in np.linspace(-1, 1, 9)], .035, parent)
        s.o.location = s.l.location = c; s.pose()
    def pose(s, look=(0, 0), up=0., lo=0., slope=0., small=1.): up, lo = float(up), float(lo); s.o.location = tuple(s.c + A(look[0]*.05, 0, look[1]*.05)); s.o.hide_render = up > .8 or lo > .8; s.l.hide_render = not s.o.hide_render; s.l.scale = (1, 1, -1 if lo > .8 else 1)
    def hide(s, on=True): s.o.hide_render = s.l.hide_render = on

class Mouth:
    """a mouth that lies on the skin; surf(x, z) -> y of the face there"""
    SHAPE = {"a": (.34, .50), "e": (.44, .26), "o": (.20, .32), "laugh": (.52, .52), "gape": (.36, .74), "grit": (.46, .24)}     # half width, how far open
    def __init__(s, surf, z, width, parent, curve=.05, k=1., lips=None):
        s.surf, s.z, s.w, s.curve, s.k = surf, z, width, curve, k; n = s.n = 21; f = [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(4) for j in range(n-1)]
        s.lips = obj("lips", np.random.rand(5*n, 3), f, mat(lips, 1), None, 0, True, parent, False) if lips else None; s.lipline = line_("lips line", 2*n, parent) if lips else None
        s.fill, s.tongue, s.teeth = [obj("mouth "+q, np.random.rand(5*n, 3), f, mat(c, 1), None, 0, True, parent, False) for q, c in (("inside", "#451518"), ("tongue", "#cf7a78"), ("teeth", "#fdfcfa"))]
        s.line = line_("mouth line", 2*n, parent)
    def _lay(s, o, x, t, b, d): move(o, [(p, s.surf(p, q+(r-q)*k/4) - d, q+(r-q)*k/4) for k in range(5) for p, q, r in zip(x, t, b)])
    def _loop(s, o, x, t, b, d, w): L = [(p, s.surf(p, q)-d, q) for p, q in zip(x, t)] + [(p, s.surf(p, q)-d, q) for p, q in zip(x[::-1], b[::-1])]; L[s.n:] = [np.asarray(p, float)+A(0, -1e-3, -1e-3) for p in L[s.n:]]; move(o, sweep(L, [w]*(2*s.n), 6, (.3, -.5, .81)))
    def pose(s, lip=None, curve=None, dx=0., dz=0.):
        """lip: (shape, how far, 0 to 1), None: shut; curve: the corners up or down"""
        c = s.curve if curve is None else curve; w, o, kind = s.w, 0., lip[0] if lip else None
        if kind in s.SHAPE: w, o = s.SHAPE[kind]; o *= lip[1]*s.k; w = (w*1.15*(.7+.3*min(1, lip[1])))*s.k
        u = np.linspace(-1, 1, s.n); e = np.sqrt(np.maximum(0, 1-u*u)); z = s.z+dz; x = w*u+dx
        if kind == "laugh": t = z + .16*s.k*u*u; b = t - o*e**.8
        elif kind == "grit": e = np.minimum(1, (1-u*u)*6)**.5; t = z + o*.45*e; b = z - o*.45*e
        else: t = z + c*u*u + .22*o*e; b = z + c*u*u - .78*o*e
        s._lay(s.fill, x, t, b, .03); s.fill.hide_render = o < .04
        q = np.clip(b + .42*o*e, b, t); s._lay(s.tongue, dx+(x-dx)*.72, np.interp(u*.72, u, q), np.interp(u*.72, u, b), .045); s.tongue.hide_render = o < .1 or kind == "grit"
        q = b if kind == "grit" else np.maximum(b, t - .26*o*np.minimum(1, e*1.6)); s._lay(s.teeth, dx+(x-dx)*.97, t, q, .05); s.teeth.hide_render = kind not in ("laugh", "grit") or o < .05
        if o < .04: q = np.linspace(0, 1, 2*s.n); X = np.interp(q, np.linspace(0, 1, s.n), x); Z = np.interp(q, np.linspace(0, 1, s.n), t); move(s.line, sweep([(p, s.surf(p, r)-.055, r) for p, r in zip(X, Z)], [.045]*(2*s.n), 6, (.3, -.5, .81)))
        else: s._loop(s.line, x, t, b, .055, .045)
        if s.lips:
            g = .06+.1*s.k; r = max(w, .2)+.09 if o else .34*s.k; X = r*u+dx; up = np.interp(X, x, t, z, z) + e*(g*1.25-.06*np.exp(-(u/.22)**2)); dn = np.interp(X, x, b, z, z) - e*g*1.75; s._lay(s.lips, X, up, dn, .015); s._loop(s.lipline, X, up, dn, .03, .032)
            if not o: q = z+.035*np.cos(2*np.pi*u); s._loop(s.line, r*.92*u+dx, q, q, .05, .02)

class Shape:
    """a head from its outlines: rows of (z, half width, front, back, middle y), front and back counted from that middle; p > 2: boxier"""
    def __init__(s, rows, p=2.2, round=(0, .07)):
        P = np.array(rows, float); s.p, s.z0, s.z1 = p, P[0, 0], P[-1, 0]; s.z = np.linspace(s.z0, s.z1, 200); C = [np.interp(s.z, P[:, 0], P[:, i]) for i in range(1, 5)]; k = np.hanning(41); k /= k.sum()
        s.C = [np.convolve(np.pad(c, 20, mode="reflect", reflect_type="odd"), k, "valid") for c in C]; h = s.z1-s.z0
        for q, r in zip((s.z-s.z0, s.z1-s.z), round):      # closed like a ball below or above
            if r: g = np.sqrt(np.clip(1-(1-np.clip(q/(r*h), 0, 1))**2, 0, 1)); s.C[:3] = [c*g for c in s.C[:3]]
    def row(s, z): return [np.interp(z, s.z, c) for c in s.C]
    def at(s, t, z, d=0.):
        """the point at height z, t radians round from the front to their left; d: that far off the surface"""
        w, f, b, y = s.row(z); c, q = np.cos(t), np.sin(t); g = lambda v: np.sign(v)*np.abs(v)**(2/s.p); return np.stack(np.broadcast_arrays((w+d)*g(q), y - np.where(c > 0, f+d, b+d)*g(c), z), -1)
    def front(s, x, z):
        w, f, b, y = s.row(z); return float(y - f*max(0, 1-abs(x/max(w, 1e-3))**s.p)**(1/s.p))
    def mesh(s, name, material, parent, n=96, m=60, line=.09):
        zs = s.z0+(s.z1-s.z0)*(1-np.cos(np.linspace(0, np.pi, m)))/2; t = np.linspace(0, 2*np.pi, n, endpoint=False); return obj(name, loft(np.array([s.at(t, z) for z in zs])), grid_faces(m, n), material, None, line, parent=parent)
    def cap(s, name, edge, material, parent, d=0., n=192, m=44, line=.07, jag=None, thick=.12):
        """hair over the head down to edge(t in degrees, -180..180); it closes at the rim, so that nothing shows between hair and skin"""
        t = np.linspace(-np.pi, np.pi, n, endpoint=False); e = edge(np.degrees(t)) + (jag(np.degrees(t)) if jag else 0); u = np.sin(np.linspace(.04, np.pi/2, m))[:, None]; Z = s.z1 - (s.z1-e)[None]*(1-np.sqrt(1-u*u*.9999))/(1-math.sqrt(1-.9999))
        V = [s.at(t, z, d) for z in Z] + [s.at(t, e, d-thick)]; return obj(name, loft(np.array(V)), grid_faces(m+1, n), material, None, line, parent=parent)
keyed = lambda *K: (lambda t: np.interp(t, *zip(*K)))
def mirror(*K): K = sorted(K); return keyed(*([(-a, b) for a, b in K[::-1]] + [(a+1e-6, b) for a, b in K]))
def tuft(name, P, r, material, parent, n=18, flat=1., line=0):
    """a lock of hair: thick at its root, a point at its end"""
    u = 1-(1-np.linspace(0, 1, n))**2; w = r*(1-u)**.62+.004; o = tube(name, smooth(P, u), np.stack([w, w*flat], 1), material, 12, line=line, parent=parent); o["swings"] = 1; return o

def spike(name, P, r, material, parent):
    """a long lock of hair that narrows evenly from its root to a fine point"""
    u = np.linspace(0, 1, 34); w = r*(1-u)**.72+.004; o = tube(name, smooth(P, 34), np.stack([w, w*.8], 1), material, 20, line=0, parent=parent); o["swings"] = 1; return o

def _soft(z, zs, v):
    """v over zs without corners"""
    g = np.linspace(zs[0], zs[-1], 200); k = np.hanning(41); k /= k.sum(); return np.interp(z, g, np.convolve(np.pad(np.interp(g, zs, v), 20, mode="reflect", reflect_type="odd"), k, "valid"))
class Body:
    """one person; d: a character of cast.py, wear: clothes over their own (parts as in assets/wardrobe.json)"""
    def __init__(s, id, d, wear=None):
        s.id, s.d = id, d; s.k = d["k"]; s.root = empty(id); s.hip = d["hip"]; skin = d["skin"]; limbs = d.get("limbs", skin); r = s.root
        own = d["wear"]; o = {**own, **{k: v for k, v in (wear or {}).items() if k != "top"}}; o["top"] = dict((wear or {}).get("top") or own["top"]); s.o = o; own_top = not (wear or {}).get("top"); own_bot = not (wear or {}).get("bottom")
        cloth = lambda c: mat(c["colour"], c.get("shade", .8), (c["pattern"]["kind"], c["colour"], c["pattern"]["colour"], c["pattern"].get("colour2")) if c.get("pattern") else None); size = lambda c: 1.2*c["pattern"].get("scale", 1) if c.get("pattern") else None
        # the trunk
        T = np.array(d["torso"], float); L = o["top"].get("length", "waist"); z = np.linspace(T[0, 0], T[-1, 0], 26); s.tz = z - s.hip; s.tr = np.stack([_soft(z, T[:, 0], T[:, i]) for i in range(1, 5)], 1); s.tn = 56; s.tp = d.get("p", 2.3)
        if L != "waist": s.tr[:3, :3] *= .97
        top = cloth(o["top"]); s.torso = obj("shirt", loft(rings(np.stack([0*z, 0*z, z], 1), A(1, 0, 0), A(0, -1, 0), *s.tr.T, s.tp, s.tn)), grid_faces(26, s.tn), top, s._uv(z, size(o["top"])), .085, parent=r)
        s.hem = line_("hem", 41, r, o["top"].get("trim")); s.hem.hide_render = L != "waist"
        s.front = []      # lines, buttons and pockets that lie on the front: (object, points (x, z), width)
        def mark(name, P, w=.028, colour=None, off=.02, back=False): P = np.asarray(P, float); s.front.append((line_(name, len(P), r, colour), P, w, off, back))
        z0, z1 = T[0, 0], T[-1, 0]; col, clo = o["top"].get("collar", "round"), o["top"].get("closure", "none"); s.buttons = []; seam = o["top"].get("seam")
        if clo in ("buttons", "zip"):
            x = o["top"].get("placket", 0.); mark("placket", [(x, q) for q in np.linspace(z0+.02, z1-.12, 14)], .05 if clo == "zip" else .028, "#f4f2ee" if clo == "zip" else None)
            if clo == "buttons": bx = o["top"].get("button_x", x+.14); s.buttons = [(ball("button", (0, 0, 0), (.085, .05, .1), mat(o["top"].get("button", "#f6f3ea")), 12, 6, .035, r), bx, q) for q in o["top"].get("button_z") or np.linspace(z0+.45, z1-.7, 4)]
        if clo == "side": sx = d["shoulder"][0]; mark("flap", smooth([(0, z1-.2), (-.3*sx, z1-.45), (-.75*sx, z1-.75), (-np.interp(z1-1.7, T[:, 0], T[:, 1])*.93, z1-1.7)], 14), .035, o["top"].get("trim"))
        for P in (o["top"].get("folds") or []): mark("fold", smooth(P, 12), .028, o["top"].get("fold"))
        for P in (o["top"].get("backfolds") or []): mark("back fold", smooth(P, 12), .028, o["top"].get("fold"), back=True)
        for P in (o["top"].get("pockets") or []): mark("pocket", [p for a, b in zip(P, P[1:]) for p in np.linspace(a, b, 6)[:-1]] + [P[-1]], .028)
        s.collar = line_("collar", 33, r); s.vneck = obj("neck skin", np.random.rand(65, 3), [(i*13+j, i*13+j+1, (i+1)*13+j+1, (i+1)*13+j) for i in range(4) for j in range(12)], mat(skin, .955), None, 0, True, r, False) if col in ("round", "shirt") else None; s.stand = limb("stand collar", 3, 24, mat(o["top"].get("trim") or o["top"]["colour"]), r, cap=(0, 0), line=.05) if col == "stand" and d["neck"][0] < .8 else None; s.collar.hide_render = col == "stand" and not s.stand
        s.flaps = [obj("collar flap", np.random.rand(4, 3), [(0, 1, 2, 3)], mat(o["top"]["colour"]), None, 0, False, r, False) for _ in (0, 1)] if col == "shirt" else []; s.flapink = [line_("collar flap line", 5, r) for _ in s.flaps]
        s.bundle = limb("hood behind", 9, 16, top, r, cap=(1, 1)) if col == "hood" and (o.get("head") or {}).get("kind") != "hood" else None
        # legs
        b = o["bottom"]; s.kind = b.get("kind", "trousers"); bm = cloth(b); s.lr = np.array(d["leg_r"], float); s.leg = d["leg"]; s.hx = d["hx"]; tile = size(b); own_leg = own["bottom"]
        s.cut = own_leg["cut_at"] if own_bot else {"shorts": .5, "skirt": .15, "trousers": .9}[s.kind]
        if own_bot: s.pr = np.array(own_leg["r"], float)
        else: w = {"wide": 1.12, "slim": .86}.get(b.get("cut"), 1.); hipr = own_leg["r"][0]; s.pr = np.array([hipr, max(s.lr[1]+.1, hipr*.86)*w, max(s.lr[2]+.12, hipr*.74)*w*(1.1 if b.get("cut") == "wide" else 1)]) if s.kind != "shorts" else np.array([hipr, hipr*.98, hipr*1.0])
        coat = L in ("coat", "panels"); s.seat = limb("seat", 5, 30, top if coat else bm, r, size(o["top"]) if coat else tile, (1, 1), long=2*s.hx, r=max(d["seat"])); s.seatr = d["seat"]
        st = d.get("stance", s.hx*1.05); far = math.hypot(st-s.hx, s.hip-.65)*1.003/sum(s.leg); s.leg = (s.leg[0]*far, s.leg[1]*far)      # straight when they stand
        s.legs = [limb("trouser leg", 13, 26, bm, r, tile, (1, 0), long=sum(s.leg)*s.cut, r=s.pr.mean()) for _ in (0, 1)]; s.shin = [limb("leg", 11, 16, mat(limbs), r) for _ in (0, 1)]; s.cuffs = [line_("trouser hem", 25, r) for _ in (0, 1)]
        s.band = [limb("turn-up", 4, 26, mat(b["cuff"]), r) for _ in (0, 1)] if b.get("cuff") else []
        s.legmarks = [(line_("trouser line", 12, r), i, np.array(P, float)) for i in (0, 1) for P in (b.get("lines") or [])]
        s.skirt = None
        if L in ("coat", "panels") or s.kind == "skirt":      # the lower part of a coat goes on from the shirt's hem; a long dress is open at the sides
            c = o["top"] if L != "waist" else b; s.skirtlong = {"coat": .78, "panels": .88}.get(L) or {"long": .92, "knee": .55, "short": .34}[b.get("length", "knee")]; s.open = .16 if L == "panels" else 0.
            tl = size(c); g = np.linspace(0, 2*np.pi, 40, endpoint=False); q = max(1, round(np.pi*(s.hx+s.pr[0]*1.1+s.seatr[1])/2/tl)) if tl else 1; u = np.abs((g/np.pi+.5) % 2-1)*q; v = np.linspace(0, sum(s.leg)*s.skirtlong, 14)/(tl or 1)
            faces = [f for f in grid_faces(14, 40)[:13*40] if not (s.open and {f[0] % 40, f[1] % 40, f[2] % 40, f[3] % 40} in ({19, 20}, {39, 0}))]
            s.skirt = obj("skirt", np.random.rand(560, 3), faces, cloth(c), np.stack([np.tile(u, 14), np.repeat(v, 40)], 1) if tl else None, 0 if s.open else .085, True, r, False); s.skirthem = [line_("skirt hem", 41, r, c.get("trim")) for _ in range(2 if s.open else 1)]; s.slits = [line_("slit", 14, r, c.get("trim")) for _ in range(4)] if s.open else []; s.long = L != "waist"; s.hem.hide_render = s.long
        # arms and hands
        s.al, s.ar = d["arm"], np.array(d["arm_r"], float); s.sh = d["shoulder"]; sl = o["top"].get("sleeve", "short"); s.scut = {"none": .0, "short": d.get("sleeve_at", .42), "half": .55, "long": .97}[sl]; sr = np.array(d["sleeve_r"], float)
        s.sr = sr if sl == "short" else np.array([sr[0], max(s.ar[1]+.1, sr[1]*.86), max(s.ar[2]+.12, sr[1]*.8)]) if sl != "none" else None
        s.sleeve = [limb("sleeve", 13, 22, top, r, size(o["top"]), long=sum(s.al)*s.scut, r=float(np.mean(s.sr))) for _ in (0, 1)] if sl != "none" else None; s.scuff = [line_("sleeve hem", 25, r) for _ in (0, 1)] if s.sleeve else None
        s.fore = [limb("arm", 15, 18, mat(limbs), r) for _ in (0, 1)]; s.hands = [Hand("hand", limbs, q, d["hand"], r, d.get("fine", 1)) for q in (1, -1)]; s.feet = [Foot("foot", skin, o["shoes"], d["foot"], r, d.get("foot_fat", 1.), d.get("fine", 1)) for _ in (0, 1)]
        # the head keeps the measures of the model sheet: its parts hang on s.h, whose zero is the ground under the standing person
        s.pivot = np.asarray(d["pivot"], float); s.headroot = empty("head", r); s.h = empty("head space", s.headroot); s.h.location = tuple(-s.pivot); s.neck = limb("neck", 9, 20, mat(skin, .955), r, cap=(0, 0)); s.neckr = d["neck"]
        s.brows, s.browz, s.loose, s.hats, s.moustache, s.extra = [], [], [], [], None, []; d["head"](s, skin); s._signs(); s._hat(o.get("head"))
        s.scarf = [obj("scarf", loft(np.zeros((9, 12, 3))+np.random.rand(9, 12, 3)), grid_faces(9, 12), mat(o["neck"]["colour"]), None, .06, parent=r) for _ in range(3)] if o.get("neck") else []
        ov = o.get("over"); s.apron = None; s.aprontile = size(ov) if ov else None
        if ov: n = 25; m = 22; s.apron = obj("apron", np.random.rand(m*n, 3), [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(m-1) for j in range(n-1)], cloth(ov), np.zeros((m*n, 2)) if size(ov) else None, 0, True, r, False); s.apronink = line_("apron edge", 2*(m+n)-3, r, None); s.straps = [line_("apron strap", 9, r) for _ in range(4)]; s.bow = line_("apron bow", 41, r)
        for c in _under(s.root):      # equally thick lines on small and tall people
            for q in c.modifiers:
                if q.type == "SOLIDIFY": q.thickness /= s.k**.6
        s.off = {}; s._loose(); s.pose()
    def _uv(s, z, tile, m=26, n=None):
        if not tile: return None
        z = np.asarray(z, float); q = max(1, round(np.pi*(s.tr[:, 0].mean()+s.tr[:, 1:3].mean())/2/tile)); a = np.abs(np.linspace(-1, 1, s.tn, endpoint=False)+.5); a = np.where(a > 1, 2-a, a)
        return np.concatenate([np.stack([a*q, np.full(s.tn, (x-z[0])/tile)], 1) for x in z] + [[[0, 0]], [[0, 0]]])
    def ball_eyes(s, x, z, r, skin, pupil=.115, bulge=.3, sink=.1, yaw=.4): s.eyes = [Eye("eye", (q*x, s.face.front(x, z)+sink, z), (r*1.05, bulge, r*1.02), skin, s.h, pupil, q*yaw, sink) for q in (-1, 1)]
    def nose(s, P, w, h, skin, open=.5):
        """from the face to its tip: half width and half height at each of the points; open: how far up its line goes from the front"""
        n = 21; u = np.linspace(0, 1, n); g = np.linspace(0, 1, len(w)); s.noses = (smooth(P, 7), np.interp(np.linspace(0, 1, 7), g, (np.array(w)+np.array(h))/2)); s.nose_ = o = tube("nose", smooth(P, n), np.stack([np.interp(u, g, w), np.interp(u, g, h)], 1), mat(skin, .955), 34, (0, 0, 1), k=8, parent=s.h); o.data.materials[1] = open_ink(); o.color = (2, 0, 0, 1)
        def view():      # its upper line fades out as it turns to the camera
            M = o.matrix_world; d = M.inverted() @ bpy.context.scene.camera.matrix_world.translation - Vector(P[-1]); d = unit(np.array(d)*A(1, 1, 0)); o.color = (float(np.interp(-d[1], [.5, .85], [1.2, open])), 0, 0, 1)
        BEFORE.append(view)
    def draw(s, name, P, w=.026, n=11, colour=None, off=.02): return stroke(name, [(x, s.face.front(x, z)-off, z) for x, z in smooth(P, n)], w, s.h, colour)
    def brow(s, P, w, n=13, colour=None):
        """a brow for each side, given for their left one from the nose outwards"""
        for q in (-1, 1):
            Q = smooth(P, n); e = empty("brow", s.h); c = Q.mean(0); e.location = (q*c[0], 0, c[1]); u = np.linspace(0, 1, n); W = np.interp(u, np.linspace(0, 1, len(w)), w); tube("brow", [(q*(x-c[0]), s.face.front(x, z)-.07, z-c[1]) for x, z in Q], np.stack([W*.6, W], 1), mat(colour or DARK, 1), 10, (0, 0, 1), line=0, parent=e); s.brows.append(e); s.browz.append(c[1])
    def ear(s, c, r, yaw, lines, parent=None):
        for q in (-1, 1):
            e = empty("ear", s.h); e.location = (q*c[0], c[1], c[2]); e.rotation_euler = (0, 0, q*yaw); ball("ear", (0, 0, 0), (r[0], .2, r[1]), mat(s.d["skin"], .955), 44, 20, parent=e); s.ears = getattr(s, "ears", []) + [e]
            for P, w in lines: P = smooth(P, 33); stroke("ear line", [(q*x*r[0], -.2*math.sqrt(max(.02, 1-x*x-z*z))-.02, z*r[1]) for x, z in P], np.linspace(w, w*.6, 33), e)
    def _signs(s):
        """tears, sweat, blushing, an angry vein: shown by name in pose(signs=...)"""
        f, h, e = s.face, s.h, s.eyes[1].place; r = getattr(s.eyes[1], "r", (.12, .1, .12)); w = r if np.ndim(r) else (r, r, r); s.signs = {}; x, z = e[0], e[2]
        def add(k, o): s.signs.setdefault(k, []).append(o); o.hide_render = True
        blue = mat("#9bd3f0", 1)
        for q in (-1, 1):
            zz = np.linspace(z-w[2]*.8, max(s.mouth.z-.05, s.d["chin"]+.35), 11); add("tears", tube("tear", [(q*(x+.12*w[0]+.05*i/10), f.front(x+.12*w[0], v)-.07, v) for i, v in enumerate(zz)], np.stack([np.linspace(.09, .13, 11), np.full(11, .05)], 1), blue, 10, line=.03, parent=h))
            a = np.linspace(0, 2*np.pi, 20, endpoint=False); X = q*(x+.38); Z = s.mouth.z+.28; V = [(X+.24*c*math.cos(t), f.front(X+.24*c*math.cos(t), Z+.13*c*math.sin(t))-.022, Z+.13*c*math.sin(t)) for c in (1, .5, .02) for t in a]; add("blush", obj("blush", V, [(i*20+j, i*20+(j+1) % 20, (i+1)*20+(j+1) % 20, (i+1)*20+j) for i in (0, 1) for j in range(20)], mat("#f0987a", 1), None, 0, True, h, False))
        X, Z = x+w[0]*1.15+.15, z+w[2]*1.3; X = min(X, float(f.row(Z)[0])*.86); y = f.front(X, Z)-.12
        add("sweat", tube("sweat", [(X, y, Z+.2), (X, y, Z+.08), (X, y, Z-.05), (X, y, Z-.12)], [.01, .055, .1, .09], blue, 14, line=.035, parent=h))
        for a, b in (((-.16, .05), (-.05, .16)), ((.05, .16), (.16, .05)), ((-.16, -.05), (-.05, -.16)), ((.05, -.16), (.16, -.05))): m_ = ((a[0]+b[0])*.22, (a[1]+b[1])*.22); add("vein", stroke("vein", smooth([(X+p_[0], y, Z+.1+p_[1]) for p_ in (a, m_, b)], 9), .035, h, "#d8322f"))
    # ---------- what is on the head ----------
    def _hat(s, q):
        if not q: return
        k, m = q["kind"], mat(q["colour"]); (y, zb, rx, ry, top) = s.d["hat"]; h = s.h
        off = lambda names: [setattr(o, "hide_render", True) for o in _under(h) if o.name.split(".")[0] in names]
        def under(up):      # locks that would come out through the hat
            for o in _under(h):
                if o.name.split(".")[0] == "lock" and max(v.co[2] for v in o.data.vertices) > zb+up: o.hide_render = True
        if s.id in ("man", "boman") and k in ("cap", "beanie", "turban", "conical"): under(.12)
        if k == "conical":
            off(("bun", "clip", "strand", "top hair")); H = 1.55; R = max(rx, ry)*1.75; z0 = zb+.25
            for o in h.children:
                if o.name.split(".")[0] in ("tail", "tie"): o.location = (-.2, .35, zb-.35-9.68)
            lathe("leaf hat", [(R, z0), (R*.985, z0+.1), (.06, z0+H+.35), (.02, z0+H+.38)], m, (0, y, 0), 48, parent=h)
            for u in (.25, .5, .75): a = np.linspace(0, 2*np.pi, 49); r = R*(1-u)+.02; stroke("leaf hat ring", np.stack([r*np.cos(a), y+r*np.sin(a), np.full(49, z0+.1+(H+.25)*u)], 1), .022, h)
            for u in range(16): a = u*np.pi/8; stroke("leaf hat rib", [(R*c*np.cos(a), y+R*c*np.sin(a), z0+.12+(H+.25)*(1-c)) for c in (.99, .5, .12)], .012, h, "#a98d4a")
            f = s.face; zc = s.d["chin"]; P = [f.at(t, zz, .05) for t, zz in ((1.35, zb), (1.2, (zb+zc)/2), (.75, zc+.25), (0, zc-.02), (-.75, zc+.25), (-1.2, (zb+zc)/2), (-1.35, zb))]; stroke("hat ribbon", smooth(P, 41), .05, h, "#d8576f")
        elif k == "cap":
            off(("top hair",)); u = np.linspace(0, np.pi/2, 10); H = top-zb+.12; o = lathe("cap", [(1, 0)]+[(math.cos(a)**.8 if a < 1.5 else .02, math.sin(a)) for a in u[1:]], m, n=40, parent=h); o.scale = (rx+.12, ry+.12, H); o.location = (0, y, zb); _even(o)
            a = np.linspace(-1.05, 1.05, 21); n = 21; V = []
            for g, dz in ((.96, .0), (1.28, .02), (1.5, -.08), (1.5, -.14), (1.28, -.06), (.96, -.08)): V += [((rx+.1)*math.sin(t)*(1+(g-1)*.35), y-(ry+.1)*math.cos(t)*g, zb+.05+dz-.1*(1-math.cos(t))) for t in a]
            obj("cap peak", V, [(i*n+j, i*n+j+1, ((i+1) % 6)*n+j+1, ((i+1) % 6)*n+j) for i in range(6) for j in range(n-1)] + [tuple(i*n for i in range(6)), tuple(i*n+n-1 for i in range(6))[::-1]], m, None, .07, parent=h); ball("cap button", (0, y, zb+H), .1, m, 12, 8, .05, h)
        elif k == "helmet":      # for the scooter: over all the hair, a strap under the chin
            off(("bun", "clip", "strand", "top hair")); R = [q_ for q_ in s.d["hood"] if zb-.6 < q_[0] < zb+1.2]; w_, f_, b_ = (max(q_[i] for q_ in R)*1.06 for i in (1, 2, 3)); yc = max(R, key=lambda q_: q_[1])[4]
            f_ = min(f_, ry*1.12); b_ = min(b_, ry*1.45); cy, dy = yc+(b_-f_)/2, (b_+f_)/2; u = np.linspace(0, np.pi/2-.02, 14); z0 = zb-.12; Hh = top-z0+.42; o = lathe("helmet", [(.97, -.06)]+[(math.cos(a_)**.86, math.sin(a_)) for a_ in u]+[(.01, 1)], m, n=48, parent=h); o.scale = (w_, dy, Hh); o.location = (0, cy, z0); _even(o)
            if s.id in ("man", "milem", "boman"): under(-.1)
            for o in h.children:
                if o.name.split(".")[0] in ("tail", "tie"): o.location = (-.2, .35, zb-.55-9.68)
            t = np.linspace(0, 2*np.pi, 73); [stroke("helmet rim", np.stack([(w_+d)*np.cos(t), cy+(dy+d)*np.sin(t), np.full(73, z0+e)], 1), r_, h, c_) for d, e, r_, c_ in ((.02, .0, .1, q.get("trim") or "#fdf3e4"), (.03, .13, .03, None), (.03, -.12, .03, None))]
            f = s.face; zc = s.d["chin"]; stroke("hat ribbon", smooth([f.at(t, zz, .05) for t, zz in ((1.35, zb), (1.2, (zb+zc)/2), (.75, zc+.25), (0, zc-.02), (-.75, zc+.25), (-1.2, (zb+zc)/2), (-1.35, zb))], 41), .05, h, "#2b2a32")
        elif k in ("beanie", "headband"):
            a = np.linspace(0, 2*np.pi, 49)
            if k == "beanie": off(("bun", "clip", "strand", "top hair")); u = np.linspace(0, np.pi/2, 10); o = lathe("beanie", [(1, 0)]+[(math.cos(t)**.8 if t < 1.5 else .02, math.sin(t)) for t in u[1:]], m, n=40, parent=h); o.scale = (rx+.12, ry+.12, top-zb+.2); o.location = (0, y, zb+.1); _even(o)
            tube("hat band", np.stack([(rx+.08)*np.cos(a), y+(ry+.08)*np.sin(a), zb+.12-.0*a], 1), [(.24, .1)]*49, mat(q.get("trim") or q["colour"], .8), 12, (0, 0, 1), cap=(0, 0), line=.05, parent=h)
        elif k == "turban":
            off(("bun", "clip", "strand", "top hair")); n = 49; a = np.linspace(0, 2*np.pi, n); o = lathe("turban crown", [(1, 0), (.95, .45), (.7, .8), (.3, .97), (.02, 1)], m, n=40, parent=h); o.scale = (rx+.05, ry+.05, max(.75, top-zb+.14)); o.location = (0, y, zb+.17); _even(o)
            for i in range(4): g = 1.02+.03*i; tube("turban fold", np.stack([rx*g*np.cos(a), y+ry*g*np.sin(a), zb+.03+.21*i+.16*np.sin(a)*(1 if i % 2 else .5)], 1), .17, m, 10, (0, 0, 1), cap=(0, 0), line=.05, parent=h)
        elif k == "hood":
            for o in _under(h):
                if o.name.split(".")[0] in ("bun", "clip", "strand", "top hair", "tail", "ear", "ear line", "earring", "lock"): o.hide_render = True
            rows = s.d["hood"]; H = Shape(rows, 2.2); lo = s.d["chin"]-.05; hi = s.d["hood_brow"]; w = s.d.get("hood_open", 62); H.cap("hood", lambda t: np.where(np.abs(t) < w, lo+(hi-lo)*np.sqrt(np.maximum(0, 1-(np.abs(t)/w)**3.2)), lo), m, h, line=.085, n=240, m=30, thick=.35)
            t = np.linspace(-w, w, 61); e = lo+(hi-lo)*np.sqrt(np.maximum(0, 1-(np.abs(t)/w)**3.2)); stroke("hood edge", np.array([H.at(math.radians(a), z, .02) for a, z in zip(t, e)]), .06, h); t2 = t*1.1; e2 = lo+(hi+.2-lo)*np.sqrt(np.maximum(0, 1-(np.abs(t)/w)**3.2)); stroke("hood seam", np.array([H.at(math.radians(a), z, .03) for a, z in zip(t2, e2)]), .022, h)
    # ---------- what follows late ----------
    def _loose(s):
        """hair and earrings that come after the head: (object, how it lies, how far each point follows, share of the swing, at most)"""
        s.hair = []; s.hung = False
        for o in s.h.children:
            n = o.name.split(".")[0]
            if o.type != "MESH" or o.hide_render: continue
            V = np.array([v.co for v in o.data.vertices])
            if n == "tail": s.hair.append((o, V, np.clip((9.7-V[:, 2])/2.8, 0, 1)**1.3, 1., 1.1))
            elif n == "earring": s.hair.append((o, V, np.ones(len(V)), .25, .12))
            elif "swings" in o or (n == "strand" and V[:, 2].min() > s.d["hat"][4]-.3): d = np.linalg.norm(V-V[:6].mean(0), axis=1); s.hair.append((o, V, (d/d.max())**1.5, .4, .3*d.max()))
    def swing(s, d):
        """d: how far what hangs on the head is behind it, in the space of the head"""
        n = float(np.linalg.norm(d))
        if n == 0 and not s.hung: return
        for o, V, w, k, most in s.hair: q = np.asarray(d)*k*min(1., most/max(1e-9, n*k)); move(o, V+w[:, None]*(q+A(0, 0, (q[0]**2+q[1]**2)/6)))
        s.hung = n > 0
    # ---------- posing ----------
    def rest(s, i):
        """where a wrist hangs, clear of the body"""
        q = (-1, 1)[i]; far = sum(s.al)*.985; z = s.sh[1]-far-s.hip; w = np.interp(np.linspace(z, z+far*.8, 8), s.tz, s.tr[:, 0]).max(); w = max(w, s.hx+s.pr[0]*1.12+.12) if s.skirt else w; wide = max(w + s.ar[2] + .12, s.sh[0]+.1); return A(q*wide, -.12, s.sh[1]-math.sqrt(max(.1, far*far-(wide-s.sh[0])**2-.02)))
    def pose(s, root=(0, 0, 0), R=None, hips=(0, 0, 0), lean=0., twist=0., side=0., head=(0, 0, 0), neck=(0, 0, 0), arms=None, legs=None, hands=None, feet=None, lip=None, eyes=None, brow=(0, 0), curve=None, signs=(), squash=1.):
        """root, R: the point on the ground they stand over and how they are turned (3x3, or an angle). All else in their own space, in the
        measures of the model sheet. hips: how far the hips moved; lean, side: the spine forward and sideways, twist: the chest about it (radians);
        head: (nod, turn, tilt); arms, legs: {'to' or 'world': the wrist or ankle, 'pole': where elbow or knee points}; hands: {'dir': fingers,
        'back': back of the hand, 'curl', 'spread', 'thumb'}; feet: (turned out, toes up); brow: how high, or (how high, angle), for each; an angle above 0 is stern"""
        R = np.eye(3) if R is None else rot("Z", R) if np.ndim(R) == 0 else np.asarray(R, float); root = np.asarray(root, float); s.R, s.at_ = R, root; s.kv = s.k*A(squash**-.5, squash**-.5, squash); place(s.root, root, R, s.kv)      # pressed together they get wider
        inv = lambda w: R.T @ (np.asarray(w, float)-root)/s.kv; H = s.H = np.asarray(hips, float) + A(0, 0, s.hip); front = A(0, -1, 0)
        z = s.tz; u = np.clip(z/z[-1], 0, 1) if not s.d.get("stiff") else np.ones(len(z)); a, b = lean*u, side*u; up = np.stack([np.sin(b), -np.sin(a)*np.cos(b), np.cos(a)*np.cos(b)], 1); C = H + A(0, 0, z[0]) + np.cumsum(up*np.diff(z, prepend=z[0])[:, None], 0)
        tw = twist*u; X = np.stack([np.cos(tw)*np.cos(b), np.sin(tw), -np.sin(b)], 1); X /= np.linalg.norm(X, axis=1)[:, None]; F = np.cross(X, up); F /= np.linalg.norm(F, axis=1)[:, None]; F = np.where((F @ front)[:, None] < 0, -F, F) if lean < 1.4 else F
        move(s.torso, loft(rings(C, X, F, *s.tr.T, s.tp, s.tn))); s.C, s.X, s.F, s.U = C, X, F, up
        def on(x, zz, off=.02, back=False):       # the point of the shirt's front (or back) at x, zz of the model sheet
            zz = zz - s.hip; g = lambda c: np.stack([np.interp(zz, z, c[:, i]) for i in range(c.shape[1])]) if c.ndim > 1 else np.interp(zz, z, c); w, f, bk, y = g(s.tr); q = max(0, 1-abs(x/w)**s.tp)**(1/s.tp); return g(C) + g(X)*x + g(F)*(-y + (-(bk*q+off) if back else f*q+off))
        s.on = on; an = np.linspace(0, 2*np.pi, 41); hem = lambda i, d, n=41, t=0.: (lambda a_: C[i] + (rings(C[i], X[i], F[i], s.tr[i, 0]+d, s.tr[i, 1]+d, s.tr[i, 2]+d, s.tr[i, 3], s.tp, n-1)[0])[np.arange(n) % (n-1)] - C[i])(0)
        move(s.hem, sweep(hem(0, .02), [.06]*41, 6, up[0]))
        for o, P, w, off, back in s.front: move(o, sweep([on(x, zz, off, back) for x, zz in P], [w]*len(P), 6, F[12]))
        for o, x, zz in s.buttons: i = int(np.argmin(np.abs(z-zz+s.hip))); place(o, on(x, zz, .04), np.stack([X[i], -F[i], up[i]], 1))
        nz = -1; r0 = s.neckr[0]; t_ = np.linspace(0, 2*np.pi, 33); top = C[-1]-F[-1]*s.tr[-1, 3]; col = s.o["top"].get("collar", "round"); dip = {"round": .16, "stand": -.02}.get(col, .1)*(r0/.3)
        cr = r0+.07; ringp = lambda g, h: np.array([top + X[-1]*g*math.sin(t) + F[-1]*g*math.cos(t) + up[-1]*(h - dip*max(0, math.cos(t))) for t in t_]); move(s.collar, sweep(ringp(cr, .03), [.05]*33, 6, up[-1]))
        if s.vneck:
            zt, w_ = z[-1]+s.hip-.02, r0+.05; dp_ = d_ = {"round": .3, "shirt": .42}[col]*(r0/.28)**.5; xs = np.linspace(-1, 1, 13); lo = [zt - dp_*(np.sqrt(max(0, 1-x*x)) if col == "round" else 1-abs(x)) for x in xs]
            move(s.vneck, [top + X[-1]*x*r0*.97 + F[-1]*r0*.97*math.sqrt(max(0, 1-x*x)) + up[-1]*.07 for x in xs] + [on(x*w_, zt+(l-zt)*v, .025) for v in np.linspace(0, 1, 4) for x, l in zip(xs, lo)]); xx = np.linspace(-1, 1, 33); move(s.collar, sweep([on(x*w_, zt - dp_*(np.sqrt(max(0, 1-x*x)) if col == "round" else 1-abs(x)), .04) for x in xx], [.05]*33, 6, F[-1]))
        if s.stand: move(s.stand, sweep([top-up[-1]*.05, top+up[-1]*.1, top+up[-1]*.24], [r0+.12]*3, 24, F[-1], (0, 0)))
        for i, q in enumerate((-1, 1)[:len(s.flaps)]):
            zt = z[-1]+s.hip; P = [top + X[-1]*q*cr*.95 + F[-1]*.05 + up[-1]*.12, top + F[-1]*(cr+.02) + X[-1]*q*.02 + up[-1]*-.08, on(q*(r0*.9+.1), zt-.62*(r0/.3)**.5, .06), on(q*min(s.sh[0]*.72, r0+.42), zt-.32*(r0/.3)**.5, .06)]; P = np.array(P); move(s.flaps[i], P); move(s.flapink[i], sweep(np.vstack([P, P[:1]]), [.032]*5, 6, F[-1]))
        if s.bundle: P = [top + X[-1]*(r0+.35)*math.sin(t) - F[-1]*(r0+.3)*math.cos(t) + up[-1]*(.1+.12*math.cos(t)) for t in np.linspace(-2.2, 2.2, 9)]; move(s.bundle, sweep(P, [(.26, .22)]*9, 16, up[-1]))
        # legs
        legs = legs or [None, None]; feet = feet or [None, None]; tilt = np.array(Matrix.Rotation(side*.0, 3, "Y")); s.knees, s.ankles, s.curves, s.hipj = [], [], [], []
        P = np.array([H + A(x, s.d.get("seat_y", 0), s.d.get("seat_up", .2)) for x in np.linspace(-s.hx, s.hx, 5)]); move(s.seat, sweep(P, [s.seatr]*5, 30, front))
        for i, q in enumerate((-1, 1)):
            hp = H + A(q*s.hx, 0, -.03); l = legs[i] or {}; to = inv(l["world"]) if "world" in l else np.asarray(l.get("to", (q*s.d.get("stance", s.hx*1.05), 0, .62)), float); kn, an_ = ik(hp, to, *s.leg, l.get("pole", (q*.15, -1, 0))); s.hipj.append(hp); s.knees.append(kn); s.ankles.append(an_)
            Q = bend(hp, kn, an_, n=19); D = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); at = lambda g, D=D, Q=Q: np.stack([np.interp(g, D, Q[:, c]) for c in range(3)], 1); s.curves.append((at, D[-1])); u13 = np.linspace(0, 1, 13)
            J = at(np.linspace(D[-1]*(.12+.25*min(1, 1+unit(kn-hp)[2])) if s.skirt and s.long else 0, D[-1]*s.cut, 13)); rr = np.interp(u13, [0, .5, 1], s.pr); fl = np.stack([rr, rr*np.interp(u13, [0, 1], [s.seatr[1]/s.pr[0]*.94, 1.])], 1)*(np.linspace(.5, 1, 13)[:, None] if s.skirt and s.long else 1); move(s.legs[i], sweep(J, fl, 26, front, (1, 0)))
            T2, N2, B2 = frames(J, front); a2 = np.linspace(0, 2*np.pi, 25); ringat = lambda j, d: J[j] + (fl[j, 0]+d)*np.cos(a2)[:, None]*B2[j] + (fl[j, 1]+d)*np.sin(a2)[:, None]*N2[j]; move(s.cuffs[i], sweep(ringat(-1, .02), [.075]*25, 6, T2[-1]))
            if s.band: move(s.band[i], sweep(at(np.linspace(D[-1]*(s.cut-.075), D[-1]*(s.cut+.004), 4)), np.array([fl[-1]+.05]*4), 26, front, (0, 0)))
            for o, side_, M in s.legmarks:
                if side_ != i: continue
                M = smooth(M, 12) if len(M) == 3 else np.array([np.interp(np.linspace(0, len(M)-1, 12), np.arange(len(M)), M[:, c]) for c in (0, 1)]).T; pts = []
                for t, ang in M: j = min(12, max(0, t))*12; j0 = int(min(11, j)); f_ = j-j0; mixv = lambda c: c[j0]*(1-f_)+c[j0+1]*f_; g_ = math.radians(ang); out = mixv(B2); out = out if out @ A(q, 0, 0) > 0 else -out; w_ = mixv(fl)+.02; pts.append(mixv(J) + out*w_[0]*math.cos(g_) + mixv(N2)*w_[1]*math.sin(g_))
                move(o, sweep(pts, [.028]*12, 6, front))
            g = np.linspace(D[-1]*max(0, s.cut-.06), D[-1], 11); g += np.arange(11)*1e-4; f_ = g/D[-1]; move(s.shin[i], sweep(at(g), np.interp(f_, [0, .5, 1], s.lr), 16, front))
            yaw, pit = feet[i] if feet[i] is not None else (q*s.d.get("out", .5), 0); Rf = l.get("foot"); place(s.feet[i].o, an_, Rf if Rf is not None else rot("Z", yaw) @ rot("X", pit))
        if s.skirt:
            (al, Ll), (ar, Lr) = s.curves; t = np.linspace(max(.03, -z[0]/Ll+.05) if s.long else 0, s.skirtlong, 13 if s.long else 14); QL, QR = al(t*Ll), ar(t*Lr); mid = (QL+QR)/2; sp = QR-QL; g = t/max(s.cut, .01); ratio = s.seatr[1]/s.pr[0]
            _, N3, B3 = frames(mid, front); B3 = np.where((B3 @ A(1, 0, 0))[:, None] < 0, -B3, B3); r_ = np.maximum(np.interp(g, [0, .5, 1], s.pr), s.pr[0]*(1-.12*t)) + .05
            wd = np.abs((sp*B3).sum(1))/2 + r_*1.12 + .04; dp = np.abs((sp*N3).sum(1))/2 + r_*np.interp(g, [0, 1], [max(1, ratio)*1.08, 1.1]) + .08; e = np.linspace(0, 1, 20); cut = lambda q: np.concatenate([q+(np.pi-2*q)*e, np.pi+q+(np.pi-2*q)*e]) if s.open else np.linspace(0, 2*np.pi, 40, endpoint=False)
            RR = np.array([rings(mid[i], B3[i], N3[i], wd[i], dp[i], dp[i], 0, 2.6, 40, cut(s.open*min(1, i/9)))[0] for i in range(len(t))])
            deep = np.interp(t, [0, .45], [s.seatr[1]-s.d.get("seat_up", .2)+.05, s.pr[0]*1.1]); RR[:, :, 2] = np.maximum(RR[:, :, 2], (mid[:, 2]-deep)[:, None])      # it lies on the seat, not through it
            s.seat.hide_render = bool(s.long and mid[-1, 2] < H[2]-.45*sum(s.leg))      # standing, the coat hangs over it
            if s.long: q = rings(C[0], X[0], F[0], s.tr[0, 0]+.03, s.tr[0, 1]+.03, s.tr[0, 2]+.03, s.tr[0, 3], s.tp, 40, cut(0.))[0]; RR = np.concatenate([q[None], RR]); RR[1] = q*.25+RR[2]*.75 if s.tz[0] > .3 else RR[1]
            off = s.off.get("cloth")
            if off is not None and s.seat.hide_render: g = np.linspace(0, 1, len(RR))**1.4; out = RR-RR.mean(1, keepdims=True); c = (out*off).sum(2)/np.maximum(1e-9, np.linalg.norm(out, axis=2)*np.linalg.norm(off)); RR = RR+(g[:, None]*np.clip(.15+.85*c, .1, 1))[..., None]*off      # it flies behind them and clings in front
            move(s.skirt, RR.reshape(-1, 3)); w = .05
            for i, o in enumerate(s.skirthem): move(o, sweep(np.array([np.interp(np.linspace(0, 19, 41), np.arange(20), RR[-1][20*i:20*i+20, c]) for c in range(3)]).T if s.open else RR[-1][np.arange(41) % 40], [w]*41, 6, A(0, 0, 1)))
            for o, c in zip(s.slits, (0, 19, 20, 39)): move(o, sweep(RR[:, c], [.035]*14, 6, front))
        # head
        nd, tn, tl = head; Rh = rot("Z", tn) @ rot("X", nd) @ rot("Y", tl); ofs = s.pivot - A(0, 0, z[-1]+s.hip-s.d.get("legs_up", 0)); Ru = np.stack([X[-1], -F[-1], up[-1]], 1); Rh = Ru @ Rh if s.d.get("stiff") else Rh; p = C[-1] + Ru @ ofs + np.asarray(neck, float); place(s.headroot, p, Rh); s.headp, s.Rh = p, Rh
        n0, n1 = C[-1]-F[-1]*s.tr[-1, 3]-up[-1]*.25, p + Rh @ np.asarray(s.d.get("neck_in", (0, 0, .25)), float); Nk = smooth([n0, n0*.5+n1*.5 + (up[-1]*.02), n1], 9); move(s.neck, sweep(Nk, np.linspace(*s.neckr, 9), 20, F[-1], (0, 0)))
        # arms, from the chest
        zi = s.sh[1]-s.hip; g3 = lambda c: np.stack([np.interp(zi, z, c[:, i]) for i in range(3)]); arms = arms or [None, None]; hands = hands or [None, None]; s.wrists, s.elbows, s.shoulders, s.reach = [], [], [], [0., 0.]; sy = np.interp(zi, z, s.tr[:, 3]); gX, gF, gU = g3(X), g3(F), g3(up)
        for i, q in enumerate((-1, 1)):
            S = g3(C) + gX*q*s.sh[0] - gF*sy; m = arms[i] or {}; hang = (lambda r_: S + gX*(r_[0]-q*s.sh[0]) - gF*(r_[1]) + A(0, 0, 1)*(r_[2]-s.sh[1]))(s.rest(i))
            def lap(t): a_, b_ = s.hipj[i], s.knees[i]; d_ = unit(b_-a_); n_ = unit(A(0, 0, 1)-d_*d_[2]) if abs(d_[2]) < .95 else front; return a_ + (b_-a_)*t + n_*(s.pr[1]+.26)
            def goal(m):      # a point in the world, in the person's space, on the shirt, on the head, on the thigh, or simply hanging
                if "mix" in m: a_, b_, u_ = m["mix"]; ga, gb = goal(a_), goal(b_); d_ = np.linalg.norm(gb-ga); return ga + (gb-ga)*u_ + front*.12*d_*math.sin(math.pi*np.clip(u_, 0, 1))
                return inv(m["world"]) if "world" in m else np.asarray(m["to"], float) if "to" in m else on(*m["on"]) if "on" in m else p + Rh @ (np.asarray(m["head"], float)-s.pivot) if "head" in m else lap(m["lap"]) if "lap" in m else hang
            to = goal(m); s.reach[i] = max(0., float(np.linalg.norm(to-S))-sum(s.al)*1.02)*s.k if m.get("must") else 0.; h = hands[i] or {}; ref = A(0, -1, .02)
            for _ in range(5):      # a hand that would sink into the trunk or the head is moved out until it only touches
                E, W = ik(S, to, *s.al, m.get("pole", (q*.5, .8, -.4))); Q = s._clear(bend(S, E, W, n=19)); W, E = Q[-1], Q[9]
                fw = unit(R.T @ np.asarray(h["wdir"], float)) if "wdir" in h else np.asarray(h["dir"], float) if "dir" in h else unit(W-E); bk = R.T @ np.asarray(h["wback"], float) if "wback" in h else np.asarray(h.get("back", (q, .0, 0) if abs(unit(fw)[0]) < .9 else (0, 0, 1)), float)
                if abs(unit(fw) @ unit(bk)) > .97: bk = bk + A(.1, -.5, .4)
                Rq = frame3(fw, bk); s.hands[i].pose(W - unit(fw)*.06, Rq, h.get("curl", .3), h.get("spread", .25), h.get("thumb")); out = s._out(np.array(s.hands[i].pts) @ Rq.T + W, .15*s.hands[i].k, p, Rh)
                if np.linalg.norm(out) < .02: break
                to = W + out*1.08
            s.shoulders.append(S); s.elbows.append(E); s.wrists.append(W); u_ = np.linspace(0, 1, len(Q)); Q = _ease(Q, np.where(u_ < s.scut, np.interp(u_/max(s.scut, .01), [0, .5, 1], s.sr), np.interp(u_, [0, .5, 1], s.ar)) if s.sleeve else np.interp(u_, [0, .5, 1], s.ar)); D = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); at = lambda g, D=D, Q=Q: np.stack([np.interp(g, D, Q[:, c]) for c in range(3)], 1)
            if s.sleeve:
                rr = np.interp(np.linspace(0, 1, 13), [0, .5, 1], s.sr); J = at(np.linspace(0, D[-1]*s.scut, 13)); move(s.sleeve[i], sweep(J, rr, 22, ref, (1, 0))); T2, N2, B2 = frames(J, ref); a2 = np.linspace(0, 2*np.pi, 25); move(s.scuff[i], sweep(J[-1]+(rr[-1]+.02)*(np.cos(a2)[:, None]*B2[-1]+np.sin(a2)[:, None]*N2[-1]), [.07]*25, 6, T2[-1]))
            g = np.linspace(D[-1]*max(0, s.scut-.08), D[-1], 15); move(s.fore[i], sweep(at(g), np.interp(g/D[-1], [0, .5, 1], s.ar), 18, ref))
        if s.o["top"].get("collar") == "none": xs = np.linspace(-1, 1, 33)*s.d["chinline"][0]; move(s.collar, sweep([on(x, s.d["chinline"][1]+s.d["chinline"][2]*abs(x/xs[-1])**3, .05) for x in xs], [.045]*33, 6, F[-1]))
        for i, o in enumerate(s.scarf):
            zt = z[-1]+s.hip
            if i == 0: move(o, loft(np.array([[top + (X[-1]*math.sin(t) + F[-1]*math.cos(t))*(cr+.05+e*.16) + up[-1]*(.06-e*.22-dip*max(0, math.cos(t))) for t in np.linspace(0, 2*np.pi, 12, endpoint=False)] for e in (0, .3, .6, 1, 1.02, .9, .6, .3, .05)])))
            else: q = (-1, 1)[i-1]; P = [on(q*(.05+.32*v), zt-.3*(r0/.3)-v*1.15, .1)+s.off.get("cloth", 0)*A(.7, 0, .7)*v**1.5 for v in np.linspace(0, 1, 9)]; W_ = np.interp(np.linspace(0, 1, 9), [0, .15, .75, 1], [.09, .13, .26, .03]); i_ = 18; move(o, loft(rings(P, X[i_], F[i_], W_, .045, .045, 0, 2, 12)))
        if s.apron: s._apron(on, front)
        e = eyes or [{}, {}]; e = [e, e] if isinstance(e, dict) else e; base = s.d.get("eye", {})
        for i, q in enumerate((-1, 1)): v = {**base, **(e[i] or {})}; s.eyes[i].pose(**{**v, "slope": q*v.get("slope", 0)})
        s.mouth.pose(lip, curve)
        for i, o in enumerate(s.brows): b_ = brow[i] if np.ndim(brow[i]) else (brow[i], 0); o.location[2] = s.browz[i] + b_[0]; o.rotation_euler = (0, (1, -1)[i]*b_[1], 0)
        for k_, L_ in s.signs.items():
            for o in L_: o.hide_render = k_ not in signs
        if s.moustache: s.moustache.location[2] = s.mz + (.05 if lip and lip[0] in Mouth.SHAPE else 0)
        return s
    def _out(s, P, r, p, Rh):
        """the longest way any of the points P (a hand, r thick) has to go to leave the trunk and the head"""
        best = np.zeros(3)
        for q in P:
            i = int(np.argmin(np.abs(((q-s.C)*s.U).sum(1)))); d = q-s.C[i]
            if abs(d @ s.U[i]) < .3:
                w, f, b, y = s.tr[i]; x, v = d @ s.X[i], d @ s.F[i]+y; g = (abs(x/(w+r))**s.tp + abs(v/((f if v > 0 else b)+r))**s.tp)**(1/s.tp)
                if 1e-3 < g < 1: m = (s.X[i]*x + s.F[i]*v)*(1/g-1); best = m if m @ m > best @ best else best
            c = Rh.T @ (q-p) + s.pivot
            if s.face.z0 < c[2] < s.face.z1:
                w, f, b, y = s.face.row(c[2]); x, v = c[0], -(c[1]-y); g = (abs(x/(w+r))**s.face.p + abs(v/((f if v > 0 else b)+r))**s.face.p)**(1/s.face.p)
                if 1e-3 < g < 1: m = Rh @ (A(x, -v, 0)*(1/g-1)); best = m if m @ m > best @ best else best
            if hasattr(s, "noses"):
                N, R_ = s.noses; D = c-N; l = np.linalg.norm(D, axis=1)-R_-r; j = int(np.argmin(l))
                if l[j] < 0: m = Rh @ (unit(D[j]*A(1, .6, 1)+A(0, -.15, 0))*-l[j]); best = m if m @ m > best @ best else best
        return best
    def _clear(s, Q):
        """an arm keeps out of the trunk: whatever would sink into it lies on it"""
        z = s.tz; n = len(Q); D = np.zeros_like(Q); C, X, F, U = s.C, s.X, s.F, s.U
        for j in range(3, n):
            i = int(np.argmin(np.abs(((Q[j]-C)*U).sum(1)))); d = Q[j]-C[i]; w, f, b, y = s.tr[i]; r = float(np.interp(j/(n-1), [0, .5, 1], s.ar))*.8*min(1, (j-2)/5); x, v = d @ X[i], d @ F[i] + y; W, V = w+r, (f if v > 0 else b)+r
            if abs((Q[j]-C[i]) @ U[i]) > .35: continue
            q = (abs(x/W)**s.tp + abs(v/V)**s.tp)**(1/s.tp)
            if q < 1:      # out by the shorter way: to the front or the back, or to the side
                g = max(1e-6, 1-abs(x/W)**s.tp)**(1/s.tp)*V; side = max(1e-6, 1-abs(v/V)**s.tp)**(1/s.tp)*W; a, c = g-abs(v), side-abs(x); D[j] = F[i]*a*(1 if v >= 0 else -1) if a <= c*1.4 or j > n*.6 else X[i]*c*(1 if x >= 0 else -1)
        if not D.any(): return Q
        k = np.array([1, 2, 3, 2, 1])/9; S = np.stack([np.convolve(np.pad(D[:, c], 2, mode="edge"), k, "valid") for c in range(3)], 1); m = np.linalg.norm(S, axis=1) < np.linalg.norm(D, axis=1); S[m] = D[m]; S[:2] = 0; return Q+S
    def _apron(s, on, front):
        T = s.tz+s.hip; zt = T[-1]-.75*(T[-1]-s.sh[1]+.5); z0 = T[0]; (al, Ll), (ar, Lr) = s.curves; n, V = 25, []; w0 = s.sh[0]*.62; ws = np.interp(z0+.3, T, s.tr[:, 0])*.9
        for v in np.linspace(0, 1, 12): zz = zt+(z0+.25-zt)*v; w = w0+(ws-w0)*min(1, max(0, (v-.35)/.2)); V += [on(x*w, zz, .07+.07*v) for x in np.linspace(-1, 1, n)]
        lo = 1.02*max(s.seatr[1], s.pr[0]); NN = []
        for v in np.linspace(.1, .62, 10):
            QL, QR = al([v*Ll])[0], ar([v*Lr])[0]; m = (QL+QR)/2; d = unit((al([v*Ll+.05])[0]+ar([v*Lr+.05])[0])/2 - (al([v*Ll-.05])[0]+ar([v*Lr-.05])[0])/2); ref = front + A(0, 0, 1); N = unit(ref - d*(ref @ d)); NN += [N]*n; f = max((QL-m) @ N, (QR-m) @ N)
            V += [m + A(1, 0, 0)*x*ws*.98 + N*(f + (max(s.tr[0, 1]*.98-.1, lo)*(1-v*.6) + .12)*max(.05, 1-abs(x*.93)**2.6)**.5) for x in np.linspace(-1, 1, n)]
        V = np.array(V); lo = V[12*n:]                 # over the thighs, never through them
        for at, L in s.curves:
            t = np.linspace(0, .7, 30); J = at(t*L); r = np.interp(t/max(s.cut, .01), [0, .5, 1], s.pr)*np.interp(t, [0, .5], [max(1, s.seatr[1]/s.pr[0]), 1])+.16
            for _ in range(4): d = lo[:, None]-J[None]; q = np.linalg.norm(d, axis=2); k = np.argmin(q-r, axis=1); g = np.maximum(0, (r-q)[np.arange(len(lo)), k]); lo += np.array(NN)*g[:, None]
        off = s.off.get("cloth")
        if off is not None: V[12*n:] += (np.repeat(np.linspace(0, 1, 10), n)**1.4)[:, None]*A(off[0], min(0., off[1]), off[2])      # away from the legs, never into them
        move(s.apron, V); V = V.reshape(22, n, 3)
        if s.aprontile:                                # an even pattern, measured on the cloth itself
            far = lambda Q: np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])/s.aprontile; v = far(V[:, n//2]); me = s.apron.data; idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx)
            uv = np.array([[a-b, y] for row, y in zip(V, v) for q in [far(row)] for a, b in zip(q, [q[n//2]]*n)]); me.uv_layers[0].data.foreach_set("uv", uv[idx].ravel()); s.aprontile = None
        E = np.vstack([V[0], V[1:, -1], V[-1][::-1][1:], V[:-1, 0][::-1]]); move(s.apronink, sweep(E + s.F[12]*.01, [.035]*len(E), 6, (.3, -.5, .81)))
        t = np.linspace(0, 1, 9); up = s.U[-1]; tp = s.C[-1]
        for i, q in enumerate((-1, 1)): a, b = V[0][0 if i == 0 else -1], tp + s.X[-1]*q*(s.neckr[0]+.12) - s.F[-1]*(s.tr[-1, 3]+.05) + up*.06; move(s.straps[i], sweep(smooth([a, on(q*(w0+s.neckr[0]+.12)/2, (zt+T[-1])/2, .07), b], 9), [.05]*9, 6, s.F[12]))
        for i, q in enumerate((-1, 1)): zz = z0+.75; w = np.interp(zz, T, s.tr[:, 0]); move(s.straps[i+2], sweep([on(q*w*x, zz, .05) for x in np.linspace(.84, .99, 5)] + [on(q*w*x, zz, .05, True) for x in (.97, .7, .35, .0)], [.05]*9, 6, s.F[12]))
        P = smooth([(-.3, -.62), (-.16, -.28), (0, 0), (.3, .2), (.52, .06), (.34, -.12), (0, 0), (-.34, -.12), (-.52, .06), (-.3, .2), (0, 0), (.16, -.28), (.3, -.62)], 41); move(s.bow, sweep([on(x, z0+.75+y, .08, True) for x, y in P], [.045]*41, 6, s.F[12]))
    # ---------- for whoever stages a scene ----------
    def world(s, p): return s.at_ + s.R @ (np.asarray(p, float)*s.kv)
    def objects(s): return _under(s.root)

def _under(o):
    out, todo = [], list(o.children)
    while todo: c = todo.pop(); todo += c.children; out += [c] if c.type == "MESH" else []
    return out
def _ease(J, r):
    """a middle line without bends sharper than its tube is thick: there the cloth would go through itself"""
    J = J.copy()
    for _ in range(24):
        d = np.diff(J, axis=0); l = np.linalg.norm(d, axis=1); d /= l[:, None]; turn = np.arccos(np.clip((d[1:]*d[:-1]).sum(1), -1, 1))
        if (turn*r[1:-1] < .85*np.minimum(l[1:], l[:-1])).all(): break
        J[1:-1] += .5*((J[2:]+J[:-2])/2 - J[1:-1])
    return J
def _even(o):
    """a scaled part keeps an even ink line: its scale goes into the points"""
    M = np.array([v.co for v in o.data.vertices])*np.array(o.scale); o.scale = (1, 1, 1); move(o, M); bpy.context.view_layer.update()
