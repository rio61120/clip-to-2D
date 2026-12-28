"""Blender: one character in many poses, for the eye and for the touch check. poses.py -- OUT ID [ID ...] [--story FOLDER]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sheet import *; from acts import *; import check
P = [dict(turn=20), dict(face="laugh", left="belly", right="belly", turn=15), dict(face="angry", left="hip", right="hip"), dict(face="startle", left="up", right="up"), dict(face="cry", left={"to": "face", "shape": "fist"}, turn=20), dict(face="sly", right={"to": "mouth", "shape": "wave"}, turn=-25),
     dict(face="doubt", right={"to": "chin", "shape": "pinch"}, turn=20), dict(face="happy", right={"to": "high", "shape": "wave"}), dict(left={"to": "front", "shape": "point"}, face="furious", turn=50), dict(left="crossed", right="crossed", face="bored", turn=-15), dict(right={"to": "head", "shape": "grab"}, turn=15, face="shy"), dict(left={"to": "out", "shape": "offer"}, right={"to": "out", "shape": "offer"}, turn=30, mouth=("a", .8)),
     dict(do="sit", seat=2.9, turn=55), dict(do="sit", seat=1.7, turn=-40, left="belly"), dict(do="kneel", turn=60, face="sad"), dict(do="squat", turn=30), dict(do="lie", at=(0, 4, 0), turn=100, face="asleep"), dict(do="floor", turn=20), dict(lean=45, turn=80, right={"to": "front", "shape": "grab"}), dict(right="ear", left="behind", turn=-30, lean=8)]
def report(id, n, p, b):
    lo, who = check.lowest(b); o = check.own(b); t = {k: v for k, v in o.items() if v > 40}
    if abs(lo) > .12 and "seat" not in p or t or max(b.reach) > .05: print(f"? {id} {n} {p.get('do', 'stand')}: lowest {lo:.2f} ({who}); through itself {t}; short of the goal by {max(b.reach):.2f}")
if __name__ == "__main__":
    v = asked(); Path(v[0]).mkdir(parents=True, exist_ok=True)
    for id in v[1:]:
        reset(); s = stage(size=(480, 600), samples=8); b = person(id); plain(s)
        g = obj("ground", [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)], mat("#cfcfcf", .86, cast=True), None, 0)
        for n, p in enumerate(P): State(b, p).apply(); look((0, -60, 12), (0, 0, 5.3*b.k), 13*b.k); shot(f"{v[0]}/{id}-{n:02d}.png"); report(id, n, p, b)
        for n, (run, a) in enumerate(((0, .25), (0, .75), (0, 1.1), (1, .2), (1, .6), (1, 1.2))): st = State(b, dict(turn=80)); L = sum(b.leg)*b.k*(1.05 if run else .8); mix(st, st, 1, add=stride(b, a*L, run=bool(run))); shot(f"{v[0]}/{id}-{20+n}.png")
