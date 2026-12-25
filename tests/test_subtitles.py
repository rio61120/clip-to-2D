"""The words on the picture: cut where the speaker breathes, said on their own frame, clear of faces and of the apps' buttons."""
from clip2d import film, subtitles
from scripts_media import LINES, SHOTS, script
from test_film import times
from test_held import build


def spoken(text):
    return [[t for t, _ in p] for p in subtitles.phrases(text, [0.3 * k for k in range(len(film.words(text)))])]


def test_phrases_are_cut_at_the_breath_and_fit_the_picture():
    assert spoken("Bà ơi, chuyện này con nghe ba lần rồi.")[0] == ["Bà", "ơi,", "chuyện", "này"]
    assert spoken("Dạ, con kín miệng lắm.") == [["Dạ,", "con", "kín", "miệng", "lắm."]]
    long = "Hôm qua cả xóm mình mất điện từ sáng đến tối mà chẳng ai nói với bà một câu nào hết"
    assert sum(spoken(long), []) == long.split() and all(len(" ".join(p)) <= 2 * subtitles.ROW for p in spoken(long))


def test_every_word_lights_up_when_it_is_said():
    params, t = build(script())
    words = [w for s in params.subtitles for row in s.rows for w in row]
    assert [w for w, _ in words] == ["Tèo", "ơi,", "ra", "đây", "bà", "bảo."]
    assert [at for _, at in words] == [t.frame("S01", f"a1.{k}") for k in range(1, 7)]


def test_a_cut_leaves_no_flash_of_a_phrase():
    first, rest = {**SHOTS[0], "until": 3}, {**SHOTS[0], "id": "S02"}
    story = script(lines=LINES[:1], shots=[first, rest])
    for k in (0, 1):
        params, _ = build(story, k)
        assert params.subtitles and all(s.end - s.start >= subtitles.GLIMPSE and 0 <= s.start and s.end <= params.frames for s in params.subtitles)


def test_they_go_to_the_top_when_a_face_is_down_there_and_away_when_not_wanted():
    params, _ = build(script())
    assert {s.y for s in params.subtitles} == {subtitles.LOW}
    low = script(places={"yard": {"batam": [230, 1290, 520], "teo": [520, 1290, 506]}})
    params, _ = build(low)
    assert {s.y for s in params.subtitles} == {subtitles.HIGH}
    params, _ = build(script(subtitles=False))
    assert params.subtitles == []
