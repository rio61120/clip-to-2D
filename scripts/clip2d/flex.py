"""Squash and stretch: a body gives way when it is pushed up or caught, and grows long while it moves.

Drawn on top of what the clip does: the push that starts a jump or a rise and the one that ends a drop press the figure together,
free movement up or down pulls it long, and it swings once or twice before it is still. The feet stay where they are."""
from __future__ import annotations

import math

import numpy as np

from clip2d import posing

PRESS, PULL = 0.007, 0.0016     # share of the height per rig unit/frame² of push, and per rig unit/frame of speed
SWING, CALM = 0.95, 0.5         # of the spring: radians a frame, damping
MOST = 0.085                    # a face is not to look like another one
LEAST = 0.004                   # nobody sees less than this: a still figure stays still


def flex(y: np.ndarray, most: float = MOST) -> np.ndarray:
    """Per frame how much taller the figure is; y: height of the head over a fixed floor on the screen, rig units, down is +."""
    n = len(y)
    if n < 5:
        return np.zeros(n)
    up = -posing.gauss(y, 1.2)
    v = np.gradient(up)
    want = PULL * np.abs(v) - PRESS * np.gradient(v)
    out, at, speed = np.zeros(n), 0.0, 0.0
    for i in range(n):
        for _ in range(4):          # four small steps a frame keep the spring true
            speed += (SWING ** 2 * (want[i] - at) - 2 * CALM * SWING * speed) / 4
            at += speed / 4
        out[i] = most * math.tanh(at / most)
    return np.sign(out) * np.maximum(np.abs(out) - LEAST, 0)
