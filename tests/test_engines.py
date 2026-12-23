"""The bundled guides: present, licensed, and every local link and anchor in the skill's documents leads somewhere."""
import json
import re

from clip2d.acting import STILL
from clip2d.paths import ASSETS, SKILL
from clip2d.schemas import Ambient

DOCS = [SKILL / "SKILL.md", *(SKILL / "references").glob("*.md"), *(SKILL / "engines").rglob("*.md"), ASSETS / "toon" / "CHARACTERS.md"]


def _anchors(text: str) -> set[str]:
    return {re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)}


def test_engines_are_guides_with_their_licences():
    engines = SKILL / "engines"
    assert {p.name for p in engines.iterdir() if p.is_dir()} == {"motion", "hyperframes"}
    assert not list(engines.rglob("SKILL.md"))
    assert all((engines / p).is_file() for p in ("motion/LICENSE", "motion/LICENSE.generative-illustration", "hyperframes/LICENSE"))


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
    assert all(f"`{m}`" in moves or f'"{m}"' in moves for m in json.loads((ASSETS / "toon/skeleton.json").read_text())["teo"]["moves"])
    assert all(f"`{s}`" in (rules / "moving-holds.md").read_text() for s in STILL)
    kinds = Ambient.model_fields["kind"].annotation.__args__
    assert all(f"`{k}`" in (rules / "ambient-world.md").read_text() for k in kinds)
    assert set(kinds) == set(re.search(r"kinds: \[(.*?)\.\.\.", (ASSETS / "ambient.js").read_text()).group(1).replace("'", "").replace(" ", "").strip(",").split(",")) | {"motes", "rain", "snow"}
