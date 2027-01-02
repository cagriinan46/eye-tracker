from types import SimpleNamespace

import pytest

from experiments.desktop_demo import dictation, voice
from experiments.desktop_demo.runtime import DesktopAPI


@pytest.mark.parametrize(
    "phrase,expected",
    [
        (" SOL  TIK!", "left"),
        ("Sol tik.", "left"),
        ("Sağ klik", "right"),
        ("Tarayıcı aç!", "browser"),
        ("Tarayıcıyı açma", ""),
        ("Sağ tıkla.", "right"),
        ("ÇİFT TIK", "double"),
        ("Yukarı kaydır", "up"),
        ("aşağı kaydır", "down"),
        ("klavyeyi aç", "keyboard_open"),
        ("klavyeyi kapat", "keyboard_close"),
        ("tarayıcıyı aç", "browser"),
        ("kafa ortala", "recentre"),
        ("geri git", "back"),
        ("İLERİ GİT", "forward"),
        ("sayfayı yenile", "reload"),
        ("duraklat", "pause"),
        ("devam et", "resume"),
        ("", ""),
        ("sol tık sağ tık", ""),
        ("sol tık?", ""),
        ("sol tık yapma", ""),
        ("sayfayı yenile; echo abc", ""),
        ("sağ", ""),
        ("tıkla", ""),
        ("geri git ve ileri git", ""),
    ],
)
def test_dictionary(phrase, expected):
    assert voice.match_command(phrase) == (expected or None)


def test_microphones_resolve_current_index_and_isolate_profiles(tmp_path, monkeypatch):
    listing = """AVFoundation video devices:
[avfoundation @ 0] [0] Camera
[avfoundation @ 0] AVFoundation audio devices:
[avfoundation @ 0] [2] USB Mikrofon
[avfoundation @ 0] [3] MacBook Pro Mikrofonu
"""
    monkeypatch.setattr(
        dictation.subprocess, "run", lambda *a, **kw: SimpleNamespace(stderr=listing)
    )
    path = tmp_path / "prefs.json"
    api = DesktopAPI(preferences_path=path)
    assert api.list_microphones() == ["USB Mikrofon", "MacBook Pro Mikrofonu"]
    assert dictation.microphone() == "3"
    assert api.command("preferences", {"microphone": "USB Mikrofon"})["ok"]
    api = DesktopAPI(preferences_path=path)
    assert dictation.microphone(api.snapshot()["preferences"]["microphone"]) == "2"
    assert api.command("profile_create", {"name": "Ada"})["ok"]
    assert api.snapshot()["preferences"]["microphone"] == ""
    with pytest.raises(RuntimeError):
        dictation.microphone("Missing")
    listing += "[avfoundation @ 0] [4] USB Mikrofon\n"
    with pytest.raises(RuntimeError):
        dictation.microphone("USB Mikrofon")


@pytest.fixture
def request_voice(monkeypatch):
    def start(self, target):
        assert target == "voice" and self.seconds == 2
        self.phase = "listening"

    monkeypatch.setattr(dictation.Dictation, "start", start)
    return voice.VoiceCommand("USB", 42, 0)


def test_only_one_click_after_stable_target(request_voice):
    session = request_voice
    assert session.poll(0, 0, 42, False, None) is None
    assert "Dinleniyor" in session.status
    session.recorder.phase = "processing"
    session.poll(0.1, 0.1, 42, False, None)
    assert "işleniyor" in session.status
    session.results.put(("voice", "çift tık", None))
    assert session.poll(1, 1, 42, False, (1100, 300)) is None
    for i in range(15):
        assert session.poll(1 + i / 10, 1 + i / 10, 42, False, None) is None
    assert session.poll(2.5, 2.5, 42, False, (300, 200)) is None
    for i in range(10):
        t = 2.6 + i / 10
        assert session.poll(t, t, 42, False, (100, 120)) is None
    assert session.poll(3.6, 3.6, 42, False, (101, 120)) == ("double", (100, 120))
    assert session.poll(4, 4, 42, False, (100, 120)) is None


@pytest.mark.parametrize(
    "reason", ["cancel", "timeout", "changed_app", "paused", "unknown", "error"]
)
def test_late_or_unsafe_results_never_execute(request_voice, reason):
    session = request_voice
    if reason == "cancel":
        session.cancel()
    session.results.put(
        (
            "voice",
            "geri git" if reason != "unknown" else "geri git ileri git",
            "Hata" if reason == "error" else None,
        )
    )
    assert (
        session.poll(
            60 if reason == "timeout" else 1,
            1,
            43 if reason == "changed_app" else 42,
            reason == "paused",
            None,
        )
        is None
    )
    assert session.done and session.recorder.cancelled.is_set()


def test_resume_only_when_paused(request_voice):
    request_voice.results.put(("voice", "devam et", None))
    assert request_voice.poll(1, 1, 42, True, None) == ("resume", None)


def test_dispatch_uses_selected_point_and_rejects_drag_and_unsupported_apps():
    module = pytest.importorskip("experiments.desktop_demo.macos_toolbar")
    bar = module.Toolbar.__new__(module.Toolbar)
    calls = []
    bar.click = lambda *args: calls.append(args)
    bar.paused = False
    bar.active_mode = None
    hints = []
    bar.show_hint = hints.append
    app = SimpleNamespace(bundleIdentifier=lambda: "test.editor")
    bar.execute_voice("double", (120, 150), app)
    bar.drag_up = object()
    bar.execute_voice("left", (1, 1), app)
    bar.drag_up = None
    bar.execute_voice("reload", None, app)
    bar.control_mode = "eye"
    bar.recentre = lambda: pytest.fail("unexpected recentre")
    bar.execute_voice("recentre", None, app)
    assert calls == [("left", (120, 150), 2)]
    assert "tarayıcı" in hints[-2] and "hibrit" in hints[-1]


def test_recentre_wait_is_cancellable(request_voice):
    request_voice.can_recentre = True
    request_voice.results.put(("voice", "Kafa ortala", None))
    assert request_voice.poll(1, 1, 42, False, None) is None
    assert request_voice.poll(2, 2, 42, False, None) is None
    request_voice.cancel()
    assert request_voice.poll(4, 4, 42, False, None) is None


def test_tracking_loss_cancels_before_any_dispatch(request_voice):
    module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    desktop = module.MacOSDesktop.__new__(module.MacOSDesktop)
    desktop.api = SimpleNamespace(drain_eye_samples=lambda: [])
    desktop.gestures = desktop.magnet = SimpleNamespace(reset=lambda: None)
    desktop.toolbar = SimpleNamespace(cancel_voice=request_voice.cancel)
    desktop.viewport = (0, 0, 1000, 800)
    desktop.size = (1000, 800)
    request_voice.results.put(("voice", "tarayıcıyı aç", None))
    desktop.update_voice(1, 1, None, None)
    assert request_voice.done and request_voice.recorder.cancelled.is_set()
    assert request_voice.poll(2, 2, 42, False, None) is None


def test_voice_excludes_rail_and_feedback_panel(monkeypatch, request_voice):
    module = pytest.importorskip("experiments.desktop_demo.macos_toolbar")
    app = SimpleNamespace(processIdentifier=lambda: 42)
    workspace = SimpleNamespace(frontmostApplication=lambda: app)
    monkeypatch.setattr(
        module,
        "UI",
        SimpleNamespace(NSWorkspace=SimpleNamespace(sharedWorkspace=lambda: workspace)),
    )
    bar = module.Toolbar.__new__(module.Toolbar)
    bar.width, bar.height = 1200, 800
    bar.paused = bar.rail_expanded = bar.voice_left_rail = False
    bar.voice_status = None
    bar.rail_size = (38, 58)
    bar.rail_origin = (1162, 371)
    bar.rail_dwell = SimpleNamespace(reset=lambda: None)
    bar.show_hint = lambda text: None
    bar.mark = lambda *args: None
    calls = []
    bar.execute_voice = lambda action, point, app: calls.append((action, point))
    bar.voice = request_voice
    request_voice.results.put(("voice", "sağ tık", None))
    for i in range(60):
        t = i / 10
        point = (1100, 200) if i < 20 else (1000, 400) if i < 40 else (1180, 400)
        bar.poll_voice(t, t, point)
    assert not calls
    for i in range(60, 74):
        if bar.voice:
            bar.poll_voice(i / 10, i / 10, (500, 300))
    assert calls == [("right", (500, 300))] and bar.voice is None
