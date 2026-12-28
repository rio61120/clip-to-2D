"""The words of a film from a script on the picture while they are spoken: one phrase at a time, the word being said in colour.

They stand in one place all through a film, under the figures and clear of what the apps lay over a video; only a phrase with a
face down there is at the top."""
from __future__ import annotations

import re
from typing import NamedTuple

from clip2d.film import CANVAS, FPS, Timeline, words
from clip2d.paths import ASSETS
from clip2d.schemas import Film

ROW = 19                 # letters in a row
ROWS = 2
SHORT = 9                # letters: a clause shorter than this does not stand alone
LOW, HIGH = 893, 196     # canvas y of the middle: TikTok's own buttons and words begin at 960 and end at 128
HALF = 70                # half the height of two rows
EARLY, STAYS = 2, 6      # frames before its first word, and after its last
GLIMPSE = 8              # frames: what a cut leaves of a phrase; shorter than this it only flashes
FONT = ASSETS / "fonts" / "Baloo2-ExtraBold.ttf"
SIZE, STEP, WIDE, EDGE = 54, 60, 590, 6.5      # letters, from row to row, the widest row, the ink round them
INK, PLAIN, NOW = "#1E1A1C", "#FFFFFF", "#FFD23F"
Word = tuple[str, float]


class Subtitle(NamedTuple):
    """One phrase on frames start..end (exclusive) of the shot; y: the middle of its rows on the canvas; each word with the frame it is said on."""
    start: int
    end: int
    y: int
    rows: list[list[tuple[str, int]]]


def phrases(text: str, starts: list[float]) -> list[list[Word]]:
    """The line in pieces that fit the picture, cut where the speaker takes breath. starts: the second of every spoken word."""
    tokens, k = [], 0
    for t in text.split():
        n = len(words(t))
        if n or not tokens:
            tokens.append((t, starts[min(k, len(starts) - 1)]))
        else:                       # a dash on its own belongs to the word before
            tokens[-1] = (f"{tokens[-1][0]} {t}", tokens[-1][1])
        k += n
    clauses: list[list[Word]] = [[]]
    for t in tokens:
        clauses[-1].append(t)
        if re.search(r"[.,!?…:;]\W*$", t[0]):
            clauses.append([])
    out: list[list[Word]] = []
    for c in filter(None, clauses):
        if out and min(_long(c), _long(out[-1])) < SHORT and _long(out[-1] + c) <= ROW * ROWS:
            out[-1] = out[-1] + c
        else:
            out.append(c)
    return [p for c in out for p in _parts(c, -(-_long(c) // (ROW * ROWS - 4)))]


def _long(p: list[Word]) -> int:
    return len(" ".join(t for t, _ in p))


def _parts(p: list[Word], n: int) -> list[list[Word]]:
    """`p` in n runs of about the same length."""
    if n < 2 or len(p) < 2:
        return [p]
    cut = min(range(1, len(p)), key=lambda k: abs(_long(p[:k]) - _long(p) / n))
    return [p[:cut], *_parts(p[cut:], n - 1)]


def rows(p: list[Word]) -> list[list[Word]]:
    return _parts(p, ROWS if _long(p) > ROW else 1)


def of_shot(film: Film, shot: str, faces: dict[int, list[tuple[float, float]]], time: Timeline) -> list[Subtitle]:
    """faces: frame of a pose -> from where to where down the canvas a face is."""
    if not film.subtitles:
        return []
    zero, end_ = time.shots[shot]
    out = []
    order = sorted(time.at, key=time.at.get)
    for k, line in enumerate(order):
        said, at = time.speech.lines[line], time.at[line]
        starts = [at + next(t for w, _, t in said.letters if w == i) for i in range(len(said.words))]
        parts = phrases(next(l.text for l in film.lines if l.id == line), starts)
        first = [round(p[0][1] * FPS) - EARLY for p in parts]
        last = round((at + said.seconds) * FPS) + STAYS
        if k + 1 < len(order):
            last = min(last, round(time.at[order[k + 1]] * FPS) - EARLY)
        for p, a, b in zip(parts, first, [*first[1:], last]):
            start, end = max(0, a - zero), min(end_ - zero, b - zero)
            if end - start >= GLIMPSE:
                near = [f for f in faces if start <= f < end] or sorted(faces, key=lambda f: abs(f - start))[:1]
                out.append(Subtitle(start, end, _free([q for f in near for q in faces[f]]), [[(t, round(s * FPS) - zero) for t, s in row] for row in rows(p)]))
    return out


def _free(faces: list[tuple[float, float]]) -> int:
    clear = lambda y: not any(a < y + HALF and b > y - HALF for a, b in faces)  # noqa: E731
    return HIGH if not clear(LOW) and clear(HIGH) else LOW


def draw(picture, subtitles: list[Subtitle], i: int):
    """The picture (PIL) with the phrase of frame i in white, the word of this moment in yellow, inked like the figures."""
    s = next((q for q in subtitles if q.start <= i < q.end), None)
    if s is None:
        return picture
    from PIL import ImageDraw, ImageFont

    k = picture.width / CANVAS[0] * (0.94 if i - s.start < 2 and s.start > 0 else 1)      # a new phrase lands, like the poses
    now = max((at for row in s.rows for _, at in row if at <= i + 1), default=None)
    picture, middle = picture.copy(), s.y * picture.width / CANVAS[0]
    pen = ImageDraw.Draw(picture)
    for n, row in enumerate(s.rows):
        font = ImageFont.truetype(str(FONT), round(SIZE * k))
        text = " ".join(t for t, _ in row)
        if (wide := pen.textlength(text, font)) > WIDE * k:
            font = ImageFont.truetype(str(FONT), int(SIZE * k * WIDE * k / wide))
        x, y = (picture.width - pen.textlength(text, font)) / 2, middle + ((n - (len(s.rows) - 1) / 2) * STEP + 18) * k
        pen.text((x, y), text, INK, font, "ls", stroke_width=round(EDGE * k), stroke_fill=INK)
        for t, at in row:
            pen.text((x, y), t, NOW if at == now else PLAIN, font, "ls")
            x += pen.textlength(t + " ", font)
    return picture
