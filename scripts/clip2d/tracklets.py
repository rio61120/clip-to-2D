"""Stage 2b: link per-frame detections into one tracklet per person within a shot.

Faces anchor a person (people cut off by the frame rarely have a body). A turned-away face is carried by the
body's nose. Hands are linked over frames and owned by the person their forearm points back to, so a fist
landing on someone else's chest still belongs to the puncher.
"""
from __future__ import annotations

import math
from typing import Any

from clip2d.schemas import Track

FACE_KEYS = ("cx", "cy", "w", "h", "roll", "yaw", "pitch", "lips", "mouth_y", "mouth_a", "mouth_e", "mouth_i", "mouth_o",
             "mouth_u", "eye_l", "eye_r", "pupil_y", "blink", "squint", "up", "brow_down", "brow_up", "smile", "jaw",
             "frown", "pucker", "press", "gaze_x", "gaze_y")
BODY_KEYS = ("sh_l", "sh_r", "el_l", "el_r", "wr_l", "wr_r", "nose", "ear_l", "ear_r")
MAX_GAP = 9          # frames bridged by interpolation; longer gaps stay missing
MIN_FRAMES = 6       # shorter tracklets are dropped
HAND_JUMP = 0.12
VIS_MIN = 0.5        # pose landmarks the model itself rates below this are guesses (off-frame or hidden)
MIN_HAND = 6         # a hand seen for fewer frames is a glimpse, not a gesture
FOREARM = 2.8        # forearm length over wrist-to-knuckle length
TORSO = 1.35         # half the width of the shoulders, in face widths
HAND_CLAIM = 0.18    # a pose wrist this close to another person's tracked hand is that hand, not this person's


def _dist(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


class _Person:
    def __init__(self, n: int):
        self.face: list[dict | None] = [None] * n
        self.kind: list[str | None] = [None] * n   # "measured" | "body"
        self.body: list[dict | None] = [None] * n
        self.hands: dict[str, list[dict | None]] = {"left": [None] * n, "right": [None] * n}
        self.seen: list[int] = []

    def predict(self, i: int) -> tuple[float, float]:
        a = self.face[self.seen[-1]]
        if len(self.seen) >= 2 and self.seen[-1] - self.seen[-2] == 1:
            b = self.face[self.seen[-2]]
            k = i - self.seen[-1]
            return a["cx"] + (a["cx"] - b["cx"]) * k, a["cy"] + (a["cy"] - b["cy"]) * k
        return a["cx"], a["cy"]

    def alive(self, i: int) -> bool:
        """A person unseen for more than MAX_GAP frames has left: whoever shows up next is a new tracklet."""
        return bool(self.seen) and i - self.seen[-1] - 1 <= MAX_GAP

    def reach(self, i: int, max_jump: float) -> float:
        return min(0.35, max_jump + 0.01 * (i - self.seen[-1] - 1))


def _assign(items: list[tuple[float, float]], people: list[_Person], i: int, max_jump: float) -> dict[int, int]:
    """Greedy nearest assignment of item index -> person index, using each person's predicted position."""
    pairs = sorted((_dist(pos, p.predict(i)), k, j) for k, pos in enumerate(items) for j, p in enumerate(people)
                   if p.alive(i) and _dist(pos, p.predict(i)) < p.reach(i, max_jump))
    out, used = {}, set()
    for _, k, j in pairs:
        if k not in out and j not in used:
            out[k] = j
            used.add(j)
    return out


def _owner_score(shoulder, wrist, mid) -> float:
    """Lower is likelier. A roughly horizontal forearm points back toward its owner: a shoulder on the
    finger side costs three times its distance. A raised or hanging hand only has distance to go on."""
    bx, by = wrist[0] - mid[0], wrist[1] - mid[1]
    norm = math.hypot(bx, by) or 1e-6
    d = _dist(shoulder, wrist)
    if abs(bx / norm) >= 0.5 and (shoulder[0] - wrist[0]) * bx < 0:
        return 3 * d
    return d


def over_body(hx: float, hy: float, other: dict, own: dict) -> bool:
    """Is this hand in front of `other` rather than of its owner? Faces are {cx, cy, w, h}; the bigger face is nearer."""
    reach = abs(hx - other["cx"]) / other["w"]
    return (reach < TORSO and hy > other["cy"] - 0.5 * other["h"]
            and (other["w"] > own["w"] or reach < abs(hx - own["cx"]) / own["w"]))


def _side(track: list[tuple[int, dict]], owner: _Person, people: list[_Person]) -> str:
    """The arm (screen side) a whole gesture belongs to. Over someone else: the arm next to them, which a cartoon arm can
    reach with. Otherwise the side the elbow is on, found by running the forearm back from the hand."""
    toward, elbow = [], []
    for i, h in track:
        own = owner.face[i]
        if own is None:
            continue
        other = next((p.face[i] for p in people if p is not owner and p.face[i] and over_body(h["cx"], h["cy"], p.face[i], own)), None)
        if other:
            toward.append(other["cx"] - own["cx"])
        elbow.append(h["wrist"][0] + FOREARM * (h["wrist"][0] - (h.get("mid") or h["wrist"])[0]) - own["cx"])
    votes = toward if 2 * len(toward) >= len(elbow) else elbow
    return "left" if sorted(votes)[len(votes) // 2] < 0 else "right"


def _fill(values: list, present: list[bool], first: int, last: int, numeric: bool = True) -> tuple[list, list[str]]:
    n = len(values)
    out = list(values)
    state = ["missing"] * n
    for i in range(n):
        if present[i]:
            state[i] = "measured"
    i = first
    while i <= last:
        if present[i]:
            i += 1
            continue
        j = i
        while j <= last and not present[j]:
            j += 1
        if j - i <= MAX_GAP and i > first and j <= last:
            a, b = values[i - 1], values[j]
            for k in range(i, j):
                u = (k - i + 1) / (j - i + 1)
                if numeric and isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
                    out[k] = a + (b - a) * u
                elif numeric and isinstance(a, list) and isinstance(b, list):
                    out[k] = [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]
                else:
                    out[k] = a if u < 0.5 else b
                state[k] = "interpolated"
        i = j
    return out, state


def _landmark(b: dict, key: str, foreign_wrists: list) -> list | None:
    """A body landmark, or None when the pose model is guessing it or it is someone else's hand."""
    pt = b.get(key)
    if pt is None or b.get("vis", {}).get(key, 1.0) < VIS_MIN:
        return None
    if key in ("wr_l", "wr_r"):
        if not (0 <= pt[0] <= 1 and 0 <= pt[1] <= 1) or any(_dist(pt, w) < HAND_CLAIM for w in foreign_wrists):
            return None
    return pt


LEGS = ("hip_l", "hip_r", "kn_l", "kn_r", "an_l", "an_r")
WHOLE_FACE = 0.30    # width of a face over the length of a torso
HAND_NEAR = 0.05     # a hand the hand model saw this close to a wrist is that wrist's


def _mid(a, b) -> list[float]:
    return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]


def _whole(tid: str, person: dict[int, dict], frames: list[dict], n: int, aspect: float) -> dict:
    """One tracklet of someone measured from head to feet (closer.py). Their size comes from the whole body, evenly over
    time: a face this small, or turned, is no measure."""
    first, last = min(person), max(person)
    long = lambda a, b: math.hypot(a[0] - b[0], (a[1] - b[1]) * aspect)  # noqa: E731
    sizes = [None] * n
    for i, q in person.items():
        v, seen = q["points"], q["vis"]
        by = [q["face"]["w"]] if q["face"] else []
        if min(seen["hip_l"], seen["hip_r"]) > VIS_MIN and max(v["hip_l"][1], v["hip_r"][1]) < 0.98:
            by.append(WHOLE_FACE * long(_mid(v["sh_l"], v["sh_r"]), _mid(v["hip_l"], v["hip_r"])))
        sizes[i] = max(by, default=None)
    known = [i for i in range(n) if sizes[i]]
    width = [None] * n
    for i in range(first, last + 1):      # bent over or turned, a body looks shorter than it is: the longer readings are right
        near = sorted(sizes[j] for j in known if abs(j - i) <= 20) or sorted(sizes[j] for j in known)
        width[i] = near[int(0.8 * (len(near) - 1))] if near else 0.1
    face = [None] * n
    wrists: dict[str, list] = {"l": [None] * n, "r": [None] * n}
    for i, q in person.items():
        v = q["points"]
        ear, w = _mid(v["ear_l"], v["ear_r"]), width[i]
        eyes = math.degrees(math.atan2((v["eye_l"][1] - v["eye_r"][1]) * aspect, v["eye_l"][0] - v["eye_r"][0]))
        turn = 1.6 * (v["nose"][0] - ear[0]) / w
        face[i] = {**{k: None for k in FACE_KEYS}, **(q["face"] or {}), "cx": (v["nose"][0] + ear[0]) / 2, "cy": (v["nose"][1] + ear[1]) / 2,
                   "w": w, "h": 1.3 * w / aspect, "yaw": turn, "roll": eyes if abs(eyes) < 60 and abs(turn) < 0.8 else 0.0}
        for s in "lr":
            if q["vis"][f"wr_{s}"] < VIS_MIN or not (0 <= v[f"wr_{s}"][0] <= 1 and 0 <= v[f"wr_{s}"][1] <= 1):
                continue
            at, tip = v[f"wr_{s}"], v[f"ix_{s}"]
            hand = min(frames[i]["hands"], key=lambda h: _dist(h["wrist"], at), default=None)
            if hand and _dist(hand["wrist"], at) < HAND_NEAR:
                wrists[s][i] = {**hand, "cx": hand["mid"][0], "cy": hand["mid"][1]}
            else:
                wrists[s][i] = {"cx": tip[0], "cy": tip[1], "wrist": at, "mid": tip, "curl": None, "palm_up": None, "size": None}
    # which arm is on screen-left: by the shoulders, or for someone side-on by where the hands are
    vote = sum((v["sh_r"][0] - v["sh_l"][0]) * 2 + (v["el_r"][0] - v["el_l"][0]) + (v["wr_r"][0] - v["wr_l"][0]) for v in (q["points"] for q in person.values()))
    sides = {"left": "r", "right": "l"} if vote < 0 else {"left": "l", "right": "r"}
    middle = lambda v: sorted(v)[len(v) // 2]  # noqa: E731
    turn = middle([f["yaw"] for f in face if f])
    if abs(turn) > 0.3 and middle([abs(q["points"]["sh_l"][0] - q["points"]["sh_r"][0]) / width[i] for i, q in person.items()]) < 0.9:
        # side-on, both shoulders in one place: the arm that reaches out is the one on the side they face
        out = {s: sum((w["cx"] - f["cx"]) * (1 if turn > 0 else -1) for w, f in zip(wrists[s], face) if w and f) for s in "lr"}
        front = max("lr", key=out.get)
        sides = {("right" if turn > 0 else "left"): front, ("left" if turn > 0 else "right"): "r" if front == "l" else "l"}
    present = [f is not None for f in face]
    series, state = {}, None
    for key in FACE_KEYS:
        series[key], state = _fill([f.get(key) if f else None for f in face], present, first, last)
    state = ["body" if person.get(i) and not person[i]["face"] else s for i, s in enumerate(state)]
    hands = {}
    for side, s in sides.items():
        obs, seen = wrists[s], [o is not None for o in wrists[s]]
        if sum(seen) < MIN_HAND:
            hands[side] = None
            continue
        a, b = seen.index(True), n - 1 - seen[::-1].index(True)
        if a - first <= MAX_GAP:           # there from the start, found a moment later; the same at the end
            obs[first:a], seen[first:a] = [obs[a]] * (a - first), [True] * (a - first)
            a = first
        if last - b <= MAX_GAP:
            obs[b + 1:last + 1], seen[b + 1:last + 1] = [obs[b]] * (last - b), [True] * (last - b)
            b = last
        out = {}
        for key in ("cx", "cy", "curl", "size"):
            out[key], hstate = _fill([o[key] if o else None for o in obs], seen, a, b)
        for key, axis in (("dx", 0), ("dy", 1)):
            out[key], _ = _fill([o["mid"][axis] - o["wrist"][axis] if o else None for o in obs], seen, a, b)
        out["palm_up"], _ = _fill([o["palm_up"] if o else None for o in obs], seen, a, b, numeric=False)
        out["sign"], _ = _fill([o.get("sign") if o else None for o in obs], seen, a, b, numeric=False)
        hands[side] = {**out, "state": hstate}
    sure = lambda q, k: q["points"][k] if q["vis"][k] >= VIS_MIN and (k not in LEGS or q["points"][k][1] <= 1) else None  # noqa: E731
    body = {k: [sure(person[i], k) if i in person else None for i in range(n)] for k in (*BODY_KEYS, *LEGS)}
    if sides["left"] == "l":              # `l` is the arm on screen-right everywhere else
        body = {(k[:-1] + {"l": "r", "r": "l"}[k[-1]] if k != "nose" else k): v for k, v in body.items()}
    body["state"] = ["measured" if i in person else "missing" for i in range(n)]
    share = lambda k: round(sum(k) / n, 3)  # noqa: E731
    return {"id": tid, "first": first, "last": last, "face": {**series, "state": state}, "hands": hands, "body": body,
            "coverage": {"face": share(present), "hands": share([bool(wrists["l"][i] or wrists["r"][i]) for i in range(n)]), "body": share(present)}}


def whole_track(shot: str, frames: list[dict], people: list[dict[int, dict]], aspect: float, max_people: int = 4, stats: dict | None = None) -> Track:
    n = len(frames)
    ranked = sorted(people, key=len, reverse=True)
    if stats is not None:
        stats["dropped"] = max(0, len(ranked) - max_people)
    kept = sorted(ranked[:max_people], key=min)
    return Track.model_validate({"schema_version": 1, "shot": shot, "frames": n, "people": [_whole(f"T{k}", p, frames, n, aspect) for k, p in enumerate(kept, 1)]})


def build_track(shot: str, frames: list[dict[str, list[dict[str, Any]]]], max_people: int = 4, max_jump: float = 0.12,
                stats: dict | None = None) -> Track:
    n = len(frames)
    people: list[_Person] = []
    for i, fd in enumerate(frames):
        faces = sorted(fd["faces"], key=lambda f: -f["w"])[:max_people]
        match = _assign([(f["cx"], f["cy"]) for f in faces], people, i, max_jump)
        for k, f in enumerate(faces):
            if k not in match:
                people.append(_Person(n))
                match[k] = len(people) - 1
            p = people[match[k]]
            p.face[i], p.kind[i] = f, "measured"
            p.seen.append(i)
        bodies = list(fd["bodies"])
        for p in people:  # bodies whose nose sits on a tracked face
            if p.kind[i] == "measured" and bodies:
                f = p.face[i]
                best = min(bodies, key=lambda b: _dist(b["nose"], (f["cx"], f["cy"])))
                if _dist(best["nose"], (f["cx"], f["cy"])) < 0.6 * f["w"]:
                    p.body[i] = best
                    bodies.remove(best)
        for p in people:  # a turned-away face continues on its body
            if p.kind[i] is None and p.alive(i) and bodies:
                pos = p.predict(i)
                best = min(bodies, key=lambda b: _dist(b["nose"], pos))
                if _dist(best["nose"], pos) < p.reach(i, max_jump):
                    last = p.face[p.seen[-1]]
                    ears = best.get("ear_l"), best.get("ear_r")
                    w = max(1.6 * _dist(*ears), last["w"]) if all(ears) else last["w"]     # ears close together: turned, not far away
                    p.face[i] = {**{k: None for k in FACE_KEYS}, "cx": best["nose"][0], "cy": best["nose"][1], "w": w,
                                 "h": w * last["h"] / max(1e-6, last["w"])}
                    p.kind[i], p.body[i] = "body", best
                    p.seen.append(i)
                    bodies.remove(best)

    # hands: link over frames, then give each hand track to the person its forearm points back to
    tracks: list[list[tuple[int, dict]]] = []
    for i, fd in enumerate(frames):
        for h in fd["hands"]:
            live = [t for t in tracks if 0 < i - t[-1][0] <= MAX_GAP + 1]
            best = min(live, key=lambda t: _dist((h["cx"], h["cy"]), (t[-1][1]["cx"], t[-1][1]["cy"])), default=None)
            if best is not None and _dist((h["cx"], h["cy"]), (best[-1][1]["cx"], best[-1][1]["cy"])) < HAND_JUMP:
                best.append((i, h))
            else:
                tracks.append([(i, h)])
    for t in tracks:
        votes: dict[int, int] = {}
        for i, h in t:
            here = [(j, p) for j, p in enumerate(people) if p.face[i] is not None]
            if not here:
                continue
            mid = h.get("mid") or h["wrist"]

            def score(jp):
                f = jp[1].face[i]
                shoulder = (f["cx"], f["cy"] + 0.9 * f["h"])
                return _owner_score(shoulder, h["wrist"], mid)

            owner = min(here, key=score)[0]
            votes[owner] = votes.get(owner, 0) + 1
        if not votes:
            continue
        p = people[max(votes, key=votes.get)]
        if len(t) < MIN_HAND or not any(p.face[i] for i, _ in t):
            continue
        side = _side(t, p, people)
        for i, h in t:
            if p.hands[side][i] is None:
                p.hands[side][i] = h

    kept = [p for p in people if len(p.seen) >= MIN_FRAMES]
    ranked = sorted(kept, key=lambda p: -sum(f["w"] for f in p.face if f))
    kept = ranked[:max_people]
    if stats is not None:
        stats["dropped"] = len(ranked) - len(kept)
    kept.sort(key=lambda p: p.seen[0])
    out = []
    for idx, p in enumerate(kept, 1):
        first, last = p.seen[0], p.seen[-1]
        present = [k is not None for k in p.kind]
        face, state = {}, None
        for key in FACE_KEYS:
            face[key], state = _fill([f.get(key) if f else None for f in p.face], present, first, last)
        state = [("body" if p.kind[i] == "body" else s) for i, s in enumerate(state)]
        hands = {}
        for side, obs in p.hands.items():
            if not any(obs):
                hands[side] = None
                continue
            seen = [o is not None for o in obs]
            a, b = seen.index(True), n - 1 - seen[::-1].index(True)
            series = {}
            for key in ("cx", "cy", "curl"):
                series[key], hstate = _fill([o[key] if o else None for o in obs], seen, a, b)
            for key, axis in (("dx", 0), ("dy", 1)):
                series[key], _ = _fill([(o.get("mid") or o["wrist"])[axis] - o["wrist"][axis] if o else None for o in obs], seen, a, b)
            if any(o and o.get("size") for o in obs):
                series["size"], _ = _fill([o.get("size") if o else None for o in obs], seen, a, b)
            series["palm_up"], _ = _fill([o["palm_up"] if o else None for o in obs], seen, a, b, numeric=False)
            series["sign"], _ = _fill([o.get("sign") if o else None for o in obs], seen, a, b, numeric=False)
            hands[side] = {**series, "state": hstate}
        has_body = [b is not None for b in p.body]
        body = None
        if any(has_body):
            others = [q for q in kept if q is not p]
            body = {key: [_landmark(b, key, [pt for q in others for h in (q.hands["left"][i], q.hands["right"][i]) if h for pt in (h["wrist"], (h["cx"], h["cy"]))])
                          if b else None for i, b in enumerate(p.body)] for key in BODY_KEYS}
            body["state"] = ["measured" if x else "missing" for x in has_body]
        hand_frames = sum(1 for i in range(n) if p.hands["left"][i] or p.hands["right"][i])
        out.append({"id": f"T{idx}", "first": first, "last": last, "face": {**face, "state": state}, "hands": hands, "body": body,
                    "coverage": {"face": round(sum(present) / n, 3), "hands": round(hand_frames / n, 3),
                                 "body": round(sum(has_body) / n, 3)}})
    return Track.model_validate({"schema_version": 1, "shot": shot, "frames": n, "people": out})
