import numpy as np
import pytest

from clip2d.camera import camera_moves
from clip2d.scenery import UNSEEN, colours, measure, solve_camera
from clip2d.schemas import Cast, Scenery, ShotRef
from clip2d.retarget import head_centre, on_screen, retarget_shot
from clip2d.tracklets import build_track
from test_retarget import sheet
from test_tracklets import face, frames

W, H, N = 360, 640, 60
SKIN = (250, 120, 40)


def _zoom(i):
    return 1.3 - 0.3 * min(1, i / 40)


def _pan(i):
    return 0.0 if i < 30 else 1.5 * (i - 30)


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    """A camera pulls back from a patterned wall, then pans, while someone walks through the picture."""
    import cv2

    rng = np.random.default_rng(3)
    wall = np.full((900, 700, 3), (210, 216, 212), np.uint8)
    for _ in range(260):
        x, y = int(rng.integers(0, 700)), int(rng.integers(0, 900))
        cv2.rectangle(wall, (x, y), (x + int(rng.integers(8, 40)), y + int(rng.integers(8, 40))), tuple(int(v) for v in rng.integers(40, 200, 3)), -1)
    raw = b""
    for i in range(N):
        k = _zoom(i)
        m = np.array([[k, 0, W / 2 + _pan(i) - k * 350], [0, k, H / 2 - k * 450]])
        im = cv2.warpAffine(wall, m, (W, H))
        cv2.ellipse(im, (int(60 + 4 * i), 420), (60, 200), 0, 0, 360, SKIN, -1)
        raw += im.tobytes()
    import subprocess

    out = tmp_path_factory.mktemp("set") / "work.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                    "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(out)], input=raw, check=True)
    return out


def _cut(rgb):
    return (np.abs(rgb.astype(int) - SKIN).sum(axis=2) > 90).astype(float)


def test_the_camera_is_measured_on_the_set_not_on_the_people(clip):
    got, plate = measure(clip, ShotRef(id="S01", start=0, end=N), _cut)
    c = got.camera
    assert c and not c.still and c.ref >= 30
    k = np.array([_zoom(i) for i in range(N)]) / _zoom(c.ref)
    assert np.abs(np.array(c.k) - k).max() < 0.02
    assert np.abs(np.array(c.x) - [_pan(i) - k[i] * _pan(c.ref) for i in range(N)]).max() < 4 and np.abs(c.y).max() < 4
    assert (np.abs(plate.astype(int) - SKIN).sum(axis=2) < 60).mean() < 0.002, "nobody is left on the clean plate"
    assert all(q.hex != "#%02X%02X%02X" % UNSEEN for q in got.colours) and sum(q.share for q in got.colours) > 0.8


def test_a_shot_with_nothing_to_hold_on_to_says_so(clip):
    got, _ = measure(clip, ShotRef(id="S01", start=0, end=12), lambda rgb: np.zeros(rgb.shape[:2]))
    assert got.camera is None and got.colours == []


def test_a_blurred_stretch_does_not_let_the_opening_slide_away():
    """The first 20 frames hang on single weak pairs whose own zooms are a little off; everything later is held many times over."""
    rng, n = np.random.default_rng(5), 400
    zoom = np.where(np.arange(n) < 20, 0.3 * (1 - np.arange(n) / 20), 0.0)
    links = []
    for d in (1, 12, 48):
        for i in range(d, n):
            weak = i - d < 24
            if weak and d > 1:
                continue
            noise = 0.004 if weak else 0.001
            off = rng.normal(0, noise)      # the set shows only at the top of the frame: a zoom read too large also reads as a move down
            links.append((i - d, i, (zoom[i] - zoom[i - d] + off, rng.normal(0, 0.2), 250 * off, 5.0 if weak else 50.0)))
    cam = solve_camera(links, n)
    assert max(np.abs(cam["x"]).max(), np.abs(cam["y"]).max()) < 25 and cam["k"][0] == pytest.approx(np.exp(0.3), rel=0.07)
    assert solve_camera([q for q in links if q[1] - q[0] == 1][: n // 2], n) is None


def test_colours_name_where_they_are():
    im = np.zeros((90, 90, 3), np.uint8)
    im[:30], im[30:] = (240, 244, 241), (58, 65, 67)
    got = colours(im, np.ones((90, 90), bool))
    assert [q["hex"] for q in got] == ["#3A4143", "#F0F4F1"] and got[1]["where"].startswith("top")


def _seen(k, x, y):
    return Scenery.model_validate({"schema_version": 1, "shot": "S01", "frames": len(k), "plate": [0, 0, 720, 1280],
                                   "camera": {"ref": len(k) - 1, "still": False, "k": list(k), "x": list(x), "y": list(y)}})


ONE = Cast.model_validate({"schema_version": 1, "people": [{"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T1"]}, "crop": "c.jpg"}]})


def test_shake_belongs_to_the_camera_and_a_nod_to_the_person():
    n = 120
    shake, nod = 9 * np.sin(np.arange(n) * 1.3), 22 * np.sin(np.arange(n) / 4)
    det = frames(n, lambda i: {"faces": [face(0.5 + (shake[i] + nod[i]) / 720, 0.4, w=0.3)], "bodies": [], "hands": []})
    p = retarget_shot(build_track("S01", det), sheet(camera={"anchor": "P1"}), ONE, 720, 1280, scenery=_seen([1.0] * n, shake, [0.0] * n))
    f = p.people[0].frames
    assert len({(q.x, q.y, q.s) for q in f}) <= 2, "feet stay on the floor"
    heads = np.array([head_centre(q)[0] for q in f])
    assert np.ptp(heads) > 25 and np.abs(np.diff([c.x for c in p.set_path])).max() < 1.5
    assert np.abs(heads - np.mean(heads) - nod)[10:-10].mean() < 9


def test_people_shrink_faster_than_the_wall_when_the_camera_steps_back():
    n = 90
    u = 1 - np.minimum(1, np.arange(n) / 45)
    wall, near = 1 + 0.3 * u, 1 + 1.0 * u
    det = frames(n, lambda i: {"faces": [face(0.5, 0.5, w=0.25 * near[i])], "bodies": [], "hands": []})
    seen = _seen(wall, [0.0] * n, [0.0] * n)
    p = retarget_shot(build_track("S01", det), sheet(camera={"anchor": "P1"}), ONE, 720, 1280, scenery=seen)
    assert p.set_path[0].k == pytest.approx(1.3, abs=0.05) and p.camera_path[0].k == pytest.approx(2.0, abs=0.12)
    f = p.people[0].frames
    assert f[0].s == pytest.approx(f[-1].s, rel=0.05), "the person did not grow, the camera was close"
    assert abs(on_screen(p, 0, head_centre(f[0]))[0] - 360) < 12
    alone = retarget_shot(build_track("S01", det), sheet(camera={"anchor": "P1", "background": False}), ONE, 720, 1280, scenery=seen)
    assert alone.set_path is None and alone.camera_path is not None
    nobody = retarget_shot(build_track("S01", det), sheet(camera={"background": True}), ONE, 720, 1280, scenery=seen)
    assert nobody.set_path is None and nobody.camera_path[0].k == pytest.approx(1.3, abs=0.05)
    assert retarget_shot(build_track("S01", det), sheet(), ONE, 720, 1280, scenery=seen).camera_path is None


def test_a_move_lies_over_the_set_and_the_people_alike():
    from clip2d.schemas import CameraMove

    n = 40
    zoom, x, y = camera_moves([CameraMove(kind="push", start=5, end=30, to=1.2)], np.ones(n), np.zeros(n), np.zeros(n), {})
    assert zoom[0] == 1 and zoom[-1] == pytest.approx(1.2) and x[-1] == pytest.approx(-72) and y[-1] == pytest.approx(-128)
