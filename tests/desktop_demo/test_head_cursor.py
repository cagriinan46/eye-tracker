"""Issue #160: head-cursor mode pieces without camera, MediaPipe or GUI."""

from types import SimpleNamespace

import numpy as np
import pytest

from experiments.desktop_demo.hold_key import R_KEY_CODE, RECENTRE_HOLD_SECONDS, HoldKey
from experiments.desktop_demo.protocol import UNIGAZE_POINTS, Session
from experiments.desktop_demo.runtime import DesktopAPI
from experiments.head_pointer import desktop
from experiments.unigaze.desktop_worker import ENGINES, EyeClosure, HeadEngine
from experiments.unigaze.mapping import Ridge


def _eye(cx, opening):
    # corner, upper outer, upper inner, corner, lower inner, lower outer (width 20)
    return [
        [cx - 10, 0],
        [cx - 4, -opening],
        [cx + 4, -opening],
        [cx + 10, 0],
        [cx + 4, opening],
        [cx - 4, opening],
    ]


def test_eye_opening_ratio_and_invalid_input() -> None:
    ratios = desktop.eye_opening([_eye(0, 3), _eye(50, 1)])
    assert ratios == pytest.approx([0.3, 0.1])
    assert desktop.eye_opening([_eye(0, 3)]) is None
    assert desktop.eye_opening([[[np.nan, 0]] * 6] * 2) is None


def test_filter_constant_is_the_158_outcome() -> None:
    assert (desktop.FILTER.name, desktop.FILTER.min_cutoff, desktop.FILTER.beta) == (
        "STEADY",
        0.3,
        0.03,
    )
    assert desktop.EYE_INDICES == ((33, 160, 158, 133, 153, 144), (362, 385, 387, 263, 373, 380))


def _fitted():
    x = np.array([[a, b] for a in np.linspace(-10, 10, 5) for b in np.linspace(-6, 6, 5)])
    y = np.c_[0.5 + x[:, 0] / 25, 0.5 - x[:, 1] / 15]
    return desktop.RecentredMapping(Ridge(standardize=True)).fit(x, y)


def test_recentred_mapping_moves_current_pose_to_centre() -> None:
    mapping = _fitted()
    assert not desktop.RecentredMapping(Ridge()).recentre()
    assert not mapping.recentre()  # nothing predicted yet
    before = mapping.predict([5.0, 3.0])
    assert before == pytest.approx([0.7, 0.3], abs=0.01)
    assert mapping.recentre()
    assert mapping.predict([5.0, 3.0]) == pytest.approx([0.5, 0.5])
    # Relative movement is unchanged by recentring.
    moved = mapping.predict([7.5, 3.0]) - mapping.predict([5.0, 3.0])
    assert moved == pytest.approx([0.1, 0.0], abs=0.01)
    mapping.fit(np.array([[0.0, 0.0], [1.0, 1.0], [2.0, 0.0]]), np.array([[0, 0], [1, 1], [2, 0]]))
    assert np.all(mapping.offset == 0) and mapping.last is None


def test_head_filter_resets_on_missing_and_smooths() -> None:
    f = desktop.HeadFilter()
    assert f.update(None, 0) == (None, None)
    assert f.update([0.5, 0.5], 0)[0] == pytest.approx([0.5, 0.5])
    out = None
    for i in range(1, 30):
        out, lag = f.update([0.5 + (0.004 if i % 2 else -0.004), 0.5], int(i * 1e9 / 30))
    assert abs(out[0] - 0.5) < 0.002 and lag is None


def test_head_engine_registered_and_observe_sets_eye_closure() -> None:
    assert ENGINES["head"] is HeadEngine
    engine = HeadEngine.__new__(HeadEngine)
    engine.eye_closure = EyeClosure(HeadEngine.minimum_eye_open)
    eyes = [_eye(0, 3), _eye(50, 3)]
    engine.pair = SimpleNamespace(observe=lambda frame, ns: ([1.0, 2.0], eyes, "valid"))
    assert engine.observe(None, 0) == ([1.0, 2.0], eyes, "valid")
    assert engine.eyes_closed is False
    closed = [_eye(0, 0.5), _eye(50, 0.5)]
    engine.pair = SimpleNamespace(observe=lambda frame, ns: ([1.0, 2.0], closed, "valid"))
    engine.observe(None, 0)
    assert engine.eyes_closed is True
    engine.pair = SimpleNamespace(observe=lambda frame, ns: (None, None, "no_face"))
    assert engine.observe(None, 0) == (None, None, "no_face") and engine.eyes_closed is None


def test_head_engine_fits_app_calibration_and_recentres() -> None:
    session = Session("head")
    assert (session.feature_count, session.sample_count) == (2, 20)
    assert session.calibration_points == UNIGAZE_POINTS
    session.start_calibration([1512, 982, 0, 0, 2], "standard")
    for index in range(13):
        onset = index * 8
        session.ack(session.token, onset)
        x, y = session.point
        for stamp in np.linspace(1.5, 4.0, 20):
            session.sample(onset + stamp, [30 * x - 15, 10 - 20 * y], None)
        session.sample(onset + 7.5, None, None)
    assert session.phase == "fitting"
    engine = HeadEngine.__new__(HeadEngine)
    engine.mapping = desktop.RecentredMapping(Ridge(standardize=True))
    resets = []
    engine.smoothing = SimpleNamespace(reset=lambda: resets.append(1))
    features, labels = session.calibration_arrays()
    assert engine.fit(features.tolist(), labels.tolist()) < 0.01
    engine.mapping.predict([6.0, 0.0])
    assert engine.recentre() is True
    assert engine.mapping.predict([6.0, 0.0]) == pytest.approx([0.5, 0.5])
    assert len(resets) == 2  # once by fit, once by recentre


def test_hold_key_fires_once_per_long_press_only() -> None:
    assert R_KEY_CODE == 15 and RECENTRE_HOLD_SECONDS == 0.35
    key = HoldKey()
    # A typing tap never fires.
    assert not key.update(0.0, True) and not key.update(0.1, True) and not key.update(0.2, False)
    assert not key.update(1.0, True)
    assert not key.update(1.3, True)
    assert key.update(1.36, True)
    assert not key.update(2.0, True)  # still held: no repeat
    assert not key.update(2.1, False)
    assert not key.update(3.0, True) and key.update(3.4, True)


def test_runtime_recentre_needs_head_model_and_calibration(tmp_path) -> None:
    head = DesktopAPI(model_name="head", output=tmp_path)
    assert head.supports_recentre() and head.snapshot()["model_name"] == "head"
    assert head.command("recentre")["ok"] is False
    gaze = DesktopAPI(model_name="mgaze", output=tmp_path)
    assert not gaze.supports_recentre()
    assert gaze.command("recentre")["ok"] is False
    head.close()
    gaze.close()


def test_validate_head_assets_reports_missing_face_model(tmp_path, monkeypatch) -> None:
    from experiments.unigaze import settings

    monkeypatch.setenv("EYE_TRACKER_BLINK_MODEL", str(tmp_path / "missing.task"))
    with pytest.raises(RuntimeError, match="Kafa imleci"):
        settings.validate_head_assets()


def test_head_engine_eye_state_only_pauses_on_bilateral_closure() -> None:
    engine = HeadEngine.__new__(HeadEngine)
    engine.eye_closure = EyeClosure(HeadEngine.minimum_eye_open)
    open_eyes = [_eye(0, 3), _eye(50, 3)]
    engine.pair = SimpleNamespace(observe=lambda frame, ns: ([1.0, 2.0], open_eyes, "valid"))
    engine.observe(None, 0)
    one_small = [_eye(0, 0.5), _eye(50, 3)]  # head turned: one eye looks closed
    engine.pair = SimpleNamespace(observe=lambda frame, ns: ([1.0, 2.0], one_small, "valid"))
    engine.observe(None, 0)
    assert engine.eyes_closed is False  # was None, which froze the cursor
    both = [_eye(0, 0.5), _eye(50, 0.5)]
    engine.pair = SimpleNamespace(observe=lambda frame, ns: ([1.0, 2.0], both, "valid"))
    engine.observe(None, 0)
    assert engine.eyes_closed is True


def _shapes(**scores):
    return [SimpleNamespace(category_name=k, score=v) for k, v in scores.items()]


FACE = dict(
    eyeBlinkLeft=0.1,
    eyeBlinkRight=0.2,
    mouthSmileLeft=0.6,
    mouthSmileRight=0.8,
    jawOpen=0.05,
    mouthPucker=0.1,
    browInnerUp=0.3,
)


def test_face_scores_need_exactly_one_face() -> None:
    from experiments.unigaze.blink_stream import face_scores

    closed, eyes = face_scores(2_000_000_000, [_shapes(**FACE)])
    assert closed is False
    assert eyes == pytest.approx((2.0, 0.1, 0.2, 0.7, 0.05, 0.1, 0.3))
    assert face_scores(0, [_shapes(**FACE | {"eyeBlinkLeft": 0.6, "eyeBlinkRight": 0.7})])[0]
    assert face_scores(0, []) == (None, None)
    assert face_scores(0, [_shapes(**FACE), _shapes(**FACE)]) == (None, None)  # a second face


def test_shared_landmarker_feeds_the_gesture_stream_without_a_thread() -> None:
    from experiments.unigaze.blink_stream import BlinkStream

    blinks = BlinkStream(None, None, external=True)
    assert blinks.available
    blinks.enable(True)
    assert blinks.thread is None  # no second Face Landmarker
    blinks.push(1_000_000_000, [_shapes(**FACE)])
    blinks.push(1_033_000_000, [])
    assert blinks.drain() == [(1.0, False), (1.033, None)]
    assert len(blinks.drain_eyes()) == 1 and blinks.drain_eyes() == []
    blinks.enable(False)
    blinks.push(1_066_000_000, [_shapes(**FACE)])  # outside desktop control: dropped
    assert blinks.drain() == [] and blinks.drain_eyes() == []


def test_head_engine_pushes_the_landmarker_blendshapes(monkeypatch) -> None:
    from experiments.unigaze.blink_stream import BlinkStream

    engine = HeadEngine.__new__(HeadEngine)
    engine.shares_face_landmarker = True
    engine.eye_closure = EyeClosure(HeadEngine.minimum_eye_open)
    engine.blinks = BlinkStream(None, None, external=True)
    engine.blinks.enable(True)
    eyes = [_eye(0, 3), _eye(50, 3)]
    engine.pair = SimpleNamespace(
        observe=lambda frame, ns: ([1.0, 2.0], eyes, "valid"),
        last_blendshapes=(5_000_000_000, [_shapes(**FACE)]),
    )
    engine.observe(None, 5_000_000_000)
    assert engine.blinks.drain_eyes()[0][:3] == pytest.approx((5.0, 0.1, 0.2))


def test_dual_mediapipe_switch_restores_the_separate_landmarker(monkeypatch) -> None:
    import experiments.unigaze.desktop_worker as worker

    seen = {}

    def fake_engine_init(self, camera_index):
        seen["shares"] = self.shares_face_landmarker
        self.metadata = {"limitations": []}
        self.mapping = None

    monkeypatch.setattr(worker.Engine, "__init__", fake_engine_init)
    monkeypatch.delenv("EYE_TRACKER_DUAL_MEDIAPIPE", raising=False)
    assert HeadEngine(0).metadata["face_landmarker"] == "shared" and seen["shares"]
    monkeypatch.setenv("EYE_TRACKER_DUAL_MEDIAPIPE", "1")
    assert HeadEngine(0).metadata["face_landmarker"] == "dual" and not seen["shares"]
    assert worker.Engine.shares_face_landmarker is False  # gaze engines are unchanged


def test_head_signal_follows_the_largest_face() -> None:
    def face(x0, x1):
        return [SimpleNamespace(x=x, y=y) for x in (x0, x1) for y in (0.2, 0.6)]

    assert desktop.largest_face([face(0.1, 0.2), face(0.4, 0.8)], 640, 480) == 1
    assert desktop.largest_face([face(0.1, 0.6)], 640, 480) == 0


def test_shared_landmarker_uses_only_the_controlling_face() -> None:
    def face(x0, x1):
        return [
            SimpleNamespace(x=x0 + (x1 - x0) * (i % 2), y=0.2 + 0.4 * (i % 3 == 0))
            for i in range(478)
        ]

    def pose(x):
        return np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, -50], [0, 0, 0, 1]], float)

    far, near = _shapes(**FACE | {"eyeBlinkRight": 0.9}), _shapes(**FACE)
    result = SimpleNamespace(
        face_landmarks=[face(0.05, 0.2), face(0.4, 0.9)],  # a bystander, then the user
        facial_transformation_matrixes=[pose(-9.0), pose(3.0)],
        face_blendshapes=[far, near],
    )
    landmarks = desktop.HeadLandmarks.__new__(desktop.HeadLandmarks)
    landmarks.cv2 = SimpleNamespace(cvtColor=lambda frame, code: frame, COLOR_BGR2RGB=None)
    landmarks.mp = SimpleNamespace(Image=lambda **kw: None, ImageFormat=SimpleNamespace(SRGB=None))
    landmarks.detector = SimpleNamespace(detect_for_video=lambda image, ms: result)
    landmarks.last_ms, landmarks.blendshapes, landmarks.signal = -1, True, "ray"
    features, eyes, reason = landmarks.observe(np.zeros((480, 640, 3)), 1_000_000)
    assert reason == "valid" and features[0] == pytest.approx(3.0)  # the user's pose
    assert landmarks.last_blendshapes == (1_000_000, [near])
    assert landmarks.last_landmarks is result.face_landmarks[1]
    result.face_landmarks, result.face_blendshapes = [], []
    assert landmarks.observe(np.zeros((480, 640, 3)), 2_000_000)[2] == "no_face"
    assert landmarks.last_blendshapes == (2_000_000, [])
    assert landmarks.last_landmarks is None


def test_nose_signal_uses_the_controlling_face_nose_tip() -> None:
    def face(x0, x1):
        points = [
            SimpleNamespace(x=x0 + (x1 - x0) * (i % 2), y=0.2 + 0.4 * (i % 3 == 0))
            for i in range(478)
        ]
        points[1] = SimpleNamespace(x=(x0 + x1) / 2, y=0.45)  # nose tip
        return points

    result = SimpleNamespace(
        face_landmarks=[face(0.05, 0.2), face(0.4, 0.9)],
        facial_transformation_matrixes=[],  # NOSE needs no matrix
        face_blendshapes=[],
    )
    landmarks = desktop.HeadLandmarks.__new__(desktop.HeadLandmarks)
    landmarks.cv2 = SimpleNamespace(cvtColor=lambda frame, code: frame, COLOR_BGR2RGB=None)
    landmarks.mp = SimpleNamespace(Image=lambda **kw: None, ImageFormat=SimpleNamespace(SRGB=None))
    landmarks.detector = SimpleNamespace(detect_for_video=lambda image, ms: result)
    landmarks.last_ms, landmarks.blendshapes, landmarks.signal = -1, False, "nose"
    features, eyes, reason = landmarks.observe(np.zeros((480, 640, 3)), 1_000_000)
    assert reason == "valid" and features == pytest.approx([0.65, 0.45])
    with pytest.raises(ValueError, match="head signal"):
        desktop.HeadLandmarks(signal="chin")


def test_head_mode_uses_the_nose_tip_and_the_old_setting_is_ignored(tmp_path, monkeypatch) -> None:
    import experiments.unigaze.desktop_worker as worker
    from experiments.desktop_demo import preferences, runtime

    assert runtime.HEAD_POINTER_SIGNAL == "nose"
    assert "head_signal" not in preferences.DEFAULTS
    saved = tmp_path / "old.json"
    saved.write_text('{"head_signal": "ray", "theme": "dark"}')  # from the short-lived switch
    assert preferences.load(saved)["theme"] == "dark"

    def fake_engine_init(self, camera_index):
        self.metadata = {"limitations": []}
        self.mapping = None

    monkeypatch.setattr(worker.Engine, "__init__", fake_engine_init)
    assert HeadEngine(0, signal="nose").metadata["pointer_signal"] == "nose"
    assert HeadEngine(0).metadata["pointer_signal"] == "ray"

    import experiments.desktop_demo.unigaze_model as unigaze_model

    seen = {}

    class Stop(Exception):
        pass

    def fake_model(camera_index, stop_event=None, **options):
        seen.update(options)
        raise Stop

    monkeypatch.setattr(unigaze_model, "CameraModel", fake_model)
    api = DesktopAPI(model_name="head", output=tmp_path, preferences_path=tmp_path / "p.json")
    try:
        api._run()
    except Stop:
        pass
    api.close()
    assert seen == {"model_name": "head", "head_signal": "nose"}


@pytest.mark.parametrize(("signal", "matrix"), [("nose", False), ("ray", True)])
def test_head_landmarker_requests_pose_matrix_only_for_ray(monkeypatch, tmp_path, signal, matrix):
    import sys
    from unittest.mock import Mock

    model = tmp_path / "face.task"
    model.touch()
    options = Mock()
    vision = SimpleNamespace(
        FaceLandmarkerOptions=options,
        RunningMode=SimpleNamespace(VIDEO=1),
        FaceLandmarker=Mock(),
    )
    monkeypatch.setitem(
        sys.modules,
        "mediapipe",
        SimpleNamespace(
            __version__="test", tasks=SimpleNamespace(vision=vision, BaseOptions=Mock())
        ),
    )
    monkeypatch.setitem(sys.modules, "cv2", SimpleNamespace())
    desktop.HeadLandmarks(model, blendshapes=True, signal=signal)
    assert options.call_args.kwargs["output_facial_transformation_matrixes"] is matrix
    assert options.call_args.kwargs["output_face_blendshapes"] is True


def test_head_initializes_one_euro_without_importing_the_gaze_filter(monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "experiments.unigaze.smoothing", None)
    engine = HeadEngine.__new__(HeadEngine)
    smoothing, name, hashes = engine.create_smoothing()
    assert isinstance(smoothing, desktop.HeadFilter)
    assert name.startswith("One Euro")
    assert hashes is None


def test_head_requests_full_hd_and_bounds_inference_frame():
    assert HeadEngine.camera_size == (1920, 1080)
    assert desktop.inference_frame_size(1920, 1080) == (640, 360)
    assert desktop.inference_frame_size(640, 480) == (640, 480)
    assert desktop.inference_frame_size(320, 240) == (320, 240)


def test_face_overlay_uses_the_same_frame_as_the_preview_image(monkeypatch):
    from experiments.unigaze.desktop_worker import Engine

    monkeypatch.setattr(Engine, "process_frame", lambda *args: {"features": [0.25, 0.6]})
    worker = HeadEngine.__new__(HeadEngine)
    worker.last_capture = 17
    worker.pair = SimpleNamespace(
        last_landmarks=[SimpleNamespace(x=0.25, y=0.6) for _ in range(478)]
    )
    worker.pair.last_landmarks[10] = SimpleNamespace(x=0.4, y=0.2)
    preview_samples = []

    def preview(sample=None):
        preview_samples.append(sample)
        return {"preview": "image"}

    worker.stream = SimpleNamespace(preview=preview)
    frame = object()
    result = worker.process_frame(frame, 5_000_000_000, preview=True)
    points = worker.preview_snapshot()["face_preview"]
    assert preview_samples[-1] == (17, 5_000_000_000, frame)
    assert result["features"] == [0.25, 0.6]
    assert len(points) == len(desktop.PREVIEW_LANDMARK_INDICES) > 20
    assert points[0] == [0.6, 0.2]
    assert [0.75, 0.6] in points

    worker.pair.last_landmarks = None
    worker.last_capture = 18
    worker.process_frame(frame, 5_300_000_000, preview=True)
    assert "face_preview" not in worker.preview_snapshot()
    assert preview_samples[-1] == (18, 5_300_000_000, frame)
    worker.process_frame(frame, 5_300_000_000, preview=False)
    assert "face_preview" not in worker.preview_snapshot()
    assert preview_samples[-1] is None
