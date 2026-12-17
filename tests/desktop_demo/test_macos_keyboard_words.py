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


def test_suggestion_row_has_inert_current_word_and_three_completions():
    keyboard = panel.FocusKeyboard.__new__(panel.FocusKeyboard)
    keyboard.prefix = "Me"
    keyboard.shift = False
    keyboard.target = (123, object())
    keyboard.stopped = False
    keyboard.focused = lambda: keyboard.target
    keyboard.suggestions_enabled = lambda: True
    keyboard.prefix_at_caret = lambda: True
    keyboard.caret_word = lambda: ("Me", True)
    from experiments.desktop_demo.keyboard import Suggester

    keyboard.suggester = Suggester([("merak", 4), ("merhaba", 3), ("merkez", 2), ("metal", 1)])
    assert keyboard.suggestion_content() == ("Me", ["Merak", "Merhaba", "Merkez"])
    keyboard.press("current-word")
    assert keyboard.prefix == "Me"
    keyboard.prefix_at_caret = lambda: False
    keyboard.caret_word = lambda: None
    assert keyboard.suggestion_content() == ("", [])


def test_caret_word_uses_a_bounded_range_and_keeps_a_word_already_in_the_editor(monkeypatch):
    keyboard = panel.FocusKeyboard.__new__(panel.FocusKeyboard)
    keyboard.target = (123, object())
    keyboard.prefix = ""
    selected = panel.AX.AXValueCreate(panel.AX.kAXValueCFRangeType, (100, 0))
    monkeypatch.setattr(panel, "attribute", Mock(return_value=selected))

    def word_range(element, name, span, result):
        start, length = panel.ax_geometry(span, panel.AX.kAXValueCFRangeType)
        if (start, length) == (100, 1):
            return 0, " "
        assert (start, length) == (35, 65)
        return 0, "." * 61 + "merh"

    monkeypatch.setattr(panel.AX, "AXUIElementCopyParameterizedAttributeValue", word_range)
    assert keyboard.caret_word() == ("merh", True)
    keyboard.suggestions_enabled = lambda: False
    keyboard.caret_word = lambda: pytest.fail("private suggestions must not read the field")
    assert keyboard.suggestion_content() == ("", [])


def test_completion_rechecks_external_word_and_does_not_learn_it(monkeypatch):
    from experiments.desktop_demo.keyboard import Suggester

    keyboard = panel.FocusKeyboard.__new__(panel.FocusKeyboard)
    keyboard.target = (123, object())
    keyboard.focused = lambda: keyboard.target
    keyboard.stopped = keyboard.shift = False
    keyboard.prefix = ""
    keyboard.current_word, keyboard.options = "merh", ["merhaba"]
    keyboard.suggestions_enabled = lambda: True
    keyboard.caret_word = lambda: ("merh", True)
    keyboard.suggester = Suggester([("merhaba", 1)])
    keyboard.suggester.remember = lambda word: pytest.fail("must not learn a preexisting word")
    posted = []
    monkeypatch.setattr(panel.Quartz, "CGEventCreateKeyboardEvent", lambda source, code, d: [d])
    monkeypatch.setattr(panel.Quartz, "CGEventSetFlags", lambda event, flags: None)
    monkeypatch.setattr(
        panel.Quartz,
        "CGEventKeyboardSetUnicodeString",
        lambda event, length, text: event.append(text),
    )
    monkeypatch.setattr(
        panel.Quartz, "CGEventPostToPid", lambda pid, event: posted.append((pid, event))
    )

    keyboard.press("sug0")
    assert posted == [(123, [True, "aba "]), (123, [False, "aba "])]
    keyboard.caret_word = lambda: ("merh", False)
    keyboard.build = lambda: None
    keyboard.press("sug0")
    assert len(posted) == 2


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


class HiddenPanel(panel.KeyboardPanel):
    def orderFrontRegardless(self):
        pass


@pytest.fixture
def dwell_keyboard(monkeypatch):
    """A real key panel that is never put on the screen."""
    monkeypatch.setattr(panel, "KeyboardPanel", HiddenPanel)
    keyboard = panel.FocusKeyboard(None, lambda: False)
    keyboard.target, keyboard.fallback = (123, None), panel.UI.NSMakePoint(0, 0)
    keyboard.free = True
    keyboard.build(reposition=True)
    yield keyboard
    keyboard.dispose()


def line_fraction(keyboard, key):
    """Filled share of the line under ``key``, or None while it is hidden."""
    line = keyboard.dwell_line
    if line.isHidden():
        return None
    (x, y), (width, height) = line.frame()
    (key_x, key_y), (key_width, _) = keyboard.keys[key].frame()
    # Left edge fixed, inside the key; AppKit may round to whole screen pixels.
    assert (x, y, height) == pytest.approx((key_x + 9, key_y + 4, 3), abs=0.5)
    return width / (key_width - 18)


def test_dwell_line_fills_the_key_and_never_takes_its_clicks(dwell_keyboard):
    keyboard = dwell_keyboard
    frames = {key: button.frame() for key, button in keyboard.keys.items()}
    assert line_fraction(keyboard, "a") is None
    for progress in (0.25, 0.5, 1.0):
        keyboard.show_dwell("a", progress)
        assert line_fraction(keyboard, "a") == pytest.approx(progress, abs=0.02)
    assert frames == {key: button.frame() for key, button in keyboard.keys.items()}
    (x, y), _ = keyboard.dwell_line.frame()
    assert keyboard.panel.contentView().hitTest_((x + 1, y + 1)) is keyboard.keys["a"]
    keyboard.build()  # refreshed suggestions rebuild the keys during a dwell
    assert line_fraction(keyboard, "a") == pytest.approx(1.0, abs=0.02)
    keyboard.show_dwell(None)
    assert line_fraction(keyboard, "a") is None
    keyboard.show_dwell("a", 0.5)
    keyboard.stow()
    assert keyboard.dwell_line.isHidden()


def test_dwell_line_follows_the_existing_key_dwell(dwell_keyboard, monkeypatch):
    from types import SimpleNamespace

    from experiments.desktop_demo import macos_toolbar

    keyboard = dwell_keyboard
    bar = macos_toolbar.Toolbar.__new__(macos_toolbar.Toolbar)
    bar.keyboard = keyboard
    bar.key_dwell = macos_toolbar.RegionDwell(seconds=1.0)
    bar.drag_up = bar.head_scroll = bar.active_mode = bar.last_action_stamp = None
    bar.head_scroll_pending = False
    bar.confirm = SimpleNamespace(phase="idle", reset=lambda: None)
    bar.mark = lambda *args: None
    bar.height = 1000
    over = {"key": "a"}
    keyboard.key_at = lambda *args: over["key"]
    pressed = []
    keyboard.press = pressed.append

    def look(stamp, key, point=(1, 1), valid=True):
        over["key"] = key
        monkeypatch.setattr(macos_toolbar.time, "monotonic", lambda: stamp)
        bar.desktop_gaze(stamp, point, False, valid, None)

    for step in range(6):
        look(step / 10, "a")
    assert line_fraction(keyboard, "a") == pytest.approx(0.5, abs=0.02)
    look(0.6, "a", point=None, valid=False)  # a blink holds the line, uncredited
    assert line_fraction(keyboard, "a") == pytest.approx(0.5, abs=0.02)
    look(0.7, "s")  # another key starts from zero
    assert line_fraction(keyboard, "s") is None
    look(0.8, "s")
    assert line_fraction(keyboard, "s") == pytest.approx(0.1, abs=0.02)
    look(0.9, None)  # off the keys
    assert line_fraction(keyboard, "s") is None and not pressed
    for step in range(10, 22):
        look(step / 10, "a")
        if not pressed:
            shown = line_fraction(keyboard, "a") or 0
            assert shown == pytest.approx(bar.key_dwell.progress, abs=0.02)
    assert pressed == ["a"]
    assert line_fraction(keyboard, "a") is None  # selection done, even while still on the key
