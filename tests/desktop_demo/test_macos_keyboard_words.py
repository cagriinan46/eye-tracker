"""Exercise native selection checks without accessing a user's focused editor."""

from unittest.mock import Mock

import pytest

panel = pytest.importorskip("experiments.desktop_demo.macos_keyboard")


@pytest.mark.parametrize(
    ("prefix", "caret", "preceding", "expected"),
    [
        ("", (0, 0), "", True),
        ("me", (2, 0), "me", True),
        ("me", (8, 0), " me", True),
        ("me", (8, 0), "ime", False),
        ("me", (8, 0), " ke", False),
        ("me", (2, 1), "me", False),
        ("me", (1, 0), "m", False),
    ],
)
def test_prefix_rechecked_before_completion(monkeypatch, prefix, caret, preceding, expected):
    keyboard = panel.FocusKeyboard.__new__(panel.FocusKeyboard)
    keyboard.target = (123, object())
    keyboard.prefix = prefix
    selected = panel.AX.AXValueCreate(panel.AX.kAXValueCFRangeType, caret)
    monkeypatch.setattr(panel, "attribute", Mock(return_value=selected))
    monkeypatch.setattr(
        panel.AX, "AXUIElementCopyParameterizedAttributeValue", Mock(return_value=(0, preceding))
    )
    assert keyboard.prefix_at_caret() is expected


def test_precision_panel_shows_dictation_without_a_text_label(monkeypatch):
    import queue
    from types import SimpleNamespace

    from experiments.desktop_demo.macos_toolbar import Toolbar

    toolbar = Toolbar.__new__(Toolbar)
    toolbar.visible = True
    toolbar.paused = False
    toolbar.status = None
    toolbar.dock_loading = False
    toolbar.results = queue.Queue()
    toolbar.keyboard = SimpleNamespace(focused=lambda: None)
    toolbar.results.put(((1, object()), None, "Dikte sonucu"))
    hints = []
    monkeypatch.setattr(toolbar, "show_hint", hints.append)
    toolbar.process_results()
    assert hints == ["Dikte sonucu"]


def test_keyboard_position_defaults_to_small_and_automatic(tmp_path):
    from experiments.desktop_demo.runtime import DesktopAPI

    api = DesktopAPI(output=tmp_path, preferences_path=tmp_path / "prefs.json")
    assert api.desktop_keyboard_size() == "small"
    assert api.keyboard_position() == "auto"
    assert api.command("preferences", {"keyboard_position": "top"})["ok"]
    assert api.keyboard_position() == "top"
    api.close()


def test_keyboard_is_centered_on_the_opposite_half():
    frame = panel.UI.NSMakeRect(100, 50, 1200, 800)
    upper = panel.UI.NSMakeRect(220, 660, 120, 20)
    lower = panel.UI.NSMakeRect(220, 180, 120, 20)
    bottom = panel.placement_rect(frame, upper, "small", "auto")
    top = panel.placement_rect(frame, lower, "small", "auto")
    assert panel.UI.NSMidX(bottom) == panel.UI.NSMidX(top) == 700
    assert bottom.origin.y == 58
    assert panel.UI.NSMaxY(top) == 842
    large = panel.placement_rect(frame, upper, "large", "auto")
    assert large.size.width > bottom.size.width
    assert panel.UI.NSMaxX(large) < panel.UI.NSMaxX(frame) - 215
    assert panel.placement_rect(frame, lower, "small", "bottom") == bottom
