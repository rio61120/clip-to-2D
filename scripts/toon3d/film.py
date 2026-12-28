"""One shot of a film, drawn by Blender from its plan (scripts/clip2d/stage.py writes it: every moment is a frame number there).
film.py -- PLAN OUT draw|look
Pictures are named after what is in them, so a held pose is drawn once and an edit draws only what it changed. OUT/<mode>.json says which
picture is on which frame, where the faces are, and what is wrong: somebody through a chair, a hand that does not reach, a face that is cut off."""
import sys, json, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from acts import *
from acts import _R, _slerp
import cast, cat, check, folk, fx, places, things
from bpy_extras.object_utils import world_to_camera_view

WALK, RUN = .27, .85        # units a frame when the sheet does not say how long a walk takes
OVER = 5                    # frames of a change of face, hand or head
BODY = 9                    # and of the whole body: it gathers, goes, and gives way
MOVES = {"do": "stand", "seat": 0, "legs": None, "on": None}      # what moves the whole body, and what bends it by so much that it needs a swing
BENDS = {"lean": 12, "side": 10, "twist": 14, "roll": 12, "dz": .4}
HIT, POINT = 8, 6           # frames until a blow lands (`hit`), and a pointing finger stands
GIVE = 6                    # frames in which the body takes up a blow
LAG = {False: 1, True: 2}   # frames an arm is behind the trunk, in a small change and in one of the whole body; the hand one more
TAKES = ("startle",)        # faces that go through the whole body
WIDE = {"full": 1.18, "half": 1.14}      # width of the picture against those who are in it
HEAD = {"full": 2.5, "half": 2.0, "close": 1.75}      # against the head of somebody alone: nearer than that and the picture is in their face
TALL = {"full": 1.22, "half": 1.2, "close": 1.6}     # its height against what is shown
deg = math.degrees
wrap = lambda a: (a+180) % 360-180
Z = lambda a: rot("Z", math.radians(a))

def heading(d): return deg(math.atan2(d[0], -d[1]))
def ease(t): t = min(1., max(0., t)); return t*t*(3-2*t)
def settle(t):
    """0 to 1, a little too far on the way, then back"""
    return 0. if t <= 0 else 1. if t >= 1 else 1.05*ease(t/.72) if t < .72 else 1+.05*(1-ease((t-.72)/.28))
def beat(t, n, k):
    """a movement with weight, t of n frames done, k: how much force -> (how far, how tall the body is): it gathers the other way, pressed
    together, shoots out long and a little too far, gives way, and rests"""
    x = t/n
    if x >= 1: return 1., 1.
    if k <= 0: return settle(x), 1.
    a, b = .34, .67; u = -.1*k*math.sin(math.pi/2*x/a) if x < a else -.1*k+(1+.18*k)*ease((x-a)/(b-a)) if x < b else 1+.08*k*(1-ease((x-b)/(1-b)))
    return u, float(np.interp(x, [0, a, (a+b)/2, b, .84, 1], [1, 1-.08*k, 1+.07*k, 1-.05*k, 1+.015*k, 1]))
def snap(x, p=6):
    """0 to 1 for a hand that hits, throws, points: back first, then faster and faster, the longest way in the last frame, and there it stands; p: how late"""
    return 1. if x >= 1 else max(0., x)**p-.16*math.sin(math.pi*max(0., x))
def strikes(k, do, was):
    """the hands that snap in a pose: those of `hit`, and one that begins to point"""
    w = k.get("hit"); return {"left", "right"} if w == "both" else ({w} if w else set()) | {q for q in ("left", "right") if isinstance(do.get(q), dict) and do[q].get("shape") == "point" and do[q] != was.get(q)}
def leap(x):
    """a jump, x of its time gone -> (how far through the air, how tall the body is)"""
    return min(1., max(0., (x-.28)/.5)), float(np.interp(x, [0, .22, .34, .53, .74, .84, .93, 1], [1, .84, 1.12, 1, 1.08, .86, 1.03, 1]))
def along(P, u):
    """the point u of the way along a line of points, and the way it goes there"""
    P = np.asarray(P, float); L = np.linalg.norm(np.diff(P, axis=0), axis=1); d = np.concatenate([[0], np.cumsum(L)]); s = u*d[-1]; i = int(min(len(L)-1, np.searchsorted(d, s, "right")-1)); f = (s-d[i])/max(1e-9, L[i]); return P[i]+(P[i+1]-P[i])*f, P[i+1]-P[i]

class Track:
    """where somebody or something stands on every frame: keys of (frame, over, spot, turn, go, via, hop)"""
    def __init__(s, film, keys, first=(0, 0, 0), talks=None):
        s.alive = talks is not None; s.K, now, turn, rides = [], np.array(first, float), 0., None
        for i, k in enumerate(keys):
            do = k.get("do") or {}; was = (keys[i-1].get("do") or {}) if i else do; whole = any(do.get(w, z) != was.get(w, z) for w, z in MOVES.items()) or k.get("hop") or not (talks and talks(k["at"])) and any(abs((do.get(w) or 0)-(was.get(w) or 0)) >= n for w, n in BENDS.items()); take = do.get("face") in TAKES and was.get("face") != do["face"]; force = k.get("force", 1.3 if take else 1. if whole else 0.) if i and s.alive else 0.      # who speaks bends without a swing
            on = do.get("on"); hits = strikes(k, do, was) if i and s.alive and not k.get("go") else set()
            if rides and on != rides: p, R = film.things[rides].matrix(k["at"]); now, turn = p*A(1, 1, 0), heading(R @ A(0, -1, 0))      # they get off where it stands
            rides = on
            to, face = film.where(k["spot"]) if k.get("spot") is not None else (now, None); to, face = (lambda q: (q[0], heading(q[1] @ A(0, -1, 0))))(film.things[on].matrix(k["at"])) if on else (to, face); go = k.get("go") if np.linalg.norm(to-now) > .3 else None; via = [film.where(v)[0] for v in k.get("via", [])] if go else []; way = np.array([now, *via, to]) if go or via else None
            dist = float(np.linalg.norm(np.diff(way, axis=0), axis=1).sum()) if go else 0.; over = 0 if k["at"] <= 0 and not go else k.get("over") or (max(8, round(dist/(RUN if go == "run" else WALK))) if go else min(max(14, round(BODY+2*k["hop"])) if k.get("hop") and s.alive else max(BODY if force else OVER, HIT if k.get("hit") else POINT if hits else 0), keys[i+1]["at"]-k["at"] if i+1 < len(keys) else 99))
            t = k.get("turn"); t = film.facing(t, k["at"]+over, to) if isinstance(t, str) else t; t = turn if t is None and face is None and not go else heading(way[-1]-way[-2]) if t is None and face is None else face if t is None else t
            blow = bool(hits and k.get("hit") and not talks(k["at"])); room = keys[i+1]["at"]-k["at"]-over if i+1 < len(keys) else 99; lag = max(0, min(LAG[force > 0], room-1)) if i and over and s.alive else 0
            s.K.append(dict(at=k["at"], over=over, hits=hits, blow=blow, lag=lag, rest=over+max(0, min(room, max(lag+1 if lag else 0, GIVE if blow else 0))), thrown=False, a=now, b=to, ta=turn, turn=t, go=go, way=way, dist=dist, hop=k.get("hop", 0), force=force, wind=min(7, over//4) if go == "run" and k.get("force", 1) > 0 and not (s.K and s.K[-1]["go"] and s.K[-1]["at"]+s.K[-1]["over"] >= k["at"]) else 0)); now, turn = to, t
        s.film = film
    def end(s, i): return s.K[i]["turn"]
    def key(s, f): return max((i for i, k in enumerate(s.K) if k["at"] <= f), default=0)
    def at(s, f):
        """(where, turned how, how far of its way it has gone)"""
        k = s.K[s.key(f)]; t = 1. if not k["over"] else min(1., max(0., (f-k["at"]+(0 if k["go"] else 1))/k["over"]))
        if k["go"]:
            w = k["wind"]/k["over"]; t = max(0., (t-w)/(1-w)); n = k["over"]-k["wind"]; g = min(.5, (3 if w else 6)/n); u = t*t/(2*g*(1-g)) if t < g else 1-(1-t)**2/(2*g*(1-g)) if t > 1-g else (t-g/2)/(1-g)       # off softly, and softly to a stop
            p, d = along(k["way"], u); h = heading(d); lead = min(1., (f-k["at"])/5); back = min(1., max(0., (k["at"]+k["over"]-f)/5)); return p, k["ta"]+wrap(h-k["ta"])*ease(lead) if back >= 1 else h+wrap(k["turn"]-h)*ease(1-back), u*k["dist"]
        u = leap(t)[0] if k["hop"] and s.alive else t if k["thrown"] else ease(t); return k["a"]+(k["b"]-k["a"])*u+A(0, 0, k["hop"]*4*u*(1-u)), k["ta"]+wrap(k["turn"]-k["ta"])*u, 0.

class Thing:
    def __init__(s, film, d):
        s.film, s.d, s.id, s.size = film, d, d["id"], d.get("size", 1); s.o = empty(s.id); s.rig = film.maker(d["thing"])(s.o, **d.get("make", {})); s.k = d.get("keys", []); s.parts = [c for c in s.o.children_recursive if c.type == "MESH"]; s.shown = [c.hide_render for c in s.parts]
        first = {"at": 0, "spot": d.get("spot", (0, 0)), "turn": d.get("turn")}; s.track = Track(film, [first, *s.k]); s.left = {}
    def matrix(s, f):
        p, t, way = s.track.at(f); tip = np.array(s.d.get("tilt", (0, 0, 0)), float)
        for k in s.k:
            if k.get("tilt") and f >= k["at"]: u = ease((f-k["at"]+1)/max(1, k.get("over") or OVER)); tip = tip+(np.array(k["tilt"], float)-tip)*u
        R = Z(t) @ rot("X", math.radians(tip[0])) @ rot("Y", math.radians(tip[1])) @ rot("Z", math.radians(tip[2])); roll = 0.
        if s.track.key(f) in s.left: k = s.track.K[s.track.key(f)]; R = _slerp(s.left[s.track.key(f)], R, min(1., (f-k["at"]+1)/max(1, k["over"])))
        for k in s.track.K: roll += np.linalg.norm(k["b"]-k["a"])*ease((f-k["at"]+1)/max(1, k["over"])) if f >= k["at"] else 0.
        if hasattr(s.rig, "roll"): s.rig.roll(roll)
        return p, R
    def let_go(s):
        """a thing that is put down or thrown starts from the hand it was in; thrown (with a `hop`) it is at full speed at once"""
        for i, k in enumerate(s.track.K):
            if i and k["over"] and s.holder(k["at"]-1) and not s.holder(k["at"]): s.film.move(k["at"]-1); k["a"], s.left[i], k["thrown"] = s.p.copy(), s.R.copy(), bool(k["hop"])
    def holder(s, f):
        """whose hand, head, back or chest it is in on this frame, or None: it stands by itself"""
        h = s.d.get("held")
        for k in s.k:
            if k.get("held") and f >= k["at"]: h = k["held"]
        return h if h and h != "none" else None
    def put(s, f):
        shown = s.d.get("show"); on = shown is None or any(a <= f < b for a, b in shown)
        for c, h in zip(s.parts, s.shown): c.hide_render = h or not on
        h = s.holder(f); tip = np.radians(s.d.get("tilt", (0, 0, 0))); T = rot("X", tip[0]) @ rot("Y", tip[1]) @ rot("Z", tip[2])
        if not h: p, R = s.matrix(f)
        else:
            who, part = h.split("."); q = s.film.people[who]; p, R = q.hold(part, s.d.get("upright", False)); R = R @ T; p = p+R @ (np.array(s.d.get("off", (0, 0, 0)), float)*s.size)
        s.p, s.R = p, R; place(s.o, p, R, s.size)
    def world(s, v): return s.p+s.R @ (np.asarray(v, float)*s.size)

class Person:
    def __init__(s, film, d, body, props=()):
        s.film, s.d, s.id, s.b, s.props = film, d, d["who"], body, list(props); s.K = d["poses"]; s.lips, s.blink = d.get("lips", {}), d.get("blink", {}); s.track = Track(film, s.K, talks=lambda f: any(str(f+q) in s.lips for q in (0, 3, 6))); s.shakes = d.get("shakes", []); s.S = [None]*len(s.K); s.X = {}; s.eye = []
        for i, k in enumerate(s.K):      # how high the eyes are in each pose, before anybody looks anywhere
            S = s.state(i, plain=True); S.apply(); bpy.context.view_layer.update(); s.eye.append(np.array(s.b.world(s.b.headp+s.b.Rh @ (np.array(s.b.eyes[0].place)*A(0, 1, 1)-s.b.pivot)))-S.v["root"])
    def words(s, i, extra=None):
        k = {**s.K[i]["do"], **(extra or {})}; q = s.track.K[i]; seat = s.film.seat(s.K[i].get("spot_was"))
        if seat is not None and "do" not in k: k["do"] = "sit" if seat > .5 else "floor"
        if k.get("do") == "sit" and "seat" not in k: k["seat"] = seat or 3.0
        if k.get("on"): k["turn"] = 0
        return {**k, "at": tuple(q["b"]), "turn": q["turn"]}
    def state(s, i, plain=False, extra=None):
        """pose i as numbers; its look, and hands on things, need everybody in place"""
        k = s.words(i, extra); on = k.pop("on", None); look_ = k.get("look"); aim = look_ if isinstance(look_, str) else None; far = {}
        if aim: k.pop("look")
        for w in ("left", "right"):
            h = k.get(w); to = h.get("to") if isinstance(h, dict) else None
            if isinstance(to, dict) and ("thing" in to or "person" in to): far[w] = to; k[w] = {**h, "to": {"world": (0, 0, 0)} if not plain else "down"}
        S = State(s.b, k); S.on, S.far, S.land = on, far, {w: s.track.K[i]["at"]+s.track.K[i]["over"]-1 for w in s.track.K[i]["hits"]}; f = s.K[i]["at"]+s.track.K[i]["over"]
        if aim and not plain:
            root = s.root(f, S)[0]; eye = root+s.eye[i]; t = s.film.point(aim, f, eye); R0 = np.array(_R(S.v)); base = S.v["head"].copy(); H = rot("Z", base[1]) @ rot("X", base[0]) @ rot("Y", base[2]); d = (R0 @ (H if "turn_head" in k or "nod" in k else rot("X", base[0]))).T @ (t-eye); yaw, el = heading(d), deg(math.atan2(d[2], math.hypot(d[0], d[1])))
            turn = 0. if "turn_head" in k or abs(yaw) < 14 else np.clip(yaw*.62, -52, 52); nod = 0. if "nod" in k or abs(el) < 10 else np.clip(-el*.55, -22, 24); S.v["head"] = base+np.radians([nod, turn, 0]); S.v["look"] = np.array([np.clip((yaw-turn)/32, -1, 1), np.clip((el+nod)/26, -1, 1)])
        return S
    def root(s, f, S=None):
        S = S or s.S[s.track.key(f)]
        if S is not None and getattr(S, "on", None): t = s.film.things[S.on]; p, R = t.matrix(f); return p, heading(R @ A(0, -1, 0))
        p, t, _ = s.track.at(f); return p, t
    def compile(s): s.S = [s.state(i) for i in range(len(s.K))]; s.X = {j: s.state(s.track.key(q["start"]), extra=q["do"]) for j, q in enumerate(s.shakes)}
    def aimed(s, S, f):
        """hands that are on something that may move; one that hit it stays where it struck"""
        for w, to in S.far.items():
            t = s.film.things.get(to.get("thing")); hit = S.land.get(w, f)
            if t and f > hit and not t.holder(hit): p, R = t.matrix(hit); S.hands[("right", "left").index(w)][0]["world"] = tuple(p+R @ (np.asarray(to.get("at", (0, 0, 0)), float)*t.size)); continue
            S.hands[("right", "left").index(w)][0]["world"] = tuple(s.film.things[to["thing"]].world(to.get("at", (0, 0, 0))) if "thing" in to else s.film.people[to["person"]].part(to.get("at", "shoulder")))
        return S
    def pose(s, f):
        i = s.track.key(f); q = s.track.K[i]; b = s.aimed(s.S[i], f); a = s.aimed(s.S[max(0, i-1)], f); t = f-q["at"]; lip, blink = s.lips.get(str(f)), s.blink.get(str(f), 0.); blink = 0. if min(b.v["small"]) < .8 or max(b.v["lo"]) > .6 else blink; p, turn, way = s.track.at(f)
        if b.on:
            p, turn = s.root(f, b)
            if i and t < q["over"] and s.S[i-1].on != b.on: e = ease((t+1)/q["over"]); p = q["a"]+(p-q["a"])*e; turn = q["ta"]+wrap(turn-q["ta"])*e
        def lift(S, k): return S.v["root"]-k["b"] if S.p.get("do") not in ("stand", "float", None) else A(0, 0, 0)
        def put(a, b, u, L, add=None, tall=1., parts=None):
            """the body u of the way from a to b, L above where the track says; tall: pressed together or stretched about what it stands or sits on; parts: as in mix"""
            r = a.v["root"]+(b.v["root"]-a.v["root"])*u; y = a.v["yaw"]+(b.v["yaw"]-a.v["yaw"])*u; h = b.p.get("seat", 0) if b.p.get("do") == "sit" else 0
            mix(a, b, u, lip, blink, {**(add or {}), "root": p+L+A(0, 0, h*(1-tall))-r, "yaw": math.radians(turn)-y, "squash": tall-1}, parts)
        shake = next((x for x in enumerate(s.shakes) if x[1]["start"] <= f < x[1]["end"]), None); n = q["over"]; first = {"face": ease((t+1)/min(3, max(1, n))), "head": settle((t+1)/min(4, max(1, n)))}
        if q["go"] and t < n+BODY+LAG[True]:      # on their way: the pose they arrive in, on walking legs
            L = sum(s.b.leg)*s.b.k; run = q["go"] == "run"; k = max(1, round(q["dist"]/(L*(1.05 if run else .8)))); w = stride(s.b, way, q["dist"]/k, run, .6); W = q["wind"]; own = [side in b.p and b.p[side] != "down" for side in ("right", "left")]
            if W: w["lean"] += float(np.interp(t, [0, W-1, W+2, W+9], [0, -.5, .16, 0]))      # leans back, then throws itself forward
            if t < n:
                if run: w["lean"] += float(np.interp(t, [n-6, n], [0, -.4]))      # brakes with the heels
                e = ease((t+1)/max(4, W)) if i else 1.
                put(a, b, e, lift(a, s.track.K[max(0, i-1)])*(1-e), s.gait(a, b, w, e, own), float(np.interp(t, [0, W-1, W+1, W+4], [1, .93, 1.05, 1])) if W else 1., first)
            else:
                m = BODY if run else OVER; e = min(1., (t-n+1)/m); u = settle(e); w["lean"] += (-.4 if run else 0.); after = settle((t-n+1-LAG[run])/m); put(b, b, 1., lift(b, q)*min(1., u), s.gait(b, b, w, 1-u, own, 1-after) if after < 1 else None, float(np.interp(e, [0, .35, .7, 1], [1, .95, 1.02, 1])) if run else 1.)
        elif shake is not None: j, x = shake; S = s.X[j]; put(b, s.aimed(S, f), .5-.5*math.cos(math.pi*(f-x["start"])/x.get("every", 4)), lift(b, q))
        elif i == 0 or t+1 >= q["rest"]: put(b, b, 1., lift(b, q))
        else:      # eyes, head, trunk, arm, hand: each a little after the one before; a hand on something, or one that hits, is there with the trunk
            u, tall = (snap((t+2)/n, 2.5), float(np.interp(t+1, [0, n/2, n-2, n, n+1, n+3, n+GIVE], [1, .94, 1.04, 1, .95, 1.02, 1]))) if q["blow"] else beat(t+1, n, q["force"]); far = wrap(q["turn"]-turn)
            if abs(far) > 1: h = float(b.v["head"][1]); most = max(1.25, abs(h)); first["add"] = {"head": A(0, float(np.clip(h+math.radians(far), -most, most)-h)*first["face"], 0)}      # the face is turned there before the body is
            behind = lambda lag: beat(max(0, t+1-lag), n, q["force"])[0]
            first["arms"] = [(snap((t+1)/n),)*2 if w in q["hits"] else (behind(0),)*2 if w in b.far else (behind(q["lag"]), behind(q["lag"]+1 if q["lag"] else 0)) for w in ("right", "left")]
            tall = leap((t+1)/n)[1] if q["hop"] else tall if b.p.get("do") not in ("lie", "ride", "pillion") else 1.
            put(a, b, u, lerp(lift(a, s.track.K[i-1]), lift(b, q), min(1., max(0., u))), first.pop("add", None), tall, first)
    def gait(s, a, b, w, e, own, swing=None):
        """what mix(a, b, e) needs on top to stand on the legs of a walk, e of the way into it; own: hands that keep to the pose; swing: how far the arms are in it, when they stop later"""
        swing = e if swing is None else swing
        mid = lerp(a.v["hips"], b.v["hips"], e); legs = [{"to": lerp(x["to"], y["to"], e), "pole": lerp(x["pole"], y["pole"], e), "foot": _slerp(x["R"], y["foot"], e)} for x, y in zip(a.legs, w["legs"])]
        arms = [None if o or swing <= 0 else {"mix": (x[0], y, swing), "pole": lerp(x[0].get("pole", (q*.5, .8, -.4)), y["pole"], swing)} for q, o, x, y in zip((-1, 1), own, a.hands, w["arms"])]
        return {"hips": lerp(a.v["hips"], w["hips"], e)-mid, "twist": w["twist"]*e, "lean": w["lean"]*e, "legs": legs, "arms": arms}
    def hold(s, part, upright=False):
        """(point, how a thing lies there): its z goes to the thumb, its front (-y) out of the palm; upright: it hangs or stands straight, as everything does on an open palm"""
        b = s.b; own = b.R
        if part in ("left", "right"):
            i = ("right", "left").index(part); h = b.hands[i]; bpy.context.view_layer.update(); M = np.array(h.o.matrix_world); H = M[:3, :3]/np.linalg.norm(M[:3, 0]); q = h.side; return np.array(h.grip.matrix_world)[:3, 3], own if upright or H[2, 1] > .8 else H @ np.stack([A(0, 0, q), A(0, -1, 0), A(q, 0, 0)], 1)
        if part == "head": y, z, _, _, top = b.d["hat"]; return b.world(b.headp+b.Rh @ (A(0, y, top)-b.pivot)), own @ b.Rh
        if part == "face": e = [np.array(x.place) for x in b.eyes]; m = (e[0]+e[1])/2; return b.world(b.headp+b.Rh @ (A(0, min(e[0][1], e[1][1], b.face.front(0, m[2]))-.12, m[2])-b.pivot)), own @ b.Rh
        if part in ("chest", "back"): j = 12; return b.world(b.on(0, b.tz[j]+b.hip, .1, part == "back")), own @ np.stack([b.X[j], -b.F[j], b.U[j]], 1) @ (rot("Z", math.pi) if part == "back" else np.eye(3))
        raise ValueError(f"{s.id} cannot hold a thing at {part!r}: left, right, head, face, chest, back")
    def part(s, name):
        b = s.b
        if name in ("left", "right"): return b.world(b.wrists[("right", "left").index(name)])
        if name == "head": return b.world(b.headp+b.Rh @ (A(0, b.d["hat"][0]-.6, b.d["hat"][4]-.3)-b.pivot))
        if name in ("shoulder", "shoulder left", "shoulder right"): i = 1 if name.endswith("left") else 0; return b.world(b.shoulders[i]+A(0, 0, .35))
        if name == "face": return b.world(b.headp+b.Rh @ (np.array(b.eyes[0].place)*A(0, 1, 1)-b.pivot))
        if name == "back": return b.world(b.on(0, b.sh[1]-.9, .1, True))
        if name == "belly": return b.world(b.on(0, b.hip+.45*(b.sh[1]-b.hip), .1))
        raise ValueError(f"no such part of {s.id}: {name}")
    def head(s): return [o for o in _tree(s.b.headroot) if not o.hide_render]
    def points(s, how):
        """what a camera has to see of them: all, from the belly up, or the head"""
        P = np.concatenate([check.world(o)[::5] for o in (s.head() if how == "close" else s.b.objects()+[c for x in s.props for c in _tree(x)]) if not o.hide_render and "lash" not in o.name])
        if how == "half": z0, z1 = P[:, 2].min(), P[:, 2].max(); H = np.concatenate([check.world(o)[::5] for o in s.head()]); low = H[:, 2].min()-1.25*(H[:, 2].max()-H[:, 2].min())*.62; P = P[P[:, 2] > max(z0, low)]
        return P
    def objects(s): return s.b.objects()+[c for x in s.props for c in _tree(x)]
    def sway(s):
        """hair, hems and ties come after the body; once for every frame, in order"""
        b = s.b; h, c = getattr(s, "loose", None) or (Spring(1.7, 1.2), Spring(1.1, .75)); s.loose = h, c; b.swing((b.R @ b.Rh).T @ h.step(b.world(b.headp+b.Rh @ A(0, 1, .6)))/b.k); x = c.step(b.world(b.H)); b.off = {"cloth": b.R.T @ x/b.k} if x.any() else {}
    def ball(s): b = s.b; lo, hi = b.d["chin"], b.d["hat"][4]; return b.world(b.headp+b.Rh @ (A(0, 0, (lo+hi)/2)-b.pivot)), (hi-lo)/2*b.k
def _tree(o): return [c for c in ([o]+list(o.children_recursive)) if c.type == "MESH"]

class Spring:
    """something that hangs on somebody: how far it is behind them, in the world"""
    def __init__(s, lag, most, w=.72, z=.32): s.lag, s.most, s.w, s.z, s.x, s.v, s.p = lag, most, w, z, A(0, 0, 0), A(0, 0, 0), None
    def step(s, p):
        goal = A(0, 0, 0) if s.p is None else (s.p-p)*s.lag; s.p = np.array(p, float); n = np.linalg.norm(goal); goal = goal*min(1., s.most/max(1e-9, n))
        s.v = s.v+(goal-s.x)*s.w**2-s.v*2*s.z*s.w; s.x = s.x+s.v
        if n < .01 and np.linalg.norm(s.x) < .03 and np.linalg.norm(s.v) < .03: s.x, s.v = A(0, 0, 0), A(0, 0, 0)      # at rest: a held pose is one picture
        return s.x

class Beast:
    def __init__(s, film, d):
        s.film, s.d, s.id, s.c, s.K = film, d, d["who"], cat.Cat(), d["poses"]; s.track = Track(film, s.K, talks=lambda f: False); s.props = []; s.blink = d.get("blink", {})
    def look(s, k, f):
        v = k.get("look", (0, 0))
        if not isinstance(v, str): return v, k.get("turn_head", 0.), k.get("nod", 0.)
        p, t, _ = s.track.at(f); eye = p+A(0, 0, 3.2); d = Z(t).T @ (s.film.point(v, f, eye)-eye); y, e = heading(d), deg(math.atan2(d[2], math.hypot(d[0], d[1]))); h = float(np.clip(y*.75, -80, 80)); n = float(np.clip(-e*.6, -35, 25)); return (np.clip((y-h)/30, -1, 1), np.clip((e+n)/26, -1, 1)), h, n
    def pose(s, f):
        i = s.track.key(f); q, k = s.track.K[i], s.K[i]["do"]; o = s.K[max(0, i-1)]["do"]; p, t, way = s.track.at(f); lo, th, nd = s.look(k, q["at"]+q["over"]); la, ta, na = s.look(o, q["at"]); go = q["go"] and f-q["at"] < q["over"]; e = f-q["at"]-(q["over"] if q["go"] else 0); u, tall = (1., 1.) if i == 0 and not q["go"] else beat(max(0, e+1), OVER, 0) if o.get("pose") == k.get("pose") and not q["force"] else beat(max(0, e+1), 7, q["force"] or 1.); tall = leap((e+1)/q["over"])[1] if q["hop"] and e < q["over"] else tall; h = 1. if u == 1 else settle((e+1)/4); m = lambda x, y: tuple(np.asarray(x)+(np.asarray(y)-np.asarray(x))*h)
        lid = max(k.get("lid", .35), s.blink.get(str(f), 0.)); w = dict(at=p, turn=t, look=m(la, lo), turn_head=ta+(th-ta)*h, nod=na+(nd-na)*h, tilt=k.get("tilt", 0.), lid=lid, mouth=k.get("mouth", "flat"), wag=.5*math.sin(f//4*4/14), squash=tall)
        if go: s.c.pose(pose="walk", phase=way/(5.2 if q["go"] == "walk" else 7.5), **w)
        else: s.c.pose(pose="walk" if q["go"] else o.get("pose", "sit"), to=k.get("pose", "sit"), u=u, **w)
    def sway(s): h = s.__dict__.setdefault("loose", Spring(1.5, 1.6)); s.c.late = s.c.R.T @ h.step(s.c.at_)/s.c.k
    def ball(s): return np.array(s.c.head.matrix_world)[:3, 3], 1.05*s.c.k
    def points(s, how): return np.concatenate([check.world(o)[::3] for o in (_tree(s.c.head) if how == "close" else s.c.objects()) if not o.hide_render])
    def head(s): return _tree(s.c.head)
    def part(s, name): return s.c.world(cat.POSES[s.K[0]["do"].get("pose", "sit")]["head"])
    def objects(s): return s.c.objects()

class Film:
    def __init__(s, plan, size, samples):
        s.plan = plan; reset(); s.scene = stage(size=size, samples=samples); s.aspect = size[0]/size[1]; own = plan.get("own", {}); s.own = {k: v for p in own.get("things", []) for k, v in own_program(p).items()}; [places.PLACES.update(own_program(p)["PLACES"]) for p in own.get("places", [])]; cast.GUESTS[:] = [own_program(p)["person"] for p in own.get("cast", [])]
        s.place = places.build(plan["place"], plan["when"]); s.solids = _tree(s.place.o); s.base = hashlib.sha256(json.dumps([plan["place"], plan["when"], size, samples, plan["code"]]).encode()).digest()
        s.things, s.people, s.other, s.fx = {}, {}, [], fx.Fx()
        for d in plan["things"]: s.things[d["id"]] = Thing(s, d)
        for d in plan["people"]:
            b = Body(d["who"], folk.FOLK[d["who"]]) if d["who"] in folk.FOLK else cast.person(d["who"], d.get("wear")); s.people[d["who"]] = Person(s, d, b)
        for d in plan["animals"]: s.people[d["who"]] = Beast(s, d)
        for d in plan["neighbours"]: p, t = s.where(d["spot"]); have = set(bpy.data.objects); B = folk.folk(d["who"], p[0], p[1], t if d.get("turn") is None else d["turn"]); s.other.append((B, [o for o in bpy.data.objects if o not in have and o.type == "MESH"], d))
        s.move(0); [p.compile() for p in s.people.values() if isinstance(p, Person)]; s.keys = [s.aim(k) for k in plan["camera"]]; s.compiled = True; [p.compile() for p in s.people.values() if isinstance(p, Person)]; [t.let_go() for t in s.things.values()]
    def facing(s, name, f, p):
        """the way from p to somebody or something, as the sheet has them on frame f"""
        if name == "camera": k = [q for q in s.plan["camera"] if q["at"] <= f][-1:] or s.plan["camera"][:1]; return (k[0]["facing"] if not isinstance(k[0].get("facing", 0), str) else 0)+k[0].get("aside", 0)
        if name in s.place.spots: return heading(s.where(name)[0]-p)
        d = next((d for d in s.plan["people"]+s.plan["animals"]+s.plan["things"] if d.get("id", d.get("who")) == name), None)
        if d is None: raise ValueError(f"nobody can turn to {name!r}: a person, an animal or a thing of the shot, a spot of the place, or \"camera\"")
        q = [k["spot"] for k in d.get("poses", []) if k["at"] <= f and k.get("spot") is not None] if "poses" in d else [d.get("spot")]+[k["spot"] for k in d["keys"] if k["at"] <= f and k.get("spot") is not None]; to = s.where(q[-1])[0] if q else A(0, 0, 0); return heading(to-p)
    def maker(s, name):
        f = s.own.get(name) or getattr(things, name, None)
        if not callable(f): raise ValueError(f"there is no thing {name!r}")
        return f
    def where(s, spot):
        """a named spot of the place, or x, y(, z) -> the point, and the way one looks there"""
        if isinstance(spot, str):
            if spot not in s.place.spots: raise ValueError(f"{s.plan['place']} has no spot {spot!r} (have: {', '.join(s.place.spots)})")
            q = s.place.spots[spot]; return A(q[0], q[1], 0), q[2]
        return A(*spot, *(0,)*(3-len(spot))), None
    def seat(s, spot): q = s.place.spots.get(spot, ()) if isinstance(spot, str) else (); return q[3] if len(q) > 3 else None
    def point(s, aim, f, eye):
        """what somebody looks at"""
        if aim == "camera": return s.camera(f)[0] if getattr(s, "keys", None) else eye+A(0, -30, 0)
        if aim in s.people: q = s.people[aim]; i = q.track.key(f); return q.root(f, q.S[i])[0]+q.eye[i] if isinstance(q, Person) else q.track.at(f)[0]+A(0, 0, 3)
        if aim in s.things:
            t = s.things[aim]; h = t.holder(f)
            if h: who = s.people[h.split(".")[0]]; return who.root(f)[0]+A(0, 0, who.eye[who.track.key(f)][2]*.62)+Z(who.root(f)[1]) @ A(0, -2, 0)
            return t.matrix(f)[0]+A(0, 0, .8)
        if aim in s.place.spots: return s.where(aim)[0]+A(0, 0, 4)
        raise ValueError(f"nobody can look at {aim!r}: a person, an animal or a thing of the shot, a spot of the place, or \"camera\"")
    def move(s, f):
        """everything where it is on frame f"""
        T = list(s.things.values()); [t.put(f) for t in T if not t.holder(f)]
        P = list(s.people.values()); lean = [p for p in P if isinstance(p, Person) and any("person" in to for S in p.S if S for to in S.far.values())]
        if not any(isinstance(p, Person) and None in p.S for p in P): [p.pose(f) for p in P if p not in lean]; [p.pose(f) for p in lean]
        else: [p.state(p.track.key(f), plain=True).apply() if isinstance(p, Person) else p.pose(f) for p in P]
        held = [t for t in T if t.holder(f)]; [t.put(f) for t in held]; both = {q for t in held for q in s.people.values() if isinstance(q, Person) and None not in q.S and any(to.get("thing") == t.id for to in q.S[q.track.key(f)].far.values())}
        if both: [q.pose(f) for q in both]; [t.put(f) for t in held]
        for B, _, d in s.other: [State(b, b.idle).apply(None, 1. if d.get("blink", {}).get(str(f)) else 0.) for b in B.values() if d.get("blink", {}).get(str(f)) != d.get("was")]; d["was"] = d.get("blink", {}).get(str(f))
        bpy.context.view_layer.update()
    # ---------- the camera ----------
    def aim(s, k):
        """a key of the sheet as numbers: where it looks, from which way, how high the picture is"""
        f = min(s.plan["frames"]-1, k["at"]+max(k["over"], 7)); s.move(f); on = k.get("on") or list(s.people); on = [on] if isinstance(on, (str, dict)) else on; how = k.get("size", "full"); pts, who = [], []
        if on and all(isinstance(v, (int, float)) for v in on): pts, centre = [A(*on)[None]], A(*on)
        else:
            for w in on:
                if w in s.people: pts.append(s.people[w].points(how if isinstance(how, str) and how != "wide" else "full")); who.append(s.people[w])
                elif w in s.things: pts.append(np.concatenate([check.world(o) for o in s.things[w].parts]))
                elif w in s.place.spots: pts.append((s.where(w)[0]+A(0, 0, 3))[None])
                else: raise ValueError(f"the camera cannot look at {w!r}: nobody and nothing in this shot is called that")
        P = np.concatenate(pts); yaw = k.get("facing", 0); yaw = s.people[yaw].root(f)[1] if isinstance(yaw, str) and isinstance(s.people.get(yaw), Person) else s.people[yaw].track.at(f)[1] if isinstance(yaw, str) else yaw; yaw += k.get("aside", 0); el = k.get("up", 4)
        back = Z(yaw) @ A(0, -math.cos(math.radians(el)), math.sin(math.radians(el))); r = Z(yaw) @ A(1, 0, 0); u = np.cross(back, r); X, Y = P @ r, P @ u; w, h = np.ptp(X), np.ptp(Y); mid = (X.min()+X.max())/2, (Y.min()+Y.max())/2; low = 0.
        if isinstance(how, (int, float)): H = float(how)
        elif how == "wide": H = 27. if s.place.inside else 34.
        else: hw = max([np.ptp(np.concatenate([check.world(o) for o in q.head()]) @ r) for q in who], default=0); H = max(h*TALL[how], hw*HEAD[how]/s.aspect if len(who) == 1 else 0, w*WIDE.get(how, 1.04)/s.aspect if len(who) != 1 or how == "full" else w*1.04/s.aspect)
        if who: low = {"close": .02, "half": .0, "full": .0}.get(how, 0.)*H
        if how == "half": low = max(0., (H*.5-h/2)-H*.1)*-1        # the head near the top, the words under it
        dx, dy = k.get("shift", (0, 0)); at = r*mid[0]+u*(mid[1]+low)+back*float((P @ back).mean())+r*dx*H*s.aspect+u*dy*H
        ref = who[0].root(f)[0] if who and isinstance(who[0], Person) else who[0].track.at(f)[0] if who else None
        return dict(at=k["at"], over=k["over"], look=at, yaw=yaw, up=el, H=H, fov=k.get("fov", 26), roll=k.get("roll", 0), follow=who[0] if k.get("follow") and who else None, ref=ref, shake=k.get("shake", 0))
    def camera(s, f):
        """(eye, point it looks at, height of the picture, fov, roll)"""
        i = max(j for j, k in enumerate(s.keys) if k["at"] <= f or j == 0); k = s.keys[i]
        def at(k):
            v = np.array([*k["look"], k["yaw"], k["up"], math.log(k["H"]), k["fov"], k["roll"]], float)
            if k["follow"]: q = k["follow"]; v[:3] += (q.root(f)[0] if isinstance(q, Person) else q.track.at(f)[0])-k["ref"]
            return v
        v = at(k); t = f-k["at"]
        if i and k["over"] and t < k["over"]: a = at(s.keys[i-1]); a[3] = v[3]-wrap(v[3]-a[3]); v = a+(v-a)*ease((t+1)/k["over"])
        H = math.exp(v[5]); el = math.radians(v[4]); back = Z(v[3]) @ A(0, -math.cos(el), math.sin(el)); d = H/2/math.tan(math.radians(v[6]/2)); look_ = v[:3]
        if k["shake"] and t < 12: e = k["shake"]*H*.02*(1-t/12); look_ = look_+A(math.sin(t*2.6)*.6, 0, math.cos(t*3.3))*e
        return look_+back*d, look_, H, v[6], v[7]
    def view(s, f):
        eye, at, _, fov, roll = s.camera(f)
        if not s.place.inside and eye[2] < .6: eye = A(eye[0], eye[1], .6)
        look(eye, at, fov, roll)
        if s.place.rain: d = unit(at-eye); c = eye+d*22; s.place.rain.step(s.plan["zero"]+f, (c[0], c[1]), eye=eye)
        s.fx.clear(); s.place.lit(); s.mood(f); n = s.plan.get("flash"); w = max(0., 1-f/n) if n and f < n else 0.; s.flash = round((1. if f < 2 or 4 <= f < 6 else w*.6) if w else 0., 3)
        if s.flash: q = bpy.data.node_groups["air"].nodes["tint"].outputs[0]; q.default_value = tuple(x+(1.25-x)*s.flash for x in list(q.default_value)[:3])+(1,)
        bpy.context.view_layer.update()
    def mood(s, f):
        """the light says what they feel: all the colours of the hour times those of the mood, and a pool of light on whom it is about"""
        now = {"by": A(1, 1, 1), "pool": A(1, 1, 1), "far": 14., "k": 0., "on": A(0, 0, 0)}; n = air().nodes
        for m in s.plan.get("mood", []):
            if f < m["at"]: break
            q = places.MOODS[m["mood"]]; u = ease((f-m["at"]+1)/max(1, m["over"])) if m["at"] else 1.; to = {"by": A(*q["by"]), "pool": A(*q.get("pool", (1, 1, 1))), "far": q.get("far", 14.), "k": q.get("k", 0.) if m.get("on") else 0., "on": s.people[m["on"]].ball()[0]-A(0, 0, 2) if m.get("on") else now["on"]}
            if not now["k"]: now.update({k: to[k] for k in ("pool", "far", "on")})
            now = {k: now[k]+(to[k]-now[k])*u for k in now}
        by = now["by"]; s.felt = "" if not s.plan.get("mood") else " ".join(f"{x:.3f}" for x in [*by, *now["pool"], now["far"], now["k"], *now["on"]])
        if not s.felt: return
        for q in [n["tint"].outputs[0]]+[n[f"lamp {k}"].inputs[7] for k in range(LAMPS)]: q.default_value = tuple(A(*list(q.default_value)[:3])*by)+(1,)
        for e in next(x for x in bpy.context.scene.world.node_tree.nodes if x.type == "VALTORGB").color_ramp.elements: e.color = tuple(A(*list(e.color)[:3])*by)+(1,)
        if now["k"] > 0: k = LAMPS-1; n[f"at {k}"].inputs[1].default_value = tuple(now["on"]); n[f"far {k}"].inputs[1].default_value = now["far"]*.3; n[f"far {k}"].inputs[2].default_value = now["far"]; n[f"far {k}"].inputs[3].default_value = now["k"]; n[f"lamp {k}"].inputs[7].default_value = tuple(now["pool"])+(1,)
    def effects(s, f):
        """dust, lines and marks as they are on frame f; the camera already stands"""
        mien = lambda k: k["do"].get("face") or ("startle" if k["do"].get("pose") == "scared" else "asleep" if k["do"].get("pose") == "lie" and k["do"].get("lid", 0) >= 1 else None); M = np.array(bpy.context.scene.camera.matrix_world)[:3, :3]; right, up = M[:, 0], M[:, 1]; wet = s.place.wet and not s.place.inside; cam = bpy.context.scene.camera
        for p in s.people.values():
            T = p.track; k = getattr(p, "b", None); size = .8 if k else .4
            for i, q in enumerate(T.K):
                if f < q["at"]: break
                at, face, old = p.K[i], mien(p.K[i]), mien(p.K[i-1]) if i else None; new = face != old if i else face == "asleep"; names = [x for x in at.get("fx", [fx.AUTO[face]] if new and face in fx.AUTO else [])]
                if any(mien(p.K[j]) != face for j in range(i+1, T.key(f)+1)): names = []
                for name in names:
                    c, r = p.ball(); x, y, z = world_to_camera_view(bpy.context.scene, cam, Vector(c)); side = p.__dict__.setdefault("side", {}).setdefault(i, 1 if x < .5 else -1); s.fx.by_head(name, f-q["at"]-(q["wind"] or (2 if q["force"] else 0)), c, r, up, right, side, k.R @ k.Rh[:, 0] if k else right, (1-y)*2*z*math.tan(cam.data.angle_y/2) if 0 < y < 1 else 99.)
                if q["hop"] and i:
                    land = q["at"]+math.ceil(.78*q["over"])
                    for w in (-1, 1): s.fx.dust(f-land, q["b"]+A(w*1.1, -.4, 0), A(w, 0, 0), size*(.7+.12*min(4, q["hop"])), wet)
                if q["go"] != "run" or f > q["at"]+q["over"]+fx.DUST: continue
                L = sum(k.leg)*k.k if k else 0; step = q["dist"]/max(1, round(q["dist"]/(L*1.05))) if k else 3.75; end = q["at"]+q["over"]
                for g in range(max(q["at"]+q["wind"]+1, f-fx.DUST+1), min(f, end)+1):
                    a, b = T.at(g-1)[2]/step+.6, T.at(g)[2]/step+.6; pt = T.at(g)[0]
                    if math.floor(b) > math.floor(a): h = unit(pt-T.at(g-1)[0]+A(0, -1e-6, 0)); s.fx.dust(f-g, pt-h*.6+np.cross(h, A(0, 0, 1))*(.4 if math.floor(b) % 2 else -.4), -h, size, wet)
                h = unit(T.at(end)[0]-T.at(end-2)[0]+A(0, -1e-6, 0))
                for w in (-1, 1): s.fx.dust(f-end+3, q["b"]+h*.8+np.cross(h, A(0, 0, 1))*w*.7, h*.6+np.cross(h, A(0, 0, 1))*w*.5, size*1.25, wet)
                if f <= end and f > q["at"]: d = T.at(f)[0]-T.at(f-1)[0]; v = float(np.linalg.norm(d)); v > .5 and s.fx.rush(f, T.at(f)[0], d/v, (k.d["hat"][4]*k.k if k else 3.), 1. if k else 1.6, v)
        for t in s.things.values():
            if not isinstance(t.rig, things.Scooter) or t.holder(f): continue
            for g in range(max(1, f-fx.DUST+1), f+1):
                (a, _), (b, R) = t.matrix(g-1), t.matrix(g); v = float(np.linalg.norm(b-a))
                if g % 3 == 0 and v > .2: s.fx.dust(f-g, b+R @ A(.3*(-1)**g, 4.6*t.size, 0), -(b-a)/v, .6 if not wet else .8, wet)
        s.fx.show()
    def name(s, f):
        """what is in the picture, as a name"""
        h = hashlib.sha256(s.base); cam = np.array(bpy.context.scene.camera.matrix_world); h.update(np.round(cam, 4).tobytes()); h.update(f"{bpy.context.scene.camera.data.angle_y:.5f} {s.flash} {s.felt} {s.plan['zero']+f if s.place.rain else ''}".encode())
        for o in [q for p in s.people.values() for q in p.objects()]+[q for t in s.things.values() for q in t.parts]+[q for _, Q, _ in s.other for q in Q]+s.fx.objects():
            if o.hide_render: continue
            n = len(o.data.vertices); V = np.empty(n*3, np.float32); o.data.vertices.foreach_get("co", V); h.update(np.round(V, 3).tobytes()); h.update(np.round(np.array(o.matrix_world), 4).tobytes()); h.update((o.name+"".join(m.name for m in o.data.materials if m)).encode())
        return h.hexdigest()[:20]
    # ---------- what is wrong ----------
    def box(s, objs):
        """left, right, top, bottom of something in the picture, 0 to 1"""
        P = np.concatenate([check.world(o)[::4] for o in objs]); c = bpy.context.scene.camera; V = np.array([world_to_camera_view(bpy.context.scene, c, Vector(p))[:3] for p in P[::max(1, len(P)//300)]]); return [round(float(v), 3) for v in (V[:, 0].min(), V[:, 0].max(), 1-V[:, 1].max(), 1-V[:, 1].min())], float(V[:, 2].min())
    def faces(s, f):
        out = {}
        for w, p in s.people.items():
            if isinstance(p, Person):
                b, z = s.box(p.head()); out[w] = b if z > 0 else [9, 9, 9, 9]
        return out
    def wrong(s, f):
        out, P = [], {w: p for w, p in s.people.items()}; eye = Vector(s.camera(f)[0]); dg = bpy.context.evaluated_depsgraph_get(); on = {}
        say = lambda level, text: out.append([level, f, text])
        for w, p in P.items():
            objs = [o for o in p.objects() if check.solid(o)]; low = min(float(check.world(o)[:, 2].min()) for o in objs) if objs else 0
            if low < (-.18 if isinstance(p, Person) else -.6): say("error", f"{w} is {-low*15:.0f} cm under the ground")
            if isinstance(p, Person):
                k = p.track.K[p.track.key(f)]; S = p.S[p.track.key(f)]; do = S.p.get("do", "stand"); base = p.root(f)[0][2]
                if do == "stand" and low-base > .35 and not k["go"]: say("review", f"{w} stands {low*15:.0f} cm above the ground")
                for i, side in enumerate(("right", "left")):
                    if p.b.reach[i] > .35: say("review", f"{w}'s {side} hand does not reach: {p.b.reach[i]*15:.0f} cm short. Stand nearer, or lean")
                n = sum(check.own(p.b).values())
                if n > 60: say("review", f"an arm of {w} goes through their own body ({', '.join(check.own(p.b))})")
                deep = check.inside(objs, s.tree())
                if deep: say("review", f"{w} is {deep*15:.0f} cm inside something of the place")
                face = p.part("face"); c = world_to_camera_view(bpy.context.scene, bpy.context.scene.camera, Vector(face)); d = p.b.R @ p.b.Rh @ A(0, -1, 0); seen = float(d @ unit(np.array(eye)-face)); talks = str(f) in p.lips or any(str(f+q) in p.lips for q in (3, 6))
                if talks and not (.02 < c[0] < .98 and .02 < c[1] < .98 and c[2] > 0): say("review", f"{w} speaks out of the picture")
                elif talks and seen < -.2: say("review", f"{w} speaks with the back of the head to the camera")
                elif c[2] > 0 and 0 < c[0] < 1 and 0 < c[1] < 1 and seen > 0:
                    mine = set(p.objects()); B = p.b; spots = [np.array(x.place) for x in B.eyes]+[A(0, B.face.front(0, B.mouth.z), B.mouth.z)]
                    for q in spots:
                        o = B.world(B.headp+B.Rh @ (q-B.pivot)); u = unit(np.array(eye)-o); hit = bpy.context.scene.ray_cast(dg, Vector(o+u*.8), Vector(u), distance=float(np.linalg.norm(np.array(eye)-o))-1)
                        if hit[0] and not hit[4].hide_render and hit[4] not in mine and not s.see_through(hit): say("review", f"something ({s.whose(hit[4])}) is in front of {w}'s face"); break
                b, deep = s.box(p.head())
                if deep > 0: [say("review", text) for text in s.cut(w, p, b, seen, f)]
                if b[1]-b[0] > .72 and b[0] < 1 and b[1] > 0: say("review", f"{w}'s head is {b[1]-b[0]:.0%} of the picture's width: too near, unless this is a close-up on purpose")
        names = list(P)
        for i, a in enumerate(names):
            for b in names[i+1:]:
                n = check.through([o for o in P[a].objects() if check.solid(o)], [o for o in P[b].objects() if check.solid(o)]); m = sum(n.values())
                if m > 80: say("review", f"{a} and {b} go through each other ({', '.join(sorted(n))})")
            for t in s.things.values():
                h = t.holder(f)
                if (h and h.startswith(a+".")) or not any(not o.hide_render for o in t.parts) or (isinstance(P[a], Person) and (P[a].S[P[a].track.key(f)].on == t.id or any(to.get("thing") == t.id for to in P[a].S[P[a].track.key(f)].far.values()))): continue
                n = check.through([o for o in P[a].objects() if check.solid(o)], [o for o in t.parts if check.solid(o) and not o.hide_render]); m = sum(n.values())
                if m > 60: say("review", f"{a} and {t.id} go through each other ({', '.join(sorted(n))})")
        return out
    def cut(s, w, p, b, seen, f):
        """who is cut by an edge of the picture: the head, or a hand that says something. Not who only stands near the camera, back to us, nor who passes the edge on foot"""
        k = [q for q in s.plan["camera"] if q["at"] <= f][-1]; on = k.get("on") or list(s.people); shown = w == on or isinstance(on, list) and w in on; way = p.track.K[p.track.key(f)]; out = []
        if (seen <= 0 and not shown) or way["go"] and f < way["at"]+way["over"]: return out
        edges = lambda b, least: [name for name, by in (("left", -b[0]), ("right", b[1]-1), ("upper", -b[2]), ("lower", b[3]-1)) if by > least]
        here = lambda b: b[0] < 1 and b[1] > 0 and b[2] < 1 and b[3] > 0
        if here(b) and (e := edges(b, .02*(b[1]-b[0]))): out.append(f"{w}'s head is cut by the {' and '.join(e)} edge of the picture")
        if shown and k.get("size") != "close" and here(b):
            for i, side in enumerate(("right", "left")):
                do = p.K[p.track.key(f)]["do"].get(side); h = p.b.hands[i]
                if do in (None, "down", "behind", "hip", "lap"): continue
                q, z = s.box([h.palm, *h.f])
                if z > 0 and (e := [x for x in edges(q, .25*(q[1]-q[0])) if x != "lower"]): out.append(f"{w}'s {side} hand is {'cut by' if here(q) else 'outside'} the {' and '.join(e)} edge of the picture")
        return out
    def see_through(s, hit): return any(m and m.use_backface_culling for m in hit[4].data.materials) and Vector(hit[2]).dot(bpy.context.scene.camera.matrix_world.translation-hit[1]) < 0
    def whose(s, o):
        for w, p in s.people.items():
            if o in p.objects(): return w
        return next((t.id for t in s.things.values() if o in t.parts), "the place")
    def tree(s):
        if not hasattr(s, "_t"): s._t = check.place_tree(s.solids)
        return s._t
    def held(s):
        """the frames on which a pose, a walk or a move of the camera has come to rest: what has to be looked at"""
        n = s.plan["frames"]; F = {min(n-1, OVER+2)}
        for p in [*s.people.values(), *s.things.values()]:
            for k in p.track.K:
                if k["at"] or k["over"]: F.add(k["at"]+(k["over"]+5 if k["go"] else k["rest"]+1))
                if k["go"]: F.add(k["at"]+k["over"]//2)
                if k["hits"]: F.add(k["at"]+k["over"]-1)
        for p in s.people.values():
            for x in getattr(p, "shakes", []): F.add(x["start"]+x.get("every", 4))
        for k in s.keys: F |= {k["at"]+max(k["over"]+1, OVER+2)}
        F = sorted(f for f in F if 0 <= f < n); out = []
        for f in F:
            if not out or f-out[-1] >= 4: out.append(f)
        return out

def main(plan, out, mode):
    plan = json.loads(Path(plan).read_text(encoding="utf-8")); out = Path(out); out.mkdir(parents=True, exist_ok=True); full = mode == "draw"; w, h = plan["size"]
    film = Film(plan, (w, h) if full else (540, 960), 16 if full else 8); frames, faces, bad, drawn = [], {}, [], 0; held = film.held()
    for f in range(plan["frames"]) if full else held:
        film.move(f); film.view(f)
        if f in held: faces[f] = film.faces(f); bad += film.wrong(f)
        film.effects(f); n = film.name(f); frames.append([f, n]); path = out/f"{n}.png"
        if not path.is_file(): part = out/f"part-{n}.png"; shot(part); part.replace(path); drawn += 1
        if full: [p.sway() for p in film.people.values()]
        if full and f % 30 == 0: print(f"FRAME {f}/{plan['frames']}", flush=True)
    (out/f"{mode}.json").write_text(json.dumps({"plan": plan["key"], "frames": frames, "faces": faces, "wrong": bad, "drawn": drawn}, ensure_ascii=False), encoding="utf-8")
if __name__ == "__main__":
    v = sys.argv[sys.argv.index("--")+1:]
    try: main(*v)
    except ValueError as e: print(f"SHEET {e}", flush=True); sys.exit(3)
