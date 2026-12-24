import math

import numpy as np
import pytest

from clip2d.posing import Bend, bend_to, bent, face_mix, gauss, lids, plant, pose, swing, travel


def _reach(noise=0.0, n=90):
    """A hand rests, goes from 0 to 100 between frames 30 and 42, and rests again."""
    rng = np.random.default_rng(1)
    t = np.clip((np.arange(n) - 30) / 12, 0, 1)
    return (100 * t * t * (3 - 2 * t) + rng.normal(0, noise, n))[:, None]


def test_noise_goes_and_the_timing_stays():
    raw, out = _reach(2.5)[:, 0], pose(_reach(2.5), [8])[:, 0]
    assert np.abs(np.diff(out[5:22])).max() < 0.5 < np.abs(np.diff(raw[5:22])).max()      # a hold is a hold
    assert abs(int(np.argmax(out > 50)) - int(np.argmax(_reach()[:, 0] > 50))) <= 1        # half way on the same frame


def test_a_quick_move_is_anticipated_and_overshoots_a_little():
    out = pose(_reach(), [8])[:, 0]
    assert -15 < out[22:32].min() < -2 and 102 < out[40:50].max() < 115 and abs(out[60:].mean() - 100) < 1.5


def test_a_steady_drift_is_left_alone():
    line = np.linspace(0, 200, 80)
    assert np.allclose(pose(line[:, None], [5])[:, 0], line, atol=0.5) and np.allclose(gauss(line, 5), line)


def test_the_bend_carries_the_head_to_its_target():
    head, waist = (300, 290), (300, 665)
    for target in ((300, 290), (370, 300), (190, 310), (330, 285)):
        b, rest = bend_to(head, target, waist)
        x, y = bent(head, waist, b)
        assert (x + rest[0], y + rest[1]) == pytest.approx(target) and abs(b.spine) <= 24
    assert bend_to(head, (370, 300), waist)[0].spine > 5 and rest == pytest.approx((0, 0), abs=1)
    assert bent((280, 900), waist, Bend(20, 0, 0)) == (280, 900)         # legs do not lean with the spine


def test_feet_stay_until_the_body_leaves_them_then_step_one_after_the_other():
    want = np.concatenate([np.full(40, 0.0), np.linspace(0, 120, 20), np.full(60, 120.0)]) + 6 * np.sin(np.arange(120) / 4)
    body, feet = plant(want, 55)
    world = {s: body + feet[s][:, 0] for s in "lr"}
    assert np.ptp(world["l"][:35]) < 1e-6 and np.ptp(world["r"][90:]) < 1e-6 and abs(world["l"][-1] - 120) < 15
    for s in "lr":
        moving = np.abs(np.diff(world[s])) > 0.3
        assert (feet[s][1:, 1][moving] > 0.02).all() or feet[s][:, 1].max() > 0.9
    still, f2 = plant(20 * np.sin(np.arange(100) / 9), 55)
    assert np.ptp(still) < 1e-6 and f2["l"][:, 1].max() == 0


def test_the_hand_arrives_in_an_arc_and_two_gestures_join():
    seen = np.zeros(100, bool)
    seen[20:40] = seen[52:70] = True
    w = travel(seen)
    assert w[5] == 0 and w[25] == 1 and w[95] == 0 and w[41:51].min() > 0.15 and np.abs(np.diff(w)).max() < 0.25
    mid = swing((0, 100), (100, 0), (0, 0), 0.5)
    assert math.hypot(*mid) == pytest.approx(100)


def test_faces_and_lids_change_over_frames():
    m = face_mix(["neutral"] * 5 + ["doubt"] * 5)
    assert m[4] == ("doubt", 0.2, "neutral") and m[5][0] == "neutral" and 0.4 < m[5][1] < 0.5 and m[7] is None and m[2] is None
    lid = lids(np.array([0, 0, 0, 1, 1, 0, 0, 0, 0]), [])
    assert list(lid) == [0, 0, 0.5, 1, 1, 0.6, 0.25, 0, 0]
