"""Layout rules of the app window that only showed up on screen before."""

import re
from pathlib import Path

import experiments.desktop_demo as package

STYLE = (Path(package.__file__).parent / "ui/style.css").read_text(encoding="utf-8")


def rule(selector: str) -> str:
    return re.search(rf"^{re.escape(selector)} {{(.*?)}}", STYLE, re.M | re.S)[1]


def test_the_scrolling_area_contains_its_absolute_children() -> None:
    """Issue #181: hidden labels made the window scroll too, so two bars appeared."""
    assert "overflow-y: auto" in rule(".main") and "position: relative" in rule(".main")
