"""Things of Mận's world, in space. Each stands on z = 0 round its own middle and looks to -y; add("name", x, y, z, yaw, s, ...) puts it
into the place. Everything is what a home or a lane in Vietnam has; words in Vietnamese."""
from kit import *
facing = lambda a: np.array(Matrix.Rotation(math.radians(a), 3, "Z"))
WOOD, DARKWOOD, RED, STEEL = "#a8683a", "#7a4524", "#d8443c", "#c3cad0"
circle = lambda r, n=33, c=(0, 0, 0), a0=0., a1=2*np.pi: np.stack([c[0]+r*np.cos(np.linspace(a0, a1, n)), c[1]+r*np.sin(np.linspace(a0, a1, n)), np.full(n, c[2])], 1)
ring = lambda r, n=33, c=(0, 0, 0), a0=0., a1=2*np.pi: np.stack([c[0]+r*np.cos(np.linspace(a0, a1, n)), np.full(n, c[1]), c[2]+r*np.sin(np.linspace(a0, a1, n))], 1)      # standing
def add(name, /, x=0, y=0, z=0, yaw=0, s=1, **k):
    o = empty(name); place(o, (x, y, z), facing(yaw), s); globals()[name](o, **k); return o
def plate_(o, name, P, colour, y=0, w=.05, shade=1):
    """a flat shape on a wall: P is (x, z)"""
    f = obj(name, [(x, y, z) for x, z in P], [tuple(range(len(P)))], mat(colour, shade), None, 0, False, o, False)
    if w: stroke(name+" ink", [(x, y-.01, z) for x, z in list(P)+[P[0]]], w, o)
    return f
quad = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
def leaf(o, P, w, colour, line=.05):
    P = smooth(P, 12); u = np.linspace(0, 1, 12); return tube("leaf", P, np.stack([w*np.sin(np.pi*np.clip(u*.92+.06, 0, 1))**.8+.02, np.full(12, .05)], 1), mat(colour), 10, (0, 0, 1), line=line, parent=o)

# ---------- the rooms and what is built ----------
def floor(o, x0=-14, x1=14, y0=-14, y1=9, colour="#d98d66", joint="#b9694a", size=2.7, off=0.):
    x0, x1, y0, y1 = x0-size*4, x1+size*4, y0-size*16, y1+size*4       # past the walls: a camera that looks in through one sees floor, not sky
    obj("floor", [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(0, 1, 2, 3)], mat(colour, .85, cast=True), None, 0, False, o); V = []
    for v in np.arange(x0+off, x1+.01, size): V += [(v-.04, y0, .012), (v+.04, y0, .012), (v+.04, y1, .012), (v-.04, y1, .012)]
    for v in np.arange(y1, y0-.01, -size): V += [(x0, v-.04, .012), (x1, v-.04, .012), (x1, v+.04, .012), (x0, v+.04, .012)]
    obj("joints", V, [tuple(range(i, i+4)) for i in range(0, len(V), 4)], mat(joint, .85, cast=True), None, 0, False, o)
def room(o, x0=-14, x1=14, y0=-14, y1=9, h=19.5, wall="#f6e3b0", low=None, line=None, dado=6.5, ceiling="#fbf4df"):
    """four walls seen from inside only, so that the camera may stand behind any of them; low: colour of the lower part, line: of the strip above it"""
    P = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]
    for i in range(4):
        (a, b), (c, d) = P[i], P[(i+1) % 4]; m = unit(A(b-d, c-a, 0)); m = -m if m @ A((x0+x1)/2-a, (y0+y1)/2-b, 0) < 0 else m
        def face(z0, z1, colour, off): q = [A(a, b, z0)+m*off, A(c, d, z0)+m*off, A(c, d, z1)+m*off, A(a, b, z1)+m*off]; F = (0, 1, 2, 3) if np.cross(q[1]-q[0], q[2]-q[0]) @ m > 0 else (3, 2, 1, 0); obj("wall", q, [F], mat(colour, .88, None, True, True), None, 0, False, o, False)
        face(0, h, wall, 0)
        if low: face(0, dado, low, .02)
        if line: face(dado-.12, dado+.12, line, .035)
        face(0, .75, "#8d5a3a" if not low else low, .05); face(.72, .8, INK, .06)
        face(0, .06, INK, .07)
        g = lambda w, z0, z1, u: obj("corner", [A(a, b, z0)+m*.03, A(a, b, z0)+m*.03+u*w, A(a, b, z1)+m*.03+u*w, A(a, b, z1)+m*.03], [(0, 1, 2, 3)], mat(INK, 1), None, 0, False, o, False); g(.07, 0, h, unit(A(c-a, d-b, 0)))
    obj("ceiling", [(x0, y0, h), (x0, y1, h), (x1, y1, h), (x1, y0, h)], [(0, 1, 2, 3)], mat(ceiling, 1, None, True), None, 0, False, o, False)
def window(o, w=6, h=6, shutters=None, sky="day", bars=5, view="garden"):
    """z = 0 is its sill"""
    lo, hi = {"day": ("#d8f1fb", "#8fd3f4"), "night": ("#33457a", "#1b2650"), "rain": ("#c3ced6", "#8fa0ad"), "morning": ("#fff1c0", "#ffe39a")}[sky]; plate_(o, "sky", quad(-w/2, w/2, 0, h), hi, -.03, 0).data.materials[0] = mat(hi, 1, lit=True)
    plate_(o, "low sky", quad(-w/2, w/2, 0, h*.45), lo, -.04, 0).data.materials[0] = mat(lo, 1, lit=True)
    if view == "garden":
        g = {"day": "#8fc858", "night": "#2c4a4e", "rain": "#7f9f78", "morning": "#cfd977"}[sky]; x = np.linspace(-w/2, w/2, 60); top = h*.16+.28*np.abs(np.sin(x*2.1))+.2*np.sin(x*.9+1); P = [(-w/2, 0), (w/2, 0)]+[(a, b) for a, b in zip(x[::-1], top[::-1])]; f = plate_(o, "garden", P, g, -.05, 0); f.data.materials[0] = mat(g, 1, lit=True); stroke("garden line", [(a, -.06, b) for a, b in zip(x, top)], .035, o)
        t = np.linspace(0, 1, 14); c = [(w*.12+w*.2*u, h*.1+h*.75*u) for u in t]; b = .13*w*np.sin(np.pi*np.clip(t*.95+.03, 0, 1))**.7; P = [(x+a*.9, z-a*.3) for (x, z), a in zip(c, b)]+[(x-a*.9, z+a*.3) for (x, z), a in zip(c[::-1], b[::-1])]; g2 = {"day": "#6fae45", "night": "#24413f", "rain": "#66905f", "morning": "#b9c65c"}[sky]; f = plate_(o, "banana leaf", P, g2, -.07, .04); f.data.materials[0] = mat(g2, 1, lit=True); stroke("rib", [(x, -.08, z) for x, z in c], .03, o)
    elif sky != "night": [plate_(o, "cloud", [(x+a*math.cos(t), z+b*math.sin(t)) for t in np.linspace(0, 2*np.pi, 24, endpoint=False)], "#ffffff", -.05, 0) for x, z, a, b in ((-w*.12, h*.5, w*.2, h*.1), (w*.05, h*.56, w*.16, h*.12), (w*.2, h*.5, w*.14, h*.08))]
    if sky == "night" and view != "garden": [ball("star", (x*w, -.06, z*h), (.07, .02, .07), mat("#fff6cf", 1, lit=True), 8, 5, 0, o) for x, z in ((-.3, .8), (.1, .6), (.32, .85), (-.1, .9))]
    lines("bars", [((x, -.2, 0), (x, -.2, h)) for x in np.linspace(-w/2, w/2, bars+2)[1:-1]], .24, o, "#7f8c92"); lines("bar lines", [((x+q*.13, -.18, 0), (x+q*.13, -.18, h)) for x in np.linspace(-w/2, w/2, bars+2)[1:-1] for q in (-1, 1)], .045, o)
    for a, b in (((-w/2-.35, -.4, 0), (-w/2, 0, h)), ((w/2, -.4, 0), (w/2+.35, 0, h)), ((-w/2-.35, -.4, h), (w/2+.35, 0, h+.35))): box("frame", a, b, mat("#c98f58"), .07, o)
    box("sill", (-w/2-.6, -.9, -.4), (w/2+.6, 0, 0), mat("#cf9b57"), .08, o)
    if shutters: shutter(o, -w/2-.4-w*.36, w*.36, h, *shutters); shutter(o, w/2+.4, w*.36, h, *shutters)
def shutter(o, x0, w, h, colour="#3a9068", dark="#2c7a56", y=0):
    box("shutter", (x0, y-.28, -.1), (x0+w, y-.02, h+.1), mat(colour), .08, o); k = (h-.3)/2; seg = []
    for i in (0, 1):
        a = .15+i*k+.12; b = a+k-.24; box("panel", (x0+w*.16, y-.33, a), (x0+w*.84, y-.2, b), mat(dark), .06, o); seg += [((x0+w*.24, y-.36, z), (x0+w*.76, y-.36, z)) for z in np.linspace(a, b, 7)[1:-1]]
    lines("slats", seg, .05, o)
def door(o, w=6, h=13.5, colour="#3a9068", dark="#2c7a56", open=False, behind="#5b4a3e"):
    """a door of two leaves; open: the leaves lie against the wall"""
    plate_(o, "way", quad(-w/2, w/2, 0, h), behind, -.16, .08); box("lintel", (-w/2-.5, -.5, h), (w/2+.5, 0, h+.7), mat("#d9ae67"), .08, o)
    for q in (-1, 1):
        x0 = (q*w/2 if q > 0 else -w) if open else (0 if q > 0 else -w/2); q_ = empty("leaf", o); q_.location = (0, 0, .1); shutter(q_, x0+.04, w/2-.08, h-.2, colour, dark)
        if not open: ball("knob", (q*.4, -.5, h*.48), .2, mat("#e0b040"), 14, 8, .05, o)
def curtain(o, w=5.6, h=13, colour="#d8677a", pattern="flowers"):
    """a cloth in a doorway"""
    plate_(o, "way", quad(-w/2, w/2, 0, h), "#5b4a3e", -.09, .08); x = np.linspace(-w/2, w/2, 60); V = [(a, -.35-.16*math.sin(a*4.2), z) for z in (.6, h*.5, h) for a in x]; uv = [(a*1.15/2.6, z/2.6) for z in (.6, h*.5, h) for a in x]
    obj("curtain", V, [(i*60+j, i*60+j+1, (i+1)*60+j+1, (i+1)*60+j) for i in range(2) for j in range(59)], mat(colour, .86, (pattern, colour, "#fff1dc", "#f5c542")), uv, 0, True, o, False); stroke("curtain hem", [(a, -.36-.16*math.sin(a*4.2), .6) for a in x], .05, o)
    lines("folds", [((a, -.53, .6), (a, -.53, h)) for a in x if abs(math.sin(a*4.2)) > .985], .035, o); box("lintel", (-w/2-.5, -.7, h), (w/2+.5, 0, h+.6), mat("#d9ae67"), .08, o); [lines("side", [((q*w/2, -.36, .6), (q*w/2, -.36, h))], .07, o) for q in (-1, 1)]
def whitetiles(o, w=12, h=5, y=0):
    plate_(o, "splash", quad(-w/2, w/2, 0, h), "#eef6f2", -.03, .05); lines("tile joints", [((x, -.05, 0), (x, -.05, h)) for x in np.arange(-w/2+1.25, w/2, 1.25)]+[((-w/2, -.05, z), (w/2, -.05, z)) for z in np.arange(1.25, h, 1.25)], .04, o, "#a9cfc8")
def tubelight(o, w=5):
    """on a wall"""
    box("case", (-w/2, -.35, -.18), (w/2, 0, .22), mat("#e8edf0"), .06, o); tube("tube", [(-w/2+.3, -.5, 0), (w/2-.3, -.5, 0)], .17, mat("#ffffff", 1, lit=True), 14, (0, 0, 1), line=.04, parent=o); [box("cap", (q*w/2-.25, -.6, -.22), (q*w/2+.25, 0, .24), mat("#9aa5ad"), .05, o) for q in (-1, 1)]
def bulb(o, drop=1.0):
    """hangs from z = 0"""
    lines("cord", [((0, 0, 0), (0, 0, -drop))], .07, o); lathe("shade", [(.2, -drop), (.35, -drop), (.95, -drop-.75), (.9, -drop-.8)], mat("#3f7f70"), n=28, parent=o); ball("bulb", (0, 0, -drop-.9), .45, mat("#fff4b8", 1, lit=True), 16, 10, parent=o)

# ---------- kitchen ----------
def bench(o, w=16, n=5, h=5.4, d=3.6):
    """cooking bench with little doors under it"""
    box("body", (-w/2, -d, 0), (w/2, 0, h-.45), mat("#b97e47"), .08, o); box("top", (-w/2-.1, -d-.25, h-.45), (w/2+.1, 0, h), mat("#e9e4d6"), .08, o); k = w/n
    for i in range(n): a = -w/2+k*i; box("door", (a+.22, -d-.1, .6), (a+k-.22, -d+.02, h-.75), mat("#cf9558"), .065, o); ball("knob", (a+(k-.55 if i % 2 == 0 else .55), -d-.18, h*.52), (.13, .1, .3), mat(DARKWOOD), 12, 8, .045, o)
def stove(o, pot=True, steam=True):
    """gas stove of two rings"""
    box("stove", (-2.6, -1.3, 0), (2.6, 1.3, .75), mat("#5f7078"), .07, o)
    for x in (-1.25, 1.35): lathe("ring", [(.95, .75), (.95, .95), (.7, .95)], mat("#3a4348"), (x, .1, 0), 24, .05, o); ball("tap", (x, -1.38, .36), (.24, .14, .24), mat("#e8edf0"), 14, 8, .05, o)
    if pot: potlid = empty("pot", o); potlid.location = (-1.25, .1, .95); pot_(potlid, steam)
def pot_(o, steam=True, lid=True):
    lathe("pot", [(1.15, 0), (1.2, .1), (1.2, 1.5), (1.3, 1.55)], mat("#cfd6da"), n=36, parent=o)
    if lid: lathe("lid", [(1.34, 1.55), (1.3, 1.72), (.8, 1.98), (.15, 2.08)], mat("#b9c2c8"), n=36, parent=o); ball("lid knob", (0, 0, 2.25), (.26, .26, .2), mat("#3a3036"), 14, 8, .05, o)
    [tube("ear", [(q*1.2, -.3, 1.15), (q*1.62, 0, 1.15), (q*1.2, .3, 1.15)], .12, mat("#3a3036"), 10, (0, 0, 1), parent=o, line=.05) for q in (-1, 1)]
    if steam: [stroke("steam", smooth([(x, 0, 2.6), (x+.28, 0, 3.3), (x-.2, 0, 4.0), (x+.15, 0, 4.8)], 14), .05, o, "#8b98a0") for x in (-.35, .4)]
def pot(o, steam=False): pot_(o, steam)
def ricecooker(o, on=True, open=False):
    """the family's rice cooker: one switch in front, its lamp red while it cooks"""
    lathe("cooker", [(1.35, 0), (1.6, .25), (1.75, 1.2), (1.7, 2.1), (1.62, 2.3)], mat("#f4efe6"), n=40, parent=o); lathe("band", [(1.69, 1.96), (1.76, 2.05), (1.76, 2.2), (1.68, 2.28)], mat("#d8677a"), n=40, line=.04, parent=o)
    l = empty("lid", o); l.location = (0, 1.5, 2.3); g = empty("lid space", l); g.location = (0, -1.5, 0); lathe("lid", [(1.68, 0), (1.62, .28), (1.1, .62), (.4, .74), (.02, .76)], mat("#fbf8f1"), n=40, parent=g); tube("handle", smooth([(-.55, 0, .72), (-.4, 0, 1.12), (.4, 0, 1.12), (.55, 0, .72)], 9), .13, mat("#3a3036"), 12, parent=g)
    if open: l.rotation_euler = (math.radians(-75), 0, 0); lathe("rice", [(1.5, 2.2), (1.3, 2.34), (.7, 2.44), (.02, 2.46)], mat("#fffdf6"), n=30, line=.05, parent=o)
    puff("panel", wavy([(-.72, .5), (.72, .5), (.72, 1.55), (-.72, 1.55)]), .1, mat("#d9dfe2"), .05, .05, o, lambda x, z: -1.72+.18*x*x); box("switch", (-.24, -2.05, .62 if on else .72), (.24, -1.75, .86 if on else .96), mat("#e5533f"), .05, o)
    ball("lamp cook", (-.3, -1.86, 1.25), (.13, .07, .13), mat("#ff4a35" if on else "#7d4a42", 1, lit=on), 12, 8, .035, o); ball("lamp warm", (.3, -1.86, 1.25), (.13, .07, .13), mat("#6f8f62" if on else "#7be05a", 1, lit=not on), 12, 8, .035, o)
    [tube("ear", [(q*1.7, -.35, 1.7), (q*2.05, 0, 1.7), (q*1.7, .35, 1.7)], .14, mat("#3a3036"), 10, (0, 0, 1), parent=o, line=.05) for q in (-1, 1)]
def bottle(o, colour="#7a3a22", cap=RED, label="#f3dfb0"):
    lathe("bottle", [(.42, 0), (.45, .1), (.45, 1.35), (.2, 1.85), (.18, 2.25)], mat(colour), n=24, parent=o, line=.06); lathe("cap", [(.22, 2.25), (.22, 2.55), (.02, 2.57)], mat(cap), n=20, parent=o, line=.05); lathe("label", [(.47, .4), (.47, 1.15)], mat(label), n=24, parent=o, line=.03)
def jar(o, inside="#f2e6c8", cap="#3f7fc0", r=.55, h=1.4):
    lathe("glass", [(r*.92, 0), (r, .1), (r, h*.85), (r*.86, h)], mat("#dcedf0"), n=26, parent=o, line=.06); lathe("inside", [(r*1.01, .12), (r*1.01, h*.6)], mat(inside), n=26, parent=o, line=.03); lathe("cap", [(r*.95, h), (r*.95, h+.3), (.02, h+.32)], mat(cap), n=26, parent=o, line=.05)
def thermos(o):
    lathe("thermos", [(.72, 0), (.78, .15), (.78, 2.6), (.62, 3.0), (.55, 3.05)], mat("#e2523f"), n=30, parent=o); lathe("foot", [(.8, 0), (.8, .3)], mat("#c3cad0"), n=30, line=.04, parent=o); lathe("cup", [(.56, 3.05), (.54, 3.75), (.4, 3.85), (.02, 3.87)], mat("#c3cad0"), n=26, parent=o); tube("handle", smooth([(.72, 0, 2.5), (1.25, 0, 2.2), (1.25, 0, 1.2), (.76, 0, .9)], 11), .11, mat("#3a3036"), 10, parent=o)
    for i in range(5): t = i*2*np.pi/5; ball("petal", (.26*math.cos(t), -.78, 1.55+.26*math.sin(t)), (.2, .05, .2), mat("#ffd9a8"), 10, 6, 0, o)
    ball("heart", (0, -.82, 1.55), (.15, .05, .15), mat("#f5c542"), 10, 6, 0, o)
def cupboard(o, w=7, h=13, d=3.2, cover=True):
    """dish cupboard: bowls above, wire doors, wooden doors"""
    t = .35; m = mat(WOOD); box("back", (-w/2, -.2, 0), (w/2, 0, h), mat("#7a4c28"), .06, o); [box("side", (q*w/2-(t if q > 0 else 0), -d, 0), (q*w/2+(0 if q > 0 else t), 0, h), m, .08, o) for q in (-1, 1)]
    for z in (0, 4.2, 8.2, 10.4, h-t): box("shelf", (-w/2, -d, z), (w/2, 0, z+t), m, .08, o)
    for q in (-1, 1): x0, x1 = (0.05, w/2-t) if q > 0 else (-w/2+t, -.05); box("low door", (x0, -d-.05, t), (x1, -d+.1, 4.2), mat("#a0622f"), .07, o); box("wire door", (x0, -d-.05, 4.55), (x1, -d+.1, 8.2), m, .07, o); plate_(o, "wire", quad(x0+.3, x1-.3, 4.85, 7.9), "#cfc69c", -d-.07, .05); lines("net", [((a, -d-.09, 4.85), (a, -d-.09, 7.9)) for a in np.arange(x0+.6, x1-.3, .32)]+[((x0+.3, -d-.09, b), (x1-.3, -d-.09, b)) for b in np.arange(5.15, 7.9, .32)], .022, o, "#7d7752"); ball("knob", (q*.35, -d-.16, 2.4), .13, mat("#e0b040"), 12, 8, .045, o); ball("knob", (q*.35, -d-.16, 6.3), .13, mat("#e0b040"), 12, 8, .045, o)
    for i in range(3): bowl_(o, (-w*.27+i*w*.27, -d*.55, 10.75), .82)
    for i in range(5): lathe("plate", [(.02, 0), (.85, .0), (.9, .12)], mat("#f2f6f8"), n=26, line=.05, parent=o).matrix_basis = Matrix.Translation((-w*.34+i*w*.17, -d*.5, 9.45)) @ Matrix.Rotation(math.radians(82), 4, "X")
    if cover: g = empty("cover", o); g.location = (0, -d*.5, h); foodcover(g)
def bowl_(o, c, r=.8, colour="#f6fafc", band="#3f7fc0", rice=None):
    c = np.asarray(c, float); lathe("bowl", [(r*.42, 0), (r*.45, .1), (r*.85, .45*r+.1), (r, .8*r), (r*.95, .82*r), (r*.8, .5*r)], mat(colour), tuple(c), 30, .055, o); stroke("bowl band", circle(r*.94, 33, (c[0], c[1], c[2]+.62*r)), .045, o, band)
    if rice: ball("rice", (c[0], c[1], c[2]+.78*r), (r*.88, r*.88, r*.42), mat(rice), 20, 10, .045, o)
def bowl(o, rice=None): bowl_(o, (0, 0, 0), .8, rice=rice)
def foodcover(o, r=2.5):
    """pink net cover against flies"""
    f = lambda q: [(r*math.cos(a)*q, r*.95*math.sin(a)*q) for a in np.linspace(0, np.pi/2-.01, 12)]; lathe("cover", f(1), mat("#ee7f9d"), n=44, parent=o); lathe("rim", [(r+.05, -.05), (r+.15, .1), (r+.02, .25)], mat("#f8c6d4"), n=44, line=.06, parent=o)
    for i in range(12): t = i*np.pi/6; stroke("rib", [(x*math.cos(t), x*math.sin(t), z) for x, z in f(1.012)], .028, o, "#c9486e")
    for i in (3, 6, 8): x, z = f(1.012)[i]; stroke("hoop", circle(x, 45, (0, 0, z)), .028, o, "#c9486e")
    ball("knob", (0, 0, r*.95+.15), .26, mat("#f8c6d4"), 14, 8, .05, o)
def ladles(o):
    """two bamboo sieves and a pan on a rail, on the wall; z = 0 is the rail"""
    tube("rail", [(-3.6, -.35, 0), (3.6, -.35, 0)], .09, mat("#6d747b"), 10, (0, 0, 1), parent=o)
    for x, r in ((-2.5, 1.15), (.1, 1.4)):
        c = (x, -.35, -r-.45); lines("string", [((x, -.35, 0), (x, -.35, -.5))], .05, o); lathe("sieve", [(r, 0), (r, .22), (r*.86, .3), (.02, .3)], mat("#dcae62"), n=36, parent=o).matrix_basis = Matrix.Translation(c) @ Matrix.Rotation(math.radians(90), 4, "X"); lines("weave", [((x+a, -.68, c[2]-math.sqrt(max(0, (r*.84)**2-a*a))), (x+a, -.68, c[2]+math.sqrt(max(0, (r*.84)**2-a*a)))) for a in np.linspace(-r*.7, r*.7, 7)]+[((x-math.sqrt(max(0, (r*.84)**2-a*a)), -.68, c[2]+a), (x+math.sqrt(max(0, (r*.84)**2-a*a)), -.68, c[2]+a)) for a in np.linspace(-r*.7, r*.7, 7)], .035, o, "#8a5f2a"); stroke("rim", ring(r*.86, 33, (c[0], -.67, c[2])), .04, o)
    c = (2.7, -.35, -2.6); box("pan handle", (2.5, -.5, -1.6), (2.9, -.25, -.1), mat("#3a3a44"), .06, o); lathe("pan", [(1.05, 0), (1.05, .3), (.9, .3), (.02, .2)], mat("#4a4a55"), n=34, parent=o).matrix_basis = Matrix.Translation(c) @ Matrix.Rotation(math.radians(90), 4, "X"); stroke("pan rim", ring(.86, 33, (c[0], -.66, c[2])), .04, o)
def leafhat(o, wall=True):
    """a leaf hat; on a wall it hangs flat, else it lies"""
    q = empty("hat", o); 
    if wall: q.matrix_basis = Matrix.Translation((0, -.15, 0)) @ Matrix.Rotation(math.radians(72), 4, "X")
    lathe("hat", [(2.3, 0), (2.28, .1), (.07, 1.75), (.02, 1.78)], mat("#ead08a"), n=44, parent=q); [stroke("hat ring", circle(2.3*(1-u)+.03, 45, (0, 0, .1+1.65*u)), .03, q, "#8a6a2c") for u in (.22, .45, .7)]
def meal(o, seats=True):
    """the family's tray on its mat, on the floor"""
    box("mat", (-5.2, -3.6, 0), (5.2, 3.6, .08), mat("#e6c878"), .06, o); lines("mat lines", [((-5.2, y, .1), (5.2, y, .1)) for y in np.linspace(-3.2, 3.2, 9)], .035, o, "#b98f3f"); [box("mat edge", (q*5.2-.25, -3.6, .02), (q*5.2+.25, 3.6, .11), mat("#d8443c"), .05, o) for q in (-1, 1)]
    g = empty("tray", o); g.location = (0, 0, .1); lathe("tray", [(2.3, 0), (2.75, .32), (2.8, .36), (2.2, .1), (.02, .1)], mat("#cfd6da"), n=44, parent=g)
    lathe("dish", [(.6, .12), (1.0, .32), (1.02, .36), (.5, .22), (.02, .2)], mat("#f6fafc"), (-1.1, .7, 0), 28, .05, g); [ball("pork", (-1.1+x, .7+y, .42), (.3, .26, .2), mat("#b4582e"), 12, 8, .045, g) for x, y in ((-.35, .1), (.25, .3), (.1, -.3), (-.1, .0))]
    lathe("dish", [(.6, .12), (1.0, .32), (1.02, .36), (.5, .22), (.02, .2)], mat("#f6fafc"), (1.1, .85, 0), 28, .05, g); [leaf(g, [(1.1+.6*math.cos(t), .85+.5*math.sin(t), .32), (1.1, .85, .7), (1.1-.6*math.cos(t+.5), .85-.5*math.sin(t+.5), .36)], .22, c, .04) for t, c in ((0, "#5fa544"), (1.1, "#7dba4c"), (2.2, "#4f9139"))]
    bowl_(g, (0, -.35, .1), .95, band="#d8443c"); lathe("soup", [(.8, .72), (.02, .74)], mat("#e9b95a"), (0, -.35, .1), 26, .03, g); [ball("tomato", (x, -.35+y, .88), (.2, .2, .09), mat("#e5533f"), 10, 6, .03, g) for x, y in ((-.3, .1), (.25, -.2), (.2, .3))]
    lathe("sauce dish", [(.3, .12), (.45, .3), (.4, .28), (.02, .2)], mat("#f6fafc"), (0, 1.45, 0), 20, .04, g); lathe("fish sauce", [(.36, .27), (.02, .275)], mat("#a8552a"), (0, 1.45, 0), 20, 0, g)
    if seats: [(bowl_(g, (x, y, .1), .62, rice="#fffdf6"), lines("chopsticks", [((x+.75, y-.5+d, .34), (x+.95, y+.6+d, .5)) for d in (0, .1)], .09, g, "#b9793f")) for x, y in ((-1.9, -.7), (1.6, -.9), (-.95, -1.75), (.6, -1.9))]
def table(o, w=6, d=3.4, h=4.8, colour=WOOD, drawer=False):
    box("top", (-w/2, -d/2, h-.35), (w/2, d/2, h), mat(colour), .08, o); [box("leg", (x-.2, y-.2, 0), (x+.2, y+.2, h-.35), mat(DARKWOOD), .07, o) for x in (-w/2+.4, w/2-.4) for y in (-d/2+.4, d/2-.4)]; box("apron", (-w/2+.4, -d/2+.3, h-1.3), (w/2-.4, -d/2+.45, h-.35), mat(colour), .06, o)
    if drawer: box("drawer", (-w*.25, -d/2+.15, h-1.25), (w*.25, -d/2+.35, h-.42), mat("#c98f58"), .06, o); ball("knob", (0, -d/2+.05, h-.85), .14, mat("#e0b040"), 12, 8, .045, o)
def stool(o, colour="#2f7fc0", h=2.6):
    """low plastic stool of every tea stall"""
    m = mat(colour); puff("seat", wavy([(-1, -1), (1, -1), (1, 1), (-1, 1)], 6), .22, m, .08, .07, o).matrix_basis = Matrix.Translation((0, 0, h-.15)) @ Matrix.Rotation(math.radians(90), 4, "X")
    for x in (-1, 1):
        for y in (-1, 1): tube("leg", [(x*.8, y*.8, h-.2), (x*1.05, y*1.05, .02)], [(.26, .16), (.2, .13)], m, 12, line=.06, parent=o, cap=(0, 0))
    [box("rail", (-.85 if a else x-.06, x-.06 if a else -.85, h-.85), (.85 if a else x+.06, x+.06 if a else .85, h-.3), m, .05, o) for a in (0, 1) for x in (-.86, .86)]
def chair(o, colour="#a8683a", h=3.0):
    box("seat", (-1.2, -1.2, h-.3), (1.2, 1.2, h), mat(colour), .08, o); [box("leg", (x-.16, y-.16, 0), (x+.16, y+.16, h-.3 if y < 0 else h+3.6), mat(DARKWOOD), .07, o) for x in (-1, 1) for y in (-1, 1)]; [box("slat", (-1, .9, z), (1, 1.08, z+.6), mat(colour), .06, o) for z in (h+1.2, h+2.7)]

# ---------- living room ----------
def board(o, text="ĐỨC LƯU QUANG", w=9.5, h=2.3):
    """lacquered board with golden words, on the wall"""
    box("board", (-w/2, -.35, -h/2), (w/2, 0, h/2), mat("#8e1f1c"), .08, o); box("board in", (-w/2+.25, -.4, -h/2+.25), (w/2-.25, -.2, h/2-.25), mat("#c4302a"), .05, o); words(text, 1.35, "#ffd45e", o, (0, -.45, 0), w-1); [tube("scroll", smooth([(q*w/2, -.18, h*.5), (q*(w/2+.55), -.18, h*.25), (q*(w/2+.55), -.18, -h*.25), (q*w/2, -.18, -h*.5)], 9), [(.2, .16)]*9, mat("#d9a441"), 12, parent=o, line=.06) for q in (-1, 1)]
def clock(o, hour=9, minute=10):
    """long pendulum clock; z = 0 is its middle"""
    P = [(-1.35, 3.2), (0, 3.9), (1.35, 3.2), (1.35, -2.8), (0, -3.7), (-1.35, -2.8)]; n = len(P); prism("clock", [(x, y, z) for y in (-.7, 0) for x, z in P], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)], mat("#8a4a25"), .08, o)
    lathe("face", [(1.05, 0), (1.05, .1), (.02, .1)], mat("#fff8e6"), n=36, line=.07, parent=o).matrix_basis = Matrix.Translation((0, -.7, 1.8)) @ Matrix.Rotation(math.radians(90), 4, "X"); lines("ticks", [((.82*math.sin(t), -.83, 1.8+.82*math.cos(t)), (.95*math.sin(t), -.83, 1.8+.95*math.cos(t))) for t in np.arange(12)*np.pi/6], .06, o)
    for t, r, w in ((np.pi*2*(hour % 12+minute/60)/12, .5, .12), (np.pi*2*minute/60, .8, .08)): lines("hand", [((0, -.86, 1.8), (r*math.sin(t), -.86, 1.8+r*math.cos(t)))], w, o)
    box("glass", (-.85, -.76, -2.3), (.85, -.6, .3), mat("#4d2914"), .06, o); lines("rod", [((0, -.82, .2), (.12, -.82, -1.3))], .08, o, "#f0c14b"); ball("bob", (.14, -.85, -1.55), (.38, .1, .38), mat("#f5c542"), 20, 10, .055, o)
def altar(o, incense=True):
    """the ancestors' altar: carved cupboard, incense bowl, candles, flowers, fruit; no portrait"""
    w, d, h = 10.6, 3.6, 9; m, dk, lt = mat("#8a4326"), mat("#6d321b"), mat("#a55a32")
    box("body", (-w/2+.4, -d, .5), (w/2-.4, 0, h-1.2), m, .09, o); box("foot", (-w/2+.2, -d-.1, 0), (w/2-.2, 0, .7), dk, .08, o); box("frieze", (-w/2+.1, -d-.15, h-1.4), (w/2-.1, 0, h-.4), m, .08, o); box("top", (-w/2-.3, -d-.45, h-.4), (w/2+.3, 0, h), lt, .09, o)
    x = np.linspace(-w/2+.4, w/2-.4, 60); stroke("gold waves", [(a, -d-.2, h-.95+.16*math.sin(a*4)) for a in x], .07, o, "#f0c14b")
    for i in range(3):
        a = -w/2+.75+i*(w-1.5)/3; b = a+(w-1.5)/3; box("door", (a+.12, -d-.1, 1.1), (b-.12, -d+.05, h-1.7), lt, .07, o); c = (a+b)/2; plate_(o, "diamond", [(c, 2.2), (c+.75, 3.3), (c, 4.4), (c-.75, 3.3)], "#c0713f", -d-.12, .05)
        plate_(o, "medal", [(c+.62*math.cos(t), 5.9+.8*math.sin(t)) for t in np.linspace(0, 2*np.pi, 28, endpoint=False)], "#e8b444", -d-.12, .055); plate_(o, "medal in", [(c+.32*math.cos(t), 5.9+.45*math.sin(t)) for t in np.linspace(0, 2*np.pi, 20, endpoint=False)], "#a55a32", -d-.14, .04)
    P = wavy([(-2.6, 0), (2.6, 0), (2.75, 2.4), (1.9, 3.1), (1.4, 4.4), (0, 4.8), (-1.4, 4.4), (-1.9, 3.1), (-2.75, 2.4)], 5); q = puff("throne", P, .3, m, .06, .085, o); q.location = (0, -.4, h); q = puff("throne in", [(x_*.76, z*.8+.25) for x_, z in P], .12, mat("#c4302a"), .03, .055, o); q.location = (0, -.62, h); stroke("gold cloud", [(a, -.74, h+2.4+.25*math.sin(a*2.2)) for a in np.linspace(-1.3, 1.3, 30)], .07, o, "#f0c14b")
    bowl_(o, (0, -2.0, h), .95, band="#3f7fc0"); 
    if incense: lines("incense", [((a, -2.0, h+.7), (a*2.1, -2.0+b, h+2.5)) for a, b in ((-.2, .1), (0, -.1), (.2, .1))], .06, o, "#b8432f"); [ball("glow", (a*2.1, -2.0+b, h+2.55), .07, mat("#ff7a3a", 1, lit=True), 8, 6, 0, o) for a, b in ((-.2, .1), (0, -.1), (.2, .1))]; [stroke("smoke", smooth([(a*2.1, -2, h+2.7), (a*2+.25, -2, h+3.5), (a*2-.2, -2, h+4.3), (a*2+.2, -2, h+5.2)], 14), .045, o, "#fff6e0") for a in (-.2, .2)]
    for q in (-1, 1): lathe("candlestick", [(.5, 0), (.45, .15), (.15, .4), (.15, .8), (.42, 1.0)], mat("#e0a93a"), (q*3.9, -2, h), 22, .055, o); lathe("candle", [(.24, 1.0), (.24, 2.6), (.02, 2.62)], mat("#d8352e"), (q*3.9, -2, h), 18, .055, o); ball("flame", (q*3.9, -2, h+2.95), (.15, .15, .34), mat("#ffc43a", 1, lit=True), 12, 8, .045, o)
    lathe("vase", [(.4, 0), (.6, .5), (.55, .9), (.28, 1.3), (.42, 1.55)], mat("#f4f8fa"), (-2.3, -2.1, h), 24, .06, o); stroke("vase band", circle(.62, 25, (-2.3, -2.1, h+.6)), .05, o, "#3f7fc0"); [(lines("stem", [((-2.3, -2.1, h+1.4), (-2.3+a, -2.1+b, h+2.2+c))], .06, o, "#4f9139"), ball("daisy", (-2.3+a, -2.1+b, h+2.3+c), (.46, .46, .34), mat("#f7b32b"), 14, 8, .055, o), ball("daisy eye", (-2.3+a, -2.35+b, h+2.42+c), (.18, .2, .15), mat("#a8552a"), 10, 6, 0, o)) for a, b, c in ((-.55, 0, 0), (0, -.1, .35), (.55, 0, .05))]
    g = empty("fruit", o); g.location = (2.2, -2.1, h); fruits(g)
def fruits(o):
    """five fruits on a dish with a foot"""
    lathe("dish", [(.5, 0), (.3, .2), (.3, .4), (1.15, .75), (1.2, .85), (.02, .7)], mat("#f4f8fa"), n=30, line=.06, parent=o); [tube("banana", smooth([(x-.95+i*.1, -.35, .95), (x-.2, -.62-.1*i, .82+.05*i), (x+.75-i*.1, -.3, 1.05+.1*i)], 9), [.1, .2, .24, .25, .25, .24, .2, .14, .08], mat("#f5cf3e"), 12, (0, 0, 1), line=.055, parent=o) for i, x in enumerate((0, 0, 0))]
    [ball("fruit", p, r, mat(c), 18, 10, .06, o) for p, r, c in (((-.45, .25, 1.3), .48, "#e5533f"), ((.5, .2, 1.3), .5, "#f09a2e"), ((0, .35, 1.85), .46, "#8cbf52"))]
def sofa(o, w=12.6):
    """carved wooden sofa with two cushions; the seat is 3 high, 3.6 deep"""
    m, dk = mat("#a05a2c"), mat("#7e4220"); d = 4.2; h = 3.0; box("seat", (-w/2+.5, -d, h-.6), (w/2-.5, -.3, h), m, .09, o); box("front", (-w/2+.5, -d-.05, h-1.5), (w/2-.5, -d+.2, h-.6), dk, .07, o); x = np.linspace(-w/2+.8, w/2-.8, 70); stroke("front wave", [(a, -d-.1, h-1.05+.14*math.sin(a*3.4)) for a in x], .05, o, "#d8a05a")
    top = lambda a: 7.0+1.15*np.exp(-(a/1.9)**2)+.25*np.cos(a*2*np.pi/w*2); x = np.linspace(-w/2+.4, w/2-.4, 61); T = [(a, top(a)) for a in x]; box("back rail", (-w/2+.4, -.55, h), (w/2-.4, -.1, h+.7), m, .07, o)
    P = [(a, z-1.0) for a, z in T]+[(a, z) for a, z in T[::-1]]; q = puff("back top", P, .34, m, .06, .085, o); q.location = (0, -.32, 0); 
    for a in np.linspace(-w/2+.75, w/2-.75, 17): 
        if abs(a) > 1.05: box("baluster", (a-.13, -.42, h+.6), (a+.13, -.22, top(a)-.9), dk, .05, o)
    q = puff("medal", [(1.05*math.cos(t), 5.2+1.55*math.sin(t)) for t in np.linspace(0, 2*np.pi, 32, endpoint=False)], .3, m, .06, .075, o); q.location = (0, -.35, 0); [leaf(o, [(0, -.62, 4.3), (b*.45, -.66, 5.1), (b*.8, -.62, 5.9)], .24, "#d8a05a", .045) for b in (-1, 0, 1)]
    for q in (-1, 1):
        [box("post", (q*(w/2-.3)-.32, y-.32, 0), (q*(w/2-.3)+.32, y+.32, z), dk, .08, o) for y, z in ((-d+.2, 5), (-.35, 7.3))]; tube("arm", smooth([(q*(w/2-.3), -.3, 5.6), (q*(w/2-.3), -2.4, 5.35), (q*(w/2-.3), -d-.1, 5.2)], 11), [(.42, .26)]*10+[(.52, .4)], m, 16, (0, 0, 1), parent=o)
    for q, c in ((-1, "#c4433a"), (1, "#2f8f83")): cushion(o, (q*w*.3, -1.35, h+1.35), c)
def cushion(o, p, colour):
    g = empty("cushion", o); g.matrix_basis = Matrix.Translation(p) @ Matrix.Rotation(math.radians(-14), 4, "X"); n = 40; t = np.linspace(0, 2*np.pi, n, endpoint=False); k = 1/np.maximum(np.abs(np.cos(t)), np.abs(np.sin(t)))**.72; lens("cushion", np.stack([1.3*k*np.cos(t), 1.3*k*np.sin(t)], 1), (0, 0), .55, mat(colour), .08, g)
    [ball("petal", (.36*math.cos(a), -.55, .36*math.sin(a)), (.3, .08, .3), mat("#fff1dc"), 12, 6, .035, g) for a in np.arange(5)*2*np.pi/5+.3]; ball("heart", (0, -.62, 0), (.18, .08, .18), mat("#f5c542"), 10, 6, .03, g)
def teatable(o, w=7.4, d=3.6, h=2.5, sweets=True):
    """low table, its top is 2.5 high"""
    m, dk = mat("#a05a2c"), mat("#7e4220"); box("top", (-w/2, -d/2, h-.4), (w/2, d/2, h), m, .085, o); box("glass", (-w/2+.4, -d/2+.35, h), (w/2-.4, d/2-.35, h+.03), mat("#cfe6ea"), .04, o); box("under", (-w/2+.35, -d/2+.3, h-1.0), (w/2-.35, d/2-.3, h-.4), dk, .06, o); [tube("leg", smooth([(q*(w/2-.55), y, h-.6), (q*(w/2-.3), y*1.06, h*.45), (q*(w/2-.5), y, .15), (q*(w/2-.35), y, .1)], 9), [.34, .36, .34, .3, .26, .24, .24, .26, .28], dk, 14, parent=o, line=.075) for q in (-1, 1) for y in (-d/2+.55, d/2-.55)]
    if sweets: g = empty("sweets", o); g.location = (-1.5, 0, h+.03); candies(g); g = empty("tea", o); g.location = (1.7, 0, h+.03); teaset(g)
def candies(o):
    """lacquer tray of sweets in its parts"""
    lathe("tray", [(1.5, 0), (1.65, .3), (1.6, .36), (1.45, .12), (.02, .12)], mat("#a82a24"), n=40, line=.07, parent=o); C = ["#e5533f", "#f5c542", "#5fa544", "#fbe6c2", "#e88fb0", "#8a5a34"]
    [lines("part", [((0, 0, .24), (1.45*math.cos(t), 1.45*math.sin(t), .24))], .06, o) for t in np.arange(6)*np.pi/3]; r = np.random.default_rng(4)
    for i in range(6):
        for k in range(5): t = i*np.pi/3+r.uniform(.2, .85); q = r.uniform(.5, 1.25); ball("sweet", (q*math.cos(t), q*math.sin(t), .26), (.2, .15, .13), mat(C[i]), 10, 6, .035, o)
def teapot(o, colour="#f4f8fa"):
    ball("teapot", (0, 0, .75), (.95, .95, .72), mat(colour), 28, 16, .065, o); lathe("foot", [(.55, 0), (.6, .12)], mat(colour), n=24, line=.04, parent=o); lathe("lid", [(.5, 1.32), (.42, 1.48), (.02, 1.56)], mat(colour), n=22, line=.05, parent=o); ball("knob", (0, 0, 1.68), .13, mat("#3f7fc0"), 10, 6, .04, o); tube("spout", smooth([(.8, 0, .6), (1.25, 0, .85), (1.5, 0, 1.35)], 9), np.linspace(.26, .12, 9), mat(colour), 12, parent=o, line=.055); tube("handle", smooth([(-.82, 0, 1.05), (-1.4, 0, 1.15), (-1.35, 0, .5), (-.85, 0, .4)], 11), .1, mat(colour), 10, parent=o, line=.05)
    stroke("blue wave", [(a, -math.sqrt(max(0, .96-(a/1.0)**2))*.97, .75+.13*math.sin(a*6)) for a in np.linspace(-.6, .6, 20)], .05, o, "#3f7fc0")
def cup(o, tea="#c58a3c", r=.38): lathe("cup", [(r*.6, 0), (r*.95, .3), (r, .55), (r*.88, .5), (.02, .42)], mat("#f4f8fa"), n=20, line=.045, parent=o); lathe("tea", [(r*.84, .47), (.02, .48)], mat(tea), n=20, line=0, parent=o)
def teaset(o): g = empty("pot", o); g.location = (.2, .35, 0); g.scale = (.85,)*3; teapot(g); [(lambda e: (setattr(e, "location", (x, y, 0)), cup(e)))(empty("cup", o)) for x, y in ((-1.0, -.6), (-.1, -.85), (.85, -.7))]
def glass(o, colour="#c98a35", ice=True):
    """iced tea"""
    lathe("glass", [(.3, 0), (.4, .95), (.36, .95)], mat("#dff0f3"), n=20, line=.05, parent=o); lathe("tea", [(.315, .08), (.385, .75), (.02, .77)], mat(colour), n=20, line=0, parent=o); 
    if ice: [box("ice", (x-.11, y-.11, .68), (x+.11, y+.11, .88), mat("#f4fbfd"), .025, o) for x, y in ((-.12, -.08), (.12, .08))]
def vase(o, tall=4.6):
    """big blue and white vase"""
    k = tall/4.6; lathe("vase", [(1.0*k, 0), (1.05*k, .15*k), (1.75*k, 1.9*k), (1.6*k, 2.9*k), (.8*k, 3.8*k), (.75*k, 4.2*k), (1.05*k, 4.6*k), (.9*k, 4.62*k), (.6*k, 4.2*k)], mat("#f4f8fa"), n=40, parent=o, line=.085); [stroke("band", circle(r*k*1.01, 41, (0, 0, z*k)), .06, o, "#2f66b1") for r, z in ((1.12, .35), (1.62, 2.75), (.78, 4.0))]
    stroke("wave", [(1.76*k*math.sin(t), -1.76*k*math.cos(t), (1.75+.45*math.sin(t*4))*k) for t in np.linspace(-1.4, 1.4, 50)], .08, o, "#2f66b1"); [stroke("curl", [(1.75*k*math.sin(t), -1.75*k*math.cos(t), z) for t, z in zip(a+.18*np.cos(np.linspace(0, 5, 16)), 1.15*k+.22*np.sin(np.linspace(0, 5, 16)))], .05, o, "#2f66b1") for a in (-.8, 0, .8)]
def blossoms(o, P, r=.3, colour="#f08db0", n=0):
    """little flowers of five petals at the points P, all in one mesh"""
    V, F, V2, F2 = [], [], [], []; g = np.random.default_rng(n)
    for p in P:
        t0 = g.uniform(0, 1.2); q = r*g.uniform(.8, 1.15); f = unit(A(g.uniform(-.6, .6), -1, g.uniform(-.2, .6))); a = unit(np.cross(f, A(0, 0, 1))); b = np.cross(a, f); t = np.linspace(0, 2*np.pi, 30, endpoint=False); e = q*(.62+.38*np.abs(np.cos((t-t0)*2.5))); i = len(V); V += [p+a*x*math.cos(s)+b*x*math.sin(s) for x, s in zip(e, t)]+[np.asarray(p)+f*q*.2]; F += [(i+j, i+(j+1) % 30, i+30) for j in range(30)]
        i = len(V2); V2 += [p+f*q*.3+a*q*.24*math.cos(s)+b*q*.24*math.sin(s) for s in t[::5]]; F2 += [tuple(range(i, i+6))]
    obj("blossom", V, F, mat(colour), None, .045, False, o, False); obj("blossom heart", V2, F2, mat("#f9d04a", 1), None, 0, False, o, False)
_last = []
def branch(o, base, seed=2, k=1., n=40):
    """a branch of peach blossom from `base` upwards"""
    g = np.random.default_rng(seed); base = np.asarray(base, float); tips = []
    def grow(p, d, L, r, depth):
        q = p+d*L; m = p+d*L*.5+A(g.uniform(-.25, .25), g.uniform(-.2, .2), .1)*L*.4; S = smooth([p, m, q], 7); tube("twig", S, np.linspace(r, r*.6, 7), mat("#6b4030"), 8, line=.05, parent=o); tips.extend([S[4], S[6]] if depth else [])
        if depth < 3:
            for i in range(2+(depth == 0)): e = unit(d+A(g.uniform(-.9, .9), g.uniform(-.6, .4), g.uniform(-.1, .6))); grow(S[3+i], e, L*.72, r*.62, depth+1)
    grow(base, unit(A(.12, -.05, 1)), 2.6*k, .2*k, 0); T = np.array(tips); T = T[g.permutation(len(T))[:n]]; _last.append(T); blossoms(o, T+g.uniform(-.12, .12, T.shape)*k, .34*k**.5, "#f08db0", seed); [leaf(o, [t, t+A(.15, -.1, .3)*k, t+A(.3, -.1, .55)*k], .12*k, "#7dba4c", .035) for t in T[::7]]
def peachvase(o): vase(o); branch(o, (0, 0, 4.0), 5, 1.15, 46)
def peach(o):
    """peach tree in a pot, for Tết"""
    lathe("pot", [(1.1, 0), (1.5, 1.6), (1.65, 1.6), (1.65, 1.95), (1.3, 1.95)], mat("#c4433a"), n=32, parent=o); lathe("soil", [(1.35, 1.8), (.02, 1.85)], mat("#6b4030"), n=24, line=0, parent=o); branch(o, (0, 0, 1.7), 9, 1.5, 60); T = _last[-1]; [(box("lucky money", (x-.22, y-.3, z-1.2), (x+.22, y-.25, z-.5), mat("#d8352e"), .045, o), lines("thread", [((x, y-.27, z-.5), (x, y-.1, z))], .04, o)) for x, y, z in T[3:8]]
def armchair(o, colour="#7d8f6a"):
    """soft armchair; seat 2.9 high, 3 deep"""
    m, dk = mat(colour), mat("#68795a"); k = lambda P, e=6: wavy(P, e); box("base", (-2.4, -1.9, .5), (2.4, 1.8, 1.7), dk, .08, o); q = puff("seat", k([(-1.75, -.5), (1.75, -.5), (1.75, .5), (-1.75, .5)]), 3.0, m, .16, .085, o); q.location = (0, -.4, 2.3); q = puff("back", k([(-2.0, 0), (2.0, 0), (2.05, 3.8), (-2.05, 3.8)]), .9, m, .2, .085, o); q.location = (0, 1.5, 2.2); [(lambda q_: setattr(q_, "location", (s*2.15, -.2, 1.5)))(puff("arm", k([(-.42, 0), (.42, 0), (.5, 2.4), (-.5, 2.4)]), 3.4, m, .16, .085, o)) for s in (-1, 1)]; [box("foot", (x-.2, y-.2, 0), (x+.2, y+.2, .5), mat(DARKWOOD), .06, o) for x in (-2, 2) for y in (-1.5, 1.4)]
def tv(o, w=7.2, h=4.2, on=True, cabinet=True):
    z = 3.4 if cabinet else 0
    if cabinet: box("cabinet", (-5, -1.6, .4), (5, 1.4, 3.2), mat(WOOD), .085, o); box("cabinet top", (-5.2, -1.8, 3.2), (5.2, 1.4, 3.5), mat("#c98f58"), .08, o); [(box("cd", (a, -1.7, .7), (a+3, -1.55, 2.9), mat("#c98f58"), .06, o), ball("knob", (a+2.6, -1.78, 1.8), .13, mat("#e0b040"), 10, 6, .04, o)) for a in (-4.7, -1.5, 1.7)]; [box("foot", (x-.25, -1.3, 0), (x+.25, -.8, .4), mat(DARKWOOD), .06, o) for x in (-4.4, 4.4)]
    box("tv foot", (-1.2, -.6, z+.1), (1.2, .5, z+.25), mat("#33323a"), .05, o); box("tv neck", (-.3, -.1, z+.2), (.3, .2, z+.7), mat("#33323a"), .05, o); box("tv", (-w/2, -.25, z+.6), (w/2, .15, z+.6+h), mat("#2b2a32"), .08, o); f = plate_(o, "screen", quad(-w/2+.2, w/2-.2, z+.85, z+.4+h), "#8fd3f4" if on else "#3b4550", -.27, .04); f.data.materials[0] = mat("#8fd3f4" if on else "#3b4550", 1, lit=on)

# ---------- Mận's room ----------
def certificate(o, text="GIẤY KHEN", w=4.6, h=3.4):
    box("frame", (-w/2, -.2, -h/2), (w/2, 0, h/2), mat("#d9a441"), .07, o); plate_(o, "paper", quad(-w/2+.3, w/2-.3, -h/2+.3, h/2-.3), "#fffbe9", -.22, .04); words(text, .78, "#cf2f2a", o, (0, -.24, h*.2), w-1.1); lines("text", [((-w*.28, -.24, z), (w*.28, -.24, z)) for z in (-.1, -.5)], .05, o, "#7a6a58"); plate_(o, "seal", [(w*.28+.32*math.cos(t), -h*.27+.32*math.sin(t)) for t in np.linspace(0, 2*np.pi, 20, endpoint=False)], "#d8352e", -.24, .04)
def calendar(o, day="7", name="CHỦ NHẬT"):
    box("calendar", (-1.1, -.22, -1.6), (1.1, 0, 1.3), mat("#fffdf6"), .06, o); box("head", (-1.2, -.28, .9), (1.2, 0, 1.6), mat("#c4302a"), .06, o); words(day, 1.75, "#d8352e", o, (0, -.25, .0)); words(name, .42, "#2b2a32", o, (0, -.25, -1.15), 1.9)
def wallfan(o):
    """z = 0 is its middle"""
    box("arm", (-.25, -.8, -.25), (.25, 0, .25), mat("#dfe6ea"), .06, o); lathe("motor", [(.55, 0), (.5, .6), (.02, .7)], mat("#dfe6ea"), n=24, line=.06, parent=o).matrix_basis = Matrix.Translation((0, -.7, 0)) @ Matrix.Rotation(math.radians(90), 4, "X"); b = empty("blades", o); b.location = (0, -1.5, 0)
    for i in range(3): t = i*2*np.pi/3+.4; a, c = A(math.cos(t), 0, math.sin(t)), A(-math.sin(t), 0, math.cos(t)); V = [a*r*1.25+c*w*.62*math.sin(r*np.pi*.62+.35)+A(0, w*.12, 0) for r in np.linspace(.1, 1, 8) for w in (-.7, 1)]; obj("blade", V, [(2*j, 2*j+1, 2*j+3, 2*j+2) for j in range(7)], mat("#6fbfe0"), None, .05, True, b, False)
    ball("hub", (0, -.1, 0), (.28, .2, .28), mat("#2f7fc0"), 14, 8, .05, b); [stroke("guard", ring(r, 41, (0, -1.75, 0)), .035, o, "#5d6a72") for r in (.75, 1.15)]; stroke("guard rim", ring(1.5, 45, (0, -1.6, 0)), .09, o, "#8c98a0"); lines("wires", [((.25*math.cos(t), -1.78, .25*math.sin(t)), (1.5*math.cos(t), -1.62, 1.5*math.sin(t))) for t in np.arange(12)*np.pi/6], .03, o, "#5d6a72"); stroke("flex", smooth([(.2, -.2, -.3), (.5, -.12, -2.5), (.9, -.1, -4.5), (.6, -.1, -6.5)], 16), .06, o)
def hooks(o, wear=("uniform", "tracksuit")):
    """clothes on a rail with hooks; z = 0 is the rail"""
    box("rail", (-4.6, -.25, -.2), (4.6, 0, .2), mat(WOOD), .07, o); [ball("hook", (x, -.45, -.1), (.13, .28, .13), mat("#6d747b"), 10, 6, .04, o) for x in (-3.4, -1.2, 1, 3.2)]
    def shirt(x, colour, w, h, sl, trim=None, pants=None):
        P = [(-.35, -.2), (.35, -.2), (w*.62, -.55), (w*.62+sl*.35, -.55-sl), (w*.62+sl*.35-.6, -.75-sl), (w*.52, -1.9), (w*.56, -h), (-w*.56, -h), (-w*.52, -1.9), (-w*.62-sl*.35+.6, -.75-sl), (-w*.62-sl*.35, -.55-sl), (-w*.62, -.55)]; q = puff("shirt", P, .35, mat(colour), .09, .075, o); q.location = (x, -.55, -.1); f = -.86
        lines("shirt lines", [((x, f, -.7), (x, f, -h))]+[((x+s*w*.5, f, -1.4), (x+s*w*.47, f, -2.4)) for s in (-1, 1)], .045, o)
        if trim: [lines("trim", [((x+s*(w*.62+sl*.35), f, -.35-sl), (x+s*(w*.62+sl*.35-.75), f, -.5-sl))], .16, o, trim) for s in (-1, 1)]; lines("trim low", [((x-w*.54, f, -h+.15), (x+w*.54, f, -h+.15))], .16, o, trim)
    if "uniform" in wear: shirt(-2.4, "#fbfcfb", 2.5, 4.4, 1.5); [plate_(o, "scarf", P, "#d8352e", -.92, .05) for P in ([(-2.4-.9, -.45), (-2.4, -1.5), (-2.4-.15, -2.0)], [(-2.4+.9, -.45), (-2.4+.15, -2.0), (-2.4, -1.5)], [(-2.55, -1.9), (-2.4, -1.35), (-2.25, -1.9), (-1.95, -3.1), (-2.4, -2.5), (-2.85, -3.1)])]
    if "tracksuit" in wear: shirt(2.1, "#2f8f83", 2.6, 5.0, 3.0, "#f5c542")
def bed(o, w=5.6, L=12.5, blanket=RED):
    """narrow bed nobody has made, the head to -x; the mattress is 3.1 high"""
    m, dk = mat(WOOD), mat(DARKWOOD); box("frame", (-L/2, -w/2, 1.5), (L/2, w/2, 2.4), m, .08, o); [box("post", (x-.28, y-.28, 0), (x+.28, y+.28, z), dk, .07, o) for x, z in ((-L/2, 6.2), (L/2, 4.6)) for y in (-w/2+.2, w/2-.2)]; box("head", (-L/2-.12, -w/2, 3.2), (-L/2+.12, w/2, 5.8), m, .07, o); box("end", (L/2-.12, -w/2, 2.4), (L/2+.12, w/2, 4.2), m, .07, o)
    box("mattress", (-L/2+.25, -w/2+.15, 2.3), (L/2-.25, w/2-.15, 3.2), mat("#dfeaf4"), .08, o); lines("ticking", [((x, -w/2+.12, 2.42), (x, -w/2+.12, 3.02)) for x in np.arange(-L/2+.7, L/2-.4, .55)], .12, o, "#7fb0d8"); ball("pillow", (-L/2+1.7, .1, 3.45), (1.25, 1.9, .55), mat("#fdf6e4"), 26, 14, parent=o); lines("pillow crease", [((-L/2+1.2, -.9, 3.93), (-L/2+2.1, -.5, 3.98))], .05, o)
    # the blanket, thrown aside: hangs over the edge
    n = 46; mm = 26; g = lambda u, v: (lambda x, d: (x, -min(d, w/2+.05)+1.4-(.18+.1*math.sin(x*3.1) if d > w/2+1.2 else 0), 3.5+.42*abs(math.sin(u*7+v*3))*math.exp(-((v-.35)/.4)**2)+.55*math.exp(-((u-.5)/.28)**2-((v-.25)/.2)**2) if d < w/2+1.35 else 3.5-(d-w/2-1.35)*(.98)))(L*(.02+.42*u)+.18*math.sin(v*6), v*(w+1.6)+.25*math.sin(u*9)*v)
    V = [g(u, v) for v in np.linspace(0, 1, mm) for u in np.linspace(0, 1, n)]; obj("blanket", V, [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(mm-1) for j in range(n-1)], mat(blanket), None, .08, True, o, False); V = np.array(V).reshape(mm, n, 3); E = np.vstack([V[0], V[1:, -1], V[-1][::-1][1:], V[1:-1, 0][::-1]]); stroke("blanket edge", np.vstack([E, E[:1]]), .045, o); stroke("blanket hem", V[-3]+A(0, -.06, .1), .09, o, "#f5c542"); stroke("blanket fold", V[8:22, 14]+A(0, -.03, .05), .04, o); stroke("blanket fold", V[5:20, 31]+A(0, -.03, .05), .04, o)
def desk(o, w=7.4, books=True):
    """school desk; its top is 5 high"""
    table(o, w, 3.6, 5.0, WOOD, True)
    if books: 
        for i, (c, a) in enumerate((("#2f7fc0", 0), ("#f5c542", 5), (RED, -4), ("#2f8f83", 2))): g = empty("book", o); g.matrix_basis = Matrix.Translation((-w*.3, .3, 5+i*.42)) @ Matrix.Rotation(math.radians(a), 4, "Z"); book(g, c)
        g = empty("cup", o); g.location = (w*.28, .5, 5); pencils(g); g = empty("copy book", o); g.location = (.6, -.6, 5); copybook(g)
def book(o, colour=RED, w=2.6, d=1.9, h=.4): box("pages", (-w/2+.08, -d/2+.08, .05), (w/2-.04, d/2-.06, h-.05), mat("#fff8e6"), .03, o); [box("cover", (-w/2, -d/2, z), (w/2, d/2, z+.07), mat(colour), .05, o) for z in (0, h-.07)]; box("spine", (-w/2-.02, -d/2, 0), (-w/2+.07, d/2, h), mat(colour), .05, o)
def copybook(o): box("sheets", (-1.5, -1.0, 0), (1.5, 1.0, .08), mat("#fffdf6"), .05, o); lines("ruled", [((x, y, .1), (x+1.2, y, .1)) for x in (-1.35, .15) for y in np.linspace(-.7, .7, 7)], .025, o, "#7fb0d8"); lines("fold", [((0, -1, .1), (0, 1, .1))], .05, o); tube("pencil", [(.3, -.3, .18), (1.3, .5, .18)], .08, mat("#f5c542"), 8, (0, 0, 1), line=.035, parent=o)
def pencils(o): lathe("cup", [(.55, 0), (.6, 1.3), (.52, 1.3), (.5, 1.0)], mat("#e8dcc0"), n=24, line=.06, parent=o); [tube("pencil", [(x, y, .3), (x*2, y*1.6, 2.3)], .09, mat(c), 8, line=.04, parent=o) for x, y, c in ((-.2, 0, "#3a3036"), (.15, .1, "#d8443c"), (.05, -.2, "#2f7fc0"))]
def schoolbag(o, colour="#3f78b8"):
    q = puff("bag", wavy([(-1.6, 0), (1.6, 0), (1.55, 2.6), (.9, 3.4), (-.9, 3.4), (-1.55, 2.6)], 6), 1.0, mat(colour), .16, .085, o); q = puff("pocket", wavy([(-1.15, .3), (1.15, .3), (1.1, 1.45), (-1.1, 1.45)], 5), .5, mat("#5a93d0"), .1, .065, o); q.location = (0, -.65, 0); lines("zip", [((-.9, -1.02, 1.1), (.9, -1.02, 1.1)), ((-1.2, -.72, 2.4), (1.2, -.72, 2.4))], .07, o, "#f5c542"); tube("loop", smooth([(-.4, 0, 3.4), (-.3, 0, 3.95), (.3, 0, 3.95), (.4, 0, 3.4)], 9), .1, mat("#2a5a94"), 10, parent=o)
def clothes(o):
    """a heap of worn clothes"""
    for p, r, c in (((-1.2, 0, .5), (2.3, 1.2, .55), "#3f68a8"), ((.9, .2, .55), (2.0, 1.1, .6), "#3f68a8"), ((-.3, .1, 1.35), (1.7, 1.1, .8), "#f5c232"), ((1.5, -.3, 1.1), (1.3, .6, .4), "#f5c232"), ((-.2, .1, 2.35), (.95, .8, .55), "#e5673f")): ball("cloth", p, r, mat(c), 26, 14, .08, o)
    [stroke("cloth stripe", [(-.2+.97*math.cos(t)*k, .1-.82*k*math.sin(t), 2.35+dz) for t in np.linspace(.15, 2.99, 20)], .09, o, "#fff1dc") for dz, k in ((.2, .92), (-.08, .99))]; [stroke("crease", smooth(P, 9), .05, o) for P in ([(-1.6, -1.0, 1.5), (-.9, -1.08, 1.2), (-.5, -1.02, 1.5)], [(-2.6, -1.0, .6), (-1.6, -1.22, .5), (-1.0, -1.2, .7)], [(.9, -.95, 1.2), (1.5, -.95, 1.05), (2.2, -.8, 1.15)])]
def litter(o):
    """comic, balls of paper, noodle bowl"""
    g = empty("comic", o); g.matrix_basis = Matrix.Translation((-2, 0, 0)) @ Matrix.Rotation(.3, 4, "Z"); box("comic", (-1.2, -.8, 0), (1.2, .8, .07), mat("#fffdf6"), .05, g); [box("picture", (x, y, .07), (x+.85, y+.6, .09), mat(c), .03, g) for x, y, c in ((-1.05, -.7, "#f5c542"), (-1.05, .05, "#6fbfe0"), (.15, -.7, "#e88fb0"), (.15, .05, "#8cbf52"))]; lines("fold", [((0, -.8, .1), (0, .8, .1))], .05, g)
    for x, y in ((.2, -.4), (.9, .3)): q = lathe("paper ball", [(.02, 0), (.24, .06), (.3, .25), (.22, .44), (.02, .5)], mat("#fffdf6"), (x, y, 0), 7, .045, o)
    g = empty("noodles", o); g.location = (2.4, 0, 0); lathe("cup", [(.55, 0), (.8, 1.1), (.86, 1.1), (.86, 1.2), (.7, 1.2), (.68, 1.0), (.02, 1.0)], mat("#e5533f"), n=28, line=.06, parent=g); lathe("noodle", [(.68, 1.05), (.4, 1.16), (.02, 1.18)], mat("#f5cf6e"), n=20, line=0, parent=g); lines("chopsticks", [((-.3, 0, 1.15), (.9, -.2, 1.9)), ((-.3, .15, 1.15), (.95, 0, 1.85))], .08, g, "#b9793f"); stroke("cup band", circle(.72, 29, (0, 0, .7)), .09, g, "#fff1dc")
def slippers(o, colour="#d8b56a", strap="#c49a4c"):
    for q in (-.55, .55): tube("slipper", [(q, .75, .14), (q, -.75, .14)], [(.4, .14)]*2, mat(colour), 14, (0, 0, 1), parent=o, line=.06); tube("strap", smooth([(q-.35, -.25, .2), (q, -.3, .55), (q+.35, -.25, .2)], 7), [(.4, .06)]*7, mat(strap), 10, (0, 0, 1), line=.05, parent=o)
def sock(o): tube("sock", smooth([(0, .5, .16), (0, 0, .16), (.1, -.35, .16), (.6, -.6, .15)], 11), [.26, .25, .25, .25, .26, .28, .28, .27, .27, .25, .2], mat("#fbfcfb"), 12, (0, 0, 1), line=.06, parent=o); stroke("sock band", [(-.24, .4, .3), (0, .4, .42), (.24, .4, .3)], .07, o, RED)

def poster(o, text="VIỆT NAM VÔ ĐỊCH", w=4.4, h=5.6):
    """football poster"""
    plate_(o, "poster", quad(-w/2, w/2, -h/2, h/2), "#d8352e", -.05, .06); plate_(o, "star", [(r*math.sin(i*np.pi/5), h*.14+r*math.cos(i*np.pi/5)) for i in range(10) for r in [1.35 if i % 2 == 0 else .52]], "#ffcd00", -.07, .05); words(text, .6, "#fff8e6", o, (0, -.08, -h*.33), w-.5)
def football(o):
    ball("football", (0, 0, .75), .75, mat("#fbfcfb"), 26, 16, .06, o); [ball("patch", A(0, 0, .75)+unit(A(*d))*.7, .2, mat(INK, 1), 10, 6, 0, o) for d in ((0, -1, .2), (.85, -.3, .5), (-.85, -.3, .5), (0, .2, 1), (.5, -.7, -.6), (-.5, -.7, -.6), (.6, .8, .1), (-.6, .8, .1))]

# ---------- yard and lane ----------
def ground(o, x0=-150, x1=150, y0=-150, y1=150, colour="#e0d8c4", z=-.02): obj("ground", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], mat(colour, .85, cast=True), None, 0, False, o)
def patches(o, x0=-20, x1=20, y0=-20, y1=20, n=26, colour="#cfc5ab", seed=3):
    """darker flecks on bare ground"""
    g = np.random.default_rng(seed); V, F = [], []
    for _ in range(n): x, y, a, b = g.uniform(x0, x1), g.uniform(y0, y1), g.uniform(.8, 2.4), g.uniform(.25, .6); i = len(V); V += [(x+a*math.cos(t)*(1+.25*math.sin(3*t+x)), y+b*math.sin(t)*(1+.2*math.sin(2*t)), .012) for t in np.linspace(0, 2*np.pi, 18, endpoint=False)]; F.append(tuple(range(i, i+18)))
    obj("patches", V, F, mat(colour, .85, cast=True), None, 0, False, o)
def puddle(o, w=5, sky="#b9cdd8"): t = np.linspace(0, 2*np.pi, 40, endpoint=False); P = [(w/2*math.cos(a)*(1+.12*math.sin(3*a)), w*.28*math.sin(a)*(1+.15*math.cos(2*a)), .025) for a in t]; obj("puddle", P, [tuple(range(40))], mat(sky, 1), None, 0, False, o); stroke("puddle line", [A(*p)+A(0, 0, .01) for p in P+P[:1]], .04, o); stroke("puddle shine", [A(*p)*A(.7, .6, 1)+A(0, 0, .015) for p in P[4:16]], .05, o, "#f2f8fb")
def bricks(o, w=20, h=9, d=.8, words_=None):
    """brick wall from -w/2 to w/2"""
    box("bricks", (-w/2, 0, 0), (w/2, d, h), mat("#d58a62", .86, cast=True), .09, o); box("cap", (-w/2-.1, -.2, h), (w/2+.1, d+.2, h+.6), mat("#cdbfa3"), .08, o); V = []; row = 1.0
    for f, y in ((0, -.02), (1, d+.02)):
        for i, z in enumerate(np.arange(0, h, row)): V += [(-w/2, y, z-.03), (w/2, y, z-.03), (w/2, y, z+.03), (-w/2, y, z+.03)]; [V.extend([(x-.03, y, z), (x+.03, y, z), (x+.03, y, min(h, z+row)), (x-.03, y, min(h, z+row))]) for x in np.arange(-w/2+(1.1 if i % 2 else 2.2), w/2, 2.2)]
    obj("brick joints", V, [tuple(range(i, i+4)) for i in range(0, len(V), 4)], mat("#b56a47", .86), None, 0, False, o)
    for i, t in enumerate(words_ or []): words(t, 1.9, "#4a4a55", o, (0, -.06, h*.62-i*2.0), w*.9, tilt=2)
def pole(o, name="NGÕ 7", h=34, wires=True, lamp=False, lit=False):
    """concrete post with the ward's loudspeakers"""
    tube("post", [(0, 0, 0), (0, 0, h)], [(.95, .95), (.7, .7)], mat("#aab2b6"), 4*5, line=.1, parent=o, cap=(1, 0)); box("arm", (-3.6, -.2, h-3.2), (3.6, .2, h-2.7), mat("#8c959c"), .08, o); [lathe("insulator", [(.22, 0), (.25, .5), (.1, .6)], mat("#dfe6ea"), (x, 0, h-2.7), 14, .05, o) for x in (-3.2, -1.8, 1.8, 3.2)]
    z = 23
    for q in (-1, 1): g = empty("speaker", o); g.matrix_basis = Matrix.Translation((q*.9, -.4, z)) @ Matrix.Rotation(math.radians(q*90-q*18), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X"); lathe("horn", [(.4, -.3), (.42, .5), (.7, 1.3), (1.7, 2.6), (1.85, 2.75), (1.7, 2.75), (.6, 1.4), (.02, 1.3)], mat("#8f9aa1"), n=32, parent=g); lathe("back", [(.02, -.5), (.6, -.45), (.62, .1), (.4, .2)], mat("#6d747b"), n=24, line=.06, parent=g)
    box("clamp", (-1.1, -1.1, z-.5), (1.1, .2, z+.5), mat("#6d747b"), .07, o)
    if name: box("plate", (-1.5, -1.12, 14.5), (1.5, -.95, 17.5), mat("#f1f1e6"), .07, o); words(name, 1.0, "#2f66b1", o, (0, -1.16, 16), 2.6)
    if wires:
        for i, x in enumerate((-3.2, -1.8, 1.8, 3.2)):
            for q in (-1, 1): stroke("wire", smooth([(x, 0, h-2.2), (x+q*22, 2+i, h-5.5-i*.5), (x+q*48, 4+i*2, h-1)], 24), .07, o)
        stroke("tangle", smooth([(.6, -.6, h-3), (2.0, -.9, h-6), (.3, -1.0, h-7), (-1.6, -.9, h-5), (.2, -.9, h-4), (1.5, -.9, h-7.5), (.4, -.9, h-9)], 40), .07, o)
    if lamp: tube("lamp arm", smooth([(.5, -.4, 26.5), (2.5, -1.6, 28), (4.6, -2.6, 28)], 9), .14, mat("#8c959c"), 10, parent=o); ball("lamp head", (5.0, -2.8, 27.8), (1.0, .55, .35), mat("#6d747b"), 18, 10, parent=o); ball("lamp light", (5.0, -2.8, 27.5), (.75, .4, .28), mat("#fff1b0" if lit else "#dfe6ea", 1, lit=lit), 16, 8, .04, o)
def townhouse(o, w=9, h=24, d=9, colour="#f3b9a4", roof="#cf7a62", tank=False, balcony=True, lit=False):
    box("house", (-w/2, 0, 0), (w/2, d, h), mat(colour), .12, o); box("roof", (-w/2-.5, -.5, h), (w/2+.5, d+.5, h+.9), mat(roof), .1, o); g = "#ffd97a" if lit else "#7ba6ba"
    for i, z in enumerate(np.arange(3.5, h-5, 7.2)):
        for x in (-w*.24, w*.24) if w > 7 else (0,): f = box("glass", (x-1.5, -.12, z), (x+1.5, .1, z+4.4), mat(g, 1, lit=lit), .1, o); lines("frame", [((x+a, -.2, z), (x+a, -.2, z+4.4)) for a in (-.75, 0, .75)], .14, o, "#f4f4ee")
        if balcony and i: box("balcony", (-w/2+.3, -1.6, z-.9), (w/2-.3, 0, z-.5), mat("#efe6d8"), .08, o); lines("rail", [((x, -1.5, z-.5), (x, -1.5, z+1.3)) for x in np.linspace(-w/2+.5, w/2-.5, 12)]+[((-w/2+.4, -1.5, z+1.3), (w/2-.4, -1.5, z+1.3))], .1, o, "#5d6a72")
    if tank: lathe("tank", [(1.6, 0), (1.6, 2.6), (1.0, 3.0), (.02, 3.1)], mat("#dfe6ea"), (0, d*.4, h+.9), 24, .09, o)
def umbrella(o, r=8.2, h=14.5, a="#2f7fc0", b="#e85d4a"):
    """the big umbrella of a stall"""
    tube("pole", [(0, 0, 0), (0, 0, h)], .2, mat("#8c959c"), 12, line=.07, parent=o); n = 8; k = 6; prof = [(.02, h), (r*.35, h-.45), (r*.7, h-1.6), (r, h-3.4)]; P = smooth(np.array([(x, 0, z) for x, z in prof]), 8)
    for i in range(n):
        t = np.linspace(i*2*np.pi/n, (i+1)*2*np.pi/n, k+1); V = [(x*math.cos(q)*(1-.05*math.sin((q-t[0])*n/2)), x*math.sin(q)*(1-.05*math.sin((q-t[0])*n/2)), z-(.55*(j/7)**2)*math.sin((q-t[0])*n/2)*(-1)) for j, (x, _, z) in enumerate(P) for q in t]; obj("cloth", V, [(j*(k+1)+m, j*(k+1)+m+1, (j+1)*(k+1)+m+1, (j+1)*(k+1)+m) for j in range(7) for m in range(k)], mat(a if i % 2 else b), None, .09, True, o, False); V = np.array(V).reshape(8, k+1, 3); stroke("seam", V[:, 0], .05, o); stroke("edge", V[-1], .055, o); lines("rib", [(tuple(V[-1, 0]), (0, 0, h-4.6))], .06, o, "#8c959c")
    ball("tip", (0, 0, h+.2), .3, mat("#dfe6ea"), 12, 8, .06, o)
def stall(o, sign="TRÀ ĐÁ", w=9):
    """Bà Tám's tea stall without its umbrella; the table is 4.4 high"""
    d, h = 3.6, 4.4; m, dk = mat("#b97e47"), mat("#8a5a30"); box("top", (-w/2, -d/2, h-.4), (w/2, d/2, h), m, .09, o); [box("leg", (x-.24, y-.24, 0), (x+.24, y+.24, h-.4), dk, .075, o) for x in (-w/2+.45, w/2-.45) for y in (-d/2+.4, d/2-.4)]; box("shelf", (-w/2+.4, -d/2+.4, 1.3), (w/2-.4, d/2-.4, 1.6), dk, .07, o)
    box("sign", (-2.3, -d/2-.15, h-2.2), (2.3, -d/2, h-.55), mat("#fff8e6"), .07, o); words(sign, 1.35, "#d8352e", o, (0, -d/2-.19, h-1.38), 4)
    def put(f, x, y, **k): g = empty("on it", o); g.location = (x, y, h); f(g, **k)
    for i, c in enumerate(("#f09a2e", "#fbe6c2", "#8cbf52")): put(jar, -w/2+.95+i*1.35, .3, inside=c, cap=RED, r=.58, h=1.55)
    put(teapot, 1.0, .2); [put(glass, 2.9+i*.75, -.5+.5*(i % 2)) for i in range(3)]
    put(candybag, -.4, -.9)
def candybag(o): box("packet", (-.55, -.12, 0), (.55, .12, .85), mat("#f5c542"), .05, o); words("KẸO LẠC", .32, "#b4302a", o, (0, -.14, .45), .95)
def bush(o, r=5, n=9, seed=0, flat=.6):
    g = np.random.default_rng(seed)
    for i in range(n): q = r*g.uniform(.42, .62); ball("bush", (g.uniform(-r, r), g.uniform(-.5, .5)*r*flat, g.uniform(.25, 1.0)*r), (q, q, q*.92), mat(["#8fc858", "#7dba4c", "#a3d667"][i % 3]), 18, 11, .085, o)
def areca(o, h=24, seed=0):
    r = np.random.default_rng(seed); tube("trunk", [(0, 0, 0), (0, 0, h)], [.55, .42], mat("#bdb48c"), 14, line=.08, parent=o); [stroke("ring", circle(.52, 20, (0, 0, z)), .035, o) for z in np.arange(1.5, h-1, 2.1)]; tube("crown", [(0, 0, h-.2), (0, 0, h+2.4)], [.52, .4], mat("#8cbf52"), 14, parent=o)
    for i in range(7): a = i*.9+.3; ball("nut", (.75*math.cos(a), .75*math.sin(a), h-.5-.3*(i % 2)), (.38, .38, .52), mat("#e49b37"), 12, 8, .07, o)
    for i in range(9): a = i*2*math.pi/9+r.uniform(-.2, .2); L = r.uniform(5.5, 7); c, s = math.cos(a), math.sin(a); e = r.uniform(1.2, 2.6); leaf(o, [(0, 0, h+2.2), (c*L*.45, s*L*.45, h+3.2+e), (c*L*.85, s*L*.85, h+2.2+e*.5), (c*L, s*L, h+.6)], .8, ["#6fae45", "#4f9139", "#82bf4f"][i % 3], .07)
def banana(o, h=9):
    """banana plant with torn leaves"""
    tube("stem", [(0, 0, 0), (.3, 0, h)], [.8, .5], mat("#a9bd6a"), 16, line=.09, parent=o); g = np.random.default_rng(3)
    for i, (a, L, e) in enumerate(((-150, 11, 7), (-95, 10, 9), (-30, 12, 8), (35, 10, 9), (110, 11, 6), (170, 9, 9))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); P = smooth([(.3, 0, h), (.3+c*L*.3, s*L*.3, h+e*.75), (.3+c*L*.7, s*L*.7, h+e*.8), (.3+c*L, s*L, h+e*.35)], 16); u = np.linspace(0, 1, 16); w = 1.7*np.sin(np.pi*np.clip(u*.9+.07, 0, 1))**.6; w[3:-1] *= g.uniform(.86, 1.06, 12); tube("banana leaf", P, np.stack([w, np.full(16, .06)], 1), mat(["#5d9f3e", "#79b94c", "#4c8b38"][i % 3]), 12, (0, 0, 1), line=.08, parent=o); stroke("rib", P+A(0, 0, .09), .06, o, "#cfe08a")
def cloud(o, k=3.):
    for dx, dz, r in ((0, 0, 3), (3.2, -.5, 2.4), (-3.2, -.6, 2.3), (1.4, 1.3, 2.3), (5.4, -1.2, 1.5), (-5.2, -1.2, 1.4)): a = np.linspace(0, 2*np.pi, 40, endpoint=False); q = puff("cloud", [(r*k*math.cos(t), max(-1.8*k-dz*k, r*k*.8*math.sin(t))) for t in a], .1, mat("#ffffff", 1), 0, 0, o); q.location = (dx*k, 0, dz*k)
def house(o, tet=False, lit=False):
    """Mận's house: wall at y = 0, 34 wide, its door at x = 6.5; the step is 1.1 high"""
    ye = mat("#f2d06f", .88, cast=True); box("house", (-17, 0, 0), (17, 14, 16.5), ye, .1, o); box("base", (-17.1, -.12, 0), (17.1, 0, 2.6), mat("#ba8a51", .88, cast=True), .09, o); box("under", (-17, -.05, 14.6), (17, 0, 16.5), mat("#dcb75f"), 0, o)
    box("step", (0, -2.6, 0), (13, 0, .55), mat("#d9d0bd", cast=True), .09, o); box("step2", (1, -1.4, .55), (12, 0, 1.1), mat("#e6dfcf", cast=True), .09, o); g = empty("door", o); g.location = (6.5, 0, 1.1); door(g, 5.6, 12.1, open=True, behind="#ffdf8a" if lit else "#4b3d36")
    if lit: [p.materials.__setitem__(0, mat("#ffdf8a", 1, lit=True)) for p in [c.data for c in g.children if c.name.startswith("way")]]
    g = empty("window", o); g.location = (-9.2, 0, 6.2); window(g, 6.8, 6.2, ("#3a9068", "#2c7a56"), "day", 5, None)
    for c in g.children:
        if c.name.split(".")[0] in ("sky", "low sky", "cloud", "star"): c.data.materials[0] = mat("#ffd97a" if lit else "#525a61", 1, lit=lit)
    g = empty("plate", o); g.location = (14.4, 0, 10.1); plate(g); a, b, zr, zt, n = -19.6, 19.6, 15.8, 26.5, 8; yf, yt = -3.2, 7
    prism("roof", [(a, yf, zr), (b, yf, zr), (b-3, yt, zt), (a+3, yt, zt), (a, 17, zr), (b, 17, zr)], [(0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)], mat("#cf6446"), .11, o); N = unit(A(0, -(zt-zr), (yt-yf))); D = unit(A(0, yf-yt, zr-zt))
    for i in range(1, n): u = i/n; xs = np.linspace(a+3*u+.2, b-3*u-.2, 121); stroke("row", [np.array((x, yf+(yt-yf)*u, zr+(zt-zr)*u))+N*.05+D*.42*abs(math.sin((x-a)*1.35)) for x in xs], .055, o)
    stroke("eave", [(x, yf-.02, zr-.36*abs(math.sin((x-a)*1.35))) for x in np.linspace(a, b, 121)], .06, o); tube("ridge", [(a+2.6, yt, zt+.1), (b-2.6, yt, zt+.1)], .55, mat("#b4513a"), 14, parent=o)
    for x in (-15.4, -13.9, -12.4): g = empty("corn", o); g.location = (x, -1.4, 15.6); corn(g)
    g = empty("lamp", o); g.location = (6.5, -1.6, 15.8); bulb(g, .8)
    if tet: g = empty("couplets", o); g.location = (6.5, -.1, 2.4); couplet(g, 7.4)
def plate(o, number="7"): box("plate", (-1.4, -.14, -.9), (1.4, 0, .9), mat("#2f66b1"), .08, o); words(number, 1.6, "#ffffff", o, (0, -.18, 0))
def corn(o): lines("string", [((0, 0, 0), (0, 0, -1))], .06, o); tube("corn", [(0, 0, -.9), (0, 0, -2), (0, 0, -3.1)], [.42, .5, .12], mat("#f0b13a"), 12, parent=o); [leaf(o, [(0, 0, -.8), (q*.35, 0, -1.2), (q*.5, 0, -1.9)], .2, "#c9c56a", .045) for q in (-1, 1)]; [stroke("rows", [(x, -math.sqrt(.25-x*x)*.98, z) for z in np.linspace(-1.2, -2.6, 6)], .03, o, "#b97a1c") for x in (-.2, 0, .2)]
def kumquat(o):
    lathe("pot", [(.7, 0), (1.05, 1.9), (1.25, 1.9), (1.25, 2.3), (1.0, 2.3)], mat("#c96a44"), n=28, parent=o); lathe("tree", [(.4, 2.4), (1.6, 3.1), (1.95, 4.4), (1.5, 6), (.8, 7.2), (.1, 7.8)], mat("#4f9a42"), n=28, parent=o)
    for i in range(22): a = i*2*np.pi/22*1.0; z = [3.4, 5.6, 4.3, 6.4, 3.7, 5.2][i % 6]; r = np.interp(z, [3.1, 4.4, 6, 7.2], [1.6, 1.95, 1.5, .8]); ball("kumquat", (r*math.cos(a), r*math.sin(a), z), .3, mat("#f09a2e"), 12, 8, .06, o)
def waterjar(o): lathe("jar", [(1.5, 0), (2.5, 1.3), (2.8, 2.7), (2.4, 4), (2.0, 4.4), (2.15, 4.7), (1.9, 4.7)], mat("#b0683c"), n=36, parent=o); lathe("water", [(1.95, 4.6), (.02, 4.62)], mat("#7fd0ea", 1), n=30, line=0, parent=o); lathe("ladle", [(.5, 0), (.62, .5), (.55, .5), (.02, .1)], mat("#7a4a26"), (.3, -.2, 4.6), 18, .05, o); tube("ladle handle", [(.8, -.3, 5.0), (2.6, -.9, 5.9)], .1, mat("#7a4a26"), 8, parent=o, line=.05)
def broom(o): 
    """leans back against what is behind it"""
    tube("broom", [(0, -1.4, 2.0), (.5, .4, 8.2)], .13, mat("#8a5a34"), 8, parent=o); tube("bristle", [(0, -1.4, 2.2), (-.1, -1.7, .9), (-.15, -1.9, .05)], [(.25, .2), (.7, .3), (1.05, .35)], mat("#dcae55"), 14, cap=(1, 0), parent=o); [stroke("binding", [(-.3, -1.72, z), (0, -1.86, z-.03), (.3, -1.72, z)], .05, o, "#d8443c") for z in (1.6, 1.85)]
def bicycle(o, colour="#2f8f83"):
    """leans on its stand, its front wheel to +x; wheels 5 apart"""
    m, blk = mat(colour), mat("#2a2930"); R = 1.75
    for x in (-2.6, 2.6): a = np.linspace(0, 2*np.pi, 41); P = np.stack([x+R*np.cos(a), 0*a, R+R*np.sin(a)], 1); tube("tyre", P, .16, blk, 10, (0, 1, 0), line=.04, parent=o); stroke("rim", np.stack([x+R*.88*np.cos(a), 0*a, R+R*.88*np.sin(a)], 1), .05, o, STEEL); lines("spokes", [((x, 0, R), (x+R*.88*math.cos(t), 0, R+R*.88*math.sin(t))) for t in np.arange(12)*np.pi/6], .035, o, "#8c959c"); ball("hub", (x, 0, R), .18, mat(STEEL), 10, 6, .04, o); f = np.linspace(.35, 2.8, 15); tube("mudguard", np.stack([x+(R+.25)*np.cos(f), 0*f, R+(R+.25)*np.sin(f)], 1), [(.2, .05)]*15, m, 10, (0, 0, 1), line=.05, parent=o)
    T = lambda *P: tube("tube", P, .13, m, 10, parent=o, line=.055); T((-2.6, 0, R), (-.5, 0, 1.5)); T((-.5, 0, 1.5), (-1.0, 0, 4.2)); T((-2.6, 0, R), (-.9, 0, 3.7)); T((-.5, 0, 1.5), (1.75, 0, 4.0)); T((-.7, 0, 2.6), (1.7, 0, 4.4)); T((2.6, 0, R), (1.6, 0, 4.9)); tube("saddle", smooth([(-1.7, 0, 4.5), (-1.0, 0, 4.5), (-.2, 0, 4.4)], 7), [(.45, .16), (.45, .18), (.36, .17), (.25, .15), (.18, .13), (.15, .12), (.12, .1)], blk, 14, (0, 0, 1), parent=o, line=.06)
    tube("bar", smooth([(1.1, -1.1, 5.2), (1.5, -.9, 5.3), (1.7, 0, 5.1), (1.5, .9, 5.3), (1.1, 1.1, 5.2)], 13), .1, mat(STEEL), 8, (0, 0, 1), line=.05, parent=o); [tube("grip", [(.8, q*1.15, 5.15), (1.35, q*1.02, 5.27)], .15, blk, 10, (0, 0, 1), line=.04, parent=o) for q in (-1, 1)]
    box("basket", (2.1, -.75, 3.9), (3.5, .75, 5.0), mat("#d8b56a"), .07, o); lines("basket weave", [((2.1+a, -.78, 3.9), (2.1+a, -.78, 5.0)) for a in np.arange(.23, 1.4, .23)]+[((2.1, -.78, z), (3.5, -.78, z)) for z in (4.2, 4.5, 4.75)], .035, o); lathe("chain wheel", [(.5, 0), (.5, .08), (.02, .08)], mat(STEEL), n=22, line=.05, parent=o).matrix_basis = Matrix.Translation((-.5, -.15, 1.5)) @ Matrix.Rotation(math.radians(90), 4, "X"); lines("crank", [((-.5, -.3, 1.5), (-.1, -.3, .75)), ((-.4, -.5, .72), (.2, -.5, .78))], .12, o, "#5d6a72"); lines("stand", [((-2.4, 0, 1.6), (-2.0, .8, 0)), ((-2.4, 0, 1.6), (-2.0, -.8, 0))], .1, o, "#8c959c")
def trellis(o, w=9, h=11, d=6):
    """loofahs on bamboo"""
    b = mat("#c9a45c"); [tube("post", [(x, y, 0), (x, y, h)], .22, b, 10, parent=o) for x in (-w/2, w/2) for y in (0, d)]; [tube("beam", [(-w/2-.8, y, h), (w/2+.8, y, h)], .16, b, 8, (0, 0, 1), parent=o) for y in (0, d/2, d)]; [tube("beam", [(x, -.8, h+.25), (x, d+.8, h+.25)], .13, b, 8, (0, 0, 1), parent=o) for x in np.linspace(-w/2, w/2, 5)]; g = np.random.default_rng(6)
    [ball("vine", (g.uniform(-w/2, w/2), g.uniform(-.6, d), h+.7+g.uniform(0, .6)), (g.uniform(1, 1.7), g.uniform(.9, 1.4), g.uniform(.6, .95)), mat(["#8fc858", "#6fae45", "#a3d667"][i % 3]), 16, 9, .08, o) for i in range(16)]
    for x, y, L in ((-3.2, -.3, 3.6), (-1, 1, 4.4), (1.2, -.4, 3.2), (3.4, .6, 4.0)): lines("stalk", [((x, y, h), (x, y, h-.8))], .07, o, "#4f9139"); tube("loofah", [(x, y, h-.7), (x, y, h-.7-L*.5), (x+.15, y, h-.7-L)], [.28, .42, .36], mat("#7dba4c"), 14, parent=o)
def scooter(o, colour="#d0342f"): return Scooter(o, colour)
def flag(o, h=20, w=6.5):
    """the national flag: yellow star on red"""
    tube("flagpole", [(0, 0, 0), (0, 0, h)], .14, mat("#c9a45c"), 10, parent=o); H = w*2/3; n = 24; X = np.linspace(0, w, n); f = lambda x: -.35*math.sin(x*1.4)*x/w; V = [(x, f(x)-.0, h-.4-H+H*k/6-.06*x) for k in range(7) for x in X]; obj("flag", V, [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(6) for j in range(n-1)], mat("#da251d", .9), None, .07, True, o, False); c = (w/2, h-.4-H/2-.06*w/2)
    P = [(c[0]+r*math.sin(t), c[1]+r*math.cos(t)) for i in range(10) for t, r in [(i*np.pi/5, H*.3 if i % 2 == 0 else H*.115)]]
    for q in (-1, 1): obj("star", [(x, f(x)+q*.05, z) for x, z in P]+[(c[0], f(c[0])+q*.05, c[1])], [(i, (i+1) % 10, 10) for i in range(10)], mat("#ffcd00", 1), None, 0, False, o, False)
def couplet(o, gap=8, a="AN KHANG THỊNH VƯỢNG", b="VẠN SỰ NHƯ Ý", w=1.7, h=8.4):
    for q, t in ((-1, a), (1, b)):
        box("strip", (q*gap/2-w/2, -.12, 0), (q*gap/2+w/2, 0, h), mat("#d8352e"), .07, o); L = t.split(); [words(k, .62, "#ffd45e", o, (q*gap/2, -.16, h-1.3-i*(h-2.2)/max(1, len(L)-1)), w-.3) for i, k in enumerate(L)]
def bunting(o, w=20, sag=1.2, n=12):
    """little flags on a string from -w/2 to w/2"""
    z = lambda x: -sag*(1-(2*x/w)**2); stroke("string", [(x, 0, z(x)) for x in np.linspace(-w/2, w/2, 40)], .05, o); C = ["#d8352e", "#f5c542", "#2f8f83", "#2f7fc0"]
    for i, x in enumerate(np.linspace(-w/2, w/2, n+2)[1:-1]): plate_(o, "pennant", [(x-.55, z(x-.55)), (x+.55, z(x+.55)), (x, z(x)-1.4)], C[i % 4], 0, .045)
def banner(o, text="CHÚC MỪNG NĂM MỚI", w=16): box("banner", (-w/2, -.06, -1.1), (w/2, .06, 1.1), mat("#d8352e"), .08, o); words(text, 1.5, "#ffd45e", o, (0, -.1, 0), w-1.4); lines("cords", [((q*w/2, 0, 1.1), (q*(w/2+2.4), 0, 2.3)) for q in (-1, 1)]+[((q*w/2, 0, -1.1), (q*(w/2+2.4), 0, 1.6)) for q in (-1, 1)], .06, o)
def ricecakes(o):
    """a pair of bánh chưng"""
    for x, y, z, a in ((-.75, 0, 0, 0), (.75, .1, 0, 8), (0, 0, 1.0, -12)): g = empty("cake", o); g.matrix_basis = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(a), 4, "Z"); box("cake", (-.72, -.72, 0), (.72, .72, .95), mat("#4f8a3a"), .07, g); lines("string", [((q, -.74, 0), (q, -.74, .97)) for q in (-.25, .25)]+[((q, -.74, .97), (q, .74, .97)) for q in (-.25, .25)]+[((-.74, q, .97), (.74, q, .97)) for q in (-.25, .25)]+[((-.74, -.74, .45), (.74, -.74, .45))], .07, g, "#e8dfae")
def gate(o, colour="#2f7f63", w=11.8):
    """two leaves of an iron gate, open along the wall; pillars at -w/2 and w/2"""
    wl, cap = mat("#e9c98a"), mat("#b4513a"); [(box("pillar", (x-1, -1, 0), (x+1, 1, 10), mat("#f2d06f"), .1, o), box("pillar cap", (x-1.3, -1.3, 10), (x+1.3, 1.3, 10.7), cap, .1, o), ball("knob", (x, 0, 11.4), .75, wl, 16, 10, parent=o)) for x in (-w/2-.6, w/2+.6)]; [lines("gate", [((x, 1.2+j*.9, .5), (x, 1.2+j*.9, 8.4)) for j in range(7)]+[((x, 1.2, z), (x, 6.6, z)) for z in (.6, 4.2, 8.2)], .24, o, colour) for x in (-w/2, w/2)]
def lowwall(o, w=20, h=6.2): box("wall", (-w/2, -.5, 0), (w/2, .5, h), mat("#e9c98a", cast=True), .1, o); box("wall cap", (-w/2, -.8, h), (w/2, .8, h+.5), mat("#b4513a"), .09, o); box("wall base", (-w/2, -.6, 0), (w/2, .6, 1.4), mat("#ba8a51"), .08, o)

class Scooter:
    """goes towards -y; wheels at y = -3.9 and 3.5; seat top 3.95; grips at (+-1.62, -1.55, 6.3); foot board top 1.75"""
    GRIP = A(1.62, -1.55, 6.3); R = 1.32
    def __init__(s, parent=None, colour="#d0342f"):
        o = s.o = empty("scooter", parent); red, dk, gr, blk = mat(colour), mat("#a3242a"), mat("#c3cad0"), mat("#2a2930"); s.w = []
        for y in (-3.9, 3.5):
            w = empty("wheel", o); w.location = (0, y, s.R); a = np.linspace(0, 2*np.pi, 41); r = s.R-.27
            P = np.stack([0*a, r*np.cos(a), r*np.sin(a)], 1); tube("tyre", P, .27, blk, 14, (1, 0, 0), line=.05, parent=w); stroke("rim", P*.84, .06, w, "#c3cad0"); tube("hub", [(-.2, 0, 0), (.2, 0, 0)], .28, gr, 16, (0, 0, 1), parent=w, line=.05)
            for k in range(6): t = k*math.pi/3; stroke("spoke", [(0, .2*math.cos(t), .2*math.sin(t)), (0, r*.86*math.cos(t), r*.86*math.sin(t))], .06, w, "#c3cad0")
            s.w.append(w)
        s.front = empty("front", o)
        a = np.linspace(math.pi*.12, math.pi*.92, 13); tube("fender", np.stack([0*a, -3.9-1.62*np.cos(a), s.R+1.62*np.sin(a)], 1), [(.42, .1)]*13, red, 16, (0, 0, 1), parent=o)
        for q in (-1, 1): tube("fork", [(q*.36, -3.85, s.R), (q*.3, -3.1, 3.4)], .1, gr, 10, parent=o)
        tube("column", smooth([(0, -3.25, 2.9), (0, -2.75, 4.6), (0, -2.35, 5.9)], 7), .3, red, 16, parent=o)
        sh = [(-.62, 1.55), (-.98, 2.2), (-1.12, 3.3), (-1.0, 4.5), (-.62, 5.2), (0, 5.35), (.62, 5.2), (1.0, 4.5), (1.12, 3.3), (.98, 2.2), (.62, 1.55)]
        puff("shield", wavy(sh), .16, red, .08, .085, o, lambda x, z: -2.95+.13*(z-1.5)+.32*x*x)
        ball("cowl", (0, -2.55, 6.0), (.85, .72, .62), red, 24, 14, parent=o); ball("light", (0, -3.1, 6.0), (.45, .26, .38), mat("#fff3b0", 1), 20, 12, parent=o)
        for q in (-1, 1): ball("blink", (q*.72, -3.1, 4.35), (.2, .12, .3), mat("#f2a33a", 1), 12, 8, .06, o)
        tube("bar", smooth([(-2.0, -1.45, 6.3), (-1.2, -1.75, 6.32), (0, -2.35, 6.3), (1.2, -1.75, 6.32), (2.0, -1.45, 6.3)], 21), .13, gr, 10, (0, 0, 1), parent=o)
        for q in (-1, 1):
            tube("grip", [(q*1.28, -1.72, 6.32), (q*2.02, -1.45, 6.3)], .19, blk, 12, (0, 0, 1), parent=o); stroke("brake", smooth([(q*1.0, -2.05, 6.3), (q*1.5, -2.05, 6.22), (q*1.95, -1.9, 6.2)], 8), .06, o, "#8c959c")
            stroke("stalk", smooth([(q*1.0, -1.9, 6.4), (q*1.35, -2.0, 7.2), (q*1.75, -2.0, 7.65)], 8), .07, o); ball("mirror", (q*1.9, -2.0, 7.9), (.5, .1, .34), mat("#cfe6f2", 1), 18, 10, parent=o)
        tube("board", [(0, -2.6, 1.62), (0, .3, 1.62)], [(.95, .15)]*2, blk, 20, (0, 0, 1), (.6, .6), parent=o)
        tube("body", smooth([(0, .1, 2.2), (0, 1.0, 2.75), (0, 2.8, 2.95), (0, 4.6, 3.25)], 15), np.stack([np.interp(np.linspace(0, 1, 15), [0, .3, .7, 1], [.7, .98, .95, .45]), np.interp(np.linspace(0, 1, 15), [0, .3, .7, 1], [.6, .85, .72, .34])], 1), red, 28, (0, 0, 1), parent=o)
        tube("seat", smooth([(0, -.05, 3.55), (0, 1.6, 3.62), (0, 2.6, 3.75), (0, 4.0, 3.85)], 13), np.stack([np.interp(np.linspace(0, 1, 13), [0, .3, 1], [.5, .82, .66]), np.full(13, .32)], 1), mat("#3a3036"), 24, (0, 0, 1), parent=o)
        tube("rack", smooth([(-.5, 4.0, 3.9), (-.55, 5.0, 4.15), (0, 5.3, 4.2), (.55, 5.0, 4.15), (.5, 4.0, 3.9)], 15), .08, gr, 8, (0, 0, 1), parent=o); ball("tail", (0, 5.0, 3.2), (.36, .2, .24), mat("#ff6a4a", 1), 16, 8, parent=o)
        tube("pipe", smooth([(-.7, 1.4, 1.0), (-.95, 2.8, 1.0), (-1.0, 4.9, 1.5)], 9), [.16, .2, .26, .3, .32, .32, .32, .32, .3], gr, 14, parent=o); box("engine", (-.55, .9, .95), (.55, 3.0, 2.2), mat("#6d747b"), .07, o)
        lines("stand", [((-.3, 1.2, 1), (-.6, .9, .05))], .14, o)
    def pose(s, p, R, dist=0., pitch=0.):
        """dist: how far it has rolled; pitch: nose down about the front wheel"""
        Q = np.array(Matrix.Rotation(-pitch, 3, "X")).T; c = A(0, -3.9, 0); s.M = R @ Q; s.p = np.asarray(p, float) + R @ (c - Q @ c); place(s.o, s.p, s.M)
        s.roll(dist)
    def roll(s, dist):
        for w in s.w: w.rotation_euler = (dist/s.R, 0, 0)
    def at(s, v): return s.p + s.M @ np.asarray(v, float)

# ---------- things in a hand: the hand closes round (0, 0, 0), z runs to the thumb, the front (-y) looks out of the palm ----------
def phone(o, screen="game", colour="#3b3a46"):
    """in a hand, its screen to whoever holds it; screen: game, call, off"""
    c = {"game": "#58c4e8", "call": "#3fae6a", "off": "#30323c"}[screen]; e = empty("phone", o); e.location = (0, 0, .28); w, h = .42, .82
    P = [(x*(w-.13)+.13*math.cos(t), z*(h-.13)+.13*math.sin(t)) for x, z, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in np.radians(np.linspace(t0, t0+90, 6))]; n = len(P)
    obj("phone", [(x, y, z) for y in (-.03, .1) for x, z in P], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)], mat(colour), None, .055, False, e)
    k = .87; q = plate_(e, "screen", [(x*k, z*.92) for x, z in P], c, -.05, .025, 1); q.data.materials[0] = mat(c, 1, lit=screen != "off")
    box("lenses", (.06, .1, .38), (.33, .15, .7), mat("#6d6b7c"), .035, e); [ball("lens", (.195, .16, z), (.075, .02, .075), mat("#16161c"), 12, 6, 0, e) for z in (.46, .62)]
    if screen == "game": ball("sun", (.16, -.07, .42), (.12, .02, .12), mat("#ffe27a", 1, lit=True), 14, 8, 0, e); lines("ground line", [((-.33, -.07, -.4), (.33, -.07, -.4))], .04, e, "#2f7f4f"); box("block", (-.24, -.08, -.38), (-.02, -.06, -.16), mat("#e5533d", 1, lit=True), .025, e); box("block", (.06, -.08, 0), (.3, -.06, .1), mat("#f5c542", 1, lit=True), .025, e)
    if screen == "call": ball("face", (0, -.07, .25), (.18, .02, .18), mat("#fdf6e0", 1, lit=True), 18, 8, 0, e); [ball("button", (x, -.07, -.48), (.1, .02, .1), mat(k, 1, lit=True), 14, 8, 0, e) for x, k in ((-.19, "#e5533d"), (.19, "#c9f27a"))]
def laptop(o, screen="map", colour="#5b6470"):
    """open, stands on its base; screen: map (a radar with a red dot), off"""
    box("base", (-1.7, -1.1, 0), (1.7, 1.1, .16), mat(colour), .06, o); [lines("keys", [((-1.4, y, .18), (1.4, y, .18)) for y in (-.35, 0, .35, .7)], .05, o, "#aeb7c2")]; e = empty("lid", o); e.location = (0, 1.05, .14); e.rotation_euler = (math.radians(-14), 0, 0); box("lid", (-1.7, 0, 0), (1.7, .12, 2.3), mat(colour), .06, e); plate_(e, "screen", quad(-1.52, 1.52, .18, 2.12), "#17352c" if screen == "map" else "#2b2f38", -.03, .03, 1)
    if screen == "map": [stroke("ring", [(r*math.cos(t), -.06, 1.15+r*math.sin(t)) for t in np.linspace(0, 2*math.pi, 33)], .035, e, "#3f9a72") for r in (.3, .6, .88)]; ball("dot", (.42, -.08, 1.5), (.13, .02, .13), mat("#ff4a3d", 1, lit=True), 14, 8, 0, e)
def cane(o, L=5.4):
    """a bamboo walking stick with a crook, the crook in the hand"""
    tube("cane", smooth([(0, -.0, -L), (0, 0, -L*.5), (0, 0, -.4), (0, -.05, .25), (0, -.45, .62), (0, -.95, .5), (0, -1.1, .15)], 31), .13, mat("#c08a4a"), 10, (1, 0, 0), parent=o, line=.05); [stroke("knot", circle(.145, 13, (0, 0, -L+z)), .025, o) for z in np.arange(.8, L-.4, 1.1)]; lathe("tip", [(.17, -L-.05), (.17, -L+.25)], mat("#4a4a52"), n=14, line=.045, parent=o)
def slipper(o, colour="#da4d48"):
    """one plastic slipper, held by the heel: the toe is up"""
    P = [(.0, -.5), (.32, -.4), (.36, .3), (.44, 1.0), (.36, 1.62), (0, 1.8)]; P = P+[(-x, z) for x, z in P[-2:0:-1]]; lens("sole", wavy(P, 4), (0, .08), .11, mat(colour), .06, o); [stroke("strap", smooth([(q*.36, -.05, .55), (q*.2, -.3, .95), (0, -.12, 1.38)], 9), .075, o, "#fdf3e4") for q in (-1, 1)]
def featherduster(o):
    """the rod every child fears"""
    tube("rod", [(0, 0, -1.2), (0, 0, 2.2)], .09, mat("#c9954c"), 10, (1, 0, 0), parent=o, line=.045); lathe("feathers", [(.1, 1.9), (.5, 2.3), (.42, 2.7), (.62, 3.1), (.46, 3.5), (.6, 3.9), (.34, 4.4), (.02, 4.8)], mat("#a34a2e"), n=20, line=.06, parent=o); [stroke("feather", smooth([(.36*math.cos(t), .36*math.sin(t), 2.3+h), (.6*math.cos(t+.2), .6*math.sin(t+.2), 2.75+h)], 5), .03, o) for h in (0, .8, 1.5) for t in np.arange(6)*math.pi/3+h]
def flyswatter(o):
    """the electric racket against mosquitoes"""
    tube("handle", [(0, 0, -.9), (0, 0, 1.3)], .19, mat("#f0b43c"), 14, (1, 0, 0), parent=o, line=.05); stroke("hoop", [(.85*math.sin(t), 0, 2.5-1.2*math.cos(t)) for t in np.linspace(0, 2*math.pi, 41)], .11, o, "#2f7fc0"); lines("mesh", [((x, 0, 2.5-1.15*math.sqrt(1-(x/.85)**2)), (x, 0, 2.5+1.15*math.sqrt(1-(x/.85)**2))) for x in np.linspace(-.7, .7, 7)]+[((-.82*math.sqrt(1-(z/1.18)**2), 0, 2.5+z), (.82*math.sqrt(1-(z/1.18)**2), 0, 2.5+z)) for z in np.linspace(-1, 1, 8)], .022, o, "#9aa4ad")
def basket(o, colour="#d9b26a"):
    """bamboo basket, its mouth down: on a head it is a helmet"""
    lathe("basket", [(1.95, -.1), (2.02, .05), (1.9, .25), (1.55, 1.05), (.9, 1.45), (.02, 1.5)], mat(colour), n=36, line=.07, parent=o); [stroke("weave", [(r*math.cos(t), r*math.sin(t), z) for t in np.linspace(0, 2*math.pi, 37)], .03, o, "#8a5f2a") for r, z in ((1.88, .4), (1.74, .75), (1.4, 1.2), (.9, 1.48))]; [stroke("weave", [(r*math.cos(t), r*math.sin(t), z) for r, z in ((1.97, .12), (1.78, .62), (1.57, 1.08), (.92, 1.48), (.1, 1.53))], .025, o, "#8a5f2a") for t in np.arange(14)*math.pi/7]
def egg(o, colour="#f6dcc0"): ball("egg", (0, 0, 0), (.42, .42, .55), mat(colour), 24, 16, .055, o)
def remote(o): box("remote", (-.26, -.1, -.5), (.26, .12, 1.3), mat("#2b2a32"), .055, o); [ball("button", (x, -.12, z), (.07, .03, .07), mat(c, 1), 10, 6, 0, o) for z in (1.05, .7, .4, .1) for x, c in ((-.12, "#e5533d" if z > 1 else "#c3cad0"), (.12, "#c3cad0"))]
def torch(o, on=True):
    """a flashlight; it shines to the thumb"""
    tube("torch", [(0, 0, -.8), (0, 0, .7)], .22, mat("#3f8f5a"), 16, (1, 0, 0), parent=o, line=.05); lathe("head", [(.22, .7), (.42, 1.0), (.42, 1.35), (.38, 1.36)], mat("#4a4a52"), n=22, line=.05, parent=o); lathe("glass_", [(.36, 1.33), (.02, 1.37)], mat("#fff3b0" if on else "#c3cad0", 1, lit=on), n=20, line=0, parent=o)
def plug(o, colour="#fdf8f2"):
    """a plug with a piece of its cord"""
    box("plug", (-.26, -.18, -.25), (.26, .18, .4), mat(colour), .05, o); [tube("pin", [(x, 0, .4), (x, 0, .8)], .06, mat("#c3cad0"), 8, (1, 0, 0), parent=o, line=.03) for x in (-.13, .13)]; stroke("cord", smooth([(0, 0, -.25), (.1, .1, -1.0), (-.3, .3, -1.9), (.2, .2, -2.8), (0, .1, -3.6)], 21), .07, o, colour)
def paper(o, text="", w=1.7, h=2.3):
    """a sheet, a letter, a school report"""
    box("sheet", (-w/2, -.01, -.3), (w/2, .03, h-.3), mat("#fffdf6"), .045, o); lines("lines", [((-w*.36, -.04, h*.62-k*.3), (w*(.36 if k % 3 else .2), -.04, h*.62-k*.3)) for k in range(5)], .03, o, "#7a8790")
    if text: words(text, .34, "#d8352e", o, (0, -.05, h-.72), w*.84)
def money(o, colour="#7fb7a8"): [box("note", (-.95, -.02-.03*k, -.2+.05*k), (.95, -.0-.03*k, .7+.05*k), mat(colour if k % 2 else "#e39aa6"), .04, o) for k in range(3)]; words("500", .42, "#5a3b52", o, (0, -.13, .32))
def glasses(o, colour="#22232b", dark=True):
    """on a face: held by .face"""
    for q in (-1, 1): lens("lens", [(q*.55+.47*math.cos(t), .4*math.sin(t)-.05*(math.sin(t) > .6)) for t in np.linspace(0, 2*math.pi, 28, endpoint=False)], (0, -.1), .06, mat(colour if dark else "#dfeef5", 1), .06, o)
    stroke("bridge", smooth([(-.14, -.14, .08), (0, -.18, .16), (.14, -.14, .08)], 7), .06, o)
def helmet(o, colour="#d8443c"):
    """for the scooter: held by .head"""
    lathe("helmet", [(1.95, -1.35)]+[(2.05*math.cos(t), -.75+1.6*math.sin(t)) for t in np.linspace(-.2, math.pi/2-.02, 12)], mat(colour), n=44, line=.08, parent=o); stroke("rim", [(2.02*math.cos(t), 2.02*math.sin(t), -1.2) for t in np.linspace(0, 2*math.pi, 41)], .07, o, "#fdf3e4"); lens("peak", [(-1.2, -.1), (-.9, .16), (0, .24), (.9, .16), (1.2, -.1), (0, -.2)], (0, 0), .06, mat("#2b2a32"), .05, (lambda e: (setattr(e, "location", (0, -2.05, -1.1)), setattr(e, "rotation_euler", (math.radians(70), 0, 0)), e)[2])(empty("peak", o)))
def chopsticks(o): [tube("stick", [(x, 0, -1.2), (x*.35, 0, 2.2)], .06, mat("#8a4a2e"), 8, (1, 0, 0), parent=o, line=.035) for x in (-.1, .1)]
def friedegg(o):
    """a dish of fried egg in six pieces, for the tray"""
    lathe("dish", [(.02, 0), (.7, .02), (1.35, .2), (1.3, .26), (.7, .1), (.02, .08)], mat("#fdfcfa"), n=36, line=.06, parent=o); lathe("egg", [(1.0, .22), (1.05, .3), (.9, .36), (.02, .38)], mat("#f7c948"), n=30, line=.05, parent=o); lines("cuts", [((math.cos(t)*1.0, math.sin(t)*1.0, .4), (-math.cos(t)*1.0, -math.sin(t)*1.0, .4)) for t in np.arange(3)*math.pi/3], .035, o, "#b5762a")
