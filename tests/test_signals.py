import numpy as np

from clip2d.signals import expressions, one_euro, runs, stabilize_eyes


def series(n=120, **over):
    base = {"eye_l": 0.3, "eye_r": 0.3, "pupil_y": -0.2, "blink": 0.1, "squint": 0.3, "up": 0.12, "brow_down": 0.08,
            "lips": 0.01, "mouth_y": 0.0, "mouth_a": 0.0, "mouth_e": 0.0, "mouth_i": 0.0, "mouth_o": 0.0, "mouth_u": 0.0, "yaw": 0.0}
    out = {k: np.full(n, v, float) for k, v in base.items()}
    for k, (a, b, v) in over.items():
        if k not in out:
            out[k] = np.full(n, np.nan)
        out[k][a:b] = v
    return out


def test_runs_keeps_long_runs_only():
    m = np.array([0, 1, 1, 0, 1, 1, 1, 1, 0], bool)
    assert runs(m, 3).tolist() == [False, False, False, False, True, True, True, True, False]


def test_profile_face_uses_near_eye():
    l, r = np.array([0.9, 0.9]), np.array([0.1, 0.1])
    assert np.allclose(stabilize_eyes(l, r, np.array([0.8, -0.8])), [0.1, 0.9])


def test_six_frame_upward_glance_is_not_an_eye_roll():
    e = expressions(series(up=(40, 46, 0.28)))
    assert not e["roll"].any()


def test_eye_roll_of_thirteen_frames_detected():
    e = expressions(series(up=(40, 53, 0.45)))
    assert (e["roll"] > 0.5).sum() >= 9


def test_baseline_is_per_person():
    assert not expressions(series(squint=(0, 120, 0.45)))["doubt"].any()
    assert expressions(series(squint=(40, 60, 0.7)))["doubt"][45:55].all()


def test_narrow_eyes_are_not_closed():
    s = series(eye_l=(0, 120, 0.22), eye_r=(0, 120, 0.25))
    s["eye_l"][60:64] = 0.0
    s["eye_r"][60:64] = 0.0
    s["blink"][60:64] = 0.7
    closed = expressions(s)["closed"]
    assert closed[60:64].all() and closed.sum() == 4


def test_lid_dip_without_blink_blendshape_is_not_closed():
    """Narrow eyes: the lid geometry dips to 0.05 while the blink blendshape stays at rest (real clip, 3.7 s)."""
    s = series(eye_l=(0, 120, 0.25), eye_r=(0, 120, 0.4), blink=(0, 120, 0.12))
    s["eye_l"][60:66] = 0.04
    s["eye_r"][60:66] = 0.12
    s["blink"][60:66] = 0.16
    e = expressions(s)
    assert not e["closed"].any() and not e["sleepy"].any()


def test_mouth_hysteresis_no_flicker():
    s = series(mouth_y=(20, 60, 0.4), mouth_a=(20, 60, 0.6))
    s["mouth_y"][30:50:2] = 0.12  # dips between the open and close thresholds
    e = expressions(s)
    assert e["mouth_open"][21:60].all() and set(e["vowel"][21:60]) == {"a"}


def test_profile_mouth_uses_lips():
    s = series(yaw=(0, 120, -1.0), lips=(30, 50, 0.08))
    e = expressions(s)
    assert e["mouth_open"][31:50].all() and not e["mouth_open"][:30].any()


def test_one_euro_nan_resets():
    x = np.array([0, 0, np.nan, 10, 10, 10], float)
    y = one_euro(x)
    assert np.isnan(y[2]) and y[3] == 10.0
    assert abs(one_euro(np.full(30, 5.0))[-1] - 5.0) < 1e-9


def test_accepts_face_series_with_state_and_none():
    s = {k: list(v) for k, v in series(10).items()}
    s["state"] = ["measured"] * 9 + ["missing"]
    s["up"][9] = None
    e = expressions(s)
    assert len(e["roll"]) == 10


def test_baseline_can_come_from_the_whole_clip():
    s = series(squint=(0, 120, 0.7))          # this shot: squinting all along
    assert not expressions(s)["doubt"].any()   # its own median hides it
    clip_rest = {"squint": 0.3, "brow_down": 0.08, "up": 0.12, "open": 0.3, "blink": 0.1}
    assert expressions(s, baseline=clip_rest)["doubt"].all()


def test_smile_run_is_happy():
    s = series(smile=(40, 60, 0.6))
    s["smile"][:40] = 0.1
    s["smile"][60:] = 0.1
    e = expressions(s)
    assert e["happy"][42:58].all() and not e["happy"][:38].any()


def test_short_smile_is_ignored():
    s = series(smile=(0, 120, 0.1))
    s["smile"][50:54] = 0.7
    assert not expressions(s)["happy"].any()


def test_surprise_needs_eyes_mouth_and_brows():
    wide = series(eye_l=(50, 70, 0.6), eye_r=(50, 70, 0.6), brow_up=(0, 120, 0.05))
    assert not expressions(wide)["surprise"].any()
    full = series(eye_l=(50, 70, 0.6), eye_r=(50, 70, 0.6), brow_up=(0, 120, 0.05), mouth_y=(50, 70, 0.5), mouth_a=(50, 70, 0.6))
    full["brow_up"][50:70] = 0.5
    assert expressions(full)["surprise"][52:68].all()


def test_old_track_without_smile_fields():
    e = expressions(series())
    assert not e["happy"].any() and not e["surprise"].any()
