"""Issue #160 follow-up: winks, long blink, head scroll, recentre button, wink settings."""

from types import SimpleNamespace

import pytest

from experiments.desktop_demo import eye_gestures, preferences
from experiments.desktop_demo.eye_gestures import EyeGestures, scroll_step
from experiments.desktop_demo.runtime import DesktopAPI


def run(gestures, frames, start=0.0, step=1 / 30):
    events = []
    for i, frame in enumerate(frames):
        events += gestures.update(start + i * step, *frame)
    return events


OPEN = (0.10, 0.12)  # user (left, right) at rest
BLINK = (0.70, 0.66)  # natural blink: both closed, slight left bias
RIGHT = (0.58, 0.72)  # this user's right wink also half-closes the left eye
LEFT = (0.68, 0.57)


def frames(closed, n, rest=3):
    return [OPEN] * rest + [closed] * n + [OPEN] * rest


def test_right_wink_is_classified_by_asymmetry_even_with_other_eye_half_closed() -> None:
    assert run(EyeGestures(), frames(RIGHT, 14)) == ["wink_right"]  # ~0.47 s
    assert run(EyeGestures(), frames(RIGHT, 5)) == []  # 0.17 s: too short


def test_left_wink_needs_to_be_longer_than_a_natural_blink() -> None:
    assert run(EyeGestures(), frames(LEFT, 22)) == ["wink_left"]  # ~0.73 s
    assert run(EyeGestures(), frames(LEFT, 13)) == []  # ~0.43 s: like a blink


def test_natural_blinks_never_click_and_long_closure_fires_once() -> None:
    assert run(EyeGestures(), frames(BLINK, 12)) == []  # 0.40 s
    assert run(EyeGestures(), frames(BLINK, 45)) == ["long_blink"]  # 1.5 s, no wink after
    # A 1.33 s right-dominant closure is a long closure, never a click.
    assert run(EyeGestures(), frames(RIGHT, 40)) == ["long_blink"]


def test_pending_tracks_an_ongoing_closure() -> None:
    g = EyeGestures()
    g.update(0.0, *OPEN)
    assert not g.pending
    g.update(0.033, *RIGHT)
    assert g.pending
    g.update(0.066, 0.42, 0.41)  # hysteresis keeps the episode open
    assert g.pending
    g.update(0.1, *OPEN)
    assert not g.pending


def test_smile_fires_once_per_smile_but_not_during_a_wink() -> None:
    g = EyeGestures()
    smile = [(0.1, 0.1, 0.8)] * 20
    neutral = [(0.1, 0.1, 0.02)] * 5
    assert run(g, neutral + smile + neutral + smile) == ["smile", "smile"]
    g = EyeGestures()
    grimace = [(0.68, 0.57, 0.8)] * 22  # left wink with a squint
    assert run(g, [(0.1, 0.1, 0.0)] * 3 + grimace + [(0.1, 0.1, 0.0)] * 3) == ["wink_left"]
    assert run(EyeGestures(), [(0.1, 0.1, 0.8)] * 10) == []  # 0.3 s: too short


def test_refractory_duplicates_and_gaps() -> None:
    g = EyeGestures()
    assert run(g, frames(RIGHT, 14), start=0.0) == ["wink_right"]
    assert run(g, frames(RIGHT, 14), start=3.0) == ["wink_right"]
    events = []
    g._emit(events, "smile", g.last_event + 0.2)  # inside the refractory period
    assert events == []
    g = EyeGestures()
    g.update(0.0, *OPEN)
    g.update(0.033, *RIGHT)
    assert g.update(0.033, *RIGHT) == [] and g.pending  # repeated sample ignored
    g.update(0.6, *OPEN)  # long gap: reset, no event
    assert not g.pending
    assert g.update(0.65, None, 0.1) == []


def test_feed_maps_blendshapes_to_user_eyes(monkeypatch) -> None:
    samples = [(i / 30, *pair) for i, pair in enumerate(frames(RIGHT, 14))]
    assert EyeGestures().feed(samples) == ["wink_right"]
    monkeypatch.setattr(eye_gestures, "BLENDSHAPE_LEFT_IS_USER_LEFT", False)
    assert EyeGestures().feed(samples) == []  # swapped: a weak "left" closure
    assert EyeGestures().feed(None) == []


def test_thresholds_are_the_recorded_values() -> None:
    g = eye_gestures
    assert (g.LONG_BLINK_SECONDS, g.LEFT_WINK_MIN_SECONDS, g.RIGHT_WINK_MIN_SECONDS) == (
        1.0,
        0.55,
        0.25,
    )
    assert (g.RIGHT_ASYMMETRY, g.LEFT_ASYMMETRY, g.SMILE_ON, g.SMILE_HOLD_SECONDS) == (
        0.07,
        -0.06,
        0.5,
        0.4,
    )


def test_scroll_step_dead_zone_direction_and_limit() -> None:
    assert scroll_step(0) == 0 and scroll_step(39) == 0 and scroll_step(-40) == 0
    assert scroll_step(80) == 10 and scroll_step(-80) == -10
    assert scroll_step(1000) == 60 and scroll_step(-1000) == -60


def test_wink_preferences_default_validate_and_migrate(tmp_path) -> None:
    assert preferences.DEFAULTS["wink_left"] == "left"
    assert preferences.DEFAULTS["wink_right"] == "right"
    off = preferences.validated({"wink_right": "off"})  # an older saved "off"
    assert (off["wink_right"], off["wink_right_enabled"]) == ("right", False)
    assert preferences.DEFAULTS["smile"] == "left"
    assert preferences.validated({"wink_left": "double"})["wink_left"] == "double"
    assert (preferences.DEFAULTS["mouth_open"], preferences.DEFAULTS["pucker"]) == (
        "scroll",
        "recentre",
    )
    assert not preferences.DEFAULTS["pucker_enabled"]
    assert preferences.DEFAULTS["brows"] == "double"
    for key in preferences.GESTURE_KEYS:
        with pytest.raises(ValueError, match="yüz hareketi"):
            preferences.validated({key: "both"})
    old = tmp_path / "prefs.json"
    old.write_text('{"theme": "dark", "keyboard_size": "large"}')
    loaded = preferences.load(old)
    assert (loaded["theme"], loaded["wink_left"], loaded["wink_right"]) == ("dark", "left", "right")


def test_saved_actions_from_before_the_switches_keep_their_meaning(tmp_path) -> None:
    old = tmp_path / "prefs.json"
    old.write_text('{"pucker": "recentre", "smile": "off", "brows": "left"}')
    loaded = preferences.load(old)
    # A chosen pucker action was on; "off" becomes a switched-off gesture.
    assert (loaded["pucker"], loaded["pucker_enabled"]) == ("recentre", True)
    assert (loaded["smile"], loaded["smile_enabled"]) == ("left", False)
    assert (loaded["brows"], loaded["brows_enabled"]) == ("left", True)
    assert loaded["wink_left_enabled"] and not preferences.load(tmp_path / "x")["pucker_enabled"]
    with pytest.raises(ValueError, match="açık veya kapalı"):
        preferences.validated({"smile_enabled": "no"})


def test_switched_off_gestures_are_not_detected() -> None:
    gestures = EyeGestures()
    gestures.enabled = {"wink_left"}
    assert run(gestures, frames(RIGHT, 14)) == []
    assert run(gestures, frames(LEFT, 22), start=5.0) == ["wink_left"]
    smile = [(*OPEN, 0.9)] * 30
    assert run(gestures, smile, start=10.0) == [] and not gestures.smiling
    pucker = [(*OPEN, 0.0, 0.0, 1.0)] * 60  # 2 s held pucker
    assert run(gestures, pucker, start=15.0) == [] and gestures.active == set()
    gestures.enabled = None  # everything on again
    assert run(EyeGestures(), pucker) == ["pucker"]
    assert run(gestures, frames(RIGHT, 14), start=20.0) == ["wink_right"]


def test_a_switched_off_gesture_is_not_acted_on_or_announced() -> None:
    desktop_module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    desktop = desktop_module.MacOSDesktop.__new__(desktop_module.MacOSDesktop)
    clicks, hints, stops = [], [], []
    actions = {"wink_right": "left", "pucker": "off", "smile": "off"}
    desktop.api = SimpleNamespace(wink_actions=lambda: actions, scroll_stop=lambda: "pucker")
    desktop.toolbar = SimpleNamespace(
        head_scroll=None,
        head_scroll_pending=False,
        paused=False,
        stop_head_scroll=lambda: stops.append(1),
        click=lambda side, point, count=1: clicks.append((side, count)),
        show_hint=hints.append,
    )
    desktop.wink_point = desktop.smile_point = None
    desktop.hold_release = 0.0
    desktop.mouse_location = lambda: (10.0, 20.0)
    seen = []
    events = iter([["pucker"], ["pucker"]])

    def feed(samples):
        seen.append(set(desktop.gestures.enabled))
        return next(events)

    desktop.gestures = SimpleNamespace(pending=False, smiling=False, active=set(), feed=feed)
    desktop.eye_gestures([])
    assert seen[-1] == {"wink_right"}  # the detector is told only the switched-on ones
    assert clicks == [] and hints == []  # no "Dudak büzme → kapalı"
    desktop.toolbar.head_scroll = 500.0  # scrolling: the stop gesture is detected anyway
    desktop.eye_gestures([])
    assert seen[-1] == {"wink_right", "pucker"} and stops == [1]


def test_runtime_wink_actions_follow_saved_preferences(tmp_path) -> None:
    api = DesktopAPI(model_name="head", output=tmp_path, preferences_path=tmp_path / "p.json")
    defaults = {
        "wink_right": "right",
        "wink_left": "left",
        "smile": "left",
        "mouth_open": "scroll",
        "pucker": "off",
        "brows": "double",
    }
    assert api.wink_actions() == defaults
    assert api.command("preferences", {"wink_right": "left", "wink_left_enabled": False})["ok"]
    assert api.wink_actions() == defaults | {"wink_right": "left", "wink_left": "off"}
    assert api.command("preferences", {"wink_left_enabled": True, "pucker_enabled": True})["ok"]
    assert api.wink_actions() == defaults | {"wink_right": "left", "pucker": "recentre"}
    assert api.command("preferences", {"wink_left": "middle"})["ok"] is False
    api.close()


def _toolbar():
    toolbar_module = pytest.importorskip("experiments.desktop_demo.macos_toolbar")
    t = toolbar_module.Toolbar.__new__(toolbar_module.Toolbar)
    t.head_scroll = t.anchor = t.recentre_at = t.reveal_after = None
    t.head_scroll_pending = t.face_holding = False
    t.active_mode = t.aim_since = t.front_pid = None
    t.last_action_stamp = None
    t.keyboard_owned = t.on_rail = t.visible = t.tools_ready = t.paused = False
    t.center_left = False
    t.rail_expanded, t.rail_rects = False, {}
    t.rail_dwell = SimpleNamespace(reset=lambda: None)
    t.mouth_scroll = lambda: False
    t.confirm = SimpleNamespace(phase="idle", reset=lambda: None)
    t.scrolling = t.direction = SimpleNamespace(reset=lambda: None)
    t.mark = lambda *a: None
    t.hints = []
    t.show_hint = t.hints.append
    t.hide = lambda *a: None
    return toolbar_module, t


def test_head_scroll_follows_tilt_and_long_blink_stops() -> None:
    _, t = _toolbar()
    scrolled = []
    t.scroll = lambda direction, amount: scrolled.append((direction, amount))
    t.head_scroll, t.anchor, t.active_mode = 500.0, (300, 500), "scroll"
    assert t.desktop_gaze(1.0, (300, 580), False, True, None) is True
    assert t.desktop_gaze(1.0, (300, 580), False, True, None) is True  # same frame: once
    t.desktop_gaze(1.1, (300, 420), False, True, None)
    t.desktop_gaze(1.2, (300, 520), False, True, None)  # inside the dead zone
    t.desktop_gaze(1.3, (300, 900), True, True, None)  # eyes closed: no scroll
    assert scrolled == [("down", 10), ("up", 10)]
    assert not t.pointer_free
    assert t.stop_head_scroll() and t.head_scroll is None and t.active_mode is None
    assert t.hints[-1] == "Kaydırma durdu."
    assert not t.stop_head_scroll()


def test_recentre_button_waits_then_recentres_and_click_reveals_keyboard(monkeypatch) -> None:
    module, t = _toolbar()
    monkeypatch.setattr(module.time, "monotonic", lambda: 12.0)
    calls = []
    t.recentre = lambda: calls.append("recentre") or True
    t.cancel_mode = lambda: None
    t.command("recentre")
    assert t.recentre_at == 14.5 and calls == []
    t.pending_actions(t.recentre_at - 0.1)
    assert calls == []
    t.pending_actions(t.recentre_at + 0.01)
    assert calls == ["recentre"] and t.hints[-1] == "Kafa ortalandı."
    revealed = []
    t.keyboard = SimpleNamespace(target=None, reveal=lambda: revealed.append(1) or True)
    t.reveal_after = 5.0
    t.pending_actions(4.9)
    assert revealed == []
    t.pending_actions(5.0)
    assert revealed == [1] and t.reveal_after is None


def test_pointer_free_over_keyboard_rail_and_pages_but_not_when_armed() -> None:
    _, t = _toolbar()
    assert not t.pointer_free
    t.keyboard_owned = True
    assert t.pointer_free
    t.confirm.phase = "armed"
    assert not t.pointer_free
    t.confirm.phase, t.keyboard_owned, t.visible = "idle", False, True
    assert t.pointer_free
    t.tools_ready = True
    assert not t.pointer_free


def test_runtime_starts_app_dictation_and_inserts_the_result(tmp_path) -> None:
    from experiments.desktop_demo.keyboard import Keyboard

    api = DesktopAPI(model_name="head", output=tmp_path, preferences_path=tmp_path / "p.json")
    started = []

    class FakeDictation:
        def start(self, target):
            started.append(target)
            return len(started) == 1

        def close(self):
            pass

    api._dictation = FakeDictation()
    keyboard = Keyboard()
    api._poll_app_dictation(keyboard)
    assert started == [] and keyboard.dictation_status is None
    keyboard.press("dictation", 1.0, "manual")
    api._poll_app_dictation(keyboard)
    assert started == ["app"] and keyboard.dictation_status == "listening"
    keyboard.press("dictation", 2.0, "manual")  # second press stops recording
    api._poll_app_dictation(keyboard)
    assert keyboard.dictation_status == "processing"
    api._dictation_results.put(("app", "merhaba", None))
    api._poll_app_dictation(keyboard)
    assert keyboard.text == "merhaba" and keyboard.dictation_status is None
    api._dictation_results.put(("app", None, "Mikrofon açılamadı."))
    api._poll_app_dictation(keyboard)
    assert keyboard.dictation_error == "Mikrofon açılamadı."
    api.close()


def test_scroll_stop_legacy_setting_and_desktop_routing(tmp_path) -> None:
    path = tmp_path / "p.json"
    path.write_text('{"scroll_stop": "smile"}')
    api = DesktopAPI(model_name="head", output=tmp_path, preferences_path=path)
    assert api.scroll_stop() == "long_blink"
    assert "scroll_stop" not in api.snapshot()["preferences"]
    api.close()

    desktop_module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    desktop = desktop_module.MacOSDesktop.__new__(desktop_module.MacOSDesktop)
    clicks, stops = [], []
    desktop.api = SimpleNamespace(
        wink_actions=lambda: {"wink_left": "left", "wink_right": "left", "smile": "right"},
        scroll_stop=lambda: "smile",
    )
    desktop.toolbar = SimpleNamespace(
        head_mode=True,
        active_mode=None,
        head_scroll=500.0,
        head_scroll_pending=False,
        paused=False,
        stop_head_scroll=lambda: stops.append(1),
        click=lambda side, point, count=1: clicks.append((side, count)),
        show_hint=lambda text: None,
    )
    desktop.wink_point = desktop.smile_point = None
    desktop.hold_release = 0.0
    desktop.mouse_location = lambda: (10.0, 20.0)
    events = iter([["wink_right", "long_blink"], ["smile"], ["wink_right"]])
    desktop.gestures = SimpleNamespace(
        pending=False, smiling=False, active=set(), feed=lambda samples: next(events)
    )
    desktop.eye_gestures([])  # scrolling: no clicks, long blink is not the stop gesture
    assert clicks == [] and stops == []
    desktop.eye_gestures([])  # the chosen stop gesture
    assert stops == [1] and clicks == []
    desktop.toolbar.head_scroll = None
    desktop.eye_gestures([])  # not scrolling: the wink clicks again
    assert clicks == [("left", 1)]


def test_chromium_apps_are_asked_once_and_their_role_is_read_again(monkeypatch) -> None:
    """Issue #176: Chrome acts on AXEnhancedUserInterface only after 2 s without
    another request, so it is set once; reading the app's role is repeated."""
    keyboard_module = pytest.importorskip("experiments.desktop_demo.macos_keyboard")
    calls = []
    monkeypatch.setattr(
        keyboard_module.AX, "AXUIElementCreateApplication", lambda pid: ("app", pid)
    )
    monkeypatch.setattr(keyboard_module.AX, "AXUIElementSetMessagingTimeout", lambda *a: 0)
    monkeypatch.setattr(
        keyboard_module.AX,
        "AXUIElementSetAttributeValue",
        lambda element, name, value: calls.append((element, name, value)) or -25208,
    )
    monkeypatch.setattr(
        keyboard_module, "attribute", lambda element, name: calls.append((element, name))
    )

    def app(bundle, pid):
        return SimpleNamespace(
            bundleIdentifier=lambda: bundle, processIdentifier=lambda: pid, bundleURL=lambda: None
        )

    clock = [0.0]
    web = keyboard_module.WebAccessibility(period=1.0, clock=lambda: clock[0])
    assert keyboard_module.needs_web_accessibility("com.brave.Browser")
    assert not keyboard_module.needs_web_accessibility("com.apple.Safari")
    assert web.update(app("com.google.Chrome", 41))
    assert calls == [
        (("app", 41), "AXManualAccessibility", True),
        (("app", 41), "AXEnhancedUserInterface", True),
        (("app", 41), "AXRole"),
        (("app", 41), "AXFocusedUIElement"),
    ]
    clock[0] = 0.5
    assert not web.update(app("com.google.Chrome", 41))
    for step in range(1, 6):
        clock[0] = 1.2 * step
        assert web.update(app("com.google.Chrome", 41))
    assert [call for call in calls if len(call) == 3] == calls[:2]  # never set again
    assert calls[-2:] == [(("app", 41), "AXRole"), (("app", 41), "AXFocusedUIElement")]
    assert not web.update(app("com.apple.Terminal", 7)) and not web.update(None)
    web.disable_all()
    assert calls[-2:] == [
        (("app", 41), "AXManualAccessibility", False),
        (("app", 41), "AXEnhancedUserInterface", False),
    ]
    assert not web.enabled and not web.last


def test_chromium_based_apps_are_found_from_their_renderer_helper(monkeypatch, tmp_path) -> None:
    keyboard_module = pytest.importorskip("experiments.desktop_demo.macos_keyboard")
    monkeypatch.setattr(keyboard_module, "_chromium_bundles", {})

    def bundle(name, helper=None):
        root = tmp_path / f"{name}.app"
        (root / "Contents" / "Frameworks").mkdir(parents=True)
        if helper:
            (root / "Contents" / "Frameworks" / helper).mkdir(parents=True)
        return SimpleNamespace(
            bundleIdentifier=lambda: f"test.{name}",
            bundleURL=lambda: SimpleNamespace(path=lambda: str(root)),
        )

    spotify = bundle("Spotify", "Spotify Helper (Renderer).app")
    browser = bundle(
        "Browser", "Browser Framework.framework/Versions/1.0/Helpers/Browser Helper (Renderer).app"
    )
    native = bundle("Notes")
    assert keyboard_module.chromium_based(spotify)
    assert keyboard_module.chromium_based(browser)
    assert not keyboard_module.chromium_based(native)
    no_url = SimpleNamespace(bundleIdentifier=lambda: "x", bundleURL=lambda: None)
    assert not keyboard_module.chromium_based(no_url)


def _focus_keyboard(module, focus, reason="no_focus", front=50):
    keyboard = module.FocusKeyboard.__new__(module.FocusKeyboard)
    keyboard.prefix, keyboard.panel, keyboard.target = "", None, None
    keyboard.stopped = keyboard.shift = keyboard.symbols = False

    def focused():
        keyboard.reason = focus[1] if focus[0] is None else "ok AXTextField"
        return focus[0]

    keyboard.focused = focused
    keyboard.frontmost_pid = lambda: front[0] if isinstance(front, list) else front
    keyboard.build = lambda **kwargs: None
    focus[1] = reason
    return keyboard


def test_rail_keyboard_opens_free_without_a_text_field(monkeypatch) -> None:
    module = pytest.importorskip("experiments.desktop_demo.macos_keyboard")
    monkeypatch.setattr(
        module, "UI", SimpleNamespace(NSEvent=SimpleNamespace(mouseLocation=lambda: (0, 0)))
    )
    focus = [None, "role=AXGroup"]
    keyboard = _focus_keyboard(module, focus, "role=AXGroup")
    assert not keyboard.reveal()  # a click elsewhere never opens it
    assert keyboard.reveal(any_app=True)
    assert keyboard.free and keyboard.target == (50, None)
    assert keyboard.sync() and keyboard.target == (50, None)  # stays open
    front = [61]
    keyboard.frontmost_pid = lambda: front[0]
    assert keyboard.sync() and keyboard.target == (61, None)  # follows the app in front
    field = (61, object())
    focus[0] = field
    assert keyboard.sync() and keyboard.target == field and not keyboard.free
    focus[0], focus[1] = None, "secure"
    keyboard.target, keyboard.free = (61, None), True
    keyboard.stow = lambda: setattr(keyboard, "target", None)
    assert not keyboard.sync() and keyboard.target is None
    keyboard.reason = "secure"
    assert not keyboard.reveal(any_app=True)  # never over a password field


def test_focused_keyboard_survives_a_momentary_empty_focus() -> None:
    module = pytest.importorskip("experiments.desktop_demo.macos_keyboard")
    field = (50, object())
    focus = [field, ""]
    keyboard = _focus_keyboard(module, focus, front=50)
    keyboard.target = field
    keyboard.stow = lambda: setattr(keyboard, "target", None)
    focus[0], focus[1] = None, "no_focus"
    assert keyboard.sync() and keyboard.target == field
    keyboard.frontmost_pid = lambda: 77  # another app came to the front
    assert not keyboard.sync() and keyboard.target is None
    keyboard.target = field
    keyboard.frontmost_pid = lambda: 50
    # Passing over a suggestion list may report another focus: the keyboard stays.
    focus[1] = "role=AXStaticText"
    assert keyboard.sync() and keyboard.target == field
    # A click outside the keyboard onto something that is not a field closes it.
    assert not keyboard.sync(clicked_at=(10, 10)) and keyboard.target is None
    # A click that reads no focus keeps it only when it landed on the field
    # (Chrome: a page that exposes nothing reads as no focus everywhere).
    keyboard.target = field
    focus[1] = "no_focus"
    keyboard.on_field = lambda point: point == (600, 150)
    assert keyboard.sync(clicked_at=(600, 150)) and keyboard.target == field
    assert not keyboard.sync(clicked_at=(300, 400)) and keyboard.target is None


def test_clicks_on_the_keyboard_never_close_it_and_clicks_outside_check_it(monkeypatch):
    module, t = _toolbar()
    t.height, t.paused = 800, False
    synced = []
    t.keyboard = SimpleNamespace(
        target=(123, object()),
        key_at=lambda *args: None,
        covers=lambda x, y, height: x < 100,
        sync=lambda clicked_at=None: synced.append(clicked_at) or True,
        reveal=lambda: pytest.fail("an open keyboard is not revealed again"),
    )
    monkeypatch.setattr(module.Quartz, "CGEventPost", lambda tap, event: None)
    t.click("left", (50, 300))  # on the keyboard panel
    assert t.reveal_after is None
    t.click("left", (500, 300))  # outside it
    assert t.reveal_after is not None
    t.pending_actions(t.reveal_after + 0.01)
    assert synced == [(500, 300)] and t.reveal_after is None


def test_free_keyboard_suggests_from_typed_letters_and_learns_nothing(monkeypatch) -> None:
    module = pytest.importorskip("experiments.desktop_demo.macos_keyboard")
    from experiments.desktop_demo.keyboard import Suggester

    focus = [None, "role=AXGroup"]
    keyboard = _focus_keyboard(module, focus, "role=AXGroup")
    keyboard.target, keyboard.free = (50, None), True
    keyboard.suggestions_enabled = lambda: True
    keyboard.caret_word = lambda: pytest.fail("a free keyboard has no field to read")
    keyboard.prefix_at_caret = lambda: pytest.fail("a free keyboard has no field to read")
    keyboard.suggester = Suggester([("merhaba", 2)])
    keyboard.suggester.remember = lambda word: pytest.fail("free typing must not be learned")
    posted = []
    monkeypatch.setattr(module.Quartz, "CGEventCreateKeyboardEvent", lambda s, c, d: [d])
    monkeypatch.setattr(module.Quartz, "CGEventSetFlags", lambda event, flags: None)
    monkeypatch.setattr(
        module.Quartz, "CGEventKeyboardSetUnicodeString", lambda e, n, text: e.append(text)
    )
    monkeypatch.setattr(module.Quartz, "CGEventPostToPid", lambda pid, e: posted.append((pid, e)))
    for key in ("m", "e"):
        keyboard.press(key)
    assert keyboard.prefix == "me" and posted[0] == (50, [True, "m"])
    assert keyboard.suggestion_content() == ("me", ["merhaba"])
    keyboard.current_word, keyboard.options = "me", ["merhaba"]
    keyboard.press("sug0")
    keyboard.press("space")
    assert posted[-2][1][-1] == " " and keyboard.prefix == ""


@pytest.fixture
def native_rail(monkeypatch):
    module = pytest.importorskip("experiments.desktop_demo.macos_toolbar")
    module.UI.NSApplication.sharedApplication()
    monkeypatch.setattr(
        module,
        "nonactivating_panel",
        lambda size: SimpleNamespace(
            setTitle_=lambda text: None,
            setIgnoresMouseEvents_=lambda disabled: None,
            orderOut_=lambda sender: None,
            setContentView_=lambda view: None,
            setFrame_display_=lambda frame, display: None,
            orderFrontRegardless=lambda: None,
        ),
    )
    return module.Toolbar(
        (1200, 800),
        lambda: None,
        lambda: None,
        SimpleNamespace(stow=lambda: None),
        recentre=lambda: True,
        select_control=lambda menu, choice: None,
        switch_workspace=lambda: True,
    )


def test_collapsed_rail_opens_only_after_continuous_edge_dwell(native_rail) -> None:
    t = native_rail
    assert not t.rail_expanded and list(t.rail_rects) == ["menu"]
    edge, away = (1195, 400), (1000, 400)
    for stamp, point in ((0.0, edge), (0.2, edge), (0.3, away), (0.4, edge), (0.7, edge)):
        t.update_rail(stamp, stamp, point, None, True)
    assert not t.rail_expanded
    t.update_rail(0.82, 0.82, edge, None, True)
    assert t.rail_expanded


def test_open_rail_stays_open_until_closed_or_a_command_is_selected(native_rail) -> None:
    t = native_rail
    t.reduced_motion = lambda: True
    t.command("menu")
    assert t.rail_expanded
    assert list(t.rail_rects) == [
        "menu",
        "left",
        "right",
        "drag",
        "scroll",
        "precise",
        "keyboard",
        "dictation",
        "voice",
        "aac",
        "control",
        "calibrate",
        "recentre",
        "settings",
        "switch_workspace",
        "pause",
    ]
    for stamp in (0.0, 2.0, 4.0, 20.0):
        t.update_rail(stamp, stamp, (400, 400), None, True)
    assert t.rail_expanded
    t.command("menu")
    assert not t.rail_expanded
    t.command("menu")
    t.command("calibrate")
    assert not t.rail_expanded


def test_cursor_opens_the_rail_without_camera_samples_and_handle_requires_reentry(native_rail):
    t = native_rail
    edge = (1195, 400)
    collapsed_width = t.rail_size[0]
    for now in (1.0, 1.2, 1.41):
        t.update_rail(0.0, now, None, edge, False)
    assert t.rail_expanded and t.rail_size[0] == collapsed_width
    t.update_rail(0.0, 1.53, None, edge, False)
    assert collapsed_width < t.rail_size[0] < t.rail_width
    assert all(not button.isEnabled() for button in t.rail_items.values())

    for frame in range(14):
        stamp = 1.7 + frame / 10
        t.update_rail(stamp, stamp, edge, edge, True)
    assert t.rail_expanded and t.rail_size[0] == t.rail_width
    assert all(button.isEnabled() for button in t.rail_items.values())

    t.update_rail(3.2, 3.2, (1000, 400), (1000, 400), True)
    (left, bottom), (width, height) = t.rail_rects["menu"]
    ox, oy = t.rail_origin
    close = (ox + left + width / 2, t.height - (oy + bottom + height / 2))
    for frame in range(14):
        stamp = 3.3 + frame / 10
        t.update_rail(stamp, stamp, close, None, True)
    assert not t.rail_expanded


def test_pause_rearms_only_after_leaving_far_right_edge(native_rail):
    t = native_rail
    t.reduced_motion = lambda: True
    t.command("menu")
    t.command("pause")
    edge = (1195, 120)
    for frame in range(15):
        stamp = 1 + frame / 10
        t.update_rail(stamp, stamp, edge, None, True)
    assert t.paused
    t.update_rail(2.5, 2.5, (1150, 120), None, True)
    for frame in range(15):
        stamp = 3 + frame / 10
        t.update_rail(stamp, stamp, edge, None, True)
    assert not t.paused


def test_rail_updates_theme_while_open(native_rail):
    t = native_rail
    t.reduced_motion = lambda: True
    t.command("menu")
    button = t.rail_items["scroll"]
    assert button.contentTintColor().redComponent() == pytest.approx(0xAA / 255)
    t.theme = lambda: "copper"
    t.update_rail(1.0, 1.0, (400, 400), None, True)
    assert t.rail_expanded
    assert button.contentTintColor().redComponent() == pytest.approx(0xE6 / 255)


def test_settings_from_the_rail_only_opens_the_web_page(native_rail):
    t = native_rail
    t.reduced_motion = lambda: True
    pages = []
    t.open_settings = lambda: pages.append("settings")
    t.command("menu")
    t.command("settings")
    assert pages == ["settings"]
    assert not t.visible and not t.rail_expanded


def test_precision_controls_recolor_in_place_with_active_dwell(native_rail):
    t = native_rail
    t.anchor = (400, 400)
    t.render_precision()
    t.set_hover("precise-up", 0.5)
    button = t.rows["precise-up"]
    previous = button.layer().backgroundColor()
    t.theme = lambda: "copper"
    t.update_rail(1.0, 1.0, (400, 400), None, True)
    assert t.rows["precise-up"] is button and t.hover == "precise-up"
    assert button.layer().backgroundColor() != previous
    assert button.contentTintColor().redComponent() == pytest.approx(0xE6 / 255)
    assert t.progress_mark == 10 and not t.progress.isHidden()


def test_gesture_times_are_per_user_preferences(tmp_path) -> None:
    from experiments.desktop_demo.eye_gestures import SENSITIVITY

    values = preferences.validated({"wink_left_min_ms": 700, "wink_sensitivity": "high"})
    assert values["wink_left_min_ms"] == 700
    for bad in (
        {"wink_left_min_ms": 725},
        {"wink_left_min_ms": 150},
        {"long_blink_ms": "1000"},
        {"wink_sensitivity": "max"},
    ):
        with pytest.raises(ValueError):
            preferences.validated(bad)
    api = DesktopAPI(model_name="head", output=tmp_path, preferences_path=tmp_path / "p.json")
    assert api.command("preferences", {"wink_left_min_ms": 400, "wink_sensitivity": "high"})["ok"]
    g = EyeGestures()
    g.configure(api.gesture_settings())
    assert (g.left_min, g.right_asymmetry) == (0.4, SENSITIVITY["high"][0])
    # The shorter left-wink time now accepts a 0.43 s left closure.
    assert run(g, frames(LEFT, 13)) == ["wink_left"]
    api.close()


def test_smiling_state_starts_below_the_click_threshold() -> None:
    g = EyeGestures()
    g.update(0.0, 0.1, 0.1, 0.05)
    assert not g.smiling
    g.update(0.033, 0.1, 0.1, 0.2)
    assert g.smiling
    g.update(0.066, 0.1, 0.1, 0.1)
    assert not g.smiling


def test_runtime_buffers_eye_samples_until_drained(tmp_path) -> None:
    api = DesktopAPI(model_name="head", output=tmp_path)
    api._eye_samples.extend([(1.0, 0.1, 0.1, 0.0), (1.03, 0.2, 0.1, 0.0)])
    assert api.drain_eye_samples() == [(1.0, 0.1, 0.1, 0.0), (1.03, 0.2, 0.1, 0.0)]
    assert api.drain_eye_samples() == []
    api.close()


def held(frames_, start=0.0):
    """Frames of (left, right, smile, jaw, pucker, brows)."""
    g = EyeGestures()
    return g, run(g, frames_, start)


REST = (0.1, 0.12, 0.0, 0.03, 0.05, 0.2)


def test_held_gestures_fire_once_after_their_hold_time() -> None:
    mouth = (0.1, 0.12, 0.0, 0.9, 0.3, 0.2)
    _, events = held([REST] * 3 + [mouth] * 20 + [REST] * 3 + [mouth] * 20)  # 0.67 s each
    assert events == ["mouth_open", "mouth_open"]
    _, events = held([REST] * 3 + [mouth] * 12 + [REST] * 3)  # 0.4 s < 0.5 s
    assert events == []
    brows = (0.1, 0.12, 0.0, 0.03, 0.1, 0.95)
    assert held([REST] * 3 + [brows] * 15 + [REST])[1] == ["brows"]
    pucker = (0.1, 0.12, 0.0, 0.03, 1.0, 0.2)
    # A talking-length pucker (0.73 s recorded) stays below the 0.8 s hold.
    assert held([REST] * 3 + [pucker] * 21 + [REST])[1] == []
    assert held([REST] * 3 + [pucker] * 27 + [REST])[1] == ["pucker"]


def test_active_set_drives_the_cursor_hold() -> None:
    g = EyeGestures()
    g.update(0.0, *REST)
    assert g.active == set()
    g.update(0.033, 0.1, 0.12, 0.0, 0.35, 0.05, 0.2)  # slightly open: still free
    assert g.active == set()
    g.update(0.066, 0.1, 0.12, 0.0, 0.45, 0.05, 0.2)  # clearly opening
    assert g.active == {"mouth_open"}
    g.update(0.1, 0.1, 0.12, 0.2, 0.03, 0.05, 0.6)
    assert g.active == {"smile", "brows"}
    g.update(0.133, 0.1, 0.12, 0.0, 0.03, 0.05, 0.5)  # looking up (<= 0.38 recorded)
    assert g.active == set()


def test_open_mouth_or_raised_brows_veto_a_wink() -> None:
    right_wink = (0.58, 0.72, 0.0, 0.03, 0.05, 0.2)
    assert held([REST] * 3 + [right_wink] * 14 + [REST] * 3)[1] == ["wink_right"]
    with_mouth = (0.58, 0.72, 0.0, 0.6, 0.05, 0.2)
    _, events = held([REST] * 3 + [with_mouth] * 14 + [REST] * 3)
    assert "wink_right" not in events


def test_recordings_replay_has_no_false_events_at_rest(tmp_path) -> None:
    # Synthetic stand-in for the recorded talk phase: jaw <= 0.27, short puckers.
    talk = [
        (0.1, 0.12, 0.0, 0.27 if i % 4 else 0.1, 0.98 if i % 9 < 7 else 0.1, 0.28)
        for i in range(90)
    ]
    assert held(talk)[1] == []


def test_head_scroll_from_a_gesture_waits_for_the_gesture_to_end() -> None:
    module, t = _toolbar()
    warps = []
    module_quartz = module.Quartz
    original = module_quartz.CGWarpMouseCursorPosition
    module_quartz.CGWarpMouseCursorPosition = lambda point: warps.append(point)
    try:
        t.cancel_mode = lambda: None
        t.scroll_stop_hint = lambda: "ağzını aç"
        t.start_head_scroll((300.0, 400.0))
    finally:
        module_quartz.CGWarpMouseCursorPosition = original
    assert t.head_scroll_pending and t.head_scroll is None and warps == [(300.0, 400.0)]
    assert "ağzını aç" in t.hints[-1]
    assert not t.pointer_free
    t.face_holding = True
    assert t.desktop_gaze(1.0, (300, 520), False, True, None) and t.head_scroll is None
    t.face_holding = False
    t.desktop_gaze(1.1, (300, 430), False, True, None)
    assert t.head_scroll == 430 and not t.head_scroll_pending
    t.cancel_mode = module.Toolbar.cancel_mode.__get__(t)
    t.mark = lambda *a: None
    assert t.stop_head_scroll() and t.head_scroll is None


def test_protocol_skips_the_check_when_asked() -> None:
    from experiments.desktop_demo.protocol import Session

    session = Session("head")
    session.skip_check = True
    session.fitted()
    assert session.phase == "ready" and session.calibrated
    other = Session("head")
    other.fitted()
    assert other.phase == "check" and not other.calibrated
    assert preferences.DEFAULTS["calibration_check"] is False
    for key in ("calibration_check", "magnet", "face_hold"):  # "magnet": legacy switch
        with pytest.raises(ValueError, match="açık veya kapalı"):
            preferences.validated({key: "yes"})


def test_gesture_started_head_scroll_sets_a_mode_origin() -> None:
    module, t = _toolbar()
    module_quartz = module.Quartz
    original = module_quartz.CGWarpMouseCursorPosition
    module_quartz.CGWarpMouseCursorPosition = lambda point: None
    try:
        t.cancel_mode = lambda: None
        t.scroll_stop_hint = lambda: "ağzını aç"
        t.start_head_scroll((300.0, 400.0))
    finally:
        module_quartz.CGWarpMouseCursorPosition = original
    # Toolbar.tick computes math.dist(point, mode_origin); this crashed before.
    assert t.mode_origin == (300.0, 400.0) and t.center_left


def test_desktop_stats_log_aggregates_every_period(caplog) -> None:
    desktop_module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    stats = desktop_module.DesktopStats(period=1.0)
    desktop = SimpleNamespace(
        last_stamp=0.0,
        last_valid=True,
        magnet=SimpleNamespace(locked=None),
        smile_point=None,
        last_cursor=(1, 2),
        toolbar=SimpleNamespace(head_scroll=None, head_scroll_pending=False, face_holding=False),
    )
    caplog.set_level("INFO", logger="experiments.desktop_demo")
    for i in range(30):
        desktop.last_stamp = i // 2
        desktop.magnet.locked = "rect" if i % 3 == 0 else None
        stats.tick(i / 20, 2.0, desktop)
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("stats")]
    assert lines and "magnet_locked=33%" in lines[0] and "update_ms p50=2.0" in lines[0]
    assert "valid=100%" in lines[0] and "frames=11" in lines[0]


def test_scroll_neutral_waits_for_the_expression_even_without_cursor_hold() -> None:
    desktop_module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    desktop = desktop_module.MacOSDesktop.__new__(desktop_module.MacOSDesktop)
    desktop.api = SimpleNamespace(
        wink_actions=lambda: {"mouth_open": "scroll", "smile": "left"},
        scroll_stop=lambda: "long_blink",
        _preferences={"face_hold": False},
    )
    desktop.toolbar = SimpleNamespace(
        head_scroll=None, head_scroll_pending=False, paused=False, face_holding=False
    )
    desktop.wink_point = desktop.smile_point = None
    desktop.hold_release = 0.0
    desktop.mouse_location = lambda: (5.0, 6.0)
    desktop.gestures = SimpleNamespace(
        pending=False, smiling=False, active={"mouth_open"}, feed=lambda samples: []
    )
    desktop.eye_gestures([])
    assert desktop.toolbar.face_holding is True  # scroll neutral waits
    assert desktop.smile_point is None  # but the cursor is not held (switch off)


def test_resting_face_above_the_recorded_rest_raises_the_levels() -> None:
    g = EyeGestures()
    # A user whose resting smile score is 0.2 (recorded rest 0.03) and brows 0.5.
    for i in range(60):
        g.update(i / 30, 0.1, 0.12, 0.2, 0.04, 0.09, 0.5)
    assert g.active == set()  # without the shift both would hold the cursor
    assert not g.smiling
    # A real smile still holds and fires.
    events = []
    for i in range(60, 80):
        events += g.update(i / 30, 0.1, 0.12, 0.85, 0.04, 0.09, 0.5)
    assert "smile" in g.active and events == ["smile"]
    # Deliberate gestures do not raise the baseline.
    assert max(g.history["smile"]) < 0.5


def test_a_one_sided_closure_holds_the_cursor_after_a_few_samples() -> None:
    gestures = EyeGestures()
    run(gestures, [OPEN] * 3)
    run(gestures, [RIGHT] * 2, start=0.1)
    assert gestures.pending and "wink_right" not in gestures.active  # 2 samples: not yet
    run(gestures, [RIGHT], start=0.2)
    assert gestures.active == {"wink_right"}
    run(gestures, [OPEN], start=0.3)
    assert gestures.active == set()


def test_natural_blinks_and_mild_left_leans_do_not_hold() -> None:
    gestures = EyeGestures()
    run(gestures, [OPEN] * 3 + [BLINK] * 12)  # natural blink, slight left lean
    assert gestures.pending and gestures.active == set()
    left = EyeGestures()
    run(left, [OPEN] * 3 + [(0.66, 0.57)] * 6)  # lean -0.09: like a blink
    assert left.active == set()
    run(left, [OPEN] * 3 + [(0.70, 0.55)] * 6, start=2.0)  # lean -0.15
    assert left.active == {"wink_left"}
    off = EyeGestures()
    off.enabled = {"smile"}
    run(off, [OPEN] * 3 + [RIGHT] * 6)
    assert off.active == set()  # a switched-off wink never holds


def test_a_wink_clicks_where_the_cursor_was_before_the_closure() -> None:
    desktop_module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    desktop = desktop_module.MacOSDesktop.__new__(desktop_module.MacOSDesktop)
    desktop.mouse_location = lambda: (999.0, 999.0)
    desktop.cursor_trail = desktop_module.deque(maxlen=60)
    assert desktop.rewound_point(10.0) == (999.0, 999.0)  # no history yet
    # The wink itself drifts the cursor 5 px per sample: 35 px in total.
    for i in range(10):
        desktop.cursor_trail.append((9.7 + i * 0.05, (100.0 + i * 5, 200.0)))
    # 9.8 s is the last shown position at least 0.2 s before 10.0 s.
    assert desktop_module.WINK_REWIND_SECONDS == 0.2
    assert desktop.rewound_point(10.0) == (110.0, 200.0)
    assert desktop.last_rewind == pytest.approx(35.0)


def test_a_wink_right_after_moving_onto_a_target_clicks_where_the_cursor_is() -> None:
    desktop_module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    desktop = desktop_module.MacOSDesktop.__new__(desktop_module.MacOSDesktop)
    desktop.mouse_location = lambda: (999.0, 999.0)
    desktop.cursor_trail = desktop_module.deque(maxlen=60)
    # The user glides 300 px onto a search field and winks at once.
    for i in range(10):
        desktop.cursor_trail.append((9.7 + i * 0.05, (100.0 + i * 30, 200.0)))
    assert desktop.rewound_point(10.0) == (370.0, 200.0)  # no rewind past 60 px
    assert desktop.last_rewind > desktop_module.WINK_REWIND_MAX_PX


def test_actions_are_logged_with_click_point_cursor_and_rewind(caplog) -> None:
    desktop_module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    desktop = desktop_module.MacOSDesktop.__new__(desktop_module.MacOSDesktop)
    clicks = []
    desktop.toolbar = SimpleNamespace(
        head_mode=False,
        click=lambda side, point, count=1: clicks.append(point),
        show_hint=lambda text: None,
    )
    desktop.last_cursor, desktop.last_rewind = (130.4, 200.0), 30.2
    with caplog.at_level("INFO", logger=desktop_module.logger.name):
        desktop.perform("wink_right", "left", (100.0, 200.0))
    assert clicks == [(100.0, 200.0)]
    assert (
        "action wink_right -> left at (100, 200) (cursor (130, 200), rewind 30 px)" in caplog.text
    )


def test_gesture_levels_report_shift_and_peaks_then_restart() -> None:
    gestures = EyeGestures()
    for i in range(40):  # a resting smile score of 0.10, above the recorded 0.03
        gestures.update(i / 30, 0.1, 0.1, 0.10)
    gestures.update(40 / 30, 0.1, 0.1, 0.45)
    shifts, peaks = gestures.levels()
    assert shifts == {"smile": 0.07} and peaks["smile"] == 0.45
    assert gestures.levels()[1] == {}


def test_head_rail_click_fires_once_after_steady_dwell(monkeypatch):
    from experiments.desktop_demo.confirmation import Confirmation

    module, t = _toolbar()
    t.head_mode = t.center_left = True
    t.active_mode = "right"
    t.confirm = Confirmation()
    t.last_keyboard_poll = 0
    t.height = 800
    t.key_dwell = module.RegionDwell(seconds=1.0)
    t.keyboard = SimpleNamespace(
        target=None, key_at=lambda *args: None, show_dwell=lambda *args: None
    )
    app = SimpleNamespace(processIdentifier=lambda: 123)
    monkeypatch.setattr(
        module.UI,
        "NSWorkspace",
        SimpleNamespace(sharedWorkspace=lambda: SimpleNamespace(frontmostApplication=lambda: app)),
    )
    calls = []
    t.click = lambda *args: calls.append(args)
    for step in range(12):
        t.desktop_gaze(1 + step / 10, (100, 200), False, True, None)
    assert not calls
    t.desktop_gaze(2.3, (100, 200), False, True, None)
    t.desktop_gaze(2.4, (100, 200), False, True, None)
    assert calls == [("right", (100, 200))]


def test_wink_clicks_backspace_twice_without_posting_mouse_events(monkeypatch):
    module, t = _toolbar()
    t.height = 800
    t.keyboard = SimpleNamespace(
        target=(123, object()),
        key_at=lambda *args: "backspace",
        press=lambda key: calls.append(key),
    )
    calls = []
    monkeypatch.setattr(
        module.Quartz, "CGEventCreateMouseEvent", lambda *args: pytest.fail("mouse event")
    )
    t.click("left", (200, 300))
    t.click("left", (200, 300))
    assert calls == ["backspace", "backspace"]
    assert t.reveal_after is None


def test_explicit_click_cancels_pending_head_rail_dwell():
    desktop_module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    desktop = desktop_module.MacOSDesktop.__new__(desktop_module.MacOSDesktop)
    _, toolbar = _toolbar()
    toolbar.head_mode = True
    toolbar.active_mode = "right"
    clicks = []
    toolbar.click = lambda *args: clicks.append(args)
    desktop.toolbar = toolbar

    desktop.perform("wink_left", "left", (120, 100))

    assert clicks == [("left", (120, 100))]
    assert toolbar.active_mode is None


def test_workspace_button_closes_rail_and_opens_mission_control(native_rail):
    toolbar = native_rail
    toolbar.reduced_motion = lambda: True
    calls = []
    toolbar.switch_workspace = lambda: calls.append("mission") or True
    toolbar.command("menu")
    assert list(toolbar.rail_rects)[-2:] == ["switch_workspace", "pause"]
    toolbar.command("switch_workspace")
    assert calls == ["mission"]
    assert not toolbar.rail_expanded and not toolbar.paused
    toolbar.command("pause")
    toolbar.command("switch_workspace")
    assert calls == ["mission"]


def test_macos_window_handoff_hides_settings_and_can_restore_window(monkeypatch):
    module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    calls = []
    desktop = module.MacOSDesktop.__new__(module.MacOSDesktop)
    desktop.window = SimpleNamespace(
        native=SimpleNamespace(
            orderOut_=lambda sender: calls.append("hide"),
            makeKeyAndOrderFront_=lambda sender: calls.append("show"),
        )
    )
    desktop.api = SimpleNamespace(request_native_page=lambda page: calls.append(page))
    monkeypatch.setattr(
        module.UI,
        "NSApplication",
        SimpleNamespace(
            sharedApplication=lambda: SimpleNamespace(
                activateIgnoringOtherApps_=lambda active: calls.append("activate")
            )
        ),
    )
    desktop.handoff_to_desktop()
    assert desktop.window_hidden_for_desktop
    desktop.native_page("settings")
    assert not desktop.window_hidden_for_desktop
    desktop.handoff_to_desktop()
    assert calls == ["hide", "settings", "show", "activate", "hide"]


def test_a_click_on_a_web_page_without_focus_wakes_it_and_looks_again(monkeypatch):
    """Issue #176: YouTube search read as no focus until the page was queried."""
    module, t = _toolbar()
    clock = [10.0]
    monkeypatch.setattr(module.time, "monotonic", lambda: clock[0])
    t.paused = False
    shown = []
    t.hide = lambda: shown.append(1)
    answers = iter([False, False, False, True])
    woken = []
    t.keyboard = SimpleNamespace(target=None, reason="?")

    def reveal():
        t.keyboard.reason = "no_focus"
        return next(answers)

    t.keyboard.reveal = reveal
    t.wake_web = lambda point: woken.append(point) or True
    t.reveal_after, t.reveal_point = 10.0, (600, 150)
    for delay in module.REVEAL_RETRY_SECONDS[:3]:
        t.pending_actions(clock[0])
        assert t.reveal_after == pytest.approx(clock[0] + delay)  # counted from now
        clock[0] = t.reveal_after
    assert woken == [(600, 150)]  # the page is woken once
    t.pending_actions(clock[0])
    assert shown == [1] and t.reveal_after is None


def test_retries_stop_and_other_reasons_wake_nothing(monkeypatch):
    module, t = _toolbar()
    monkeypatch.setattr(module.time, "monotonic", lambda: 0.0)
    t.paused = False
    woken = []
    t.wake_web = lambda point: woken.append(point) or True
    t.keyboard = SimpleNamespace(target=None, reason="?")
    t.keyboard.reveal = lambda: setattr(t.keyboard, "reason", "no_focus") or False
    t.reveal_after, t.reveal_point = 0.0, (1, 2)
    for _ in range(len(module.REVEAL_RETRY_SECONDS) + 1):
        t.pending_actions(t.reveal_after)
    assert t.reveal_after is None and woken == [(1, 2)]
    t.keyboard.reveal = lambda: setattr(t.keyboard, "reason", "role=AXButton") or False
    t.reveal_after, t.reveal_retries = 0.0, 0
    t.pending_actions(0.0)
    assert woken == [(1, 2)] and t.reveal_after is None


def test_wake_queries_the_page_under_the_point(monkeypatch):
    keyboard_module = pytest.importorskip("experiments.desktop_demo.macos_keyboard")
    calls = []
    monkeypatch.setattr(keyboard_module.AX, "AXUIElementCreateApplication", lambda pid: "app")
    monkeypatch.setattr(keyboard_module.AX, "AXUIElementSetMessagingTimeout", lambda *a: 0)
    monkeypatch.setattr(keyboard_module.AX, "AXUIElementSetAttributeValue", lambda *a: -25208)
    monkeypatch.setattr(
        keyboard_module.AX,
        "AXUIElementCopyElementAtPosition",
        lambda element, x, y, out: calls.append((element, x, y)) or (0, "hit"),
    )
    monkeypatch.setattr(
        keyboard_module,
        "attribute",
        lambda element, name: "AXTextField" if element == "hit" else None,
    )
    app = SimpleNamespace(
        bundleIdentifier=lambda: "com.brave.Browser",
        processIdentifier=lambda: 9,
        bundleURL=lambda: None,
    )
    web = keyboard_module.WebAccessibility(clock=lambda: 0.0)
    assert web.update(app)
    assert web.wake(app, (600, 150))  # within the period, but forced
    assert calls == [("app", 600.0, 150.0)]


def test_on_field_uses_the_fields_screen_frame(monkeypatch):
    module = pytest.importorskip("experiments.desktop_demo.macos_keyboard")
    keyboard = module.FocusKeyboard.__new__(module.FocusKeyboard)
    values = {
        "AXPosition": module.AX.AXValueCreate(module.AX.kAXValueCGPointType, (500, 130)),
        "AXSize": module.AX.AXValueCreate(module.AX.kAXValueCGSizeType, (300, 40)),
    }
    monkeypatch.setattr(module, "attribute", lambda element, name: values.get(name))
    keyboard.target = (1, object())
    assert keyboard.on_field((600, 150))
    assert not keyboard.on_field((600, 200)) and not keyboard.on_field((499, 150))
    keyboard.target = (1, None)  # a free keyboard has no field
    assert not keyboard.on_field((600, 150))


@pytest.fixture
def drag_desktop(monkeypatch):
    module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    bar_module, bar = _toolbar()
    posted = []
    pressed = set()
    quartz = SimpleNamespace(
        kCGEventSourceStateCombinedSessionState=0,
        kCGHIDEventTap=0,
        kCGMouseButtonLeft=0,
        kCGMouseEventClickState="count",
        kCGMouseEventDeltaX="dx",
        kCGMouseEventDeltaY="dy",
        kCGEventLeftMouseDown="down",
        kCGEventLeftMouseDragged="drag",
        kCGEventLeftMouseUp="up",
        CGEventSourceButtonState=lambda state, button: button in pressed,
        CGEventCreateMouseEvent=lambda source, kind, point, button: dict(kind=kind, point=point),
        CGEventSetIntegerValueField=lambda event, key, value: event.update({key: value}),
        CGEventSetTimestamp=lambda event, stamp: None,
        CGEventSetLocation=lambda event, point: event.update(point=point),
        CGEventPost=lambda tap, event: posted.append(event.copy()),
    )
    monkeypatch.setattr(module, "Quartz", quartz)
    monkeypatch.setattr(bar_module, "Quartz", quartz)
    bar.key_dwell = SimpleNamespace(reset=lambda: None)
    bar.keyboard = SimpleNamespace(target=None, show_dwell=lambda *args: None)
    bar.hint = SimpleNamespace(orderOut_=lambda sender: None)
    bar.head_mode = True
    desktop = module.MacOSDesktop(None, SimpleNamespace())
    desktop.toolbar = bar
    desktop.size = (1000, 1000)
    desktop.viewport = (0, 0, 1000, 1000)
    desktop.last_cursor = desktop.last_ring = (100, 100)
    desktop.ring_locked = False
    desktop.ring = SimpleNamespace(setFrame_display_=lambda *args: None, isVisible=lambda: True)
    desktop.eye_gestures = lambda samples: None
    desktop.can_drag = True
    return desktop, posted, pressed


def test_drag_gesture_moves_with_own_button_down_and_releases_once(drag_desktop):
    desktop, posted, pressed = drag_desktop
    desktop.perform("smile", "drag", (100, 100))
    pressed.add(0)
    desktop.magnet.locked = object()
    for action in ("left", "right", "double", "scroll", "keyboard"):
        desktop.perform("wink_left", action, (30, 40))
    desktop.update(1, (1, (0.2, 0.3), False, None))
    assert desktop.magnet.locked is None
    desktop.perform("smile", "drag", (90, 90))
    desktop.toolbar.release_drag()
    assert posted == [
        dict(kind="down", point=(100, 100), count=1),
        dict(kind="drag", point=(200, 300), dx=100, dy=200),
        dict(kind="up", point=(200, 300), count=1),
    ]


def test_drag_refuses_existing_physical_press(drag_desktop):
    desktop, posted, pressed = drag_desktop
    pressed.add(0)
    desktop.toolbar.begin_drag((100, 100))
    desktop.toolbar.release_drag()
    assert posted == []


@pytest.mark.parametrize(
    "frame", [(1, None, None, None), (1, None, False, None), (0, (0.2, 0.3), False, None)]
)
def test_drag_releases_on_lost_or_stale_tracking(drag_desktop, frame):
    desktop, posted, _ = drag_desktop
    desktop.toolbar.begin_drag((100, 100))
    desktop.update(1, frame)
    assert [event["kind"] for event in posted] == ["down", "up"]


def test_drag_from_rail_then_long_closure_drops_in_place(drag_desktop, monkeypatch):
    desktop, posted, _ = drag_desktop
    bar = desktop.toolbar
    module = pytest.importorskip("experiments.desktop_demo.macos_toolbar")
    app = SimpleNamespace(processIdentifier=lambda: 1)
    workspace = SimpleNamespace(frontmostApplication=lambda: app)
    monkeypatch.setattr(
        module,
        "UI",
        SimpleNamespace(NSWorkspace=SimpleNamespace(sharedWorkspace=lambda: workspace)),
    )
    bar.confirm = module.Confirmation()
    bar.latest_point = (900, 200)
    bar.command("drag")
    bar.center_left = True
    for i in range(8):
        bar.desktop_gaze(i * 0.2, (100, 100), False, True, (101, 102))
    desktop.update(2, (2, (0.1, 0.1), True, None))
    assert [event["kind"] for event in posted] == ["down"]
    desktop.update(3, (3, (0.1, 0.1), True, None))
    assert posted[-1] == dict(kind="up", point=(101, 102), count=1)


def test_pause_releases_drag(drag_desktop):
    desktop, posted, _ = drag_desktop
    bar = desktop.toolbar
    bar.keyboard = SimpleNamespace(stow=lambda: None, show_dwell=lambda *args: None)
    bar.dictation = SimpleNamespace(close=lambda: None)
    bar.home = lambda: None
    bar.begin_drag((100, 100))
    bar.command("pause")
    assert bar.paused and [event["kind"] for event in posted] == ["down", "up"]


@pytest.mark.parametrize("reason", ["escape", "inactive", "close", "stale"])
def test_desktop_exit_or_stalled_sample_releases_drag_once(drag_desktop, monkeypatch, reason):
    desktop, posted, _ = drag_desktop
    module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    monkeypatch.setattr(module, "call_later", lambda *args: None)
    monkeypatch.setattr(module, "AppHelper", SimpleNamespace(callAfter=lambda fn: fn()))
    module.Quartz.CGEventSourceKeyState = lambda state, key: key == 53
    desktop.last_stamp = 0
    desktop.ring.close = lambda: None
    desktop.api.desktop_sample = lambda: (
        None if reason == "stale" else (reason == "escape", (), False)
    )
    commands = []
    desktop.api.command = commands.append
    bar = desktop.toolbar
    bar.dictation = SimpleNamespace(close=lambda: None)
    bar.keyboard = SimpleNamespace(dispose=lambda: None, show_dwell=lambda *args: None)
    bar.reticle = bar.rail = bar.panel = SimpleNamespace(close=lambda: None)
    bar.hint.close = lambda: None
    bar.begin_drag((100, 100))
    if reason == "close":
        desktop.close()
    else:
        desktop.tick()
    assert commands == (["desktop_stop"] if reason == "escape" else [])
    assert [event["kind"] for event in posted] == ["down", "up"]


def test_drag_action_can_be_saved_for_each_gesture(tmp_path):
    path = tmp_path / "preferences.json"
    api = DesktopAPI(preferences_path=path)
    actions = dict.fromkeys(preferences.GESTURE_KEYS, "drag")
    assert api.command("preferences", actions)["ok"]
    saved = DesktopAPI(preferences_path=path).snapshot()["preferences"]
    assert all(saved[key] == "drag" for key in actions)


def test_control_submenus_use_existing_panel_and_cancel_safely(native_rail):
    bar = native_rail
    selected = []
    bar.select_control = lambda *args: selected.append(args)
    bar.reduced_motion = lambda: True
    bar.recentre_at = bar.reveal_after = 12
    bar.command("control")
    assert bar.visible and list(bar.rects) == ["mode-head", "mode-eye", "mode-hybrid", "cancel"]
    assert bar.recentre_at is bar.reveal_after is None
    bar.command("cancel")
    assert not bar.visible and not selected
    bar.command("calibrate")
    assert list(bar.rows) == ["calibration-head", "calibration-eye", "calibration-full", "cancel"]
    assert list(bar.rects) == ["calibration-head", "cancel"]
    bar.command("calibration-full")
    assert bar.visible and not selected
    bar.command("calibration-head")
    assert not bar.visible and selected == [("calibration", "head")]


@pytest.mark.parametrize("mode,kind", [("head", "head"), ("eye", "eye"), ("hybrid", "full")])
def test_only_active_method_accepts_calibration(native_rail, mode, kind):
    bar = native_rail
    bar.control_mode = mode
    bar.command("calibrate")
    for key, button in bar.rows.items():
        enabled = key in ("cancel", "calibration-" + kind)
        assert button.isEnabled() == enabled
        assert (key in bar.rects) == enabled


def test_section_labels_do_not_overlap_rail_commands(native_rail):
    bar = native_rail
    bar.height = 720
    bar.rail_expanded = True
    bar.render_rail()
    assert bar.rail_height <= bar.height
    assert [label.stringValue() for label, _ in bar.rail_sections] == [
        "Fare",
        "İletişim",
        "Kontrol",
        "Sistem",
    ]
    for label, _ in bar.rail_sections:
        bottom = label.frame().origin.y
        top = bottom + label.frame().size.height
        for (_, y), (_, height) in bar.rail_rects.values():
            assert y >= top or y + height <= bottom


def test_mode_change_releases_drag_and_cancels_pending_click(drag_desktop):
    desktop, posted, _ = drag_desktop
    bar = desktop.toolbar
    bar.begin_drag((200, 200))
    bar.active_mode = "left"
    calls = []
    bar.select_control = lambda *args: calls.append(args)
    bar.command("mode-eye")
    assert [event["kind"] for event in posted] == ["down", "up"]
    assert bar.active_mode is None and calls == [("mode", "eye")]


def test_first_fresh_point_seeds_glide_without_posting_mouse_events(drag_desktop):
    desktop, posted, _ = drag_desktop
    desktop.awaiting_cursor = True
    desktop.mouse_location = lambda: (15, 30)
    desktop.api.control_mode = "eye"
    desktop.api.drain_eye_samples = lambda: []
    desktop.update(12, (1, (0.8, 0.8), False, None))
    assert desktop.awaiting_cursor
    desktop.update(12, (12, (0.8, 0.8), False, None))
    assert not posted and desktop.cursor.point == (15, 30)
    assert not desktop.awaiting_cursor


def test_method_selection_uses_panel_dwell(native_rail):
    bar = native_rail
    bar.keyboard.target = None
    bar.reduced_motion = lambda: True
    calls = []
    bar.select_control = lambda *args: calls.append(args)
    bar.command("menu")
    bar.command("control")
    (x, y), _ = bar.last_frame
    (left, bottom), (width, height) = bar.rects["mode-eye"]
    point = (x + left + width / 2, bar.height - y - bottom - height / 2)
    for index in range(9):
        bar.tick(index / 10, index / 10, point, False, point)
    assert not calls
    bar.tick(0.9, 0.9, point, False, point)
    assert calls == [("mode", "eye")] and not bar.visible


def test_paused_voice_requires_exit_to_listen_again(native_rail):
    bar = native_rail
    bar.command("pause")
    calls = []
    bar.start_voice = lambda: calls.append("listen")
    point = (1130, 370)
    for i in range(16):
        bar.update_rail(i / 10, i / 10, point, None, True)
    assert not calls
    bar.update_rail(2, 2, (500, 300), None, True)
    for i in range(16):
        bar.update_rail(3 + i / 10, 3 + i / 10, point, None, True)
    assert calls == ["listen"] and bar.paused


@pytest.fixture
def aac_rail(native_rail, monkeypatch, tmp_path):
    module = pytest.importorskip("experiments.desktop_demo.macos_aac")
    api = DesktopAPI(preferences_path=tmp_path / "profiles.json")
    bar = native_rail
    bar.phrases = lambda values=None: api._aac_phrases(0, values)
    bar.keyboard.size = lambda: "small"
    bar.keyboard.target = None
    bar.hints = []
    bar.show_hint = bar.hints.append
    bar.spoken = []
    bar.stops = []
    synth = SimpleNamespace(
        name="Yelda",
        ready=True,
        process=None,
        start=lambda text: bar.spoken.append(text) or True,
        playing=lambda: False,
        stop=lambda: bar.stops.append(True),
    )
    monkeypatch.setattr(module, "Speech", lambda: synth)
    monkeypatch.setattr(module.SentenceKeyboard, "build", lambda *a, **kw: None)
    return bar


@pytest.mark.parametrize("mode", ["head", "eye", "hybrid"])
def test_aac_dwell_speaks_once_and_owns_desktop(aac_rail, mode):
    bar = aac_rail
    bar.control_mode = mode
    bar.command("aac")
    bar.command("aac-needs")
    (ox, oy), _ = bar.last_frame
    (left, bottom), (w, h) = bar.rects["aac-card-0"]
    point = ox + left + w / 2, bar.height - oy - bottom - h / 2
    # The category and first card share a rectangle. Leave it to re-arm dwell.
    assert bar.tick(0, 0, point, False)
    assert bar.tick(0.1, 0.1, (1, 1), False)
    for frame in range(2, 35):
        assert bar.tick(frame / 10, frame / 10, point, False)
    assert bar.spoken == ["Su istiyorum"]
    assert bar.tick(4, 4, (1, 1), False)
    bar.command("aac-card-0")
    assert bar.spoken == ["Su istiyorum"]
    bar.command("aac-stop")
    assert bar.stops
    bar.command("aac-home")
    bar.command("aac-health")
    bar.command("aac-card-0")
    assert bar.spoken[-1] == "Yardıma ihtiyacım var"
    panel = bar.aac
    bar.command("aac-home")
    bar.command("aac-close")
    assert panel.closed and bar.aac is None and not bar.visible
    panel.speak("geç sonuç")
    assert len(bar.spoken) == 2


def test_aac_custom_card_add_edit_confirm_delete(aac_rail):
    bar = aac_rail
    bar.command("aac")
    bar.command("aac-write")
    for key in ("ç", "a", "y"):
        bar.aac.keyboard.press(key)
    bar.command("aac-speak")
    assert bar.spoken == ["Çay"] and not bar.phrases()
    bar.command("aac-save")
    assert bar.phrases() == ["Çay"]
    bar.command("aac-edit")
    bar.command("aac-card-0")
    bar.aac.keyboard.press("period")
    bar.command("aac-save")
    assert bar.phrases() == ["Çay."]
    bar.command("aac-edit")
    bar.command("aac-card-0")
    bar.command("aac-delete")
    assert bar.phrases() == ["Çay."]
    bar.command("aac-confirm")
    assert bar.phrases() == []


def test_aac_audio_exclusion_and_missing_voice(aac_rail, monkeypatch):
    module = pytest.importorskip("experiments.desktop_demo.macos_aac")
    bar = aac_rail
    bar.app_dictating = lambda: True
    bar.command("aac")
    assert bar.aac is None
    bar.app_dictating = lambda: False
    monkeypatch.setattr(
        module,
        "Speech",
        lambda: SimpleNamespace(name=None, ready=True, process=None, stop=lambda: None),
    )
    bar.command("aac")
    assert "Türkçe ses bulunamadı" in bar.status.stringValue()
    for key in ("voice", "dictation", "left", "drag"):
        bar.command(key)
    assert not bar.voice and not bar.dictation.busy and bar.active_mode is None
    bar.command("aac-daily")
    bar.command("aac-card-0")
    assert bar.hints[-1] == module.MISSING and not bar.spoken


def test_aac_desktop_teardown_stops_audio_and_blocks_pointer_actions(aac_rail, monkeypatch):
    module = pytest.importorskip("experiments.desktop_demo.macos_toolbar")
    bar = aac_rail
    bar.command("aac")
    bar.command("aac-daily")
    bar.command("aac-card-0")
    assert bar.spoken == ["Evet"]
    monkeypatch.setattr(
        module.Quartz, "CGEventCreateMouseEvent", lambda *args: pytest.fail("OS mouse event")
    )
    bar.click("left", (100, 100))
    bar.begin_drag((100, 100))
    assert bar.drag_up is None
    panel = bar.aac
    bar.keyboard.dispose = lambda: None
    for surface in (bar.reticle, bar.hint, bar.rail, bar.panel):
        surface.close = lambda: None
    bar.close()
    assert panel.closed and bar.stops and bar.aac is None
    panel.speak("Hayır")
    assert bar.spoken == ["Evet"]


@pytest.fixture
def context_rail(native_rail, monkeypatch):
    module = pytest.importorskip("experiments.desktop_demo.macos_context")
    bar = native_rail
    bar.keyboard.target = None
    bar.reduced_motion = lambda: True
    bar.sent = []
    monkeypatch.setattr(module, "post_shortcut", lambda *args: bar.sent.append(args) or True)
    center = SimpleNamespace(addObserverForName_object_queue_usingBlock_=lambda *args: args[-1])
    workspace = SimpleNamespace(notificationCenter=lambda: center)
    bar.context = module.AppContext(lambda: True, workspace)
    bar.front = module.Target(80, "com.apple.Safari", "Safari")
    bar.queries = 0

    def current():
        bar.queries += 1
        return bar.front

    bar.context.current = current
    bar.command("menu")
    bar.tick(0, 0, (100, 100), False)
    return bar


def test_context_footer_switches_without_moving_the_main_commands(context_rail):
    bar = context_rail
    assert list(bar.rail_rects)[-2:] == ["pause", "context"]

    def positions():
        return [bar.rail_origin[1] + bar.rail_rects[key][0][1] for key, _, _ in bar.commands]

    before = positions()
    bar.command("context")
    assert bar.context_open and bar.panel_title.stringValue() == "Safari"
    bar.command("context")
    assert not bar.visible
    bar.command("context")
    bar.front = None
    bar.context.observer(None)
    bar.tick(0.1, 0.1, (100, 100), False)
    assert not bar.visible and "context" not in bar.rail_rects
    assert positions() == before
    for i in range(2, 20):
        bar.tick(i / 10, i / 10, (100, 100), False)
    assert bar.queries == 2


def test_context_switch_cancels_dwell_and_requires_reentry(context_rail):
    bar = context_rail
    bar.command("context")
    old = next(iter(bar.rects))
    (x, y), _ = bar.last_frame
    (left, bottom), (width, height) = bar.rects[old]
    point = (x + left + width / 2, bar.height - y - bottom - height / 2)
    for i in range(1, 9):
        bar.tick(i / 10, i / 10, point, False)
    assert bar.dwell.progress > 0
    bar.front = type(bar.front)(81, "com.apple.finder", "Finder")
    bar.context.observer(None)
    for i in range(9, 24):
        bar.tick(i / 10, i / 10, point, False)
    bar.command(old)
    assert bar.panel_title.stringValue() == "Finder" and not bar.sent
    bar.tick(2.4, 2.4, (100, 100), False)
    for i in range(25, 33):
        bar.tick(i / 10, i / 10, point, False)
    bar.tick(3.3, 3.3, None, False)
    assert not bar.dwell.target
    for i in range(34, 44):
        bar.tick(i / 10, i / 10, point, False)
    assert bar.sent == [(81, "new-folder")]
    assert not bar.visible and not bar.rail_expanded


@pytest.mark.parametrize(
    "field,value",
    [
        ("paused", True),
        ("drag_up", object()),
        ("aac", object()),
        ("voice", object()),
        ("active_mode", "scroll"),
        ("context_tracked", False),
    ],
)
def test_context_actions_reject_conflicting_states(context_rail, field, value):
    bar = context_rail
    bar.command("context")
    key = next(iter(bar.rects))
    setattr(bar, field, value)
    bar.command(key)
    assert not bar.sent
