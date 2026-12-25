"""One value per frame: what every step does with such a row, in one place. Smoothing and easing are in posing.py."""
from __future__ import annotations

import itertools

import numpy as np


def spans(mask, gap: int = 1, least: int = 1) -> list[tuple[int, int]]:
    """[start, end) of every run of True. Runs whose nearest frames are at most `gap` apart are one (1: they touch);
    a run counts from `least` True frames."""
    on = np.flatnonzero(np.asarray(mask, bool))
    if not len(on):
        return []
    parts = np.split(on, np.flatnonzero(np.diff(on) > gap) + 1)
    return [(int(p[0]), int(p[-1]) + 1) for p in parts if len(p) >= least]


def fill(v: np.ndarray, empty: float = np.nan) -> np.ndarray:
    """No gaps: straight lines between the known frames, the nearest one before the first and after the last; `empty` without any."""
    on = np.flatnonzero(np.isfinite(v))
    return np.interp(np.arange(len(v)), on, v[on]) if len(on) else np.full(len(v), empty)


def calm(values: list, least: int) -> list:
    """No run shorter than `least`: the shortest one goes to its longer neighbour until all are long enough."""
    runs = [[v, len(list(g))] for v, g in itertools.groupby(values)]
    while len(runs) > 1:
        k = min(range(len(runs)), key=lambda q: runs[q][1])
        if runs[k][1] >= least:
            break
        near = max((q for q in (k - 1, k + 1) if 0 <= q < len(runs)), key=lambda q: runs[q][1])
        runs[near][1] += runs.pop(k)[1]
        runs = [[v, sum(q[1] for q in g)] for v, g in ((v, list(g)) for v, g in itertools.groupby(runs, key=lambda q: q[0]))]
    return [v for v, m in runs for _ in range(m)]


def debounce(values: list, least: int) -> list:
    """For what the clip really does (a turn of the head, a big expression), where `calm` would be wrong: only a run shorter than
    `least` between two runs of the same value goes (A B A -> A A A), merging as it goes so that alternating flickers collapse.
    Short runs at the ends, between two different values, and None (nobody there) stay."""
    stack: list[list] = []
    for v in values:
        if stack and stack[-1][0] == v:
            stack[-1][1] += 1
            continue
        stack.append([v, 1])
        while (len(stack) >= 3 and stack[-2][0] is not None and stack[-2][1] < least
               and stack[-3][0] == stack[-1][0] is not None):
            stack[-3][1] += stack[-2][1] + stack[-1][1]
            del stack[-2:]
    return [v for v, n in stack for _ in range(n)]


def median(v: np.ndarray, half: int = 3, bridge: bool = False) -> np.ndarray:
    """The median of the frames round each one: what jumps away for a frame or two was misread. Missing frames stay missing,
    unless `bridge`: then they get the median of what is near."""
    out = v.copy()
    for i in range(len(v)):
        near = v[max(0, i - half):i + half + 1]
        near = near[np.isfinite(near)]
        if len(near) > (0 if bridge else 2) and (bridge or np.isfinite(v[i])):
            out[i] = np.median(near)
    return out


def usual(v: np.ndarray) -> float:
    """The median of the known frames, NaN without any."""
    return float(np.nanmedian(v)) if np.isfinite(v).any() else float("nan")
