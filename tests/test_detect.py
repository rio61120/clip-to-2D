import numpy as np

from clip2d import detect
from clip2d.schemas import ShotRef
from media import colors


class FakeDetector:
    def __init__(self):
        self.ts, self.resets, self.shapes = [], 0, set()

    def reset(self):
        self.resets += 1

    def __call__(self, rgb, ts_ms):
        self.ts.append(ts_ms)
        self.shapes.add(rgb.shape)
        return {"faces": [], "hands": [], "bodies": []}


def test_run_shot_reads_exact_frame_range(tmp_path):
    clip = colors(tmp_path / "c.mp4", [("red", 3.0)], size="72x128")
    fake = FakeDetector()
    frames = detect.run_shot(clip, ShotRef(id="S02", start=30, end=60), fake)
    assert len(frames) == 30 and fake.ts[0] == 1000 and fake.ts[-1] == 1967
    assert fake.shapes == {(128, 72, 3)}


def test_detector_reset_per_shot(tmp_path):
    clip = colors(tmp_path / "c.mp4", [("red", 1.0)], size="72x128")
    fake = FakeDetector()
    for shot in (ShotRef(id="S01", start=0, end=10), ShotRef(id="S02", start=10, end=30)):
        detect.run_shot(clip, shot, fake)
    assert fake.resets == 2


def face(n=478):
    """A frontal face: eyes level, mouth closed, irises centred, open eyes."""
    lm = np.zeros((n, 3))
    lm[:, :2] = 0.5
    pts = {33: (0.40, 0.40), 263: (0.60, 0.40), 1: (0.50, 0.48), 13: (0.50, 0.58), 14: (0.50, 0.581),
           10: (0.50, 0.25), 152: (0.50, 0.75), 61: (0.45, 0.58), 291: (0.55, 0.58),
           130: (0.38, 0.40), 133: (0.46, 0.40), 160: (0.40, 0.385), 159: (0.42, 0.383), 158: (0.44, 0.385),
           144: (0.40, 0.415), 145: (0.42, 0.417), 153: (0.44, 0.415),
           362: (0.54, 0.40), 385: (0.56, 0.385), 386: (0.58, 0.383), 387: (0.60, 0.385),
           380: (0.56, 0.415), 374: (0.58, 0.417), 373: (0.60, 0.415),
           468: (0.42, 0.394), 473: (0.57, 0.3955), 21: (0.36, 0.33), 251: (0.64, 0.33), 397: (0.60, 0.70), 172: (0.40, 0.70)}
    for i, (x, y) in pts.items():
        lm[i, :2] = (x, y)
    return lm


def test_formulas():
    lm = face()
    assert abs(detect.roll_deg(lm)) < 1e-6
    assert detect.lips_ratio(lm) < 0.01
    assert detect.eye_open(lm, "l") > 0.9 and detect.eye_open(lm, "r") > 0.9
    assert abs(detect.pupil_y(lm)) < 0.3
    up = lm.copy()
    up[[468, 473], 1] -= 0.012
    assert detect.pupil_y(up) > 1.0
    closed = lm.copy()
    closed[[160, 159, 158, 385, 386, 387], 1] = 0.414
    assert detect.eye_open(closed, "l") == 0.0
    opened = lm.copy()
    opened[14, 1] = 0.63
    m = detect.mouth(opened)
    assert m["mouth_y"] > 0.3 and max(m, key=lambda k: m[k] if k != "mouth_y" else -1) == "mouth_a"


def test_run_shot_reads_the_right_pixels(tmp_path):
    clip = colors(tmp_path / "c.mp4", [("red", 1.0), ("blue", 2.0)], size="72x128")
    seen = []

    class Probe(FakeDetector):
        def __call__(self, rgb, ts_ms):
            seen.append("red" if rgb[64, 36, 0] > 150 else "blue")
            return super().__call__(rgb, ts_ms)

    detect.run_shot(clip, ShotRef(id="S02", start=25, end=35), Probe())
    assert seen == ["red"] * 5 + ["blue"] * 5
