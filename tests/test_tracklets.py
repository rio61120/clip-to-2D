from clip2d.tracklets import build_track


def face(cx, cy=0.4, w=0.3):
    return {"cx": cx, "cy": cy, "w": w, "h": w * 1.3, "box": [cx - w / 2, cy - w * 0.65, cx + w / 2, cy + w * 0.65],
            "roll": 0.0, "yaw": 0.0, "pitch": 0.0, "lips": 0.01, "mouth_y": 0.0, "mouth_a": 0.0, "mouth_e": 0.0,
            "mouth_i": 0.0, "mouth_o": 0.0, "mouth_u": 0.0, "eye_l": 0.8, "eye_r": 0.8, "pupil_y": 0.0,
            "blink": 0.1, "squint": 0.2, "up": 0.05, "brow_down": 0.05, "brow_up": 0.05}


def hand(cx, cy, wrist, mid, curl=1.0):
    return {"cx": cx, "cy": cy, "wrist": list(wrist), "mid": list(mid), "curl": curl, "palm_up": False}


def body(nose, ear_gap=0.1):
    x, y = nose
    pts = {"nose": [x, y], "ear_l": [x + ear_gap / 2, y], "ear_r": [x - ear_gap / 2, y], "sh_l": [x + 0.15, y + 0.3],
           "sh_r": [x - 0.15, y + 0.3], "el_l": None, "el_r": None, "wr_l": None, "wr_r": None}
    return {**pts, "vis": {k: 0.9 for k in pts}}


def frames(n, fn):
    return [fn(i) for i in range(n)]


def test_two_faces_keep_identity_when_crossing_order():
    det = frames(40, lambda i: {"faces": [face(0.3 + 0.01 * i), face(0.7 - 0.01 * i)], "hands": [], "bodies": []})
    t = build_track("S01", det)
    starts = sorted((p.face.cx[0], p.face.cx[-1]) for p in t.people)
    assert [round(a, 2) for a, _ in starts] == [0.3, 0.7]
    assert [round(b, 2) for _, b in starts] == [0.69, 0.31]


def test_gap_policy():
    det = frames(60, lambda i: {"faces": [] if 10 <= i < 19 or 30 <= i < 40 else [face(0.5)], "hands": [], "bodies": []})
    p = build_track("S01", det).people[0]
    assert set(p.face.state[10:19]) == {"interpolated"} and p.face.cx[15] is not None
    assert set(p.face.state[30:40]) == {"missing"} and p.face.cx[35] is None


def test_person_enters_mid_shot():
    det = frames(90, lambda i: {"faces": [face(0.3)] + ([face(0.7)] if i >= 40 else []), "hands": [], "bodies": []})
    late = next(p for p in build_track("S01", det).people if p.first == 40)
    assert late.face.cx[39] is None and late.face.state[0] == "missing" and late.face.cx[40] == 0.7


def test_hand_goes_to_nearest_person_below():
    det = frames(20, lambda i: {"faces": [face(0.3), face(0.7)], "bodies": [],
                                "hands": [hand(0.72, 0.8, wrist=(0.72, 0.86), mid=(0.72, 0.76))]})
    owner = next(p for p in build_track("S01", det).people if p.hands.left or p.hands.right)
    assert round(owner.face.cx[0], 1) == 0.7


def test_punch_on_a_chest_belongs_to_b():
    """B (right) punches A's chest: the fist sits under A's face but the forearm comes from B's side."""
    det = frames(30, lambda i: {"faces": [face(0.25), face(0.75)], "bodies": [],
                                "hands": [hand(0.32, 0.85, wrist=(0.37, 0.86), mid=(0.30, 0.85))]})
    owner = next(p for p in build_track("S01", det).people if p.hands.left or p.hands.right)
    assert round(owner.face.cx[0], 2) == 0.75


def test_more_than_four_keeps_largest():
    det = frames(20, lambda i: {"faces": [face(0.1 * k + 0.1, w=0.05 + 0.02 * k) for k in range(6)], "hands": [], "bodies": []})
    t = build_track("S01", det)
    assert len(t.people) == 4 and min(round(p.face.w[0], 2) for p in t.people) == 0.09


def test_shot_without_faces_is_empty():
    assert build_track("S01", frames(30, lambda i: {"faces": [], "hands": [], "bodies": []})).people == []


def test_body_keeps_tracklet_when_face_turns_away():
    det = frames(60, lambda i: {"faces": [] if 20 <= i < 41 else [face(0.5)], "hands": [],
                                "bodies": [body((0.5, 0.42))]})
    t = build_track("S01", det)
    assert len(t.people) == 1
    p = t.people[0]
    assert set(p.face.state[20:41]) == {"body"} and p.face.cx[30] == 0.5 and p.body is not None


def test_track_run_reviews_empty_shot_and_caches(tmp_path):
    from clip2d import track
    from clip2d.intake import run as intake
    from clip2d.jsonio import read_json
    from clip2d.result import Result
    from clip2d.workspace import Workspace
    from media import colors

    src = colors(tmp_path / "s.mp4", [("red", 1.0), ("blue", 1.0)])
    ws = Workspace(tmp_path / "ws")
    _, d = ws.new_job(str(src))
    intake(d, ws, Result("intake"))
    calls = []

    class Fake:
        def reset(self):
            pass

        def __call__(self, rgb, ts):
            calls.append(ts)
            return {"faces": [face(0.5)] if ts < 1000 else [], "hands": [], "bodies": []}

    r = Result("track")
    track.run(d, ws, r, detector_factory=lambda: Fake())
    assert r.code == 20 and any("S02: no people tracked" in m["msg"] for m in r.messages)
    assert len(read_json(d / "shots/S01/track.json")["people"]) == 1
    n = len(calls)
    track.run(d, ws, Result("track"), detector_factory=lambda: Fake())
    assert len(calls) == n, "unchanged shots reuse cached detections"


def test_exit_then_entry_makes_a_new_tracklet():
    """A leaves at frame 50, C walks in at frame 120 nearby: C must not inherit A's tracklet (no frozen ghost)."""
    det = frames(200, lambda i: {"faces": ([face(0.30)] if i <= 50 else []) + [face(0.75)] + ([face(0.55)] if i >= 120 else []),
                                 "hands": [], "bodies": []})
    t = build_track("S01", det)
    spans = sorted((p.first, p.last) for p in t.people)
    assert spans == [(0, 50), (0, 199), (120, 199)]


def _arm_body(nose, wrist, vis=0.9):
    b = body(nose)
    b["wr_l"] = list(wrist)
    b["vis"]["wr_l"] = vis
    return b


def test_invisible_wrist_is_dropped():
    """The pose model guesses wrists it cannot see (vis ~0.05): they must not move an arm."""
    det = frames(20, lambda i: {"faces": [face(0.5)], "hands": [], "bodies": [_arm_body((0.5, 0.4), (0.6, 0.8), vis=0.05)]})
    (p,) = build_track("S01", det).people
    assert p.body is not None and all(w is None for w in p.body.wr_l)
    assert all(s is not None for s in p.body.sh_l)


def test_wrist_outside_frame_is_dropped():
    det = frames(20, lambda i: {"faces": [face(0.5)], "hands": [], "bodies": [_arm_body((0.5, 0.4), (0.6, 1.3))]})
    (p,) = build_track("S01", det).people
    assert all(w is None for w in p.body.wr_l)


def test_wrist_on_another_persons_hand_is_dropped():
    """B's hand on A's shoulder: the single pose (A's) claims it as A's wrist; the hand belongs to B."""
    b_hand = hand(0.62, 0.62, wrist=(0.66, 0.66), mid=(0.6, 0.6))
    det = frames(20, lambda i: {"faces": [face(0.3), face(0.75)], "hands": [b_hand],
                                "bodies": [_arm_body((0.3, 0.4), (0.665, 0.655))]})
    a, b = build_track("S01", det).people
    assert round(a.face.cx[0], 1) == 0.3 and (b.hands.left or b.hands.right)
    assert all(w is None for w in a.body.wr_l)
    assert all(w is not None for w in build_track("S01", frames(20, lambda i: {
        "faces": [face(0.3)], "hands": [], "bodies": [_arm_body((0.3, 0.4), (0.4, 0.7))]})).people[0].body.wr_l)


def test_one_gesture_stays_on_one_arm_when_the_hand_crosses_the_face_line():
    """B (right, behind) pats A's shoulder: the hand slides from B's right to B's left. It is one arm, the one next to A."""
    def det(i):
        x = 0.74 - 0.004 * i
        return {"faces": [face(0.30, w=0.40), face(0.68, w=0.36)], "bodies": [],
                "hands": [hand(x, 0.70, wrist=(x + 0.27, 0.80), mid=(x + 0.02, 0.71))]}
    b = max(build_track("S01", frames(40, det)).people, key=lambda p: p.face.cx[0])
    assert b.hands.right is None and all(v is not None for v in b.hands.left.cx)


def test_a_free_hand_goes_to_the_arm_its_forearm_comes_from():
    """Alone, right forearm across the chest: the hand is left of the face, the elbow is not."""
    det = frames(20, lambda i: {"faces": [face(0.5, w=0.2)], "bodies": [], "hands": [hand(0.46, 0.75, wrist=(0.54, 0.77), mid=(0.47, 0.75))]})
    p = build_track("S01", det).people[0]
    assert p.hands.left is None and p.hands.right is not None


def test_a_hand_seen_for_a_moment_is_not_a_gesture():
    det = frames(60, lambda i: {"faces": [face(0.5)], "bodies": [],
                                "hands": [hand(0.6, 0.8, wrist=(0.62, 0.9), mid=(0.6, 0.8))] if 20 <= i < 24 else []})
    p = build_track("S01", det).people[0]
    assert p.hands.left is None and p.hands.right is None
