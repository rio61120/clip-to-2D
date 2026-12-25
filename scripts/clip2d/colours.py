"""Colours between pictures (RGB 0..255), CIELAB (how different two look) and #rrggbb."""
from __future__ import annotations

import numpy as np


def to_lab(rgb) -> np.ndarray:
    """CIELAB rows for any number of RGB colours."""
    import cv2

    return cv2.cvtColor(np.asarray(rgb, np.float32).reshape(-1, 1, 3) / 255, cv2.COLOR_RGB2Lab).reshape(-1, 3)


def far(a, b) -> float:
    """How different two RGB colours look (delta E)."""
    return float(np.linalg.norm(to_lab(a)[0] - to_lab(b)[0]))


def to_hex(rgb) -> str:
    return "#" + "".join(f"{int(round(float(v))):02x}" for v in rgb)


def of_hex(text: str) -> np.ndarray:
    return np.array([int(text[i:i + 2], 16) for i in (1, 3, 5)], float)
