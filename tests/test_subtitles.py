"""The words on the picture: cut where the speaker breathes, said on their own frame, clear of faces and of the apps' buttons."""
from PIL import Image

from clip2d import film, subtitles
from scripts_media import LINES, SHOTS, script
from test_film import times


def spoken(text):
    return [[t for t, _ in p] for p in subtitles.phrases(text, [0.3 * k for k in range(len(film.words(text)))])]


def of(story, shot="S01", faces=None):
    t = times(story)
    return subtitles.of_shot(story, shot, faces or {0: [(200, 400)]}, t), t


def test_phrases_are_cut_at_the_breath_and_fit_the_picture():
    assert spoken("Bà ơi, chuyện này con nghe ba lần rồi.")[0] == ["Bà", "ơi,", "chuyện", "này"]
    assert spoken("Dạ, con kín miệng lắm.") == [["Dạ,", "con", "kín", "miệng", "lắm."]]
    long = "Hôm qua cả xóm mình mất điện từ sáng đến tối mà chẳng ai nói với bà một câu nào hết"
    assert sum(spoken(long), []) == long.split() and all(len(" ".join(p)) <= 2 * subtitles.ROW for p in spoken(long))


def test_every_word_lights_up_when_it_is_said():
    rows, t = of(script())
    words = [w for s in rows for row in s.rows for w in row]
    assert [w for w, _ in words] == ["Mận", "ơi,", "ra", "đây", "bà", "bảo."]
    assert [at for _, at in words] == [t.frame("S01", f"a1.{k}") for k in range(1, 7)]


def test_a_cut_leaves_no_flash_of_a_phrase():
    first, rest = {**SHOTS[0], "until": 3}, {**SHOTS[0], "id": "S02"}
    story = script(lines=LINES[:1], shots=[first, rest])
    for shot in ("S01", "S02"):
        rows, t = of(story, shot)
        frames = t.shots[shot][1] - t.shots[shot][0]
        assert rows and all(s.end - s.start >= subtitles.GLIMPSE and 0 <= s.start and s.end <= frames for s in rows)


def test_they_go_to_the_top_when_a_face_is_down_there_and_away_when_not_wanted():
    assert {s.y for s in of(script())[0]} == {subtitles.LOW}
    assert {s.y for s in of(script(), faces={0: [(800, 1000)]})[0]} == {subtitles.HIGH}
    assert of(script(subtitles=False))[0] == []


def test_they_are_drawn_only_while_they_last_and_inside_the_picture():
    rows, _ = of(script())
    blank = Image.new("RGB", (1080, 1920), "#5a8fd0")
    assert subtitles.draw(blank, rows, rows[-1].end + 5) is blank
    from PIL import ImageChops
    box = ImageChops.difference(blank, subtitles.draw(blank, rows, rows[0].start + 3)).getbbox()
    assert box[0] > 40 and box[2] < 1040 and abs((box[1] + box[3]) / 2 - subtitles.LOW * 1.5) < 60
