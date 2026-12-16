"""Issue #179: the eyes move a resting head cursor. No camera, model or GUI."""

import socket
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from experiments.desktop_demo import preferences
from experiments.desktop_demo.eye_assist import MOVE_PX, RETURN_SECONDS, HeadEyePointer
from experiments.desktop_demo.protocol import Session
from experiments.desktop_demo.runtime import DesktopAPI
from experiments.unigaze import eye_stream
from experiments.unigaze.desktop_worker import HeadEngine
from experiments.unigaze.wire import receive, send

SIZE = (1500.0, 900.0)
STEP = 1 / 20


class Rig:
    """Drives the pointer with 20 Hz head samples and gaze at every third one."""

    def __init__(self):
        self.pointer = HeadEyePointer(SIZE)
        self.i = 0

    def run(self, seconds, head, gaze=None, **options):
        out = []
        for _ in range(round(seconds / STEP)):
            self.i += 1
            stamp = 10 + self.i * STEP
            new = [(stamp - 0.02, gaze)] if self.i % 3 == 0 else []
            out.append(self.pointer.update(stamp, head, new, **options))
        return out


def resting(head=(700.0, 400.0), gaze=(820.0, 340.0)):
    """A head at rest while looking at the cursor, with a constant gaze error."""
    rig = Rig()
    rig.run(1.2, head, gaze)
    assert rig.pointer.mode == "eye"
    return rig


def test_a_moving_head_drives_the_cursor_exactly_as_before() -> None:
    rig = Rig()
    for i in range(60):
        head = (200.0 + 15 * i, 300.0)
        assert rig.run(STEP, head, (900.0, 100.0)) == [head]
    assert rig.pointer.mode == "head" and rig.pointer.switches == 0


def test_the_eyes_take_over_without_a_jump_despite_a_gaze_error() -> None:
    rig = Rig()
    assert set(rig.run(1.2, (700.0, 400.0), (820.0, 340.0))) == {(700.0, 400.0)}
    assert rig.pointer.mode == "eye"
    # Looking 300 px to the right moves the cursor by 300 px, not to the raw gaze.
    moved = rig.run(0.6, (700.0, 400.0), (1120.0, 340.0))
    assert moved[-1] == pytest.approx((1000.0, 400.0))


def test_the_eye_cursor_stays_on_the_screen() -> None:
    rig = resting()
    assert rig.run(0.6, (700.0, 400.0), (3000.0, -900.0))[-1] == (SIZE[0] - 1, 0.0)


def test_small_head_noise_and_slow_drift_keep_the_eyes_in_control() -> None:
    rig = resting()
    for i in range(200):  # 100 px of posture drift over 10 s, with jitter
        rig.run(STEP, (700.0 + i * 0.5 + (6 if i % 2 else -6), 400.0), (820.0, 340.0))
    assert rig.pointer.mode == "eye"


def test_a_head_movement_glides_back_to_the_head_point() -> None:
    rig = resting()
    last = rig.run(0.6, (700.0, 400.0), (1120.0, 340.0))[-1]
    target = (700.0 + MOVE_PX + 40, 400.0)
    path = rig.run(0.7, target, (1120.0, 340.0))
    assert path[0] == pytest.approx(last)
    steps = [abs(b[0] - a[0]) for a, b in zip([last, *path], path, strict=False)]
    assert max(steps) < 0.35 * abs(last[0] - target[0])  # no jump on the way
    assert path[-1] == target and RETURN_SECONDS < 0.7


def test_a_wink_neither_moves_the_cursor_nor_returns_it_to_the_head() -> None:
    rig = resting()
    before = rig.pointer.output
    # The closure shifts both the nose and the gaze reading.
    during = rig.run(0.5, (700.0 + MOVE_PX + 30, 400.0), (300.0, 800.0), held=True)
    assert set(during) == {before}
    after = rig.run(0.6, (700.0, 400.0), (820.0, 340.0))
    assert all(point == pytest.approx(before) for point in after)
    assert rig.pointer.mode == "eye"


def test_closed_eyes_are_not_a_lost_face() -> None:
    rig = resting()
    assert set(rig.run(0.9, None, None, held=True)) == {None}
    assert rig.run(STEP, (700.0, 400.0), (820.0, 340.0)) == [(700.0, 400.0)]
    assert rig.pointer.mode == "eye"
    rig.run(0.9, None, None)  # the face left the picture
    assert rig.run(STEP, (900.0, 500.0))[0] == (900.0, 500.0)
    assert rig.pointer.mode == "head"


def test_looking_down_does_not_freeze_the_cursor_for_good() -> None:
    rig = resting()
    moved = rig.run(3.0, (700.0, 400.0), (820.0, 640.0), held=True)  # lids read as closed
    assert moved[0] == (700.0, 400.0) and moved[-1] == pytest.approx((700.0, 700.0))


def test_without_gaze_the_head_takes_over_again() -> None:
    rig = resting()
    rig.run(0.6, (700.0, 400.0), (1120.0, 340.0))
    assert rig.run(2.0, (700.0, 400.0), None)[-1] == (700.0, 400.0)
    assert rig.pointer.mode == "head"


def test_a_glance_around_is_not_used_as_the_reference() -> None:
    rig = Rig()
    for i in range(12):
        rig.run(3 * STEP, (700.0, 400.0), (100.0 + 900 * (i % 2), 300.0))
    assert rig.pointer.mode == "head"


def test_head_scrolling_sees_the_head_only() -> None:
    rig = resting()
    rig.run(0.6, (700.0, 400.0), (820.0, 700.0))
    assert set(rig.run(2.0, (700.0, 420.0), (820.0, 100.0), head_only=True)) == {(700.0, 420.0)}


def test_a_repeated_head_sample_changes_nothing() -> None:
    rig = resting()
    stamp = rig.pointer.stamp
    assert rig.pointer.update(stamp, (0.0, 0.0)) == rig.pointer.output


# --- the gaze process ---------------------------------------------------------------


class Camera:
    def __init__(self):
        self.sequence = 0

    def read_after(self, sequence, timeout=5):
        time.sleep(0.002)
        self.sequence += 1
        return self.sequence, self.sequence * 10_000_000, np.zeros((480, 640, 3), np.uint8)


class Process:
    def __init__(self):
        self.terminated = False

    def terminate(self):
        self.terminated = True

    def wait(self, timeout=None):
        return 0


def fake_start(ready, reply=None):
    process = Process()

    def start():
        ours, theirs = socket.socketpair()

        def serve():
            try:
                send(theirs, ready)
                while True:
                    request, payload = receive(theirs)
                    assert len(payload) == 640 * 480 * 3 and "stamp_ns" in request
                    send(theirs, reply)
            except (EOFError, OSError):
                theirs.close()

        threading.Thread(target=serve, daemon=True).start()
        return process, ours

    return start, process


def wait_for(condition, seconds=3.0):
    end = time.monotonic() + seconds
    while not condition() and time.monotonic() < end:
        time.sleep(0.005)
    assert condition()


def test_eye_stream_infers_only_while_needed_and_ends_its_process() -> None:
    start, process = fake_start({"status": "ready"}, {"status": "ok", "features": [0.1, 0.2]})
    camera = Camera()
    eyes = eye_stream.EyeStream(camera, None, start=start)
    wait_for(lambda: eyes.status == "ready")
    time.sleep(0.05)
    assert camera.sequence == 0  # loaded but idle
    eyes.run(True)
    wait_for(lambda: len(eyes.results) > 3)
    stamp, features = eyes.drain()[0]
    assert stamp == pytest.approx(0.01) and features == [0.1, 0.2]
    eyes.run(False)
    time.sleep(0.05)
    seen = camera.sequence
    time.sleep(0.05)
    assert camera.sequence == seen and eyes.drain() == []
    eyes.close(timeout=2)
    assert process.terminated and not eyes.thread.is_alive()


@pytest.mark.parametrize(
    ("ready", "reply"),
    [
        ({"status": "error", "error": "weights missing"}, None),
        ({"status": "ready"}, {"status": "error", "error": "weights missing"}),
    ],
)
def test_eye_stream_reports_a_failure_and_ends_its_process(ready, reply) -> None:
    start, process = fake_start(ready, reply)
    eyes = eye_stream.EyeStream(Camera(), None, start=start)
    eyes.run(True)
    wait_for(lambda: eyes.status == "error")
    eyes.thread.join(2)
    assert eyes.error == "weights missing" and process.terminated


def test_gaze_frame_takes_the_centre_four_by_three_part() -> None:
    seen = {}

    def resize(frame, size, interpolation):
        seen.update(shape=frame.shape, size=size, left=int(frame[0, 0, 0]))
        return frame

    cv2 = SimpleNamespace(resize=resize, INTER_AREA=None)
    frame = np.zeros((1080, 1920, 3), np.uint16)
    frame[:, :, 0] = np.arange(1920)
    eye_stream.gaze_frame(cv2, frame)
    assert seen == {"shape": (1080, 1440, 3), "size": (640, 480), "left": 240}
    native = np.zeros((480, 640, 3), np.uint8)
    assert eye_stream.gaze_frame(None, native) is native


def test_head_engine_creates_the_gaze_process_only_when_switched_on(monkeypatch) -> None:
    created = []

    class Eyes:
        status, error = "ready", None

        def __init__(self, camera, cv2):
            created.append(self)
            self.active, self.closed = None, False

        def run(self, active):
            self.active = active

        def drain(self):
            return [(1.0, [0.1, 0.2])]

        def close(self, timeout=0.0):
            self.closed = True

    monkeypatch.setattr(eye_stream, "EyeStream", Eyes)
    engine = HeadEngine.__new__(HeadEngine)
    engine.eyes = engine.stream = engine.cv2 = None
    for _ in range(3):
        engine.set_eye_mode("off")
    assert created == []
    assert engine.eye_report() == {"eye_status": "off", "eye_error": None, "eye_results": []}
    engine.set_eye_mode("idle")
    engine.set_eye_mode("run")
    assert len(created) == 1 and created[0].active is True
    assert engine.eye_report()["eye_results"] == [(1.0, [0.1, 0.2])]
    engine.set_eye_mode("off")
    assert created[0].closed and engine.eyes is None


# --- calibration round and runtime ------------------------------------------------------


def test_cancelling_the_eye_round_keeps_the_head_calibration() -> None:
    session = Session("head")
    with pytest.raises(ValueError):
        session.start_eye_calibration()
    session.start_calibration([1512, 900, 0, 0, 2], "quick")
    session.skip_check = True
    session.fitted()
    session.start_eye_calibration()
    assert session.calibrating_eyes and session.snapshot()["calibration_stage"] == "eye"
    session.pause(5.0)  # Esc or a lost window focus
    assert session.phase == "ready" and session.calibrated and not session.eye_calibrated


class HeadModel:
    """Nose and gaze both follow the shown calibration point."""

    status = "ready"
    fail_in_round = False

    def __init__(self, api):
        self.api = api
        self.modes = []
        self.eye_mode = "off"
        self.eye_status, self.eye_error, self.eye_results = "off", None, []
        self.desktop_blink = False
        self.raw_point = [0.5, 0.5]
        self.eyes_closed, self.blink_samples, self.eye_samples = False, [], []

    def metadata(self):
        return {}

    def reset_filter(self):
        pass

    def fit(self, x, y):
        return 0.0

    def close(self):
        pass

    def read(self, preview=False):
        time.sleep(0.002)
        self.modes.append(self.eye_mode)
        s = self.api._session
        if not self.modes[-1] == "off":
            self.eye_status = self.status
        if self.fail_in_round and s.calibrating_eyes:
            self.eye_status = "error"
        point = s.point or (0.5, 0.5)
        now = time.monotonic()
        self.eye_results = []
        if self.eye_mode == "run" and self.eye_status == "ready":
            self.eye_results = [(now, [0.4 * point[0], -0.2 * point[1]])]
        return now, list(point), list(point), None


def start(monkeypatch, tmp_path, *, eye_assist, **attributes):
    from experiments.desktop_demo import protocol, unigaze_model

    # The protocol timing is covered elsewhere; one second per point is too slow here.
    original = protocol.Session.sample

    def quick(self, now, features, point, raw_point=None):
        if self.onset is not None and self.phase == "calibration":
            self.onset = min(self.onset, now - 1.0)
            if self.calibration_sample_start is not None:
                self.calibration_sample_start = now - 1.0
        return original(self, now, features, point, raw_point=raw_point)

    monkeypatch.setattr(protocol.Session, "sample", quick)
    api = DesktopAPI(model_name="head", output=tmp_path, preferences_path=tmp_path / "p.json")
    model = HeadModel(api)
    for key, value in attributes.items():
        setattr(model, key, value)
    monkeypatch.setattr(unigaze_model, "CameraModel", lambda *a, **k: model)
    assert api.command("preferences", {"eye_assist": eye_assist})["ok"]
    assert api.command("camera")["ok"]
    wait_for(lambda: api.snapshot()["camera"] == "ready" and len(model.modes) > 2)
    return api, model


def calibrate(api, until="ready"):
    stages = []
    assert api.command("calibrate", {"geometry": [1512, 900, 0, 0, 2], "variant": "quick"})["ok"]
    end = time.monotonic() + 20
    while time.monotonic() < end:
        state = api.snapshot()
        if state["phase"] == "calibration" and state["calibration_stage"] not in stages:
            stages.append(state["calibration_stage"])
        if state["phase"] == until:
            return stages, state
        api.command("ack", {"token": state["token"]})
        time.sleep(0.002)
    raise AssertionError(f"calibration did not finish: {api.snapshot()['phase']}")


def test_off_by_default_nothing_about_head_mode_changes(monkeypatch, tmp_path) -> None:
    assert preferences.DEFAULTS["eye_assist"] is False
    api, model = start(monkeypatch, tmp_path, eye_assist=False)
    try:
        stages, state = calibrate(api)
        assert stages == ["head"] and state["can_demo"] and not state["eye_calibrated"]
        api._desktop_active = True
        seen = len(model.modes)
        wait_for(lambda: len(model.modes) > seen + 5)
        assert set(model.modes) == {"off"}  # the worker is never asked for a gaze model
        assert api.drain_eye_points() is None
    finally:
        api.close()


def test_the_eye_round_follows_and_desktop_control_gets_gaze_points(monkeypatch, tmp_path) -> None:
    api, model = start(monkeypatch, tmp_path, eye_assist=True)
    try:
        stages, state = calibrate(api)
        assert stages == ["head", "eye"] and state["eye_calibrated"]
        seen = len(model.modes)
        wait_for(lambda: len(model.modes) > seen + 5)
        assert model.modes[-1] == "idle"  # loaded, but not inferring outside desktop control
        api._desktop_active = True
        points = []
        wait_for(lambda: points.extend(api.drain_eye_points()) or len(points) > 2)
        assert points[-1][1] == pytest.approx((0.5, 0.5), abs=0.02)
        assert api.command("preferences", {"eye_assist": False})["ok"]
        wait_for(lambda: model.modes[-1] == "off")
        assert api.drain_eye_points() is None
    finally:
        api.close()


def test_calibration_waits_for_a_loading_gaze_model(monkeypatch, tmp_path) -> None:
    api, _ = start(monkeypatch, tmp_path, eye_assist=True, status="loading")
    try:
        result = api.command("calibrate", {"geometry": [1512, 900, 0, 0, 2], "variant": "quick"})
        assert not result["ok"] and "hazırlanıyor" in result["message"]
    finally:
        api.close()


@pytest.mark.parametrize("attributes", [{"status": "error"}, {"fail_in_round": True}])
def test_a_failed_gaze_model_leaves_the_head_pointer_usable(
    monkeypatch, tmp_path, attributes
) -> None:
    api, _ = start(monkeypatch, tmp_path, eye_assist=True, **attributes)
    try:
        _, state = calibrate(api)
        assert state["can_demo"] and not state["eye_calibrated"]
        assert api.drain_eye_points() is None
    finally:
        api.close()


def test_the_desktop_returns_the_head_point_untouched_without_eye_control() -> None:
    module = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    desktop = module.MacOSDesktop.__new__(module.MacOSDesktop)
    points = {"value": None}
    desktop.api = SimpleNamespace(drain_eye_points=lambda: points["value"])
    desktop.size, desktop.viewport = SIZE, (0.0, 0.0, *SIZE)
    desktop.gestures = SimpleNamespace(pending=False)
    desktop.toolbar = SimpleNamespace(
        face_holding=False, head_scroll=None, head_scroll_pending=False
    )
    head = (700.0, 400.0)
    assert desktop.with_eyes(1.0, head) is head and desktop.eye_assist is None
    for i in range(30):
        points["value"] = [(1.0 + i * STEP, (0.5, 0.5))]
        assert desktop.with_eyes(1.0 + i * STEP, head) == head
    assert desktop.eye_assist.mode == "eye"
    desktop.toolbar.head_scroll = 300.0
    assert desktop.with_eyes(3.0, (700.0, 450.0)) == (700.0, 450.0)
    points["value"] = None  # switched off in Settings
    assert desktop.with_eyes(3.1, head) is head and desktop.eye_assist is None
