"""The words of a film from a script on the picture while they are spoken: one phrase at a time, the word being said in colour.

They stand in one place all through a film, under the figures and clear of what the apps lay over a video; only a shot with a
face down there has them at the top."""
from __future__ import annotations

import re

from clip2d.film import FPS, Timeline, words
from clip2d.schemas import Film, Params, Subtitle

ROW = 19                 # letters in a row
ROWS = 2
SHORT = 9                # letters: a clause shorter than this does not stand alone
LOW, HIGH = 893, 196     # canvas y of the middle: TikTok's own buttons and words begin at 960 and end at 128
HALF = 70                # half the height of two rows
EARLY, STAYS = 2, 6      # frames before its first word, and after its last
GLIMPSE = 8              # frames: what a cut leaves of a phrase; shorter than this it only flashes
Word = tuple[str, float]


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


def of_shot(film: Film, params: Params, time: Timeline) -> list[Subtitle]:
    if not film.subtitles:
        return []
    zero, y, out = time.shots[params.shot][0], _free(params), []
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
            start, end = max(0, a - zero), min(params.frames, b - zero)
            if end - start >= GLIMPSE:
                out.append(Subtitle(start=start, end=end, y=y, rows=[[(t, round(s * FPS) - zero) for t, s in row] for row in rows(p)]))
    return out


def _free(params: Params) -> int:
    from clip2d.sight import face_spans

    clear = lambda y: not any(a < y + HALF and b > y - HALF for a, b in face_spans(params))  # noqa: E731
    return HIGH if not clear(LOW) and clear(HIGH) else LOW
