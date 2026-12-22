"""Where the skill's own files live."""
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
ASSETS = SKILL / "assets"
CHROME_DEFAULT = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
