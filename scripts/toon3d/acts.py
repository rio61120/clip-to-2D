"""What people do: faces, hands, and ways to stand, sit, kneel, lie, walk, run. A pose is a dict of plain words; State works it out for
one body and mixes one pose into the next. Angles in degrees here, as in film.json."""
from people import *

FACES = {       # what a face adds to the eyes, brows and mouth a character always has
 "neutral": {}, "happy": dict(curve=.16, lo=.12, brow=(.06, -.05)), "laugh": dict(lo=1, brow=(.12, -.1), lip=("laugh", 1)), "smile": dict(brow=(.08, -.05), lip=("laugh", .55)),
 "roll": dict(up=.35, look=(.3, .95), brow=(.02, 0), curve=-.08), "doubt": dict(up=(.4, .12), brow=((-.06, .15), (.16, -.1)), curve=-.04), "panic": dict(up=0, small=.65, brow=(.2, -.35), lip=("grit", 1), signs=("sweat",)),
 "angry": dict(up=.3, slope=.35, brow=(-.08, .4), curve=-.14), "furious": dict(up=.25, slope=.4, brow=(-.1, .45), lip=("grit", 1), signs=("vein",)), "shout": dict(up=.15, slope=.35, brow=(-.06, .4), lip=("gape", .9), signs=("vein",)),
 "cry": dict(up=.35, lo=.3, slope=-.3, brow=(.1, -.4), lip=("gape", .6), signs=("tears",)), "sad": dict(up=.3, slope=-.25, brow=(.05, -.35), curve=-.14), "sing": dict(lip=("a", .9), brow=(.1, -.05)), "sleepy": dict(up=.68, brow=(-.02, 0)), "asleep": dict(up=1, curve=0),
 "startle": dict(up=0, small=.55, brow=(.3, -.12), lip=("gape", 1)), "gasp": dict(up=.4, brow=(.12, -.3), lip=("o", 1)), "sly": dict(up=.4, lo=.25, slope=.12, brow=(-.03, .15), curve=.14), "shy": dict(lo=.2, brow=(.08, -.2), curve=.1, signs=("blush",)), "bored": dict(up=.5, brow=(-.03, 0), curve=-.06)}
HANDS = {       # curl of the little, ring, middle and index finger, spread, thumb (0 out, 1 folded)
 "relaxed": (.3, .22, None), "open": (.04, .8, 0), "flat": (.02, .1, .3), "fist": (1, 0, 1), "point": ((1, 1, 1, 0), .1, .8), "peace": ((1, 1, 0, 0), .8, 1), "ok": ((.05, .1, .2, .75), .5, .75), "thumb": (1, 0, 0), "stop": (0, .25, .1), "wave": (.08, .6, 0), "grab": (.5, .6, .1), "pinch": ((.3, .35, .45, .7), .2, .7), "hold": (.62, .1, .6), "grip": (.86, .05, .85), "offer": (.18, .35, .1), "phone": ((.5, .34, .3, .34), .25, .12), "type": ((.35, .35, .35, .3), .4, .4)}

def spot(b, i, name):
    """a place for a hand that every body has: the arm's goal and how the hand lies there; i: 0 right, 1 left"""
    q = (-1, 1)[i]; d, f = b.d, b.face; T = d["torso"]; zs = b.sh[1]; far = sum(b.al); w = lambda z: float(np.interp(z-b.hip, b.tz, b.tr[:, 0])); fr = lambda z: float(np.interp(z-b.hip, b.tz, b.tr[:, 1])-np.interp(z-b.hip, b.tz, b.tr[:, 3])); zm = b.mouth.z; hk = .55*b.hands[0].k
    if name == "down": return {}, {"back": (q, -d.get("shows", .25), 0)}      # shows: how much of the back of the hand one sees from the front
    ex = max(float(np.max(f.C[0])), max((abs(o.location[0])+.5 for o in getattr(b, "ears", [])), default=0)) + hk + .12; rise = lambda x, y: math.sqrt(max(.04, far*far*.97-(x-b.sh[0])**2-y*y))
    if name == "up": x = min(max(b.sh[0]+far*.5, ex), b.sh[0]+far*.9); return {"to": (q*x, -.3*far, zs+min(far*.4, rise(x, .3*far)*.8)), "pole": (q*.9, .3, -1)}, {"dir": (q*.12, -.05, 1), "back": (0, 1, 0)}
    if name == "high": x = min(max(b.sh[0]+far*.34, ex), b.sh[0]+far*.85); return {"to": (q*x, -.08*far, zs+rise(x, .08*far)), "pole": (q, .2, 0)}, {"dir": (q*.1, 0, 1), "back": (0, 1, 0)}
    if name == "raise": x = min(max(b.sh[0]+far*.45, ex), b.sh[0]+far*.85); return {"to": (q*x, -.34*far, zs+min(far*.3, rise(x, .34*far)*.7)), "pole": (q, .3, -.7)}, {"dir": (0, -1, .3), "back": (q, 0, .1)}
    if name == "out": return {"to": (q*(b.sh[0]+far*.42), -fr(zs)-far*.55, zs-far*.12), "pole": (q*.8, .5, -.8)}, {"dir": (q*.3, -1, .1), "back": (0, .2, -1)}
    if name == "side": return {"to": (q*(b.sh[0]+far*.8), -.15*far, zs-far*.3), "pole": (q*.2, .8, -.6)}, {"dir": (q, -.1, .1), "back": (0, .3, -1)}
    if name == "front": return {"to": (q*b.sh[0]*.6, -fr(zs-.3)-far*.62, zs-far*.1), "pole": (q*.8, .2, -.9)}, {"dir": (-q*.05, -1, .15), "back": (q*.2, .1, 1)}
    if name == "read": return {"to": (q*b.sh[0]*.75, -fr(zs-.6)-far*.5, zs-far*.34), "pole": (q*.9, .2, -.9)}, {"dir": (-q*.8, -.5, .25), "back": (q*.1, -1, -.55)}
    if name == "hold": return {"to": (q*(b.sh[0]*.9+.1), -fr(zs-.6)-far*.42, zs-far*.36), "pole": (q*.9, .2, -.9)}, {"dir": (-q*.25, -1, .1), "back": (q, -.25, 0)}
    if name == "offer": return {"to": (q*b.sh[0]*.8, -fr(zs-.6)-far*.6, zs-far*.36), "pole": (q*.8, .2, -.9)}, {"dir": (-q*.15, -1, .1), "back": (0, -.1, -1)}
    if name == "cane": return {"to": (q*(max(w(T[0][0]), b.sh[0])+.45), -fr(T[0][0])-.35, b.hip+.55), "pole": (q*.6, .9, -.4)}, {"dir": (0, -1, -.15), "back": (q, 0, .15)}
    if name == "hip": z = b.hip+.62*(T[0][0]-b.hip)+.3; z = max(z, T[0][0]+.25); return {"to": (q*(w(z)+hk*.75), .15, z+.12), "pole": (q, .55, .05)}, {"dir": (-q*.42, -.8, -.42), "back": (q, -.35, .3)}
    if name == "lap": return {"lap": .72, "pole": (q, .55, -.2)}, {"dir": (-q*.25, -1, -.25), "back": (0, -.2, 1)}
    if name == "chest": z = zs-.55; return {"on": (q*(.12+hk), z, .34), "pole": (q, .1, -.75)}, {"dir": (-q, -.08, .25), "back": (0, -1, .1)}
    if name == "belly": z = T[0][0]+.38*(zs-T[0][0]); return {"on": (q*(.1+hk*1.2), z, .34), "pole": (q, .4, -.5)}, {"dir": (-q, -.1, -.1), "back": (0, -1, .1)}
    if name == "mouth": return {"head": (q*(.36+.1*b.k), f.front(.3, zm)-.62, zm-.62), "pole": (q*.9, -.1, -.8)}, {"dir": (-q*.35, .25, 1), "back": (q*.55, -1, .1)}
    if name == "chin": return {"head": (q*.3, f.front(.2, zm)-.45, d["chin"]-.55), "pole": (q*.8, -.2, -.8)}, {"dir": (-q*.15, .1, 1), "back": (q*.3, -1, 0)}
    if name == "ear": e = 1.0; r_ = f.row(zm+.7)[0]; return {"head": (q*(r_+.9), -.1, zm+.1), "pole": (q, .1, -.5)}, {"dir": (-q*.25, 0, 1), "back": (q, -.2, 0)}
    if name == "head" and d.get("stiff"): z = b.sh[1]-d.get("legs_up", 0)+1.35; x = .9*f.row(z)[0]; return {"head": (q*x, f.front(q*x, z)-.45, z), "pole": (q, -.45, -.25)}, {"dir": (-q*.5, -.05, .85), "back": (q*.25, -1, .1)}
    if name == "head": y, zb, rx, ry, top = d["hat"]; return {"head": (q*(rx+.42), y-.35, zb-.05), "pole": (q, .1, -.1)}, {"dir": (-q*.8, .1, .75), "back": (q*.6, -.2, .8)}
    if name == "face": e = b.eyes[i].place; return {"head": (q*(e[0]*q+.12), f.front(abs(e[0]), e[2])-.72, e[2]-.85), "pole": (q*.8, -.3, -.6)}, {"dir": (-q*.12, .12, 1), "back": (0, -1, .1)}
    if name == "behind": z = b.hip+.5*(T[0][0]-b.hip)+.4; return {"on": (q*.3, max(z, T[0][0]+.3), .3, True), "pole": (q, .4, -.2)}, {"dir": (-q, .1, -.2), "back": (0, 1, 0)}
    if name == "crossed": fat = max(0, b.ar[1]-.27); z = zs-.75-2.6*fat; return {"on": (-q*min(w(z)*.38, sum(b.al)*.95-b.sh[0]), z+(.18+1.4*fat if q > 0 else -.12-1.6*fat), .42+2.2*fat if q > 0 else .3), "pole": (q, -.35, -.35)}, {"dir": (-q, .1, .15), "back": (0, -1, .15)}
    raise ValueError(f"no such place for a hand: {name}")

def lerp(a, b, u):
    if a is None or b is None: return b if u >= .5 else a
    return np.asarray(a, float)+(np.asarray(b, float)-np.asarray(a, float))*u

class State:
    """a pose in numbers. words of a pose:
    do: stand, sit, kneel, squat, floor (cross-legged), lie, float, ride, pillion; seat: height of what they sit on; at: [x, y] or [x, y, z] of the ground under them; turn: degrees, 0 looks to
    -y, + to their left; lean, side, twist: the trunk; nod, turn_head, tilt: the head (nod + is down); face, look [x, z], brow, up, lo, curve, mouth,
    signs; left, right: a hand: a place (spot), or {"to": place | [x, y, z] of their own space | {"world": [x, y, z]}, "shape", "dir", "back", "pole", "move": [x, y, z]};
    legs: 'apart', 'cross', 'together', or [{"to"}, {"to"}]; dz: up on the toes or knees bent (−)"""
    WORDS = {"do", "seat", "at", "turn", "lean", "side", "twist", "nod", "turn_head", "tilt", "face", "look", "brow", "up", "lo", "small", "slope", "curve", "mouth", "signs", "left", "right", "legs", "dz", "roll", "squash", "neck"}
    def __init__(s, b, p):
        bad = set(p)-State.WORDS
        if bad: raise ValueError(f"unknown in a pose: {', '.join(sorted(bad))}")
        s.b, s.p = b, p; g = p.get; rad = math.radians; k = b.k; do = g("do", "stand"); at = list(g("at", (0, 0))); at = np.array(at+[0]*(3-len(at)), float); f = {**FACES[g("face", "neutral")], **{w: p[w] for w in ("look", "brow", "up", "lo", "small", "slope", "curve", "signs") if w in p}}
        if "mouth" in p: f["lip"] = p["mouth"]
        s.v = v = {"root": at, "yaw": rad(g("turn", 0)), "hips": np.zeros(3), "lean": rad(g("lean", 0)), "side": rad(g("side", 0)), "twist": rad(g("twist", 0)), "head": np.array([rad(g("nod", 0)), rad(g("turn_head", 0)), rad(g("tilt", 0))]), "neck": np.array(g("neck", (0, 0, 0)), float), "tip": np.zeros(3), "curve": f.get("curve", b.mouth.curve), "squash": float(g("squash", 1))}
        base = b.d.get("eye", {}); two = lambda w, z: np.array([float(x) for x in (f.get(w, base.get(w, z)) if np.ndim(f.get(w, base.get(w, z))) else (f.get(w, base.get(w, z)),)*2)])
        for w, z in (("up", 0), ("lo", 0), ("slope", 0), ("small", 1)): v[w] = two(w, z)
        v["look"] = np.array(f.get("look", (0, 0)), float); br = f.get("brow", (0, 0)); v["brow"] = np.array([[*x] if np.ndim(x) else [*br] for x in (br if np.ndim(br[0]) else (br, br))], float); s.lip, s.signs = f.get("lip"), tuple(f.get("signs", ()))
        s.hands = []
        for i, w in enumerate(("right", "left")):
            h = g(w, "lap" if do in ("sit", "floor") and not b.d.get("stiff") else "down"); h = {"to": h} if isinstance(h, str) else dict(h); to = h.get("to", "down"); arm, lie = spot(b, i, to) if isinstance(to, str) else ({"must": True, **({"world": to["world"]} if isinstance(to, dict) else {"to": to})}, {})
            if "pole" in h: arm["pole"] = h["pole"]
            if "move" in h and "world" not in arm: key = "head" if "head" in arm else "to" if "to" in arm else None; arm = {**arm, key: np.asarray(arm[key], float)+np.asarray(h["move"], float)} if key else arm
            c, sp, th = HANDS[h.get("shape", "relaxed" if to in ("down", "behind", "hip") else "flat" if to in ("belly", "chest", "crossed", "lap") else "open")]; lie = {**lie, **{x: h[x] for x in ("dir", "back", "wdir", "wback") if x in h}}
            s.hands.append((arm, {**lie, "curl": np.broadcast_to(np.asarray(c, float), 4).copy(), "spread": sp, "thumb": float(np.mean(c)) if th is None else th}))
        st = b.d.get("stance", b.hx*1.05); L = sum(b.leg); legs = g("legs"); out = b.d.get("out", .5); F = [[(-st, 0, .62), (-out, 0), (-.15, -1, 0)], [(st, 0, .62), (out, 0), (.15, -1, 0)]]
        if legs == "apart": F[0][0], F[1][0] = (-st*1.6, .1, .62), (st*1.6, -.1, .62)
        if legs == "together": F[0][0], F[1][0] = (-b.hx*.8, 0, .62), (b.hx*.8, 0, .62)
        dz = g("dz", 0.); v["hips"][2] += dz
        if dz > 0: up = min(dz, .7); F = [[(x, y+.15*up, .62+up*.95), (o, -up*.75), pl] for (x, y, _), (o, _), pl in F]
        if do == "sit":
            h = g("seat", 3.0)/k; r = b.seatr[0]*.55+.12; back = .0; v["hips"][2] = h + r*1.15 + .1 - b.hip; hz = b.hip+v["hips"][2]; t, l = b.leg; ky = -t*.98
            drop = hz-.62; fold = min(l*.999, drop); fy = ky-math.sqrt(max(0, l*l-min(drop, l)**2))*.9; low = max(.62, hz-l*.97) if drop > l else .62       # short legs dangle
            F = [[(q*b.hx*1.1, fy if drop < l else ky-.12, low), (q*out*.45, 0 if drop <= l else .25), (q*.3, -1, .9)] for q in (-1, 1)]
            if legs == "cross": F[1][0] = (-b.hx*.5, fy-l*.25, low+l*.55); F[1][1] = (.1, .2)
            F = [[t_, (y_[0], 0 if t_[2] < .7 else y_[1]), p_] for t_, y_, p_ in F]
            if h < b.leg[1]*.7: F = [[(q*b.hx*1.7, -t*1.15, .62), (q*.5, 0), (q*.9, -.5, 1)] for q in (-1, 1)]
        elif do == "floor":      # cross-legged on a mat
            v["hips"][2] = b.seatr[0]*.9+.12-b.hip+.1; t, l = b.leg; F = [[(-q*b.hx*.35, -t*.62-(.35 if q > 0 else 0), .5), None, (q, -.35, .25)] for q in (-1, 1)]; F[0].append(rot("Z", 1.2) @ rot("Y", -1.1)); F[1].append(rot("Z", -1.2) @ rot("Y", 1.1))
        elif do == "kneel": t, l = b.leg; v["hips"] = A(0, l*.35, .42+t*.62-b.hip); F = [[(q*b.hx*1.1, v["hips"][1]+l*.7, .42), None, (q*.1, -1, -.25), rot("X", 2.8)] for q in (-1, 1)]
        elif do == "squat": v["hips"] = A(0, .25, -L*.52); F = [[(q*b.hx*1.45, -.1, .62), (q*out, 0), (q*.6, -1, .5)] for q in (-1, 1)]
        elif do in ("ride", "pillion"):      # on a scooter whose ground point is theirs: hands on the grips, feet on the board; pillion: behind the one who rides
            back = do == "pillion"; r = b.seatr[0]*.55+.12; v["hips"] = A(0, (2.75 if back else .85)/k, (4.0 if back else 3.95)/k+r*1.05-b.hip)
            F = [[(q*max(.55/k, b.hx*.75) if not back else q*1.25/k, (1.35 if back else -.6)/k, 2.4/k if not back else max(1.9/k, v["hips"][2]+b.hip-L*.97)), (q*.1, 0), (q*(.35 if not back else .8), -1, .5)] for q in (-1, 1)]
            if not back:
                for i, q in enumerate((-1, 1)):
                    if ("right", "left")[i] not in p: s.hands[i] = ({"to": A(q*1.62, -1.55, 6.3)/k+A(0, .42, .14), "pole": (q, .3, -.5)}, {"dir": (0, -1, -.12), "back": (0, -.1, 1), "curl": np.full(4, .8), "spread": 0, "thumb": .8})
        elif do == "lie":        # on the back, the head to +y of their own space before the turn
            v["tip"] = A(-math.pi/2, 0, 0); back = max(b.tr[:, 2]+b.tr[:, 3])+.06; v["root"] = at + A(0, 0, back*k); v["lie"] = 1.; D = np.array(b.d["hood"], float); hb = back-.06+.12; turn = next((t for t in np.radians(np.arange(0, 76, 2)) if max((y+bk)*math.cos(t)-(z-b.pivot[2])*math.sin(t) for z, _, _, bk, y in D)+b.pivot[1] <= hb+.02), 1.2); v["head"][0] += turn; F = [[(q*b.hx*1.25, 0, b.hip-L*.985), (q*.5, -.35), (q*.4, -1, 0)] for q in (-1, 1)]
        elif do != "stand" and do != "float": raise ValueError(f"no such way to be: {do}")
        if isinstance(legs, (list, tuple)): F = [[*f_[:3], *f_[3:]] if not n else [np.asarray(n.get("to", f_[0]), float), n.get("foot", f_[1]), n.get("pole", f_[2]), *([np.asarray(n["turned"], float)] if "turned" in n else [])] for f_, n in zip(F, legs)]
        s.legs = [{"to": np.asarray(f_[0], float), "pole": np.asarray(f_[2], float), "yaw": np.array(f_[1] if f_[1] is not None else (0, 0), float), "R": f_[3] if len(f_) > 3 else rot("Z", f_[1][0]) @ rot("X", f_[1][1])} for f_ in F]
        if "roll" in p: v["tip"] = v["tip"] + A(0, rad(p["roll"]), 0)
        if do in ("kneel", "floor", "lie", "squat"):      # down on the ground whatever they wear and however wide they are
            import check
            s.apply(); bpy.context.view_layer.update(); v["root"][2] += at[2]-check.lowest(b)[0]+.02
    def apply(s, lip=None, blink=0.): return mix(s, s, 1., lip, blink)

def _R(v): return rot("Z", v["yaw"]) @ rot("Z", 0) @ (rot("X", v["tip"][0]) @ rot("Y", v["tip"][1]) @ rot("Z", v["tip"][2]))
def _slerp(A_, B_, u):
    q = Matrix(A_.tolist()).to_quaternion().slerp(Matrix(B_.tolist()).to_quaternion(), min(1., max(0., u))); return np.array(q.to_matrix())
FACE = ("look", "up", "lo", "slope", "small", "brow", "curve")
HEAD = ("head", "neck")
def mix(a, b, u, lip=None, blink=0., add=None, parts=None):
    """pose the body u of the way from state a to state b, below 0 and above 1 too; lip: what the mouth says now; blink 0 to 1; add: numbers on top
    of the pose (a walk, a shake); parts: how far those are that do not keep step with the trunk: face, head, and arms: (arm, hand) right and left"""
    p = parts or {}; face, head, reach = p.get("face", min(1., max(0., u))), p.get("head", u), p.get("arms", ((u, u), (u, u))); B = b.b; v = {k: lerp(a.v[k], b.v[k], face if k in FACE else head if k in HEAD else u) for k in a.v if k in b.v}; near = b if face >= .5 else a
    if add: v = {**v, **{k: v[k]+np.asarray(x, float) for k, x in add.items() if k in v}}
    arms = [y[0] if a is b or w == 1 else {"mix": (x[0], y[0], w), "pole": lerp(x[0].get("pole", (q*.5, .8, -.4)), y[0].get("pole", (q*.5, .8, -.4)), w)} for q, x, y, (w, _) in zip((-1, 1), a.hands, b.hands, reach)]
    hands = []
    for i, q in enumerate((-1, 1)):
        x, y = a.hands[i][1], b.hands[i][1]; over = "dir" in x and "dir" in y and np.dot(unit(np.asarray(x["dir"], float)), unit(np.asarray(y["dir"], float))) < 0; e = reach[i][0 if over else 1]; c = min(1., max(0., e)); h = {w: lerp(x[w], y[w], c) for w in ("curl", "spread", "thumb")}; now = y if e >= .5 else x
        for w in ("dir", "back", "wdir", "wback"):
            if w in x and w in y: h[w] = unit(lerp(unit(np.asarray(x[w], float)), unit(np.asarray(y[w], float)), c)+1e-6)
            elif w in now and (w not in ("dir", "wdir") or e >= .85 or e <= .15): h[w] = now[w]
        hands.append(h)
    legs = [{"to": lerp(x["to"], y["to"], u), "pole": lerp(x["pole"], y["pole"], u), "foot": _slerp(x["R"], y["R"], u)} for x, y in zip(a.legs, b.legs)]
    for l, x, y in zip(legs, a.legs, b.legs): l["to"][2] = max(l["to"][2], min(x["to"][2], y["to"][2]))      # going back before it goes, no foot goes into the ground
    if add and "legs" in add: legs = [{**l, **n} if n else l for l, n in zip(legs, add["legs"])]
    if add and "arms" in add: arms = [n or m for m, n in zip(arms, add["arms"])]
    R = _R(v); up = np.maximum(v["up"], blink); lo = v["lo"]*(1-blink) if blink else v["lo"]
    root = v["root"] if "lie" not in v or v.get("lie", 0) == 0 else v["root"] - R @ A(0, 0, B.hip)*B.k
    B.pose(root, R, v["hips"], v["lean"], v["twist"], v["side"], v["head"], v["neck"], arms, legs, hands, None, lip if lip else near.lip, [{"look": v["look"], "up": up[i], "lo": lo[i], "slope": v["slope"][i], "small": v["small"][i]} for i in (0, 1)], v["brow"], float(v["curve"]), near.signs, float(v["squash"]))
    return B

def stride(b, way, step=None, run=False, phase=0.):
    """walking or running: way = how far they have gone; returns what mix() adds. The foot on the ground does not slide"""
    L = sum(b.leg)*b.k; step = step or L*(1.05 if run else .8); st = b.d.get("stance", b.hx)*(.55 if run else .75); a = way/step+phase; legs = []; duty = .42 if run else .6; bob = 0
    for i, q in enumerate((-1, 1)):
        f = (a/2+(0 if i else .5)) % 1; S = step/b.k; reach = S*duty
        if f < duty: y, z, pit = -reach+2*reach*f/duty, 0., 0.; y = -reach + 2*S*f       # planted: moves back as fast as the body moves on
        else: g = (f-duty)/(1-duty); e = g*g*(3-2*g); y = (-reach+2*S*duty) + (-reach-(-reach+2*S*duty))*e; z = math.sin(math.pi*g)*L/b.k*(.34 if run else .16); pit = -math.sin(math.pi*g)*(.9 if run else .35)+(.3*g*g)
        roll = max(0, (f-duty*.75)/(duty*.25))*.35 if f < duty else 0; legs.append({"to": A(q*st, y, .62+z+roll*.5), "foot": rot("Z", q*.12) @ rot("X", -abs(pit) if pit < 0 else -roll-pit*0), "pole": A(q*.12, -1, 0)})
    c = math.cos(2*math.pi*a); dz = -(.12 if run else .05)*sum(b.leg) + (.07 if run else .03)*sum(b.leg)*-c; sw = math.sin(math.pi*a); arms = []; far = sum(b.al)
    for i, q in enumerate((-1, 1)):
        s_ = sw*(1 if i else -1); arms.append({"to": A(q*(b.rest(i)[0]*q), -.1-s_*far*(.42 if run else .3)-(.3 if run else 0), b.sh[1]-far*(.5 if run else .93)+abs(s_)*far*.08), "pole": (q*.3, 1, -.35)})
    return {"hips": A(0, 0, dz), "legs": legs, "arms": arms, "twist": -sw*.12, "lean": .22 if run else .05}
