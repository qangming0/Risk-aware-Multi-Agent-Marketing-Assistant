"""Design system guards: ui/theme.py is the single source; config, CSS, exported tokens and assets cannot drift."""
import json
from pathlib import Path
import re
import tomllib
import xml.dom.minidom

from ui.theme import (
    BOUNDARY, BRAND, BREAKPOINTS, COLORS, MODE_COPY, PERSONAS, asset_path, css_variables, design_tokens,
    streamlit_theme,
)

ROOT = Path(__file__).resolve().parents[1]
HEX = re.compile(r"#[0-9A-Fa-f]{3,8}\b")


def luminance(hex_colour):
    channels = [int(hex_colour.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_streamlit_config_colours_equal_theme_tokens():
    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
    expected = streamlit_theme()
    for key in ("primaryColor", "backgroundColor", "textColor", "secondaryBackgroundColor", "linkColor", "borderColor"):
        assert config[key].upper() == expected[key].upper(), key
    for key, value in expected["sidebar"].items():
        assert config["sidebar"][key].upper() == value.upper(), "sidebar." + key


def test_committed_design_tokens_match_the_module():
    committed = json.loads((ROOT / "docs" / "ui" / "design-tokens.json").read_text(encoding="utf-8"))
    assert committed == json.loads(json.dumps(design_tokens(), ensure_ascii=False))
    for group in ("color", "typography", "spacing", "radius", "shadow", "breakpoint"):
        assert group in committed
    assert committed["color"]["cream"] == {"$type": "color", "$value": COLORS["cream"]}
    assert committed["breakpoint"]["phone"]["$value"] == {"value": BREAKPOINTS["phone"], "unit": "px"}


def test_stylesheet_uses_only_generated_variables_and_theme_breakpoints():
    css = (ROOT / "ui" / "workspace.css").read_text(encoding="utf-8")
    assert not HEX.findall(css), "hex colours belong in ui/theme.py"
    generated = set(re.findall(r"--([\w-]+):", css_variables()))
    local = set(re.findall(r"--([\w-]+):", css))
    used = set(re.findall(r"var\(--([\w-]+)", css))
    assert used <= generated | local, sorted(used - generated - local)
    widths = {int(w) for w in re.findall(r"\((?:max|min)-width:\s*(\d+)px\)", css)}
    allowed = set(BREAKPOINTS.values()) | {value + 1 for value in BREAKPOINTS.values()}
    assert widths and widths <= allowed, sorted(widths - allowed)
    assert "prefers-reduced-motion" in css and ":focus-visible" in css


def test_python_ui_code_has_no_hard_coded_colours_or_brand():
    for path in (ROOT / "app.py", ROOT / "ui" / "presentation.py", ROOT / "ui" / "response.py"):
        source = path.read_text(encoding="utf-8")
        assert not HEX.findall(source), path.name
        assert BRAND["name"] not in source, f"{path.name}: read the brand from ui.theme.BRAND"


def test_text_colour_pairs_meet_wcag_aa():
    c = COLORS
    pairs = [("ink", "cream"), ("muted", "cream"), ("muted", "surface"), ("muted", "latte"), ("placeholder", "surface"),
             ("surface", "caramel-ink"), ("caramel-deep", "caramel-soft"), ("caramel-ink", "cream"), ("ink", "caramel"),
             ("warn-ink", "warn-soft"), ("bad-ink", "bad-soft"), ("ok", "ok-soft"), ("wait", "wait-soft"),
             ("green", "green-soft"), ("espresso-text", "espresso"), ("espresso-muted", "espresso"),
             ("espresso-accent", "espresso"), ("surface", "bad")]
    for fg, bg in pairs:
        assert contrast(c[fg], c[bg]) >= 4.5, (fg, bg, round(contrast(c[fg], c[bg]), 2))
    for persona in PERSONAS:
        assert contrast(persona["color"], c["surface"]) >= 4.5, persona["key"]
        assert contrast(persona["color"], persona["soft"]) >= 4.5, persona["key"]


def test_persona_sheet_and_assets_are_complete_small_and_on_palette():
    assert [p["key"] for p in PERSONAS] == ["coordinator", "research", "strategy", "creative", "risk_cost"]
    assert [p["name"] for p in PERSONAS] == ["Coordinator", "Research", "Strategy", "Creative", "Risk & Cost"]
    assert [p["title"] for p in PERSONAS] == ["Quản lý quán", "Người khảo sát", "Người lên kế hoạch", "Nhà sáng tạo", "Thủ quỹ"]
    total = 0
    for persona in PERSONAS:
        path = asset_path(persona["avatar"])
        xml.dom.minidom.parse(str(path))
        text = path.read_text(encoding="utf-8")
        assert persona["color"] in text and persona["soft"] in text, persona["key"]
        assert path.stat().st_size < 4096
        total += path.stat().st_size
    for name in (BRAND["mascot"], "hero-cafe.svg", "scenes/new-drink.svg", "scenes/plan.svg", "scenes/neighbourhood.svg"):
        path = asset_path(name)
        xml.dom.minidom.parse(str(path))
        assert path.stat().st_size < 30 * 1024
        total += path.stat().st_size
    assert total < 30 * 1024
    assert not re.search(r"https?://(?!www\.w3\.org/2000/svg)", "".join(
        p.read_text(encoding="utf-8") for p in asset_path(".").rglob("*.svg"))), "assets must stay offline"


def test_disclosure_copy_is_honest():
    assert "mô phỏng, không phải AI thật" in MODE_COPY["mock"]["detail"]
    assert "phí" in MODE_COPY["live"]["detail"] and "mô phỏng" not in MODE_COPY["live"]["detail"]
    assert BOUNDARY == "Chỉ tư vấn và tạo bản nháp — không đăng bài, chạy quảng cáo hoặc chi tiền"
    assert BRAND["footer"] == "CS311 · Risk-aware Multi-Agent Marketing Assistant"
