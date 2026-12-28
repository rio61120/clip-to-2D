"""The bundled guides: present, licensed, and every local link and anchor in the skill's documents leads somewhere."""
import json
import re

from clip2d.acting import STILL
from clip2d.paths import ASSETS, SKILL
from clip2d.direct import FACES, SHAPES, VALUES, VOICED
from clip2d.schemas import Ambient, Hold, Override

DOCS = [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md"), *(SKILL / "engines").rglob("*.md"), ASSETS / "toon" / "CHARACTERS.md"]


def _anchors(text: str) -> set[str]:
    return {re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}


def test_engines_are_guides_with_their_licences():
    engines = SKILL / "engines"
    assert {p.name for p in engines.iterdir() if p.is_dir()} == {"motion", "hyperframes"}
    assert not list(engines.rglob("SKILL.md"))
    assert all((engines / p).is_file() for p in ("motion/LICENSE", "motion/LICENSE.generative-illustration", "motion/LICENSE.animation-principles", "motion/LICENSE.blender-procedural-animation", "hyperframes/LICENSE"))


def test_links_lead_somewhere():
    for doc in DOCS:
        for target in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
            if target.startswith("http"):
                continue
            path, _, anchor = target.partition("#")
            file = (doc.parent / path).resolve() if path else doc
            assert file.exists(), f"{doc.name}: {target}"
            assert file.is_relative_to(SKILL), f"{doc.name}: {target} leaves the skill"
            if anchor:
                assert anchor in _anchors(file.read_text(encoding="utf-8")), f"{doc.name}: {target}"


def test_guides_name_what_the_code_has():
    rules = SKILL / "engines/hyperframes/rules"
    moves = (rules / "acting-moves.md").read_text()
    assert all(f"`{m}`" in moves or f'"{m}"' in moves for m in json.loads((ASSETS / "toon/skeleton.json").read_text())["man"]["moves"])
    assert all(f"`{s}`" in (rules / "moving-holds.md").read_text() for s in STILL)
    kinds = Ambient.model_fields["kind"].annotation.__args__
    assert all(f"`{k}`" in (rules / "ambient-world.md").read_text() for k in kinds)
    assert set(kinds) == set(re.search(r"kinds: \[(.*?)\.\.\.", (ASSETS / "ambient.js").read_text()).group(1).replace("'", "").replace(" ", "").strip(",").split(",")) | {"motes", "rain", "snow"}


def test_every_guide_is_reached_from_the_entry():
    seen, todo = set(), [SKILL / "SKILL.md"]
    while todo:
        doc = todo.pop()
        if doc in seen:
            continue
        seen.add(doc)
        todo += [(doc.parent / t.partition("#")[0]).resolve() for t in re.findall(r"\]\(([^)#]+\.md[^)]*)\)", doc.read_text(encoding="utf-8")) if not t.startswith("http")]
    assert {d.resolve() for d in DOCS} <= {d.resolve() for d in seen}


def test_the_guide_of_overrides_has_every_field_and_name_once():
    text, fields = (SKILL / "references/overrides.md").read_text(encoding="utf-8"), Override.model_fields["field"].annotation.__args__
    first = [c for row in re.findall(r"^\| (`[^|]*) \|", text, re.M) if row != "`field`" for c in re.findall(r"`(\w+)`", row)]
    assert sorted(first) == sorted(fields)
    assert set(fields) - set(VALUES) == {"hidden", "still", "stand", "move"}
    assert all(f"`{name}`" in text for name in (*FACES, *SHAPES, *VOICED, *STILL))
    assert all(f"`{g}`" in (SKILL / "references/props.md").read_text(encoding="utf-8") for g in Hold.model_fields["grip"].annotation.__args__)


def test_the_guide_of_the_film_sheet_says_what_the_code_does():
    from clip2d import schemas, stage
    from clip2d.film import VOICES as CAST, problems
    from test_film import times

    text = (SKILL / "references/film.md").read_text(encoding="utf-8")
    example = schemas.Film.model_validate_json(re.search(r"```json\n(.*?)```", text, re.S)[1])
    assert problems(example) == stage.problems(example, times(example)) == stage.warnings(example, times(example)) == []
    fields = {f for m in (schemas.FilmShot, schemas.Pose, schemas.Shake, schemas.HandDo, schemas.HandOn, schemas.Stuff, schemas.ThingKey, schemas.CameraKey, schemas.FilmSfx, schemas.Mood) for f in m.model_fields} - {"id"}
    assert {f for f in fields if not re.search(rf'[`"]{f}[`"]', text)} == set()
    words = [v for f in ("do", "go", "legs") for v in schemas.Pose.model_fields[f].annotation.__args__[0].__args__] + [*schemas.CameraKey.model_fields["size"].annotation.__args__[0].__args__, *stage.catalogue()["fx"], *stage.catalogue()["moods"]]
    assert [w for w in words if f"`{w}`" not in text] == []
    rows = {(name, *map(float, how)) for name, *how in re.findall(r"^\| [^|]+ \| ([^|]+) \| ([\d.]+) \| ([\d.]+) \| ([\d.]+) \|$", text, re.M)}
    assert rows == {(v.name, v.pitch, v.body, v.age) for v in CAST.values()}


def test_the_guide_of_the_world_names_all_there_is():
    from clip2d.jsonio import read_json
    from clip2d.schemas import AnimalPose, Hour, Neighbour
    from clip2d.stage import catalogue

    text = (SKILL / "references/world.md").read_text(encoding="utf-8")
    names = [f for f in AnimalPose.model_fields if f not in ("at", "over")] + [v for f in ("pose", "mouth") for v in AnimalPose.model_fields[f].annotation.__args__[0].__args__]
    names += [*Hour.__args__, *Neighbour.__args__, *catalogue()["places"], *catalogue()["neighbours"], *read_json(ASSETS / "wardrobe.json"), "comnguoi"]
    assert [n for n in names if not re.search(rf'[`"]{n}[`"]', text)] == []
    assert set(read_json(ASSETS / "when.json")) <= set(Hour.__args__)
