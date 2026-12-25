"""Composes and plays the background music of this folder: our own tunes on the Vietnamese five-note scales, so nobody else has a claim on them.

    <python with numpy> assets/music/compose.py [piece ...]      writes <piece>.ogg and manifest.json

A tune is written in eighths: 1-5 the notes of the scale, ' an octave up, , an octave down, - holds, . rests, | only for the eye.
Everything is laid on a ring as long as the piece, tails and echo too, so it can go round without a seam."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RATE = 48000
BAC, NAM = (0, 2, 5, 7, 9), (0, 3, 5, 7, 10)      # the bright scale and the wistful one
LOUD = -20                                       # LUFS of every piece
noise = np.random.default_rng(7)


# ---------- instruments: (frequency, seconds held) -> sound ----------

def _string(f: float, last: float, where: float, dull: float, bend: float = 0.0) -> np.ndarray:
    """A plucked string: its overtones as the place of the pluck gives them, the high ones dying first. bend: pressed up to pitch, in semitones."""
    t = np.arange(int(last * RATE)) / RATE
    turn = 2 * np.pi * f * np.cumsum(2 ** (-bend / 12 * np.exp(-t / 0.05))) / RATE
    k = np.arange(1, min(26, int(9000 / f) + 1))
    return sum(np.sin(np.pi * n * where) / n * np.sin(n * np.sqrt(1 + 2e-4 * n * n) * turn) * np.exp(-t * (3.2 / last + dull * n ** 1.5)) for n in k)


def tranh(f: float, held: float) -> np.ndarray:
    return _string(f, max(1.1, held + 0.7), 0.13, 0.35, 0.5 if held > 0.4 else 0.0)


def pizz(f: float, held: float) -> np.ndarray:
    return _string(f, 0.42, 0.28, 2.6)


def bass(f: float, held: float) -> np.ndarray:
    return 1.3 * _string(f, 0.65, 0.3, 1.1)


def trung(f: float, held: float) -> np.ndarray:
    """Bamboo tubes, struck."""
    t = np.arange(int(0.5 * RATE)) / RATE
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 11) + 0.3 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 30) + 0.12 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t * 60)


def sao(f: float, held: float) -> np.ndarray:
    """A bamboo flute: breath first, the shake of the tone later."""
    n = int((held + 0.12) * RATE)
    t = np.arange(n) / RATE
    turn = 2 * np.pi * f * np.cumsum(1 + 0.006 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - 0.25) / 0.3, 0, 1)) / RATE
    shape = np.clip(np.minimum(t / 0.05, (held + 0.12 - t) / 0.12), 0, 1)
    air = np.convolve(noise.normal(size=n), np.ones(8) / 8, "same") * (0.05 + 0.15 * np.exp(-t * 25))
    return 0.6 * shape * (np.sin(turn) + 0.28 * np.sin(2 * turn) + 0.12 * np.sin(3 * turn) + air)


def _hit(last: float, *tones: tuple[float, float, float], hiss: float = 0.0, fade: float = 60) -> np.ndarray:
    t = np.arange(int(last * RATE)) / RATE
    return sum((a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in tones), hiss * np.diff(noise.normal(size=len(t) + 1)) * np.exp(-t * fade))


BEATS = {"o": lambda: _hit(0.12, (820, 0.8, 55), (1310, 0.4, 80)),                 # mõ, high
         "u": lambda: _hit(0.16, (520, 0.9, 42), (850, 0.4, 70)),                  # mõ, low
         "D": lambda: _hit(0.6, (92, 1.6, 9), (150, 0.8, 16), hiss=0.12, fade=90),   # drum, the skin
         "c": lambda: _hit(0.09, (1500, 0.5, 70), (2350, 0.3, 90), hiss=0.12, fade=80),  # drum, the rim
         "z": lambda: _hit(0.7, hiss=0.32, fade=9),                                # small cymbals
         "s": lambda: _hit(0.08, hiss=0.14, fade=55)}                              # shaker


# ---------- pieces ----------

def oompah(roots: str, low, high, gain: float) -> list:
    """Bass on one and three, a pair of notes on two and four."""
    lows = "|".join(f"{r},, . . . {r},, . . ." for r in roots.split())
    pairs = [(r, {"1": "4", "2": "4", "3": "5", "4": "2'", "5": "3'"}[r]) for r in roots.split()]
    return [(low, lows, 0.55, 0)] + [(high, "|".join(f". . {p[k]} . . . {p[k]} ." for p in pairs), gain, 0.35 - 0.7 * k) for k in (0, 1)]


def rolling(roots: str, who, gain: float) -> list:
    """Broken chords, softly, all the way through."""
    up = {"1": "1, 4, 1 2 4 2 1 4,", "2": "2, 4, 1 2 4 2 1 4,", "4": "4,, 2, 4, 1 2 1 4, 2,", "5": "5,, 2, 5, 1 2 1 5, 2,"}
    return [(who, "|".join(up[r] for r in roots.split()), gain, -0.3)]


PIECES = {
    "tung-tang": {
        "use": "Đời thường, tưng tửng: mở đầu, nói chuyện phiếm, khoe khoang", "bpm": 108, "scale": BAC, "root": 60, "swing": 0.16,
        "parts": [(tranh, "1 . 2 4 . 4 5 . | 4 . 2 1 . 5, 1 . | 2 . 4 5 . 1' 5 4 | 2 4 1 - - . . . |"
                          "1 . 2 4 . 4 5 . | 4 . 2 1 . 5, 1 . | 2 4 2 1 5, . 4, 5, | 1 - - . 1 . . . |"
                          "1' . 5 1' . 5 4 . | 5 . 4 2 . 4 5 . | 1' . 2' 1' 5 . 4 . | 2 . 4 . 5 - . . |"
                          "1 . 2 4 . 4 5 . | 4 . 2 1 . 5, 1 . | 2 4 2 1 5, . 4, 5, | 1 - - . . . . .", 0.8, 0.1),
                  *oompah("1 4 2 1 1 4 2 1 1 2 1 5 1 4 2 1", bass, trung, 0.2)],
        "beat": "o . s . u . s o"},
    "ren-ren": {
        "use": "Rón rén, giấu giếm, mưu mẹo, sắp bị lộ", "bpm": 92, "scale": NAM, "root": 57, "swing": 0.1,
        "parts": [(pizz, "1 . . 1 2 . 1 . | 3 . 2 . 1 . . . | 1 . . 1 2 . 3 . | 4 . 3 . 2 . . . |"
                         "1 . . 1 2 . 1 . | 3 . 2 . 1 . . . | 5 . 4 . 3 2 1 . | 5, . 1 . . . . . |"
                         "4 . . 4 5 . 4 . | 3 . 4 . 2 . . . | 3 . . 3 4 . 3 . | 2 . 1 . 5, . . . |"
                         "1 . . 1 2 . 1 . | 3 . 2 . 1 . . . | 5 4 3 2 1 . 5, . | 1 . . . 1' . . .", 1.0, 0.15),
                  (bass, "1,, . . . 4,, . . . | 1,, . . . 4,, . . . | 1,, . . . 3,, . . . | 4,, . . . 5,, . . . |"
                         "1,, . . . 4,, . . . | 1,, . . . 4,, . . . | 3,, . . . 4,, . . . | 5,, . 1,, . . . . . |"
                         "4,, . . . 1,, . . . | 3,, . . . 2,, . . . | 3,, . . . 1,, . . . | 5,, . . . 5,, . . . |"
                         "1,, . . . 4,, . . . | 1,, . . . 4,, . . . | 3,, . . . 4,, . . . | 1,, . . . . . . .", 0.6, 0)],
        "beat": ". . o . . . u ."},
    "lang-xa": {
        "use": "Ấm áp, thật lòng, nhớ nhà, kết phim nhẹ nhàng", "bpm": 76, "scale": BAC, "root": 62, "swing": 0,
        "parts": [(sao, "4 - - 5 1' - - - | 5 - 4 - 2 - - . | 1 - 2 - 4 - 5 - | 4 - - - - - . . |"
                        "4 - - 5 1' - - - | 2' - 1' - 5 - - . | 4 - 5 4 2 - 1 - | 1 - - - - - . . |"
                        "2 - - 4 5 - - - | 1' - 5 - 4 - - . | 2 - 4 - 5 - 4 2 | 2 - - - - - . . |"
                        "4 - - 5 1' - - - | 5 - 4 - 2 - - . | 1 - 2 4 2 - 5, - | 1 - - - - - . .", 0.42, 0.15),
                  *rolling("1 2 1 4 1 5 2 1 2 4 5 2 1 2 5 1", tranh, 0.3)],
        "beat": ""},
    "ngay-tet": {
        "use": "Tết, hội hè, tin vui, khoe quần áo mới", "bpm": 132, "scale": BAC, "root": 62, "swing": 0,
        "parts": [(tranh, "1' . 1' 5 4 . 5 . | 1' 5 4 2 4 . . . | 2 . 2 4 5 . 4 . | 2 4 2 1 2 . . . |"
                          "1' . 1' 5 4 . 5 . | 1' 5 4 2 4 . . . | 2 4 5 4 2 . 1 . | 1 . 1 . 1 . . . |"
                          "4 . 4 5 1' . 1' . | 2' . 1' 5 1' . . . | 5 . 5 4 2 . 4 . | 5 4 2 4 5 . . . |"
                          "1' . 1' 5 4 . 5 . | 1' 5 4 2 4 . . . | 2 4 5 4 2 . 1 . | 1 . 1 . 1 . . .", 0.7, 0.2),
                  (sao, "1' - - - 4 - 5 - | 1' - - 2 4 - - . | 2 - - 4 5 - 4 - | 2 - - 1 2 - - . |"
                        "1' - - - 4 - 5 - | 1' - - 2 4 - - . | 2 - 5 - 2 - 1 - | 1 - - - - . . . |"
                        "4 - - 5 1' - - - | 2' - - 5 1' - - . | 5 - - 4 2 - 4 - | 5 - - 4 5 - - . |"
                        "1' - - - 4 - 5 - | 1' - - 2 4 - - . | 2 - 5 - 2 - 1 - | 1 - - - - . . .", 0.26, -0.25),
                  *oompah("1 4 2 2 1 4 2 1 4 1 2 5 1 4 2 1", bass, trung, 0.16)],
        "beat": "Dz . c . D D cz . | D . c c D . cz ."},
    "cuong-quit": {
        "use": "Cuống cuồng, đuổi bắt, muộn học, hỏng việc", "bpm": 164, "scale": NAM, "root": 57, "swing": 0,
        "parts": [(trung, "1 2 1 2 3 2 1 5, | 1 2 3 4 3 2 1 . | 1 2 1 2 3 4 5 4 | 3 4 3 2 1 . 5, . |"
                          "1 2 1 2 3 2 1 5, | 1 2 3 4 3 2 1 . | 5 4 3 4 3 2 1 2 | 1 . 5, . 1 . . . |"
                          "4 5 4 5 1' 5 4 3 | 4 5 4 3 4 . . . | 3 4 3 4 5 4 3 2 | 3 4 3 2 3 . . . |"
                          "5 1' 5 4 5 4 3 4 | 3 4 3 2 3 2 1 2 | 1 2 3 4 5 4 3 2 | 1 . 5, . 1 . . .", 0.75, 0.15),
                  (pizz, "|".join(f"{r},, . {r}, . {r},, . {r}, ." for r in "1 1 1 4 1 1 5 1 4 4 3 3 5 3 4 1".split()), 0.7, -0.1)],
        "beat": "D s o s c s o s"},
}


def play(piece: dict) -> np.ndarray:
    step = 60 / piece["bpm"] / 2
    bars = len(piece["parts"][0][1].strip("| ").split("|"))
    size = round(bars * 8 * step * RATE)
    ring = np.zeros((2, size))

    def lay(x: np.ndarray, at: float, gain: float, side: float) -> None:
        where = (int(at * RATE) + np.arange(len(x))) % size
        for ear, share in enumerate((1 - side, 1 + side)):
            np.add.at(ring[ear], where, gain * share * x)

    def when(k: int) -> float:
        return (k + (piece["swing"] if k % 2 else 0)) * step

    for who, tune, gain, side in piece["parts"]:
        notes = tune.replace("|", " ").split()
        if len(notes) != bars * 8:
            raise SystemExit(f"{who.__name__}: {len(notes)} eighths in {bars} bars")
        for k, n in enumerate(notes):
            if n in ".-":
                continue
            held = 1 + next((j for j, m in enumerate(notes[k + 1:]) if m != "-"), 0)
            tone = piece["root"] + piece["scale"][int(n[0]) - 1] + 12 * (n.count("'") - n.count(","))
            lay(who(440 * 2 ** ((tone - 69) / 12), held * step), when(k), gain * (1.0 if k % 4 == 0 else 0.82) * noise.uniform(0.93, 1.05), side)
    hits = piece["beat"].replace("|", " ").split()
    for k in range(bars * 8 if hits else 0):
        for h in hits[k % len(hits)].strip("."):
            lay(BEATS[h](), when(k), 0.42 * noise.uniform(0.85, 1.05), -0.15)
    t = np.arange(int(0.9 * RATE)) / RATE         # the room, round the ring as well
    room = [np.convolve(noise.normal(size=len(t)), np.ones(6) / 6, "same") * np.exp(-t * 7) for _ in ring]
    wet = np.array([np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(r, size), size) for x, r in zip(ring, room)])
    return ring + 0.16 * wet * ring.std() / wet.std() * 2


def save(name: str, x: np.ndarray) -> float:
    """Every piece equally loud, as Ogg Opus."""
    raw = (np.clip(x / np.abs(x).max() * 0.8, -1, 1).T * 32767).astype("<i2").tobytes()
    source = ["ffmpeg", "-nostdin", "-hide_banner", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "-"]
    heard = subprocess.run([*source, "-af", "ebur128", "-f", "null", "-"], input=raw, capture_output=True, check=True).stderr.decode()
    level = float(heard.rsplit("I:", 1)[1].split()[0])
    subprocess.run([*source, "-af", f"volume={LOUD - level:.2f}dB,alimiter=limit=0.84:level=0", "-c:a", "libopus", "-b:a", "80k", "-map_metadata", "-1",
                    str(HERE / f"{name}.ogg")], input=raw, capture_output=True, check=True)
    return round(x.shape[1] / RATE, 3)


if __name__ == "__main__":
    file = HERE / "manifest.json"
    known = {p["name"]: p for p in json.loads(file.read_text(encoding="utf-8"))["pieces"]} if file.is_file() else {}
    for name in sys.argv[1:] or PIECES:
        known[name] = {"name": name, "file": f"{name}.ogg", "duration_s": save(name, play(PIECES[name])), "bpm": PIECES[name]["bpm"], "use": PIECES[name]["use"]}
        print(name, known[name]["duration_s"])
    file.write_text(json.dumps({"version": 1, "license": "Composed for this skill by compose.py; free for any use, monetised videos too.",
                                "pieces": [known[n] for n in PIECES if n in known]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
