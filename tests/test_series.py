"""One value per frame: the helpers every step shares."""
import numpy as np

from clip2d.series import calm, debounce, fill, median, spans, usual

NAN = np.nan


def test_spans_are_half_open_and_join_over_small_gaps():
    mask = [0, 1, 1, 0, 0, 1, 0, 1]
    assert spans(mask) == [(1, 3), (5, 6), (7, 8)]
    assert spans(mask, gap=2) == [(1, 3), (5, 8)] and spans(mask, gap=3) == [(1, 8)]
    assert spans(mask, least=2) == [(1, 3)] and spans(mask, 2, 2) == [(1, 3), (5, 8)]    # `least` counts the frames that are True
    assert spans([]) == [] and spans([False] * 4) == []


def test_fill_draws_lines_and_holds_the_ends():
    assert fill(np.array([NAN, 1, NAN, 3, NAN])).tolist() == [1, 1, 2, 3, 3]
    assert np.isnan(fill(np.full(3, NAN))).all() and fill(np.full(3, NAN), 0.0).tolist() == [0, 0, 0]


def test_median_drops_a_jump_and_leaves_holes_unless_told():
    v = np.array([1, 1, 9, 1, NAN, 1, 1.0])
    out = median(v)
    assert out[2] == 1 and np.isnan(out[4]) and median(v, bridge=True)[4] == 1
    assert np.isnan(usual(np.full(2, NAN))) and usual(v) == 1


def test_no_shape_is_only_a_flicker():
    assert calm(["fist"] * 10 + ["open"] * 2 + ["fist"] * 10, 6) == ["fist"] * 22
    assert calm(["fist"] * 10 + ["point"] * 3 + ["open"] * 8, 6) == ["fist"] * 13 + ["open"] * 8
    assert calm([], 6) == []


def test_a_two_frame_expression_flicker_is_absorbed():
    faces = ["sleepy"] * 5 + ["neutral"] * 2 + ["sleepy"] * 5 + ["happy"] * 6 + [None] * 2 + ["neutral"] * 3
    out = debounce(faces, 4)
    assert out[5:7] == ["sleepy", "sleepy"] and out[12:18] == ["happy"] * 6
    assert out[18:20] == [None, None] and out[20:] == ["neutral"] * 3   # gaps and runs at the edges stay


def test_alternating_short_flickers_merge_instead_of_swapping():
    faces = ["neutral"] * 6 + ["sleepy"] * 3 + ["neutral"] * 2 + ["sleepy"] * 2 + ["neutral"] * 6
    assert debounce(faces, 4) == ["neutral"] * 19
