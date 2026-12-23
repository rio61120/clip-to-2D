"""The timing of what we add follows engines/motion/animation-principles/guide.md."""
from clip2d.acting import STILL, blinks, gestures, nods, phrases, reach, talk, whispers


def test_reach_anticipates_overshoots_and_settles():
    v = [reach(i / 40) for i in range(41)]
    assert min(v[:8]) < -0.05 and max(v) > 1.03 and v[0] == 0 and abs(v[-1] - 1) < 1e-9


def test_beats_and_blinks_are_irregular_and_repeatable():
    lengths = [b for _, b in phrases(3000)]
    assert len(set(lengths)) > 8 and all(abs(a - b) >= 2 for a, b in zip(lengths, lengths[1:]))
    b = blinks(3000, 3)
    gaps = [y - x for x, y in zip(b, b[1:])]
    assert b == blinks(3000, 3) != blinks(3000, 4) and len(set(gaps)) > 10
    assert all(g == 8 or 58 <= g <= 135 for g in gaps) and 20 <= len(b) <= 55


def test_nothing_jumps_from_one_frame_to_the_next():
    for arm in (gestures(900), whispers(900)):
        assert max(abs(a["f"] - b["f"]) for a, b in zip(arm, arm[1:])) < 20
        assert max(abs(a["u"] - b["u"]) for a, b in zip(arm, arm[1:])) < 8
    n = nods(900)
    assert max(abs(a["nod"] - b["nod"]) for a, b in zip(n, n[1:])) < 0.35
    assert len(gestures(451)) == len(whispers(451)) == len(nods(451)) == len(talk(451)) == 451


def test_the_two_eyes_shut_together_except_for_a_wink():
    n = nods(900)
    assert any(f["lid_l"] == f["lid_r"] == 1 for f in n) and any(f["lid_l"] == 0 and f["lid_r"] == 1 for f in n)
    assert "hold" in STILL
