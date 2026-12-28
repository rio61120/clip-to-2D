"""How much of each line the recogniser still gets out of the finished mix."""
import sys, json, numpy as np, soundfile; from pathlib import Path
d = Path(__file__).resolve().parent; sys.path.insert(0, "scripts"); from speak import Listener
L = Listener(Path("workspace/clip2d/tools/voices/aligner")); w, r = soundfile.read(d/"sound.wav", dtype="float32"); w = w.mean(1); S = json.loads((d/"voice/spoken.json").read_text())
for i, l in json.loads((d/"timing.json").read_text())["lines"].items(): q = L(w[int((l["at"]-.05)*r):int((l["end"]+.1)*r)], S[i]["words"]); print(i, S[i]["score"], q[0], q[1])
