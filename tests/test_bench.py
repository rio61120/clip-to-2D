import json
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1] / "bench"
sys.path.insert(0, str(BENCH))

from score import Event, match  # noqa: E402


def test_event_matching_tolerance():
    truth = [Event("eye_roll", 0, 429, 441)]
    assert match(truth, [Event("eye_roll", 0, 432, 443)]) == (1, 0, 0)
    assert match(truth, [Event("eye_roll", 0, 450, 460)]) == (0, 1, 1)
    assert match(truth, [Event("eye_roll", 1, 432, 443)]) == (0, 1, 1)
    assert match(truth, [Event("eye_roll", 0, 430, 435), Event("eye_roll", 0, 436, 441)]) == (1, 0, 0)


def test_cases_schema():
    cases = json.loads((BENCH / "cases.json").read_text())
    seed = next(c for c in cases if c["id"] == "tiktok-uynh-uych")
    assert seed["fps"] == 30 and {e["kind"] for e in seed["events"]} == {"contact", "squint", "eye_roll"}
