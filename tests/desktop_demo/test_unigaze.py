import numpy as np
import pytest

from experiments.desktop_demo.protocol import Session


def test_unigaze_calibration_selects_twenty_per_target_after_full_window():
    s = Session(model_name="unigaze")
    s.start_calibration([1000, 800, 0, 0, 1])
    now = 0
    for _ in range(13):
        s.ack(s.token, now)
        s.sample(now + 1, [9, 9], None)
        s.sample(now + 1.55, np.ones(258), None)
        for j in range(24):
            s.sample(now + 1.6 + j * 0.24, [j, j + 1], None)
        assert s.phase == "calibration"
        s.sample(now + 7.6, None, None)
        now += 8
    assert s.phase == "fitting"
    x, y = s.calibration_arrays()
    assert x.shape == (260, 2) and y.shape == (260, 2)
    assert x[0].tolist() == [0, 1] and x[19].tolist() == [23, 24]
    assert y[0].tolist() == [0.5, 0.5]


def test_unigaze_insufficient_samples_offer_retry_without_fitting():
    s = Session(model_name="unigaze")
    s.start_calibration([1000, 800, 0, 0, 1])
    s.ack(s.token, 0)
    s.sample(2, [1, 2], None)
    s.sample(7.6, None, None)
    assert s.phase == "calibration_retry" and not s.calibrated


def test_check_keeps_raw_and_filtered_errors_separate():
    s = Session(model_name="unigaze")
    s.geometry = [1000, 800, 0, 0, 1]
    s.fitted()
    s.ack(s.token, 0)
    for t in np.linspace(1.1, 2.9, 10):
        s.sample(t, None, s.point, raw_point=[s.point[0] + 0.1, s.point[1]])
    s.sample(3.1, None, None)
    assert s.check_results[0]["mean_px"] == 0
    assert s.check_results[0]["raw_mean_px"] == pytest.approx(100)


def test_unknown_backend_rejected_without_camera():
    from experiments.desktop_demo.runtime import DesktopAPI

    with pytest.raises(ValueError):
        DesktopAPI(model_name="unknown")


def test_explicit_unigaze_starts_camera_off(tmp_path):
    from experiments.desktop_demo.runtime import DesktopAPI

    api = DesktopAPI(model_name="unigaze", output=tmp_path)
    assert api.snapshot()["model_name"] == "unigaze"
    assert api.snapshot()["camera"] == "off"
    assert api._worker is None
    assert api._session.feature_count == 2
    api.close()


def test_gate_rejects_closed_eyes_and_invalid_angles():
    from experiments.unigaze.desktop_worker import eligible_features

    row = dict(
        mgaze_valid=True, unigaze_valid=True, unigaze_angles=[0.1, 0.2], eye_gap_ratios=[0.2, 0.2]
    )
    assert eligible_features(row) == [0.1, 0.2]
    for change in [
        dict(mgaze_valid=False),
        dict(unigaze_valid=False),
        dict(unigaze_angles=[np.nan, 0.2]),
        dict(eye_gap_ratios=[0.09, 0.2]),
        dict(eye_gap_ratios=[]),
    ]:
        assert eligible_features(dict(row, **change)) is None


def test_missing_assets_fail_without_starting_worker(monkeypatch, tmp_path):
    from experiments.desktop_demo import unigaze_model
    from experiments.unigaze import settings

    monkeypatch.setattr(unigaze_model.sys, "platform", "darwin")
    monkeypatch.setattr(settings, "PYTHON", tmp_path / "missing-python")
    called = []
    monkeypatch.setattr(unigaze_model.subprocess, "Popen", lambda *a, **k: called.append(True))
    with pytest.raises(RuntimeError, match="eksik"):
        unigaze_model.CameraModel(0)
    assert not called


def test_worker_error_propagates_without_silent_fallback(monkeypatch):
    from experiments.desktop_demo import unigaze_model

    model = unigaze_model.CameraModel.__new__(unigaze_model.CameraModel)
    model.sock = object()
    model.desktop_blink = False
    import threading

    model.stop_event = threading.Event()
    monkeypatch.setattr(unigaze_model, "send", lambda *a: None)
    monkeypatch.setattr(
        unigaze_model, "receive", lambda *a, **k: ({"status": "error", "error": "lost camera"}, b"")
    )
    with pytest.raises(RuntimeError, match="lost camera"):
        model.read()


def test_default_worker_uses_unigaze_and_releases_on_stop(monkeypatch, tmp_path):
    import sys
    import threading
    import time
    from types import SimpleNamespace

    from experiments.desktop_demo.runtime import DesktopAPI

    opened, released = threading.Event(), threading.Event()

    class Model:
        def __init__(self, index, stop_event=None):
            opened.set()

        def metadata(self):
            return {"model_id": "unigaze"}

        def read(self, preview=False):
            time.sleep(0.005)
            return time.monotonic(), [0, 0], None, None

        def close(self):
            released.set()

    monkeypatch.setitem(
        sys.modules, "experiments.desktop_demo.unigaze_model", SimpleNamespace(CameraModel=Model)
    )
    api = DesktopAPI(model_name="unigaze", output=tmp_path)
    try:
        assert api.command("camera")["ok"]
        assert opened.wait(2)
        assert api.command("stop_camera")["ok"]
        api._worker.join(2)
        assert released.is_set() and not api._worker.is_alive()
        assert not api.snapshot()["can_demo"]
    finally:
        api.close()


def test_wire_rejects_oversize_and_disconnect():
    import socket
    import struct

    from experiments.unigaze.wire import receive

    a, b = socket.socketpair()
    try:
        b.sendall(struct.pack("!II", 1_000_001, 0))
        with pytest.raises(ValueError):
            receive(a)
        b.close()
        with pytest.raises(EOFError):
            receive(a)
    finally:
        a.close()
        b.close()


def test_socket_wait_is_cancellable_without_camera():
    import socket
    import threading

    from experiments.unigaze.wire import receive

    a, b = socket.socketpair()
    stop = threading.Event()
    stop.set()
    try:
        with pytest.raises(InterruptedError):
            receive(a, cancelled=stop.is_set, timeout=1)
    finally:
        a.close()
        b.close()


def test_resume_requests_fresh_filter_history(tmp_path):
    from experiments.desktop_demo.runtime import DesktopAPI

    api = DesktopAPI(model_name="unigaze", output=tmp_path)
    api._session.phase = "ready"
    api._session.start_demo()
    api._session.ack(api._session.token, 0)
    api.command("pause")
    api._reset_filter = False  # Worker consumed initial reset and processed paused frames.
    api.command("resume")
    assert api._reset_filter
    api.close()


def test_cancelled_startup_reaps_worker_and_nested_child(monkeypatch, tmp_path):
    import os
    import subprocess
    import sys
    import threading

    from experiments.desktop_demo import unigaze_model

    monkeypatch.setattr(unigaze_model.sys, "platform", "darwin")
    monkeypatch.setattr(unigaze_model, "validate_assets", lambda: None)
    original = subprocess.Popen
    processes = []
    child_pid = tmp_path / "child-pid"
    code = (
        "import subprocess,sys,time; from pathlib import Path; "
        "p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']); "
        "Path(sys.argv[1]).write_text(str(p.pid)); time.sleep(60)"
    )

    def stalled(args, **kwargs):
        p = original([sys.executable, "-c", code, str(child_pid)], **kwargs)
        processes.append(p)
        return p

    monkeypatch.setattr(unigaze_model.subprocess, "Popen", stalled)
    stop = threading.Event()
    timer = threading.Timer(0.5, stop.set)
    timer.start()
    try:
        with pytest.raises(InterruptedError):
            unigaze_model.CameraModel(1, stop_event=stop)
        assert processes[0].poll() is not None
        if child_pid.exists():
            check = original(
                ["ps", "-o", "stat=", "-p", child_pid.read_text()],
                stdout=subprocess.PIPE,
                text=True,
            )
            stat = check.communicate(timeout=2)[0].strip()
            assert not stat or stat.startswith("Z")
    finally:
        timer.cancel()
        if processes:
            try:
                os.killpg(processes[0].pid, 9)
            except ProcessLookupError:
                pass


def test_inflight_paused_frame_is_discarded_on_resume(monkeypatch, tmp_path):
    import sys
    import threading
    import time
    from types import SimpleNamespace

    from experiments.desktop_demo.runtime import DesktopAPI

    entered, release = threading.Event(), threading.Event()
    resets, samples = [], []

    class Model:
        def __init__(self, index, stop_event=None):
            self.stop = stop_event
            self.n = 0

        def metadata(self):
            return {}

        def reset_filter(self):
            resets.append(True)

        def read(self, preview=False):
            self.n += 1
            if self.n == 1:
                entered.set()
                assert release.wait(2)
            else:
                self.stop.set()
            return time.monotonic(), [0, 0], [0.2, 0.2], None

        def close(self):
            pass

    monkeypatch.setitem(
        sys.modules, "experiments.desktop_demo.unigaze_model", SimpleNamespace(CameraModel=Model)
    )
    api = DesktopAPI(model_name="unigaze", output=tmp_path)
    monkeypatch.setattr(api._session, "sample", lambda *a, **k: samples.append(a))
    try:
        assert api.command("camera")["ok"]
        assert entered.wait(2)
        api._session.phase = "ready"
        api._session.start_demo()
        api.command("pause")
        api.command("resume")
        release.set()
        api._worker.join(2)
        assert not samples and resets
    finally:
        release.set()
        api.close()


def test_measurement_progress_uses_acknowledged_time_and_phase_duration():
    s = Session(model_name="unigaze")
    s.start_calibration([1000, 800, 0, 0, 1])
    assert s.measurement_progress(99)["remaining_s"] == 7.5
    s.ack(s.token, 100)
    assert s.measurement_progress(101)["remaining_s"] == 6.5
    assert s.measurement_progress(101)["settling"]
    assert s.measurement_progress(103)["remaining_fraction"] == pytest.approx(0.6)
    assert s.measurement_progress(103)["index"] == 1
    assert s.measurement_progress(103)["total"] == 13
    s.fitted()
    s.ack(s.token, 110)
    assert s.measurement_progress(111)["remaining_s"] == 2
    assert s.measurement_progress(111)["total"] == 5
    assert s.measurement_progress(120)["remaining_fraction"] == 0


def test_calibration_retry_keeps_completed_targets_and_restarts_only_current():
    s = Session(model_name="unigaze")
    s.start_calibration([1000, 800, 0, 0, 1])
    s.training = [np.ones((20, 2))]
    s.index = 1
    s.ack(s.token, 10)
    s.sample(12, [1, 2], None)
    s.sample(17.6, None, None)
    assert s.phase == "calibration_retry"
    assert len(s.training) == 1
    assert s.index == 1
    s.retry_calibration()
    assert s.phase == "calibration" and s.onset is None
    assert not s.samples and len(s.training) == 1
    s.ack(s.token, 20)
    for t in np.linspace(21.6, 27.4, 22):
        s.sample(t, [1, 2], None)
    s.sample(27.6, None, None)
    assert s.index == 2 and len(s.training) == 2


def test_eye_preview_expires_from_completed_inference_not_capture_age():
    import time
    from types import SimpleNamespace

    from experiments.unigaze.desktop_worker import Engine

    e = Engine.__new__(Engine)
    e.stream = SimpleNamespace(preview=lambda: {"preview": "camera"})
    e.eye_preview = "eyes"
    e.eye_captured = time.monotonic() - 0.7
    e.eye_updated = time.monotonic() - 0.01
    e.eye_detected = True
    snap = e.preview_snapshot()
    assert snap["eye_preview"] == "eyes"
    assert snap["eye_age_ms"] >= 690
    e.eye_updated = time.monotonic() - 2
    assert e.preview_snapshot()["eye_preview"] is None


@pytest.mark.parametrize("phase", ["calibration", "check", "demo"])
def test_delayed_valid_features_train_but_never_drive_live_pointer(monkeypatch, tmp_path, phase):
    import sys
    import time
    from types import SimpleNamespace

    from experiments.desktop_demo.runtime import DesktopAPI

    class Model:
        def __init__(self, index, stop_event=None):
            self.stop, self.n = stop_event, 0

        def metadata(self):
            return {}

        def read(self, preview=False):
            self.n += 1
            if self.n > 1:
                self.stop.set()
            return time.monotonic() - 0.6, [0.1, 0.2], [0.5, 0.5], None

        def close(self):
            pass

    monkeypatch.setitem(
        sys.modules, "experiments.desktop_demo.unigaze_model", SimpleNamespace(CameraModel=Model)
    )
    api = DesktopAPI(model_name="unigaze", output=tmp_path)
    api._session.start_calibration([1000, 800, 0, 0, 1])
    api._session.phase = phase
    rows = []
    monkeypatch.setattr(api._session, "sample", lambda t, f, p, **kw: rows.append((f, p)))
    api._run()
    expected = {
        "calibration": ([0.1, 0.2], None),
        "check": ([0.1, 0.2], [0.5, 0.5]),
        "demo": (None, None),
    }
    assert rows == [expected[phase]]
    assert not api.snapshot()["tracking"]
    assert api.pointer_sample() is None


def test_quick_mode_keeps_all_targets_and_uses_ten_samples_after_settling():
    s = Session(model_name="mpiifacegaze")
    geometry = [1000, 800, 0, 0, 1]
    s.start_calibration(geometry, "quick")
    for index in range(13):
        now = index * 2.2
        s.ack(s.token, now)
        s.sample(now + 0.9, [99, 99], None)
        for j in range(10):
            s.sample(now + 1.01 + j * 0.08, [index, j], None)
        assert s.phase == "calibration" and s.index == index
        s.sample(now + 2.02, [index, 10], None)
    assert s.phase == "fitting"
    x, y = s.calibration_arrays()
    assert x.shape == (130, 2) and y.shape == (130, 2)
    assert x[0, 1] == 0 and x[9, 1] == 10 and np.max(x) < 99
    assert len(np.unique(y, axis=0)) == 13
    assert s.calibration_seconds == pytest.approx(12 * 2.2 + 2.02)
    s.start_calibration(geometry)
    assert s.sample_count == 20 and s.calibration_seconds is None


def test_quick_mode_retries_insufficient_target_without_losing_previous_samples():
    s = Session(model_name="mpiifacegaze")
    s.start_calibration([1000, 800, 0, 0, 1], "quick")
    s.ack(s.token, 0)
    for j in range(10):
        s.sample(1 + 0.1 * j, [j, j], None)
    s.sample(2.02, [10, 10], None)
    s.ack(s.token, 3)
    s.sample(4.2, [1, 2], None)
    s.sample(8.1, None, None)
    assert s.phase == "calibration_retry"
    s.retry_calibration()
    assert s.phase == "calibration" and s.index == 1
    assert len(s.training) == 1 and not s.samples


def test_preview_requests_pause_and_resume_with_visibility(monkeypatch):
    import queue
    import threading

    from experiments.desktop_demo import unigaze_model

    model = unigaze_model.CameraModel.__new__(unigaze_model.CameraModel)
    model.preview_sock = object()
    model.preview_lock = threading.Lock()
    model.preview_requested = threading.Event()
    model.preview_stop = threading.Event()
    model.latest_preview = {}
    model.desktop_blink = False
    requests = queue.Queue()
    reply = {
        "captured": 1,
        "features": None,
        "point": None,
        "preview": None,
        "raw_point": None,
        "filter_history_ms": None,
    }
    monkeypatch.setattr(model, "_request", lambda *args, **kw: reply)
    monkeypatch.setattr(unigaze_model, "send", lambda sock, message: requests.put(message))
    monkeypatch.setattr(unigaze_model, "receive", lambda *args, **kw: ({}, b""))
    thread = threading.Thread(target=model._preview_loop, daemon=True)
    thread.start()
    try:
        with pytest.raises(queue.Empty):
            requests.get(timeout=0.05)
        for _ in range(2):
            model.read(preview=True)
            assert requests.get(timeout=1) == {"command": "preview"}
            model.read(preview=False)
            assert model.latest_preview == {}
            # Allow one in-flight request to finish as the pause takes effect.
            while not requests.empty():
                requests.get_nowait()
            with pytest.raises(queue.Empty):
                requests.get(timeout=0.05)
    finally:
        model.preview_stop.set()
        model.preview_requested.set()
        thread.join(timeout=1)
    assert not thread.is_alive()


def test_full_hd_preview_fits_the_local_packet_budget():
    from experiments.unigaze.preview import camera_jpeg_url

    cv2 = pytest.importorskip("cv2")
    frame = np.random.default_rng(7).integers(0, 256, (1080, 1920, 3), dtype=np.uint8)
    preview = camera_jpeg_url(cv2, frame)
    assert preview.startswith("data:image/jpeg;base64,")
    assert len(preview) < 990_000
