"""Speaks the lines of a script and says when each letter falls. Runs in the voices' own Python (tools/voices, setup.py --voices),
started by `voice` (clip2d/film.py): speak.py request.json folder -> folder/<line>.wav and folder/spoken.json.

Every line is spoken several times; a Vietnamese recogniser listens, and the clearest take is kept. Its letters, found by forced
alignment, move the lips."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from itertools import groupby
from pathlib import Path

import numpy as np
import onnxruntime
import parselmouth
import soundfile
import soxr
from parselmouth.praat import call

RATE = 48000
FPS = 30
TAKES = (0.6, 0.75, 0.9)      # how freely each take is spoken, in turn
LEAST, MOST, GOOD = 6, 14, 0.9
PAUSE = 0.12                  # seconds: a pause inside a line is no longer than this, or the line drags
LEVEL = 0.13                  # everybody equally loud
HUM = (70, 500)               # Hz: how low and how high anybody's voice goes
SAMPLE = "Ơ, sao hôm nay nhà mình đông người thế nhỉ? Để con chạy ra ngoài ngõ xem có chuyện gì, rồi con về kể cho cả nhà nghe nhé!"      # 8 s: more is not listened to


class Listener:
    def __init__(self, folder: Path):
        self.vocab = json.loads((folder / "vocab.json").read_text(encoding="utf-8"))
        self.net = onnxruntime.InferenceSession(str(folder / "model_int8.onnx"))
        self.blank, self.letters = self.vocab["[PAD]"], {v: k for k, v in self.vocab.items()}

    def __call__(self, w: np.ndarray, words: list[str]) -> tuple[float, str, list]:
        """(share of the letters it got, what it heard, [word, letter, second])."""
        x = soxr.resample(w, RATE, 16000).astype("float32")
        x = (x - x.mean()) / (x.std() + 1e-7)
        scores = self.net.run(None, {"input_values": x[None]})[0][0]
        want, own = [], []
        for k, word in enumerate(words):
            if want:
                want.append(self.vocab["|"])
                own.append(None)
            for c in word:
                want.append(self.vocab.get(c, self.vocab["[UNK]"]))
                own.append((k, c))
        heard = [i for i, _ in groupby(scores.argmax(1)) if i != self.blank]
        step = len(w) / RATE / len(scores)
        at = align(scores, want, self.blank)
        return like(want, heard), "".join(self.letters[i] for i in heard).replace("|", " "), [[o[0], o[1], round(float(t) * step, 2)] for o, t in zip(own, at) if o]


def like(a: list, b: list) -> float:
    """1 - edit distance over length."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(new[-1] + 1, row[j] + 1, row[j - 1] + (x != y)))
        row = new
    return round(1 - row[-1] / max(len(a), len(b), 1), 3)


def align(scores: np.ndarray, want: list[int], blank: int) -> np.ndarray:
    """The first step of each wanted letter on the best path (Viterbi over the letters with blanks between them)."""
    path = np.full(2 * len(want) + 1, blank)
    path[1::2] = want
    best = np.full(len(path), -np.inf)
    best[0] = 0
    back = np.zeros((len(scores), len(path)), np.uint8)
    skip = (path != blank) & (path != np.roll(path, 2))
    skip[:2] = False
    for t, row in enumerate(scores):
        one = np.roll(best, 1)
        one[0] = -np.inf
        two = np.where(skip, np.roll(best, 2), -np.inf)
        back[t] = np.where(two > np.maximum(best, one), 2, one > best)
        best = np.maximum(np.maximum(best, one), two) + row[path]
    s = len(path) - 2 + int(best[-1] > best[-2])
    first = np.zeros(len(want), int)
    for t in reversed(range(len(scores))):
        if s % 2:
            first[s // 2] = t
        s -= int(back[t, s])
    return first


def _level(w: np.ndarray) -> np.ndarray:
    return np.sqrt(np.convolve(w ** 2, np.ones(480) / 480, "same"))


def trim(w: np.ndarray) -> np.ndarray:
    e = _level(w)
    on = np.flatnonzero(e > min(0.012, 0.04 * e.max()))
    return w[max(0, on[0] - 1400):on[-1] + 3000] if len(on) else w


def close_up(w: np.ndarray, most: float) -> np.ndarray:
    """Pauses inside the line cut down to `most` seconds."""
    e, keep, m, i = _level(w), np.ones(len(w), bool), int(most * RATE), 0
    quiet = e < 0.03 * e.max()
    while i < len(w):
        j = i
        while j < len(w) and quiet[j]:
            j += 1
        if j - i > m:
            keep[i + m // 2:j - m // 2] = False
        i = max(j, i + 1)
    return w[keep]


def through(w: np.ndarray, chain: str) -> np.ndarray:
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "a.wav", Path(tmp) / "b.wav"
        soundfile.write(a, w, RATE)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(a), "-af", chain, "-ar", str(RATE), "-ac", "1", str(b)], check=True)
        return soundfile.read(b, dtype="float32")[0]


def aged(w: np.ndarray, pitch: float, body: float, age: float) -> np.ndarray:
    """For a voice's sample (`sample`), never for a line of a film. The same words from somebody else's throat: `pitch` times as high, spoken through a mouth and neck `body` times as short (a
    teenager's above 1), and with `age` (0-1) a voice that trembles slowly and is duller. Nothing random goes in, neither breath nor
    scratches: over a clean voice both are heard as a bad recording."""
    s = parselmouth.Sound(w.astype(float), RATE)
    hum = s.to_pitch_ac(pitch_floor=HUM[0], pitch_ceiling=HUM[1]).selected_array["frequency"]
    if (pitch, body) != (1, 1) and (hum > 0).any():
        s = call(s, "Change gender", *HUM, body, float(np.median(hum[hum > 0])) * pitch, 1, 1)
    if not age:
        return s.values[0].astype(np.float32)
    whole = call(s, "To Manipulation", 0.01, *HUM)
    tier = call(whole, "Extract pitch tier")
    call(tier, "Formula", f"self * (1 + {age} * (0.03 * sin(2 * pi * 4.6 * x) + 0.012 * sin(2 * pi * 2.9 * x + 1)))")
    call([whole, tier], "Replace pitch tier")
    w = call(whole, "Get resynthesis (overlap-add)").values[0]
    w = w * (1 - age * 0.07 * (1 + np.sin(2 * np.pi * 4.6 * np.arange(len(w)) / RATE + 0.7)))
    return through(w.astype(np.float32), f"highpass=f=90,highshelf=f=3800:g={-4 * age:.1f}").astype(np.float32)


def spoken(engine, text: str, heat: float, **who) -> np.ndarray:
    return trim(np.asarray(engine.infer(text, temperature=heat, **who), np.float32).reshape(-1))


def sample(engine, line: dict, out: Path) -> dict:
    """Whose voice the engine takes. A voice with another pitch, body or age than its preset is made up: a few seconds of the preset
    are bent once (`aged`), and the engine then speaks every line afresh in that voice. Bending the lines themselves sounds fake."""
    how = [line["pitch"], line["body"], line["age"]]
    if how == [1, 1, 0]:
        return {"voice": line["voice"]}
    if line["sample"]:
        return {"ref_audio": line["sample"]}
    name = "-".join(map(str, [line["voice"], *how])).encode()
    made = out / f"sample-{hashlib.sha256(name).hexdigest()[:10]}.wav"       # kept, so that somebody sounds the same all through the film
    if not made.is_file():
        w = aged(spoken(engine, SAMPLE, 0.7, voice=line["voice"]), *how)
        soundfile.write(made, w * 0.8 / np.abs(w).max(), RATE)
    return {"ref_audio": str(made)}


def pace(words: int, rate: float) -> float:
    """Words a second: a very short line is spoken slower, or it is over before it is understood."""
    return rate * (0.63 if words <= 2 else 0.8 if words == 3 else 1)


def main(request: Path, out: Path) -> None:
    ask = json.loads(request.read_text(encoding="utf-8"))
    listen, engine, done = Listener(Path(ask["aligner"])), None, {}
    for line in ask["lines"]:
        words = line["words"]
        if line["wav"]:
            w = through_file(line["wav"])
        else:
            if engine is None:
                from vieneu import Vieneu

                engine = Vieneu(mode="v3turbo", precision="fp32")
            who = sample(engine, line, out)
            best = (-1.0, None)
            for k in range(MOST):
                if k >= LEAST and best[0] >= GOOD:
                    break
                w = close_up(spoken(engine, line["text"], TAKES[k % len(TAKES)], **who), PAUSE + 0.01)
                tempo = float(np.clip(len(w) / RATE * pace(len(words), line["rate"]) / len(words), 0.85, 1.55))
                w = close_up(through(w, f"atempo={tempo:.3f}"), PAUSE)
                w = w * 0.8 / max(1e-6, np.abs(w).max())
                score = listen(w, words)[0]
                if score > best[0]:
                    best = (score, w)
            w = best[1]
        score, heard, letters = listen(w, words)
        step = RATE // FPS
        loud = np.array([np.sqrt(np.mean(w[i:i + step] ** 2)) for i in range(0, len(w), step)])
        loud = np.clip(loud / max(1e-6, np.percentile(loud, 90)), 0, 1.15)
        w = through(w, "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120")
        w = w * LEVEL / np.sqrt(np.mean(w[np.abs(w) > 0.02 * np.abs(w).max()] ** 2))
        soundfile.write(out / f"{line['id']}.wav", np.tanh(w / 0.7) * 0.7, RATE, subtype="PCM_16")
        done[line["id"]] = {"seconds": round(len(w) / RATE, 3), "words": words, "letters": letters, "loud": [round(float(v), 3) for v in loud], "heard": heard, "score": score}
        print(f"{line['id']}: {score:.0%} {heard}", flush=True)
    (out / "spoken.json").write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")


def through_file(path: str) -> np.ndarray:
    """The owner's own recording: only the silence round it goes."""
    got = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    w = trim(np.frombuffer(got, np.float32))
    return w * 0.8 / max(1e-6, np.abs(w).max())


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
