"""The five places of Mận's world, in space: build("bep", ["dem", "tet"]) -> Place. Rooms have four walls and a ceiling that are only seen from inside:
the camera may stand anywhere, behind a wall too. The middle of the free floor is (0, 0); the wall most shots see is at the back (+y)."""
from things import *
HOURS = {      # tint of what no lamp reaches, sky at the horizon and high up
    "ngay": ("#ffffff", "#d8f1fb", "#5cc0f2"), "trua": ("#fffdf0", "#eef9ff", "#48b4f0"), "chieu": ("#ffd2a4", "#ffd08a", "#f0906a"), "dem": ("#6f7fc0", "#3b4f8c", "#131c44"), "giong": ("#b4bcc6", "#8e9aa6", "#5f6b79"), "mua": ("#ccd4da", "#c3ced6", "#93a3b0")}
MOODS = {      # by: what all colours are multiplied by; pool, k, far: the light on the one it is about, how strong, how wide
    "none": dict(by=(1, 1, 1)), "anger": dict(by=(.5, .2, .22), pool=(1, .86, .78), k=.92, far=15.), "gloom": dict(by=(.36, .42, .62), pool=(.82, .88, 1), k=.6, far=13.), "spot": dict(by=(.12, .12, .22), pool=(1, .98, .9), k=1., far=12.),
    "warm": dict(by=(1.04, .9, .68)), "cold": dict(by=(.66, .84, 1.06))}
class Place:
    """spots: name -> (x, y, the way one looks there in degrees: 0 to the front, 90 to the right of the picture[, height of the seat]); bounds: x0, x1, y0, y1 of the free floor; inside; lamps"""
    def __init__(s, name, when): s.name, s.when, s.spots, s.lamps, s.inside, s.bounds, s.o, s.rain = name, when, {}, [], True, (-10, 10, -10, 6), empty(name), None; s.walls = None; s.hour = next((h for h in when if h in HOURS), "ngay"); s.night = s.hour == "dem"; s.wet = "mua" in when; s.tet = "tet" in when
    def add(s, name, /, *q, **k): o = add(name, *q, **k); o.parent = s.o; return o
    def lit(s):
        tint, lo, hi = HOURS[s.hour]
        if s.inside: tint = {"dem": "#b3978f", "mua": "#dfe5e8", "giong": "#c9cfd6", "chieu": "#ffd9b0"}.get(s.hour, "#ffffff")
        light(tint, s.lamps, (lo, hi))
def _window(s, x, y, z, w, h, yaw=0, shutters=None, view="garden", bars=5): s.add("window", x, y, z, yaw, w=w, h=h, shutters=shutters, bars=bars, view=view, sky={"dem": "night", "mua": "rain", "giong": "rain", "chieu": "morning"}.get(s.hour, "day"))
GREEN, BLUE = ("#3a9068", "#2c7a56"), ("#5aabc9", "#3f8caa")

def bep(s):
    s.bounds = (-11, 11, -10, 4.5); s.walls = (-14, 14, -13, 10); a = add("room"); a.parent = s.o; clear(a); room(a, -14, 14, -13, 10, 19.5, "#f6e3b0"); floor(a, -14, 14, -13, 10, "#d98d66", "#b9694a", 2.6)
    s.add("whitetiles", -6, 10, 5.4, w=16, h=5.4); s.add("bench", -6, 10); T = 5.4; s.add("stove", -7.6, 8.1, T); s.add("ricecooker", -12, 8.2, T); s.add("bottle", -3.4, 8.8, T); s.add("jar", -2.1, 8.7, T); s.add("jar", -.9, 8.9, T, inside="#c05a3a", cap="#d8443c"); s.add("thermos", 1, 8.4, T)
    _window(s, -8.6, 10, 11.6, 5.2, 5, view=None); s.add("ladles", -.9, 10, 14.6); s.add("leafhat", -.9, 10, 17.3); s.add("cupboard", 7.4, 10)
    s.add("curtain", 14, 3, 0, -90); s.add("door", -14, -5, 0, 90); s.add("calendar", -14, 3.5, 12.5, 90, name="THỨ BẢY", day="6"); _window(s, 2, -13, 7, 7, 6.5, 180, GREEN); s.add("table", -9, -11, 0, 180, w=6.5); s.add("pot", -10, -11, 4.8); s.add("jar", -7.4, -11, 4.8, inside="#e9b95a"); s.add("broom", 11.6, -10.6, 0, 180)
    s.spots = {"middle": (0, 0, 0), "left": (-4, 0, 60), "right": (4, 0, -60), "stove": (-7.6, 4.3, 180), "cooker": (-11.2, 4.4, 180), "cupboard": (7, 4.5, 180), "door": (11, 3, -90), "yard door": (-11, -5, 90), "meal left": (-7.2, -.4, 90, 0), "meal right": (7.2, -.4, -90, 0), "meal back": (-2.6, 5.0, 0, 0), "meal back right": (2.8, 5.0, 0, 0), "meal front": (0, -5.6, 180, 0)}
    if s.night: s.add("tubelight", 4, 10, 17.6)
    if s.tet: s.add("ricecakes", -10.2, 7.4, T, s=.8); s.add("fruits", -4.6, 7.3, T); s.add("bunting", 0, 9.6, 18.8, w=26, sag=.9, n=16)
def phong_khach(s):
    s.bounds = (-11, 11.5, -10, 5); s.walls = (-15, 15, -14, 10); a = add("room"); a.parent = s.o; clear(a); room(a, -15, 15, -14, 10, 21, "#f6d078", "#dca650", "#b57f33", 6.4); floor(a, -15, 15, -14, 10, "#d5dcc6", "#93a689", 3)
    s.add("altar", -5.6, 10); s.add("board", -5.6, 10, 17.4); s.add("clock", 7.4, 10, 14.6); s.add("sofa", 7.4, 9.8); s.add("teatable", 7.2, 1.6); s.add("peachvase", -13, 7.6); s.add("tv", -13.4, -3.5, 0, 90); s.add("armchair", 12.6, -4.5, 0, -90)
    s.add("curtain", 15, 3.5, 0, -90); s.add("door", -5.6, -14, 0, 180, w=7, open=True, behind="#33457a" if s.night else "#cfe9f5"); _window(s, 8, -14, 7, 6, 7, 180, GREEN); s.add("wallfan", 15, -4, 15.5, -90); s.add("certificate", -15, -3.5, 15, 90)
    s.spots = {"middle": (0, -1, 0), "left": (-4.5, -1, 60), "right": (2, -1, -60), "sofa left": (4.4, 6.9, 0, 3.0), "sofa": (7.4, 6.9, 0, 3.0), "sofa right": (10.5, 6.9, 0, 3.0), "armchair": (12.1, -4.5, -90, 2.9), "altar": (-5.6, 3.8, 180), "door": (-5, -11, 180), "kitchen door": (12.4, 3.5, -90), "tv": (-9, -3.5, -90)}
    if s.night: s.add("tubelight", 1.6, 10, 19.4)
    if s.tet: s.add("couplet", -5.6, 10, 8.6, gap=14.4); s.add("ricecakes", 6.4, 2.3, 2.55, s=.62); s.add("bunting", 0, 9.6, 20.4, w=29, sag=.9, n=18)
def phong_man(s):
    s.bounds = (-9, 9.5, -8, 3); s.walls = (-12.5, 12.5, -11, 9); a = add("room"); a.parent = s.o; clear(a); room(a, -12.5, 12.5, -11, 9, 19.5, "#c3e6d6", "#74b39d", "#5a9a84", 6.8); floor(a, -12.5, 12.5, -11, 9, "#ead9b8", "#bd9166", 2.6)
    s.add("bed", -6, 6); s.add("certificate", -8.6, 9, 16.6); s.add("hooks", -7.6, 9, 13.8); _window(s, 1.8, 9, 8.6, 6, 7.4, 0, BLUE); s.add("desk", 8.4, 7.1); s.add("chair", 8.2, 3.9, 0, 168); s.add("calendar", 7.9, 9, 14.8, s=.95); s.add("wallfan", 11, 9, 14.6)
    s.add("schoolbag", 11, 2.6, 0, -25); s.add("clothes", 2.6, 4.6); s.add("litter", 4.6, -1.0, 0, 10); s.add("slippers", -5.4, 1.6, 0, 20); s.add("sock", 6.6, .8, 0, 40); s.add("curtain", 12.5, -4, 0, -90, colour="#4f8fc0"); s.add("poster", -12.5, -1, 13, 90); s.add("football", -10.6, -8.6); s.add("table", 0, -9.6, 0, 180, w=7); s.add("book", -1.6, -9.6, 4.8, 170); s.add("book", -1.5, -9.6, 5.2, 188, colour="#2f7fc0"); _window(s, 0, -11, 9, 6, 6, 180, BLUE)
    s.spots = {"middle": (0, -1, 0), "left": (-4, -1.5, 60), "right": (4.5, -2.5, -60), "bed": (-6, 3.6, 0, 3.1), "bed end": (-2.2, 3.6, 0, 3.1), "desk": (8.2, 4.0, 180, 3.0), "window": (1.6, 6.2, 180), "door": (9.8, -4, -90)}
    if s.hour in ("ngay", "trua", "chieu"):      # the sun lies on the floor
        obj("sun patch", [(-1.2, 2.4, .02), (3.4, 1.0, .02), (6.2, -5.4, .02), (1.0, -4.4, .02)], [(0, 1, 2, 3)], mat("#ffc27a" if s.hour == "chieu" else "#fbeec2", .95, cast=True), None, 0, False, s.o)
    if s.night: s.add("tubelight", 1.8, 9, 18.2)
    if s.tet: s.add("peach", 4.4, 7.0, 0, s=.8); s.add("bunting", 0, 8.6, 18.8, w=24, sag=.9, n=14)
def _sky(s, front=True):
    if s.night:
        g = np.random.default_rng(5); [ball("star", (190*math.cos(a)*math.cos(e), 190*math.sin(a)*math.cos(e), 190*math.sin(e)), g.uniform(.3, .65), mat("#fff6cf", 1, lit=True), 6, 4, 0, s.o) for a, e in zip(g.uniform(0, 6.28, 130), g.uniform(.12, 1.2, 130))]
        ball("moon", (-52, 165, 96), 9, mat("#fff3c4", 1, lit=True), 30, 18, 0, s.o); [ball("crater", (-52+x, 156.6, 96+z), (r, .4, r), mat("#f0dc9a", 1, lit=True), 14, 8, 0, s.o) for x, z, r in ((-2.5, 2, 1.6), (3, -2.4, 2.0), (1.8, 3.6, 1.0))]
    if not s.night and s.hour not in ("mua",):
        for x, y, z, k, a in ((-40, 95, 52, 3.2, 0), (34, 100, 64, 3.6, 0), (4, 105, 84, 2.6, 0), (120, 40, 44, 3, -90), (120, -14, 58, 3.4, -90), (-30, -120, 46, 3, 180), (22, -120, 62, 3.2, 180), (-120, 10, 50, 3.2, 90), (-120, -50, 66, 2.8, 90)): s.add("cloud", x, y, z, a, k=k)
def nha_man(s):
    s.inside = False; s.bounds = (-20, 26, -20, 12); s.walls = (-26.5, 30.5, -28.5, 17); s.add("ground", colour="#94b86a"); o = add("room"); o.parent = s.o; clear(o); floor(o, -26, 30, -28, 17, "#d07a59", "#b45f42", 2.8); Y = 17; s.add("house", 0, Y, tet=s.tet, lit=s.night)
    s.add("kumquat", -4.6, 12.6); s.add("waterjar", -14.5, 11.5); s.add("broom", -10.4, Y-.5); s.add("slippers", 8, 13.4); s.add("bicycle", 16.6, 13.6, 0, 8); s.add("trellis", 24, 9, w=8); s.add("areca", -19.5, 21, h=24, seed=1); s.add("areca", 21.5, 22, h=26, seed=2); s.add("areca", -13, -40, h=17, seed=3); s.add("areca", 9, -44, h=20, seed=4); s.add("bush", 23, 19, r=5, n=12, seed=1); s.add("bush", -23, 19, r=5, n=12, seed=2)
    for y0, y1 in ((-28, -10.4), (2.4, 17)): s.add("lowwall", 30.5, (y0+y1)/2, 0, 90, w=y1-y0, h=7.2)
    s.add("gate", 30.2, -4, 0, 90); s.add("lowwall", 2, -28.5, w=56); s.add("lowwall", -26.5, -5.5, 0, 90, w=45)
    for i, x in enumerate(np.arange(-24, 30, 9)): s.add("bush", x, -33, r=4.6, n=9, seed=10+i)
    obj("lane", [(31, -60, .01), (44, -60, .01), (44, 60, .01), (31, 60, .01)], [(0, 1, 2, 3)], mat("#c9c1ae", .82, cast=True), None, 0, False, s.o)
    for y, w, h, c, r in ((-28, 13, 20, "#f0c9a0", "#b4513a"), (-13, 12, 27, "#a9d3c4", "#7c8f97"), (1.5, 13, 18, "#f3dd96", "#cf6446"), (16, 12, 24, "#e7a98f", "#7c8f97"), (30.5, 13, 19, "#b9cfe6", "#b4513a")): s.add("townhouse", 46, y, 0, -90, w=w, h=h, d=12, colour=c, roof=r, lit=s.night)
    for i, y in enumerate((-26, -12.5, 3.5, 16)): s.add("bush", 44, y, r=2.6, n=6, seed=30+i)
    _sky(s); s.spots = {"middle": (2, 2, 0), "left": (-4, 2, 60), "right": (8, 2, -60), "door": (6.5, 12.6, 0), "step": (6.5, 14.0, 0, 1.1), "jar": (-10.6, 10.6, -120), "gate": (26, -4, -90), "bike": (14.6, 10.4, 160)}
    if s.night: s.lamps = [((6.5, 14, 13), "#fff0c8", 24, .95)]
    if s.wet: [s.add("puddle", x, y, w=w) for x, y, w in ((-7, 4, 7), (10, -4, 9), (0, -10, 5))]
    if s.tet: s.add("bunting", 0, 13.6, 15.4, w=36, sag=1.4, n=22); s.add("peach", 1.0, 13.4, 0, s=1.05); s.add("flag", 17.6, 12.4)
def dau_ngo(s):
    s.inside = False; s.bounds = (-18, 18, -9, 6); s.walls = (-70, 70, -34, 14); s.add("ground", colour="#e0d8c4"); o = add("room"); o.parent = s.o; clear(o); patches(o, -26, 26, -14, 12, 30)
    s.add("bricks", -21, 14, w=32, h=10.5, words_=["KHOAN CẮT", "BÊ TÔNG"]); s.add("pole", -3.4, 11.6, lamp=True, lit=s.night)
    for i, (x, y, r) in enumerate(((2, 17, 5.5), (10, 18.5, 5.5), (18, 17, 5.5), (26, 18, 5.5), (34, 17, 5.5))): s.add("bush", x, y, r=r, n=10, seed=40+i)
    s.add("banana", 19, 21, h=12); s.add("banana", 31, 23, h=10); [s.add("townhouse", x, y, w=w, h=h, colour=c, roof=r, tank=t, lit=s.night) for x, y, w, h, c, r, t in ((-30, 26, 14, 21, "#f3dd96", "#cf6446", False), (-14, 30, 12, 27, "#b9cfe6", "#7c8f97", True), (3, 28, 11, 33, "#f3b9a4", "#cf7a62", False), (16, 32, 11, 27, "#cfe3bf", "#8fb58a", True), (31, 30, 13, 22, "#f0c9a0", "#b4513a", False))]
    s.add("stall", 8.5, 5); s.add("umbrella", 9.4, 8.6); s.add("stool", 3.4, .2); s.add("stool", 11.6, -.6, colour="#d8443c"); s.add("stool", 7.5, -2.4, colour="#f5c542"); s.add("stool", 8.4, 9.6, colour="#d8443c")
    obj("road", [(-150, -34, .005), (150, -34, .005), (150, -14, .005), (-150, -14, .005)], [(0, 1, 2, 3)], mat("#b9b6b0", .85, cast=True), None, 0, False, s.o); stroke("kerb", [(-150, -14, .02), (150, -14, .02)], .06, s.o); stroke("kerb", [(-150, -34, .02), (150, -34, .02)], .06, s.o)
    for x, w, h, c, r in ((-34, 14, 24, "#f3b9a4", "#cf7a62"), (-19, 13, 19, "#f3dd96", "#cf6446"), (-4, 13, 27, "#a9d3c4", "#7c8f97"), (11, 13, 21, "#f0c9a0", "#b4513a"), (26, 14, 29, "#b9cfe6", "#7c8f97"), (41, 13, 20, "#e7a98f", "#b4513a")): s.add("townhouse", x, -40, 0, 180, w=w, h=h, colour=c, roof=r, lit=s.night)
    [s.add("bush", x, -37, r=2.8, n=6, seed=60+i) for i, x in enumerate((-26, -11, 4, 19, 34))]; s.add("areca", -27, -37, h=20, seed=7)
    _sky(s); s.spots = {"middle": (0, -2, 0), "left": (-6, -2, 60), "right": (2, -4, -60), "stall": (8.4, 9.4, 0, 2.6), "blue stool": (3.4, .2, 40, 2.6), "red stool": (11.6, -.6, -150, 2.6), "yellow stool": (7.5, -2.4, 180, 2.6), "pole": (-5.6, 7.6, 0), "wall": (-14, 11, 0), "road": (0, -22, 90)}
    if s.night: s.lamps = [((1.6, 8.8, 12), "#fff0c8", 34, .9), ((9, 5, 10), "#ffe6ae", 14, .9)]; g = s.add("bulb", 8.3, 6.6, 12.2)
    if s.wet: [s.add("puddle", x, y, w=w) for x, y, w in ((-8, -5, 8), (12, -8, 9), (0, 4, 5), (-14, 2, 6))]
    if s.tet: s.add("banner", 6, 13, 21, w=17); s.add("peach", -8, 9.6, 0, s=1.1); s.add("bunting", -14, 13.4, 12.6, w=22, sag=1, n=14)
def clear(o):
    for c in list(o.children_recursive): bpy.data.objects.remove(c)

class Rain:
    """streaks round the camera's sight and rings where they land; step(frame) lets them fall"""
    def __init__(s, parent=None, n=520): s.n = n; s.o = lines("rain", [((0, 0, i*.01), (0, 0, i*.01+1)) for i in range(n)], .05, parent, "#f2f8fb"); s.o.data.materials[0] = mat("#eaf3f8", 1, lit=True); s.k = len(s.o.data.vertices)//n; s.V = np.array([v.co for v in s.o.data.vertices]); s.V = (s.V[:s.k]-s.V[:s.k].mean(0)); s.r = np.random.default_rng(1); s.P = s.r.uniform(0, 1, (n, 3)); s.L = s.r.uniform(.8, 1.7, n)
    def step(s, f, at=(0, 0), wide=60, deep=60, top=34, eye=None):
        z = (s.P[:, 2]-f*.07*(.8+.4*s.P[:, 0])) % 1; c = np.stack([at[0]+(s.P[:, 0]-.5)*wide-z*2.5, at[1]+(s.P[:, 1]-.5)*deep, z*top], 1); on = np.ones(s.n) if eye is None else (np.linalg.norm(c[:, :2]-np.asarray(eye)[:2], axis=1) > 16)*1.; move(s.o, (s.V[None]*np.stack([on, on, s.L*on], 1)[:, None]+c[:, None]).reshape(-1, 3))

PLACES = {"bep": bep, "phong-khach": phong_khach, "phong-man": phong_man, "nha-man": nha_man, "dau-ngo": dau_ngo}
def build(name, when=()):
    s = Place(name, list(when)); PLACES[name](s)
    if s.night and s.inside: s.lamps = [((0, 0, 12), "#ffe9b4", 31, 1.)]      # the lamp under the ceiling; the corners stay dark
    if s.hour == "chieu" and not s.inside: bpy.data.objects["sun"].rotation_quaternion = Vector((.8, .45, -.42)).to_track_quat("-Z", "Y")      # low: long shadows
    s.lit(); bpy.context.view_layer.update(); out = {}
    if s.walls:       # what stands at a wall goes out of sight with it when the camera looks in through that wall
        x0, x1, y0, y1 = s.walls
        for c in s.o.children:
            x, y = c.matrix_world.translation[:2]; d, k = min((y-y0, "front"), (x-x0, "left"), (x1-x, "right"), (y1-y, "back")); k = k if d < 2.6 and len(c.children) and c.name.split(".")[0] not in ("room", "ground") else None      # its nearest wall
            if k: out.setdefault(k, []).append(c)
    sides = {k: solid(s.o, [m for c in Q for m in c.children_recursive]) for k, Q in out.items()}; solid(s.o, [c for c in s.o.children_recursive if c not in sides.values()])
    def see():
        x, y = bpy.context.scene.camera.matrix_world.translation[:2]
        for k, q in sides.items(): q.hide_render = bool({"front": y < s.walls[2]+1.5, "back": y > s.walls[3]-1.5, "left": x < s.walls[0]+1.5, "right": x > s.walls[1]-1.5}[k])
    if sides: BEFORE.append(see)
    if s.wet and not s.inside: s.rain = Rain(); s.rain.step(0)
    return s
def solid(o, Q):
    """all that never moves becomes one mesh: much quicker to draw"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); Q = [c for c in Q if c.type == "MESH"]; V, F, M, S, UV, mats, n = [], [], [], [], [], {}, 0
    for c in Q:
        e = c.evaluated_get(dg); me = e.to_mesh(); k = len(me.vertices)
        if not k or not len(me.polygons): e.to_mesh_clear(); continue
        w = np.array(c.matrix_world); co = np.empty(k*3); me.vertices.foreach_get("co", co); V.append(co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]); lv = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", lv); lt = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_total", lt); mi = np.empty(len(me.polygons), int); me.polygons.foreach_get("material_index", mi); sm = np.empty(len(me.polygons), bool); me.polygons.foreach_get("use_smooth", sm)
        sl = [mats.setdefault(q.name, (len(mats), q))[0] for q in c.data.materials]; F.append((lv+n, lt)); M.append(np.array(sl)[np.minimum(mi, len(sl)-1)]); S.append(sm); uv = np.zeros(len(lv)*2)
        if me.uv_layers: me.uv_layers[0].data.foreach_get("uv", uv)
        UV.append(uv); n += k; e.to_mesh_clear()
    me = bpy.data.meshes.new("place"); V = np.concatenate(V); lv = np.concatenate([f[0] for f in F]); lt = np.concatenate([f[1] for f in F]); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(len(lv)); me.loops.foreach_set("vertex_index", lv); me.polygons.add(len(lt)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(lt)[:-1]])); me.polygons.foreach_set("loop_total", lt)
    for _, q in sorted(mats.values(), key=lambda q: q[0]): me.materials.append(q)
    me.polygons.foreach_set("material_index", np.concatenate(M)); me.polygons.foreach_set("use_smooth", np.concatenate(S)); me.uv_layers.new().data.foreach_set("uv", np.concatenate(UV)); me.update(calc_edges=True)
    [bpy.data.objects.remove(c) for c in Q]
    q = bpy.data.objects.new(o.name+" solid", me); bpy.context.scene.collection.objects.link(q); q.parent = o; return q
