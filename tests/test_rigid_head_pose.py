"""Issue #169: rigid-landmark head pose analysis on synthetic recordings."""

import json
from math import cos, radians, sin
from types import SimpleNamespace

import numpy as np
import pytest

from experiments.rigid_head_pose import analysis, protocol, record

FPS = 30
IMAGE = (640, 480)
SCREEN = (1500, 1000)


def rotation(yaw, pitch):
    y, p = radians(yaw), radians(pitch)
    ry = np.array([[cos(y), 0, sin(y)], [0, 1, 0], [-sin(y), 0, cos(y)]])
    rx = np.array([[1, 0, 0], [0, cos(p), -sin(p)], [0, sin(p), cos(p)]])
    return ry @ rx


def synthetic(mp_bias=3.0, rigid_moves=False, seed=0):
    """A recording where expressions bias MediaPipe's pitch by ``mp_bias`` degrees.

    Non-rigid landmarks always move during expressions; with ``rigid_moves`` the
    rigid ones move too, so the rigid pose should be no better than MediaPipe.
    """
    rng = np.random.default_rng(seed)
    face = rng.normal(0, 60, (record.LANDMARKS, 3))
    rigid = list(protocol.RIGID)
    flexible = [i for i in range(record.LANDMARKS) if i not in rigid and i != protocol.NOSE_TIP]
    rows = {"t": [], "segment": [], "landmarks": [], "matrix": [], "blend": []}
    names = list(protocol.BLENDSHAPES)
    t = 0.0
    for index, (_, (fx, fy), segment, seconds, _) in enumerate(protocol.schedule()):
        yaw, pitch = (fx - 0.5) * 40, (fy - 0.5) * 30
        for k in range(int(seconds * FPS)):
            local = k / FPS
            # Expressions at 1.0-1.5 s, 3.0-3.5 s and 5.0-5.5 s of a segment.
            on = segment != "neutral" and any(s <= local < s + 0.5 for s in (1.0, 3.0, 5.0))
            ramp = segment != "neutral" and any(s - 0.15 <= local < s for s in (1.0, 3.0, 5.0))
            bias = mp_bias if on else mp_bias / 2 if ramp else 0.0
            r = rotation(yaw, pitch)
            points = face.copy()
            if on or ramp:
                points[flexible] += rng.normal(0, 8, (len(flexible), 3))
                if rigid_moves:  # half the rigid set moves: the fit tilts
                    points[rigid[:7]] += np.array([0, 25 * (1 if on else 0.5), 0])
            pixels = points @ r.T + rng.normal(0, 0.3, points.shape)
            pixels += np.array([IMAGE[0] / 2, IMAGE[1] / 2, 0])
            landmarks = pixels / np.array([IMAGE[0], IMAGE[1], IMAGE[0]])
            matrix = np.eye(4)
            noise = rng.normal(0, 0.1, 2)
            matrix[:3, :3] = rotation(yaw + noise[0], pitch + bias + noise[1])
            blend = np.zeros(len(names))
            if on:
                if segment == "wink_right":
                    blend[names.index("eyeBlinkRight")], blend[names.index("eyeBlinkLeft")] = (
                        0.8,
                        0.3,
                    )
                elif segment == "wink_left":
                    blend[names.index("eyeBlinkLeft")], blend[names.index("eyeBlinkRight")] = (
                        0.8,
                        0.3,
                    )
                elif segment == "smile":
                    blend[names.index("mouthSmileLeft")] = blend[names.index("mouthSmileRight")] = (
                        0.9
                    )
                elif segment == "mouth_open":
                    blend[names.index("jawOpen")] = 0.9
                elif segment == "brows":
                    blend[names.index("browInnerUp")] = 0.9
            rows["t"].append(t)
            rows["segment"].append(index)
            rows["landmarks"].append(landmarks)
            rows["matrix"].append(matrix)
            rows["blend"].append(blend)
            t += 1 / FPS
        t += protocol.READY_SECONDS
    out = {key: np.asarray(value) for key, value in rows.items()}
    out["meta"] = {"screen_size": list(SCREEN), "image_size": list(IMAGE)}
    return out


def test_kabsch_recovers_a_known_rotation() -> None:
    rng = np.random.default_rng(1)
    reference = rng.normal(0, 50, (14, 3))
    turned = reference @ rotation(12.0, -7.0).T + np.array([5.0, -3.0, 2.0])
    yaw, pitch = analysis.euler(analysis.kabsch(reference, turned))
    assert (yaw, pitch) == pytest.approx((12.0, -7.0), abs=1e-6)


def test_rigid_set_excludes_lids_brows_mouth_and_is_frozen() -> None:
    assert protocol.RIGID == (151, 9, 8, 168, 6, 197, 195, 5, 133, 362, 127, 356, 234, 454)
    lids_brows_mouth = {159, 145, 386, 374, 70, 300, 105, 334, 13, 14, 61, 291, 17, 0}
    assert not lids_brows_mouth & set(protocol.RIGID)
    assert len(protocol.schedule()) == len(protocol.POSES) * len(protocol.SEGMENTS) == 30


def test_events_are_found_per_expression_and_pose() -> None:
    found = analysis.events(synthetic())
    per = {}
    for expression, pose, first, last in found:
        per[(expression, pose)] = per.get((expression, pose), 0) + 1
        assert last - first + 1 >= analysis.MIN_EVENT_FRAMES
    expected_counts = {"wink_right": 3, "wink_left": 3, "smile": 3, "mouth_open": 3, "brows": 3}
    for expression, count in expected_counts.items():
        for pose, _ in protocol.POSES:
            assert per[(expression, pose)] == count


def test_rigid_pose_passes_when_only_flexible_landmarks_move() -> None:
    summary = analysis.summarize(synthetic(mp_bias=3.0))
    mp, rigid = summary["signals"]["MP"], summary["signals"]["RIGID"]
    assert mp["calibration_rms_px"] < 5 and rigid["calibration_rms_px"] < 5
    assert mp["pooled_events"] == rigid["pooled_events"] == 30  # winks: 2 x 3 x 5 poses
    assert mp["pooled_shift_px"] > 50  # 3 degrees of pitch bias
    assert rigid["pooled_shift_px"] < 0.5 * mp["pooled_shift_px"]
    assert analysis.session_verdict(summary) == "PASS"


def test_rigid_pose_fails_when_rigid_landmarks_move_too() -> None:
    summary = analysis.summarize(synthetic(mp_bias=0.5, rigid_moves=True))
    assert analysis.session_verdict(summary) == "FAIL"


def test_too_few_events_is_inconclusive_and_overall_needs_two_passes() -> None:
    data = synthetic()
    data["blend"][:] = 0.0  # no expression ever visible
    assert analysis.session_verdict(analysis.summarize(data)) == "INCONCLUSIVE"
    assert analysis.verdict(["PASS", "PASS"]) == "PASS"
    assert analysis.verdict(["PASS", "FAIL"]) == "FAIL"
    assert analysis.verdict(["PASS"]) == "INCONCLUSIVE"
    assert analysis.verdict(["PASS", "INCONCLUSIVE"]) == "INCONCLUSIVE"


def test_saved_record_round_trips(tmp_path) -> None:
    data = synthetic()
    path = tmp_path / "s.npz"
    np.savez_compressed(
        path,
        t=data["t"],
        segment=data["segment"].astype(np.int16),
        landmarks=data["landmarks"].astype(np.float32),
        matrix=data["matrix"].astype(np.float32),
        blend=data["blend"].astype(np.float32),
        meta=json.dumps(data["meta"]),
    )
    loaded = analysis.load(path)
    assert loaded["meta"]["screen_size"] == list(SCREEN)
    assert analysis.session_verdict(analysis.summarize(loaded)) == "PASS"


def test_recorder_keeps_the_largest_face_and_fills_missing_with_nan() -> None:
    def face(x0, x1):
        return [
            SimpleNamespace(x=x0 + (x1 - x0) * (i % 2), y=0.2 + 0.4 * (i % 3 == 0), z=0.0)
            for i in range(478)
        ]

    shapes = [
        [SimpleNamespace(category_name="jawOpen", score=0.1)],
        [SimpleNamespace(category_name="jawOpen", score=0.7)],
    ]
    result = SimpleNamespace(
        face_landmarks=[face(0.1, 0.2), face(0.3, 0.9)],
        facial_transformation_matrixes=[np.zeros((4, 4)), np.eye(4)],
        face_blendshapes=shapes,
    )
    landmarks, matrix, blend = record.frame_row(result, 640, 480)
    assert landmarks[1, 0] == pytest.approx(0.9) and np.allclose(matrix, np.eye(4))
    assert blend[list(protocol.BLENDSHAPES).index("jawOpen")] == pytest.approx(0.7)
    empty = record.frame_row(SimpleNamespace(face_landmarks=[]), 640, 480)
    assert all(np.isnan(part).all() for part in empty)
