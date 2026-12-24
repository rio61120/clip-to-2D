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
                    w = 1.6 * _dist(*ears) if all(ears) else last["w"]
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
