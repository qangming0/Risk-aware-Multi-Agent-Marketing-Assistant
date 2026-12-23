"""Export ui/theme.py as W3C Design Tokens JSON (docs/ui/design-tokens.json).

Usage: python scripts/export_design_tokens.py [--check]
--check exits 1 if the committed file differs from the module (also asserted by tests).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ui.theme import design_tokens  # noqa: E402

TARGET = ROOT / "docs" / "ui" / "design-tokens.json"


def render():
    return json.dumps(design_tokens(), ensure_ascii=False, indent=2) + "\n"


def main(argv):
    text = render()
    if "--check" in argv:
        current = TARGET.read_text(encoding="utf-8") if TARGET.is_file() else ""
        if current != text:
            print(f"{TARGET.relative_to(ROOT)} is out of date; run scripts/export_design_tokens.py")
            return 1
        print("design tokens up to date")
        return 0
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(text, encoding="utf-8")
    print(f"wrote {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
