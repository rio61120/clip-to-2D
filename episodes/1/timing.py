"""When each line starts, and the mouths frame by frame -> timing.json"""
import json, sys
from pathlib import Path
from types import SimpleNamespace as NS
from clip2d.stage import lips, SHUT
d = Path(__file__).resolve().parent; sp = json.loads((d/"voice/spoken.json").read_text()); L = json.loads((d/"lines.json").read_text())
AT = dict(m0=.30, m1=1.12, d2=2.12, d4=4.02, c6=6.05, c7=7.12, n8=8.12, n11=11.15, n12=12.02, n14=14.35, n15=15.12, n16=16.12, c17=17.2, n18=18.1, c19=19.12, n20=20.2, c21=21.12,
          m22=22.12, m25=25.05, d26=26.05, c31=31.2, n33=33.05, n36=36.02, n37=36.94, m39=39.12)
mouth = {w: [None]*1200 for w in ("man", "nao", "chan")}; rows = {}; last = None
for i, t in AT.items():
    s = sp[i]; who = L[i]["who"]; end = t+s["seconds"]
    if last and t < last[1]-.02: print("OVERLAP", last, i, t)
    last = (i, round(end, 2)); rows[i] = dict(at=t, end=round(end, 3), who=who, text=L[i]["text"], letters=s["letters"]); print(i, t, round(end, 2), s["score"], s["heard"])
    if who in mouth:
        for k, m in enumerate(lips(NS(**s))):
            f = round(t*30)+k
            if f < 1200 and m and m != SHUT and m[1] > .02: mouth[who][f] = m
(d/"timing.json").write_text(json.dumps(dict(lines=rows, mouth=mouth), ensure_ascii=False))
