"""Issue #179: eyes bring the head cursor near, the head places it. No camera or GUI."""

import socket
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from experiments.desktop_demo import preferences
from experiments.desktop_demo.eye_assist import (
    CLICK_ERROR_PX,
    FINE_PX,
    LOOK_PX,
    TURN_PX,
    HeadEyePointer,
)
from experiments.desktop_demo.eye_mapping import EyeMapping
from experiments.desktop_demo.protocol import UNIGAZE_POINTS, Session
from experiments.desktop_demo.runtime import DesktopAPI
from experiments.unigaze import eye_stream
from experiments.unigaze.desktop_worker import HeadEngine
from experiments.unigaze.eye_extractor import FaceWindow, matching_face, window_camera
from experiments.unigaze.gaze_geometry import gaze_features
from experiments.unigaze.mapping import Ridge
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


HEAD = (700.0, 400.0)
TARGET = (1200.0, 700.0)


def looked(head=HEAD, gaze=TARGET):
    """The eyes have brought the cursor to ``gaze`` while the head rests at ``head``."""
    rig = Rig()
    rig.run(0.6, head, head)
    assert rig.pointer.offset is None
    assert rig.run(1.0, head, gaze)[-1] == pytest.approx(gaze)
    return rig


def turn(rig, start, end, seconds=1.0, gaze=None):
    path = []
    steps = round(seconds / STEP)
    for i in range(1, steps + 1):
        part = i / steps
        head = tuple(a + part * (b - a) for a, b in zip(start, end, strict=True))
        path += rig.run(STEP, head, gaze)
    return path


def test_a_moving_head_drives_the_cursor_exactly_as_before() -> None:
    rig = Rig()
    for i in range(60):
        head = (200.0 + 15 * i, 300.0)
        assert rig.run(STEP, head, (900.0, 100.0)) == [head]
    assert rig.pointer.offset is None and rig.pointer.looks == 0


def test_a_clear_look_brings_the_cursor_to_the_gaze_point_once() -> None:
    rig = looked()
    assert rig.pointer.looks == 1
    noisy = rig.run(0.3, HEAD, (1240.0, 660.0)) + rig.run(0.5, HEAD, (1150.0, 730.0))
    assert set(noisy) == {TARGET}  # gaze noise never shakes the cursor


def test_small_head_movements_adjust_from_there_and_stay() -> None:
    rig = looked()
    moved = (HEAD[0] + 70, HEAD[1] - 40)
    assert turn(rig, HEAD, moved, 0.8, TARGET)[-1] == pytest.approx((1270.0, 660.0))
    # The cursor neither returns to the nose nor to the gaze point.
    assert rig.run(5.0, moved, TARGET)[-1] == pytest.approx((1270.0, 660.0))
    assert rig.pointer.looks == 1


def test_a_wrong_gaze_estimate_never_fights_the_adjustment() -> None:
    rig = looked()  # the real target is 200 px left of where the model says
    place = HEAD
    for _ in range(4):
        new = (place[0] - 50, place[1])
        turn(rig, place, new, 0.4, TARGET)
        rig.run(0.6, new, TARGET)
        place = new
    assert rig.run(3.0, place, TARGET)[-1] == pytest.approx((1000.0, 700.0))


def test_a_new_look_moves_on_after_an_adjustment() -> None:
    rig = looked()
    turn(rig, HEAD, (740.0, 400.0), 0.5, TARGET)
    assert rig.run(1.2, (740.0, 400.0), (300.0, 200.0))[-1] == pytest.approx((300.0, 200.0))


def test_a_look_near_the_cursor_is_left_to_the_head() -> None:
    rig = looked()
    near = (TARGET[0] - 0.8 * LOOK_PX, TARGET[1])
    assert set(rig.run(2.0, HEAD, near)) == {TARGET}


def test_a_glance_without_a_steady_gaze_moves_nothing() -> None:
    rig = Rig()
    for i in range(12):
        assert set(rig.run(3 * STEP, HEAD, (100.0 + 900 * (i % 2), 300.0))) == {HEAD}


def test_the_eyes_do_not_interfere_while_the_head_is_moving() -> None:
    rig = looked()
    path = turn(rig, HEAD, (HEAD[0] + 0.9 * FINE_PX, HEAD[1]), 0.5, (200.0, 100.0))
    assert rig.pointer.looks == 1
    assert path[-1][0] == pytest.approx(TARGET[0] + 0.9 * FINE_PX)


def test_a_large_turn_ends_at_the_head_point_without_a_jump() -> None:
    rig = looked(head=(300.0, 400.0), gaze=(900.0, 500.0))
    end = (300.0 + TURN_PX + 150, 400.0)
    path = turn(rig, (300.0, 400.0), end, 1.0, end)
    assert path[-1] == end and rig.pointer.offset is None
    head_step = (TURN_PX + 150) * STEP
    steps = [np.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(path, path[1:], strict=False)]
    assert max(steps) < 4 * head_step


def test_stopping_half_way_does_not_pull_the_cursor() -> None:
    rig = looked(head=(300.0, 400.0), gaze=(900.0, 500.0))
    stop = (300.0 + 0.6 * TURN_PX, 400.0)
    last = turn(rig, (300.0, 400.0), stop, 0.6, None)[-1]
    rest = rig.run(3.0, stop, None)
    # The head travel is a median of three samples, so two samples may still settle.
    assert dist_px(rest[2], last) < 100
    assert len(set(rest[2:])) == 1


def dist_px(a, b):
    return float(np.hypot(a[0] - b[0], a[1] - b[1]))


def test_the_cursor_leaves_the_screen_edge_at_once() -> None:
    rig = Rig()
    rig.run(0.6, HEAD, HEAD)
    assert rig.run(1.0, HEAD, (1800.0, 700.0))[-1] == (SIZE[0] - 1, 700.0)
    turn(rig, HEAD, (780.0, 400.0), 0.4, None)  # pushing against the edge
    back = turn(rig, (780.0, 400.0), (740.0, 400.0), 0.4, None)[-1]
    assert back[0] == pytest.approx(SIZE[0] - 41)


def test_a_wink_or_smile_does_not_move_the_cursor() -> None:
    rig = looked()
    during = rig.run(0.5, (HEAD[0] + 120, HEAD[1]), (300.0, 800.0), held=True)
    after = rig.run(0.8, HEAD, TARGET)
    assert set(during) == {TARGET} and all(p == pytest.approx(TARGET) for p in after)


def test_closed_eyes_are_not_a_lost_face() -> None:
    rig = looked()
    assert set(rig.run(0.9, None, None, held=True)) == {None}
    assert rig.run(0.5, HEAD, TARGET)[-1] == pytest.approx(TARGET)
    rig.run(0.9, None, None)  # the face left the picture
    assert rig.run(STEP, (900.0, 500.0))[0] == (900.0, 500.0)


def test_looking_down_does_not_block_the_eyes_for_good() -> None:
    rig = looked()
    down = (1200.0, 890.0)
    assert rig.run(4.0, HEAD, down, held=True)[-1] == pytest.approx(down)


def test_without_gaze_the_head_still_moves_the_cursor() -> None:
    rig = looked()
    rig.run(3.0, HEAD, None)
    assert turn(rig, HEAD, (650.0, 400.0), 0.5)[-1] == pytest.approx((1150.0, 700.0))


def test_head_scrolling_sees_the_head_only_and_leaves_the_cursor_in_place() -> None:
    rig = looked()
    tilted = (700.0, 520.0)
    assert set(rig.run(2.0, tilted, (820.0, 100.0), head_only=True)) == {tilted}
    assert rig.run(0.3, tilted, None)[-1] == pytest.approx(TARGET)


def test_a_repeated_head_sample_changes_nothing() -> None:
    rig = looked()
    stamp = rig.pointer.stamp
    assert rig.pointer.update(stamp, (0.0, 0.0)) == rig.pointer.output


def test_clicks_correct_later_looks_nearby() -> None:
    rig = looked()
    turn(rig, HEAD, (760.0, 400.0), 0.5, TARGET)  # the real target is 60 px to the right
    rig.run(0.5, (760.0, 400.0), TARGET)
    before, corrected = rig.pointer.clicked((1260.0, 700.0))
    assert before == corrected == pytest.approx(60.0)
    for _ in range(3):
        before, corrected = rig.pointer.clicked((1260.0, 700.0))
    assert before == pytest.approx(60.0) and corrected < 20
    assert rig.pointer.corrected(TARGET)[0] > TARGET[0] + 40
    assert dist_px(rig.pointer.corrected((100.0, 100.0)), (100.0, 100.0)) < 5  # far away


def test_a_click_while_looking_elsewhere_teaches_nothing() -> None:
    rig = looked()
    before, _ = rig.pointer.clicked((TARGET[0] + CLICK_ERROR_PX + 50, TARGET[1]))
    assert before > CLICK_ERROR_PX and not rig.pointer.corrections
    rig.run(3.0, HEAD, None)
    assert rig.pointer.clicked(TARGET) is None  # no recent gaze


# --- the gaze process ---------------------------------------------------------------


def face(centre, height, frame=(1080, 1920)):
    """Normalized landmarks that fill a face-shaped box, the same way every time."""
    spread = np.random.default_rng(1).uniform(-0.5, 0.5, (478, 2))
    spread[:2] = [[-0.5, -0.5], [0.5, 0.5]]
    points = np.array(centre) + spread * [0.8 * height, height]
    return [SimpleNamespace(x=x / frame[1], y=y / frame[0]) for x, y in points]


FAKE_CV2 = SimpleNamespace(
    resize=lambda frame, size, interpolation: np.zeros((size[1], size[0], 3), np.uint8),
    INTER_AREA=None,
)
FRAME = np.zeros((1080, 1920, 3), np.uint8)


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
                    assert len(request["points"]) == 468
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
    reply = {"status": "ok", "features": [0.1, 0.2], "reason": "valid"}
    start, process = fake_start({"status": "ready"}, reply)
    eyes = eye_stream.EyeStream(FAKE_CV2, start=start)
    wait_for(lambda: eyes.status == "ready")
    landmarks = face((960, 500), 400)
    eyes.offer(5_000_000, FRAME, landmarks)
    time.sleep(0.05)
    assert eyes.latest is None and eyes.drain() == []  # loaded but idle
    eyes.run(True)
    eyes.offer(10_000_000, FRAME, landmarks)
    wait_for(lambda: len(eyes.results) == 1)
    eyes.offer(20_000_000, FRAME, None)  # the head pointer sees no face
    wait_for(lambda: len(eyes.results) == 2)
    assert eyes.drain() == [(0.01, [0.1, 0.2]), (0.02, None)]
    assert eyes.drain_reasons() == {"valid": 1, "no_face": 1} and eyes.drain_reasons() == {}
    eyes.run(False)
    eyes.offer(30_000_000, FRAME, landmarks)
    time.sleep(0.05)
    assert eyes.latest is None and eyes.drain() == []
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
    eyes = eye_stream.EyeStream(FAKE_CV2, start=start)
    eyes.run(True)
    eyes.offer(10_000_000, FRAME, face((960, 500), 400))
    wait_for(lambda: eyes.status == "error")
    eyes.thread.join(2)
    assert eyes.error == "weights missing" and process.terminated


def box(points):
    return np.array([[p.x * 1920, p.y * 1080] for p in points])


@pytest.mark.parametrize("centre", [(960, 500), (300, 500), (1650, 500), (960, 200), (960, 900)])
@pytest.mark.parametrize("height", [180, 350])
def test_the_picture_follows_a_face_anywhere_in_the_frame(centre, height) -> None:
    """Issue #179, third live run: a face off-centre or far away gave no gaze at all."""
    landmarks = face(centre, height)
    picture, details = eye_stream.face_picture(FAKE_CV2, FRAME, landmarks, FaceWindow())
    left, top, w, h = details["window"]
    assert picture.shape == (480, 640, 3) and w * 3 == h * 4
    assert left >= 0 and top >= 0 and left + w <= 1920 and top + h <= 1080
    points = np.array(details["points"])
    assert (points >= 0).all() and (points < [640, 480]).all()
    assert 150 < np.ptp(points[:, 1]) < 300  # large enough in the picture, at any distance


def test_the_window_is_steady_for_small_movements() -> None:
    window = FaceWindow()
    first = window.update((1080, 1920), box(face((900, 500), 300)))
    assert window.update((1080, 1920), box(face((930, 515), 310))) == first
    assert window.update((1080, 1920), box(face((1300, 500), 300))) != first
    assert window.update((1080, 1920), box(face((1300, 500), 120)))[3] < first[3]


def test_the_camera_matrix_follows_the_window() -> None:
    """The same 3D point must land on the same camera pixel through any window."""
    matrix = np.array([[527.0, 0, 328], [0, 527, 237], [0, 0, 1]])
    shape = (1080, 1920)
    assert window_camera(matrix, shape, (240, 0, 1440, 1080)) == pytest.approx(matrix)
    assert window_camera(matrix, (480, 640), (0, 0, 640, 480)) == pytest.approx(matrix)
    point = np.array([40.0, -30.0, 600.0])

    def frame_pixel(window):
        x, y, z = window_camera(matrix, shape, window) @ point
        left, top, w, h = window
        return left + x / z * w / 640, top + y / z * h / 480

    assert frame_pixel((1000, 300, 640, 480)) == pytest.approx(frame_pixel((240, 0, 1440, 1080)))


def test_gaze_is_taken_from_the_head_pointers_face_only() -> None:
    points = np.random.default_rng(2).uniform([200, 100], [400, 350], (468, 2))
    mine = np.random.default_rng(3).uniform([205, 120], [395, 345], (68, 2))
    other = mine + [230, 0]
    assert matching_face([other, mine], points) is mine
    assert matching_face([other], points) is None and matching_face(None, points) is None


def test_head_engine_creates_the_gaze_process_only_when_switched_on(monkeypatch) -> None:
    created = []

    class Eyes:
        status, error = "ready", None

        def __init__(self, cv2):
            created.append(self)
            self.active, self.closed = None, False

        def run(self, active):
            self.active = active

        def drain(self):
            return [(1.0, [0.1, 0.2])]

        def drain_reasons(self):
            return {"valid": 1}

        def close(self, timeout=0.0):
            self.closed = True

    monkeypatch.setattr(eye_stream, "EyeStream", Eyes)
    engine = HeadEngine.__new__(HeadEngine)
    engine.eyes = engine.stream = engine.cv2 = None
    for _ in range(3):
        engine.set_eye_mode("off")
    assert created == []
    assert engine.eye_report() == {
        "eye_status": "off",
        "eye_error": None,
        "eye_results": [],
        "eye_reasons": {},
    }
    engine.set_eye_mode("idle")
    engine.set_eye_mode("run")
    assert len(created) == 1 and created[0].active is True
    assert engine.eye_report()["eye_results"] == [(1.0, [0.1, 0.2])]
    engine.set_eye_mode("off")
    assert created[0].closed and engine.eyes is None


# --- gaze that survives head movement -------------------------------------------------


def observe(target, position, turn, bias=0.0):
    """Ideal UniGaze row: the eyes at ``position`` (mm) look at ``target`` on the screen.

    ``bias``: the model's error grows with the head turn, as real models' errors do.
    """
    screen = np.array([(0.5 - target[0]) * 330, 20 + target[1] * 210, 0.0])
    ray = screen - position
    ray = ray + np.linalg.norm(ray) * bias * np.array([turn[0], turn[1], 0.0])
    ray = -ray / np.linalg.norm(ray)  # UniGaze's sign: away from the camera
    angles = [np.arcsin(ray[1]), np.arctan2(ray[0], ray[2])]
    return gaze_features(
        dict(
            unigaze_face_center=list(position),
            unigaze_vector=list(ray),
            unigaze_angles=angles,
            unigaze_head_rotation=[turn[1], turn[0], 0.0],
        )
    )


SEAT = np.array([0.0, 60.0, 550.0])


def rounds(bias, rng):
    def noisy(values):
        return [v + rng.normal(0, s) for v, s in zip(values, (2, 2, 0.01, 0.01, 0, 0), strict=True)]

    def turned(p):  # pointing the nose at a dot turns the head and shifts the eyes
        turn = ((0.5 - p[0]) * 0.5, (p[1] - 0.4) * 0.4)
        return SEAT + [60 * turn[0], 40 * turn[1], 0], turn

    x = [noisy(observe(p, SEAT, (0.0, 0.0), bias)) for p in UNIGAZE_POINTS for _ in range(10)]
    y = np.repeat(UNIGAZE_POINTS, 10, axis=0)
    nose = {p: [noisy(observe(p, *turned(p), bias)) for _ in range(9)] for p in UNIGAZE_POINTS}
    return x, y, nose


def test_a_moved_and_turned_head_keeps_the_gaze_point() -> None:
    x, y, nose = rounds(0.4, np.random.default_rng(3))
    mapping = EyeMapping().fit(x, y, nose)
    old = Ridge(standardize=True).fit(np.array(x)[:, 4:], y)
    new_error, old_error = [], []
    for target in [(0.2, 0.3), (0.5, 0.5), (0.8, 0.7), (0.35, 0.8)]:
        for shift in ([60, 0, 0], [-60, 20, 0], [0, 0, 70]):  # mm: the user moved in the seat
            for turn in ((0.15, 0.05), (-0.15, -0.05)):
                features = observe(target, SEAT + shift, turn, 0.4)
                new_error.append(np.linalg.norm(mapping.predict(features) - target))
                old_error.append(np.linalg.norm(old.predict(features[4:]) - target))
    assert np.mean(new_error) < 0.03
    assert np.mean(old_error) > 5 * np.mean(new_error)  # what the first version did
    report = mapping.report
    assert report["nose_round_points"] == 13 and report["nose_round_points_dropped"] == 0
    assert report["uses_head_angles"]
    assert report["turned_head_ray_head"] < report["turned_head_ray"]
    assert report["turned_head_ray_head"] < report["turned_head_angles"]


def test_head_angles_are_used_only_when_they_help() -> None:
    rng = np.random.default_rng(6)
    x, y, nose = rounds(0.0, rng)  # no pose error to learn, and useless head angles
    for rows in (x, *nose.values()):
        for row in rows:
            row[2:4] = rng.normal(0, 0.2, 2)
    report = EyeMapping().fit(x, y, nose).report
    assert report["uses_head_angles"] == (
        report["turned_head_ray_head"] < report["turned_head_ray"]
    )


def test_unusable_nose_round_data_is_left_out() -> None:
    x, y, nose = rounds(0.0, np.random.default_rng(4))
    nose[UNIGAZE_POINTS[1]] = nose[UNIGAZE_POINTS[5]]  # looked at another corner
    nose[UNIGAZE_POINTS[2]] = nose[UNIGAZE_POINTS[2]][:2]  # too few gaze samples
    mapping = EyeMapping().fit(x, y, nose)
    assert mapping.report["nose_round_points"] == 11
    assert mapping.report["nose_round_points_dropped"] == 2
    alone = EyeMapping().fit(x, y, {})  # the ray alone still handles a moved head
    target = (0.7, 0.4)
    moved = observe(target, SEAT + [60, 0, 0], (0.1, 0.0))
    assert np.linalg.norm(alone.predict(moved) - target) < 0.03
    assert alone.report["nose_round_points"] == 0


def test_head_angles_are_not_extrapolated() -> None:
    mapping = EyeMapping().fit(*rounds(0.4, np.random.default_rng(5)))
    features = observe((0.5, 0.5), SEAT, (0.0, 0.0))
    far, edge = list(features), list(features)
    far[2], edge[2] = 3.0, mapping.high[2]
    assert mapping.predict(far) == pytest.approx(mapping.predict(edge))


def test_impossible_gaze_rays_are_rejected() -> None:
    row = dict(
        unigaze_face_center=[0.0, 0.0, 500.0],
        unigaze_vector=[0.0, 0.0, 1.0],
        unigaze_angles=[0.0, 0.0],
        unigaze_head_rotation=[0.0, 0.0, 0.0],
    )
    assert gaze_features(row)[:2] == [0.0, 0.0]
    assert gaze_features(row | {"unigaze_vector": [0.99, 0.0, 0.1]}) is None  # sideways
    assert gaze_features(row | {"unigaze_face_center": [0.0, 0.0, -5.0]}) is None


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
            x, y = 0.4 * point[0], -0.2 * point[1]
            turn = [0.0, 0.0] if s.calibrating_eyes else [point[0], point[1]]
            self.eye_results = [(now, [x, y, *turn, y, x])]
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
        assert api._meta["eye_calibration"]["nose_round_points"] == 13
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
    assert desktop.with_eyes(1.0, HEAD) is HEAD and desktop.eye_assist is None

    def feed(start, gaze):
        for i in range(30):
            points["value"] = [(start + i * STEP, gaze)]
            result = desktop.with_eyes(start + i * STEP, HEAD)
        return result

    assert feed(1.0, (0.8, 0.8)) == pytest.approx((1200.0, 720.0))
    desktop.toolbar.head_scroll = 300.0
    assert desktop.with_eyes(2.6, (700.0, 450.0)) == (700.0, 450.0)
    desktop.toolbar.head_scroll = None
    assert feed(2.65, (0.8, 0.8)) == pytest.approx((1200.0, 720.0))
    desktop.api._recentre_count = 1  # recentring always ends at the head point
    points["value"] = []
    assert desktop.with_eyes(4.2, HEAD) == HEAD
    points["value"] = None  # switched off in Settings
    assert desktop.with_eyes(4.25, HEAD) is HEAD and desktop.eye_assist is None


def test_the_desktop_loop_keeps_running_while_a_menu_is_open() -> None:
    """Fourth live run: a click on the Apple menu froze the cursor for 30.8 s."""
    desktop = pytest.importorskip("experiments.desktop_demo.macos_desktop")
    ui, foundation = desktop.UI, desktop.Foundation
    ui.NSApplication.sharedApplication()  # adds the menu-tracking mode to the common modes
    calls = []

    def tick():
        calls.append(1)
        if len(calls) < 5:
            desktop.call_later(0.005, tick)

    desktop.call_later(0.005, tick)
    loop, end = foundation.NSRunLoop.mainRunLoop(), time.monotonic() + 2
    while len(calls) < 5 and time.monotonic() < end:
        until = foundation.NSDate.dateWithTimeIntervalSinceNow_(0.02)
        if not loop.runMode_beforeDate_(ui.NSEventTrackingRunLoopMode, until):
            time.sleep(0.002)
    assert len(calls) == 5


def test_switch_control_and_recalibrate_independently(monkeypatch, tmp_path):
    api, model = start(monkeypatch, tmp_path, eye_assist=False)
    try:
        calibrate(api)
        api._desktop_active = True
        assert api.select_control("mode", "eye")
        assert api.snapshot()["calibration_kind"] == "eye"
        assert api.snapshot()["target_mode"] == "eye"
        assert api.snapshot()["preferences"]["preferred_mode"] == "eye"
        assert api.control_mode == "head"
        wait_for(lambda: api.snapshot()["eye_status"] == "ready")
        stages, state = calibrate(api)
        assert stages == ["eye"] and state["control_mode"] == "eye"
        assert state["head_calibrated"] and state["eye_calibrated"]
        assert not state["hybrid_calibrated"] and not api.supports_recentre()
        assert not api.command("recentre")["ok"]
        api._desktop_active = True
        model.raw_point = [0.1, 0.9]
        wait_for(lambda: api.desktop_sample()[1][1] is not None)
        assert api.desktop_sample()[1][1] == pytest.approx((0.5, 0.5), abs=0.02)
        assert api.drain_eye_points() is None
        assert not api.select_control("mode", "head")
        assert api.snapshot()["preferences"]["preferred_mode"] == "head"
        wait_for(lambda: model.modes[-1] == "off")
        assert api.supports_recentre()
        assert not api.select_control("mode", "eye")
        assert api.select_control("mode", "hybrid")
        assert api.snapshot()["calibration_kind"] == "full"
        wait_for(lambda: api.snapshot()["eye_status"] == "ready")
        stages, state = calibrate(api)
        assert stages == ["head", "eye"] and state["hybrid_calibrated"]
        assert state["control_mode"] == "hybrid"
        assert api._eye_mapping.report["nose_round_points"] == 13
        assert api._pure_mapping.report["nose_round_points"] == 0
        api._desktop_active = True
        for mode in ("eye", "head", "hybrid"):
            assert not api.select_control("mode", mode)
            assert api.control_mode == mode
        assert not api.select_control("calibration", "eye")
        assert not api.select_control("mode", "eye")
        assert api.select_control("calibration", "eye")
        wait_for(lambda: api.snapshot()["eye_status"] == "ready")
        stages, state = calibrate(api)
        assert stages == ["eye"] and state["hybrid_calibrated"]
        assert api._eye_mapping.report["nose_round_points"] == 13
        pure = api._pure_mapping
        api._desktop_active = True
        assert not api.select_control("mode", "head")
        assert api.select_control("calibration", "head")
        stages, state = calibrate(api)
        assert stages == ["head"] and state["eye_calibrated"]
        assert api._pure_mapping is pure and not state["hybrid_calibrated"]
        assert api._eye_mode() == "off"
        api.command("geometry", {"geometry": [1200, 800, 0, 0, 2]})
        state = api.snapshot()
        assert not state["head_calibrated"] and not state["eye_calibrated"]
    finally:
        api.close()


def test_cancel_and_failed_refit_keep_previous_controls(monkeypatch, tmp_path):
    api, model = start(monkeypatch, tmp_path, eye_assist=True)
    try:
        calibrate(api)
        original = api._pure_mapping, api._eye_mapping
        for kind in ("head", "eye", "full"):
            api._desktop_active = True
            mode = "hybrid" if kind == "full" else kind
            assert not api.select_control("mode", mode)
            assert api.select_control("calibration", kind)
            if kind != "head":
                wait_for(lambda: api.snapshot()["eye_status"] == "ready")
            calibrate(api, until="calibration")
            api.command("pause")
            state = api.snapshot()
            assert state["phase"] == "ready" and state["head_calibrated"]
            assert state["hybrid_calibrated"] and state["control_mode"] == mode
            assert (api._pure_mapping, api._eye_mapping) == original

        def rejected(*args):
            raise ValueError("fit rejected")

        model.fit = rejected
        api._desktop_active = True
        assert not api.select_control("mode", "head")
        assert api.select_control("calibration", "head")
        _, state = calibrate(api)
        assert state["desktop_error"] == "fit rejected" and state["camera"] == "ready"
        assert state["head_calibrated"] and state["hybrid_calibrated"]
        assert (api._pure_mapping, api._eye_mapping) == original
    finally:
        api.close()


def test_switch_discards_pending_input_and_pre_switch_gaze(tmp_path):
    api = DesktopAPI(model_name="head", output=tmp_path, preferences_path=tmp_path / "prefs")
    api._camera = "ready"
    api._desktop_active = api._head_valid = api._session.calibrated = True
    api._pure_mapping = SimpleNamespace(predict=lambda row: np.array(row[:2]))
    api._eye_points.append((1, (0, 0)))
    api._eye_samples.append((1, 1, 1))
    api._recentre_requested = True
    api._desktop_frame = (1, [0, 0], False, [], [])
    assert not api.select_control("mode", "eye")
    assert not api._recentre_requested and not api._eye_points and not api._eye_samples
    assert api._desktop_frame[1] is None
    model = SimpleNamespace(eye_status="ready", eye_results=[(1, [0.9, 0.9])])
    api._take_eyes(model, api._session.token)
    assert api._pure_frame == (0, None)
    model.eye_results = [(time.monotonic(), [0.1, 0.3])]
    api._take_eyes(model, api._session.token)
    assert api._pure_frame[1] == [0.1, 0.3]
    model.eye_status = "error"
    api._take_eyes(model, api._session.token)
    assert api.control_mode == "head" and api._pure_frame == (0, None)


def test_rejected_head_fit_keeps_worker_mapping():
    engine = HeadEngine.__new__(HeadEngine)
    previous = engine.mapping = object()
    with pytest.raises(ValueError):
        engine.fit([], [])
    assert engine.mapping is previous


def test_cancel_during_model_start_ignores_late_window_request(monkeypatch, tmp_path):
    api, model = start(monkeypatch, tmp_path, eye_assist=False)
    try:
        calibrate(api)
        model.status = "loading"
        api._desktop_active = True
        assert api.select_control("mode", "eye")
        request = api.control_epoch
        wait_for(lambda: api.snapshot()["eye_status"] == "loading")
        assert api.command("pause")["ok"]
        assert api.snapshot()["native_page"] is None
        api._desktop_active = True
        assert not api.command("calibrate", {"request_epoch": request})["ok"]
        assert api.desktop_running() and api.control_mode == "head"
        assert api._eye_mode() == "off"
    finally:
        api.close()


def test_eye_failure_and_camera_restart_do_not_reuse_old_measurements(monkeypatch, tmp_path):
    api, model = start(monkeypatch, tmp_path, eye_assist=True)
    try:
        calibrate(api)
        previous = api._pure_mapping
        api._desktop_active = True
        assert not api.select_control("calibration", "eye")
        assert not api.select_control("mode", "eye")
        assert api.select_control("calibration", "eye")
        model.fail_in_round = True
        _, state = calibrate(api)
        assert state["head_calibrated"] and state["eye_calibrated"]
        assert api._pure_mapping is previous
        assert api.command("stop_camera")["ok"]
        state = api.snapshot()
        assert not state["head_calibrated"] and not state["eye_calibrated"]
        assert not state["hybrid_calibrated"] and not api._nose_round_eyes
    finally:
        api.close()


def test_eye_only_fit_does_not_require_or_create_a_nose_mapping(monkeypatch, tmp_path):
    api, _ = start(monkeypatch, tmp_path, eye_assist=False)
    try:
        assert api.select_control("mode", "eye")
        wait_for(lambda: api.snapshot()["eye_status"] == "ready")
        stages, state = calibrate(api)
        assert stages == ["eye"] and state["can_demo"] and state["eye_calibrated"]
        assert not state["head_calibrated"] and not state["hybrid_calibrated"]
        assert api.select_control("mode", "head")
        assert api.snapshot()["calibration_kind"] == "head"
        api.command("pause")
        assert api.snapshot()["can_demo"] and api.control_mode == "eye"
    finally:
        api.close()


def test_full_quality_checks_use_independent_predictions(monkeypatch, tmp_path):
    api, model = start(monkeypatch, tmp_path, eye_assist=True)
    original = Session.sample

    def accelerated(self, now, features, point, raw_point=None):
        if self.phase == "check" and self.onset is not None:
            self.onset = now - (3.1 if len(self.samples) >= 6 else 1.2)
        return original(self, now, features, point, raw_point=raw_point)

    monkeypatch.setattr(Session, "sample", accelerated)
    try:
        assert api.command("preferences", {"calibration_check": True})["ok"]
        _, state = calibrate(api)
        assert state["control_mode"] == "hybrid"
        assert state["head_calibrated"] and state["eye_calibrated"]
        head, eye = state["quality"]["head"], state["quality"]["eye"]
        assert head["n"] == eye["n"] == 30
        assert head["mean_px"] > 100 and eye["mean_px"] < 10
        assert not api.command("retry_quality", {"method": "head"})["ok"]
        assert not api.select_control("mode", "head")
        assert api.command("retry_quality", {"method": "head"})["ok"]
        assert api.snapshot()["calibration_kind"] == "head"
        _, state = calibrate(api, until="check")
        assert state["check_method"] == "head"
        assert api.command("skip_check", {"token": state["token"]})["ok"]
        state = api.snapshot()
        assert state["quality"]["head"]["skipped"] and state["quality"]["eye"] == eye
        assert state["can_demo"] and state["eye_calibrated"]
        assert model.modes[-1] == "off"
    finally:
        api.close()


def test_skip_checks_is_token_guarded_and_keeps_both_fits(tmp_path):
    api = DesktopAPI(model_name="head", output=tmp_path, preferences_path=tmp_path / "prefs")
    s = api._session
    s.calibrated = s.eye_calibrated = True
    s.start_checks(["head", "eye"])
    token = s.token
    for _ in range(2):
        api.command("skip_check", {"token": token})
    assert s.check_method == "eye" and s.quality["head"]["skipped"]
    api.command("pause")
    assert s.phase == "ready" and s.calibrated and s.eye_calibrated
    assert s.quality["eye"]["skipped"]


def test_eye_check_counts_each_capture_once_and_times_out_without_gaze(tmp_path):
    api = DesktopAPI(model_name="head", output=tmp_path, preferences_path=tmp_path / "prefs")

    def predict(row):
        if not row:
            raise ValueError("Invalid prediction features")
        return row

    api._pure_mapping = SimpleNamespace(predict=predict)
    s = api._session
    s.geometry = [1000, 800, 0, 0, 1]
    s.start_checks(["eye"])
    s.ack(s.token, 10)
    model = SimpleNamespace(eye_results=[(9, s.point), (11, s.point), (11, s.point), (11.1, [])])
    api._check_eyes(model, 11.1)
    assert len(s.samples) == 1
    model.eye_results = []
    api._check_eyes(model, 13.2)
    assert s.index == 1 and s.check_results[0]["n"] == 1


def test_profile_switch_stops_camera_and_requires_fresh_eye_fit(monkeypatch, tmp_path):
    api, _ = start(monkeypatch, tmp_path, eye_assist=False)
    try:
        assert api.command("preferences", {"preferred_mode": "eye"})["ok"]
        assert api.command("profile_create", {"name": "Ada"})["ok"]
        wait_for(lambda: api.snapshot()["camera"] == "off")
        assert api.command("camera")["ok"]
        wait_for(lambda: api.snapshot()["camera"] == "ready")
        assert calibrate(api)[1]["head_calibrated"]
        assert api.command("profile_switch", {"id": "default"})["ok"]
        wait_for(lambda: api.snapshot()["camera"] == "off")
        assert not api.snapshot()["can_demo"]
        assert api.command("camera")["ok"]
        wait_for(lambda: api.snapshot()["eye_status"] == "ready")
        stages, state = calibrate(api)
        assert stages == ["eye"] and state["eye_calibrated"]
        assert not state["head_calibrated"] and not state["hybrid_calibrated"]
    finally:
        api.close()
