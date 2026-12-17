import os
import time
from types import SimpleNamespace

import pytest

context = pytest.importorskip("experiments.desktop_demo.macos_context")


def app(bundle, pid=234, terminated=False):
    return SimpleNamespace(
        bundleIdentifier=lambda: bundle,
        processIdentifier=lambda: pid,
        localizedName=lambda: "Uygulama",
        isTerminated=lambda: terminated,
    )


@pytest.fixture
def workspace():
    callbacks = []
    center = SimpleNamespace(
        addObserverForName_object_queue_usingBlock_=lambda *args: (
            callbacks.append(args[-1]) or args[-1]
        ),
        removeObserver_=callbacks.remove,
    )
    ws = SimpleNamespace(
        notificationCenter=lambda: center, current=app("com.apple.Safari"), callbacks=callbacks
    )
    ws.frontmostApplication = lambda: ws.current
    return ws


@pytest.mark.parametrize(
    "bundle,actions",
    [
        ("com.apple.Safari", "new-tab close-tab back forward reload address"),
        ("com.google.Chrome", "new-tab close-tab back forward reload address"),
        ("org.mozilla.firefox", "new-tab close-tab back forward reload address"),
        ("com.apple.finder", "new-folder rename copy paste parent find"),
        ("com.apple.TextEdit", "copy cut paste undo redo save"),
        ("com.coteditor.CotEditor", "copy cut paste undo redo save"),
        ("com.apple.Preview", "copy find"),
    ],
)
def test_supported_commands(workspace, bundle, actions):
    workspace.current = app(bundle)
    ctx = context.AppContext(lambda: True, workspace)
    ctx.refresh()
    assert [key.split("-", 2)[2] for key, _, _ in ctx.buttons] == actions.split()


@pytest.mark.parametrize(
    "front",
    [
        None,
        app("unknown"),
        app("com.apple.Safari", os.getpid()),
        app("com.apple.finder", terminated=True),
        app(None),
    ],
)
def test_no_target_for_self_unknown_or_closed_apps(workspace, front):
    workspace.current = front
    ctx = context.AppContext(lambda: True, workspace)
    ctx.refresh()
    assert ctx.target is None
    assert not ctx.execute("ctx-1-copy")


def test_switch_and_return_invalidates_old_controls(workspace, monkeypatch):
    sent = []
    monkeypatch.setattr(context, "post_shortcut", lambda *args: sent.append(args) or True)
    ctx = context.AppContext(lambda: True, workspace)
    ctx.refresh()
    key = ctx.buttons[1][0]
    assert not ctx.execute("ctx-1-rename")
    workspace.current = app("com.apple.Safari", 235)
    assert not ctx.execute(key)
    workspace.current = app("com.apple.Safari")
    workspace.callbacks[0](None)
    assert not ctx.execute(key)
    ctx.refresh()
    assert not ctx.execute(key)
    assert ctx.execute(ctx.buttons[1][0])
    assert sent == [(234, "close-tab")]
    ctx.close()
    assert not workspace.callbacks


@pytest.mark.parametrize(
    "action,code,flags",
    [
        ("rename", 36, 0),
        ("new-folder", 45, context.SHIFT_CMD),
        ("parent", 126, context.CMD),
        ("redo", 6, context.SHIFT_CMD),
        ("reload", 15, context.CMD),
    ],
)
def test_keys_sent_as_a_pair_to_verified_process(monkeypatch, action, code, flags):
    events = []
    monkeypatch.setattr(context.Quartz, "CGEventCreateKeyboardEvent", lambda _, k, down: [k, down])
    monkeypatch.setattr(context.Quartz, "CGEventSetFlags", lambda event, f: event.append(f))
    monkeypatch.setattr(
        context.Quartz, "CGEventPostToPid", lambda pid, event: events.append((pid, event))
    )
    assert context.post_shortcut(123, action)
    assert events == [(123, [code, True, flags]), (123, [code, False, flags])]


def test_live_desktop_check_rejects_stale_lost_or_calibrating_frames(monkeypatch):
    desktop = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    monkeypatch.setattr(desktop.Quartz, "CGEventSourceButtonState", lambda *args: False)
    controller = desktop.MacOSDesktop.__new__(desktop.MacOSDesktop)
    controller.closed = False
    controller.control_epoch = 1
    controller.viewport = (0, 0, 1000, 800)
    controller.size = (1000, 800)
    frame = [time.monotonic(), (0.5, 0.5), False]
    controller.api = SimpleNamespace(
        control_epoch=1,
        _tracking=True,
        _calibration_kind=None,
        desktop_sample=lambda: (True, frame, False),
    )
    assert controller.context_available()
    controller.api._calibration_kind = "eye"
    assert not controller.context_available()
    controller.api._calibration_kind = None
    controller.api._tracking = False
    assert not controller.context_available()
    controller.api._tracking = True
    frame[0] -= 1
    assert not controller.context_available()
