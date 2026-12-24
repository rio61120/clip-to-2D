import numpy as np

from clip2d.face import act, fixate, grown, measure, mouth, steady
from test_signals import series

REST = {"gaze_x": 0.1, "gaze_y": 0.0, "brow_up": 0.1, "brow_down": 0.05, "squint": 0.3, "blink": 0.1}


def person(n=120, **over):
    base = {"gaze_x": (0, n, 0.1), "gaze_y": (0, n, 0.0), "brow_up": (0, n, 0.1), "brow_down": (0, n, 0.05), "smile": (0, n, 0.0),
            "frown": (0, n, 0.0), "pucker": (0, n, 0.0)}
    return series(n, **{**base, **over})


def acted(roll=None, **over):
    return act(measure(person(**over), REST), np.zeros(120) if roll is None else roll)


def test_a_resting_face_looks_ahead_with_a_straight_mouth():
    a = acted()
    assert all(np.abs(a[k]).max() < 0.03 for k in ("look_x", "look_y", "lift", "curve", "lower")) and a["upper"].max() < 0.15


def test_brows_lids_and_mouth_follow_by_degrees():
    a = acted(brow_down=(40, 80, 0.3), squint=(40, 80, 0.6))
    assert a["knit"][60] > 15 and a["lift"][60] < -0.2 and 0.3 < a["upper"][60] <= 0.6
    assert np.abs(np.diff(a["knit"])).max() < 5                              # over a few frames, not in one
    up = acted(brow_up=(40, 80, 0.6))
    assert up["lift"][60] > 0.3 and up["knit"][60] < 0
    assert acted(smile=(0, 120, 0.2))["curve"][60] > 0.3 > -0.3 > acted(frown=(0, 120, 0.2))["curve"][60]


def test_the_eyes_jump_to_a_glance_and_hold_still_between():
    s = person()
    s["gaze_x"] += np.random.default_rng(1).normal(0, 0.04, 120)
    s["gaze_x"][50:80] += 0.6
    x = act(measure(s, REST), np.zeros(120))["look_x"]
    assert abs(x[30]) < 0.15 and x[65] > 0.6 and abs(x[110]) < 0.15
    assert (np.abs(np.diff(x)) > 0.01).sum() < 14
    assert fixate(np.zeros((5, 2))).shape == (5, 2)


def test_an_eye_roll_goes_all_the_way_up():
    roll = np.zeros(120)
    roll[40:70] = 1
    a = acted(roll)
    assert a["look_y"][55] < -0.9 and abs(a["look_y"][10]) < 0.05


def test_a_profile_says_nothing_about_looking_sideways():
    a = acted(yaw=(0, 120, -1.0), gaze_x=(0, 120, 0.7))
    assert not a["sideways"].any() and np.abs(a["look_x"]).max() == 0


def test_a_profile_mouth_opens_by_the_lips():
    lips = person(yaw=(0, 120, -1.0), lips=(30, 50, 0.04))
    lips["lips"][60:80], lips["lips"][90:110] = 0.075, 0.13
    names, tall = mouth(measure(lips, REST), np.ones(120, bool))
    assert names[10] == "auto" and names[40] == "i" and names[70] == "e" and names[100] == "a" and tall[40] < 1.1
    lips["pucker"][90:110] = 0.5
    assert mouth(measure(lips, REST), np.ones(120, bool))[0][100] == "o"


def test_a_frontal_mouth_keeps_its_vowel_through_a_dip():
    s = person(mouth_y=(20, 60, 0.4), mouth_a=(20, 60, 0.6))
    s["mouth_y"][30:50:2] = 0.12
    names, _ = mouth(measure(s, REST), np.ones(120, bool))
    assert set(names[22:58]) == {"a"} and set(names[:17]) == {"auto"}


def test_the_sound_moves_the_mouth_of_a_talker_whose_face_is_lost():
    s = person(yaw=(0, 120, -1.0), lips=(0, 120, 0.07))
    for v in s.values():
        v[50:80] = np.nan
    voice = np.zeros(120)
    voice[50:65] = 1
    here = np.ones(120, bool)
    names, _ = mouth(measure(s, REST), here, voice)
    assert names[57] != "auto" and names[73] == "auto"
    assert mouth(measure(s, REST), here)[0][57] == "auto"                    # a silent clip: closed
    s["lips"][:] = np.where(np.isfinite(s["lips"]), 0.0, np.nan)
    assert set(mouth(measure(s, REST), here, voice)[0]) == {"auto"}          # someone who listens stays quiet


def test_steady_absorbs_single_frames():
    assert steady(["a", "a", "e", "a", "a", "i", "i"], 2) == ["a"] * 5 + ["i"] * 2


def test_tracks_without_the_newer_values():
    a = act(measure(series(), {}), np.zeros(120))
    assert all(np.isfinite(a[k].astype(float)).all() for k in a)
    assert np.isnan(grown(np.full(3, np.nan), np.full(3, 0.3))).all() and grown(np.array([0.1]), np.array([0.3]))[0] == 1
