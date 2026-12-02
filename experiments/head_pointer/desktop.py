"""Head-cursor pieces for the desktop demo worker (Issue #160).

The worker owns the camera; this module turns one BGR frame into the RAY signal
(Issue #156 winner) plus eye landmarks for blink detection, and provides the
#158 point filter and a recentrable mapping. No GUI or OS dependency.
"""

from pathlib import Path

import numpy as np

from experiments.head_pointer.pointer import OneEuroFilter2D
from experiments.head_pointer.signals import NOSE_TIP, ray_signal
from experiments.head_pointer_tuning.protocol import BY_NAME

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = ROOT / ".venv/models/face_landmarker.task"
# MediaPipe Face Mesh points in the dlib 36-47 order used by the existing eye
# closure code: corner, upper outer, upper inner, corner, lower inner, lower outer.
EYE_INDICES = ((33, 160, 158, 133, 153, 144), (362, 385, 387, 263, 373, 380))
PREVIEW_LANDMARK_INDICES = (
    10,
    109,
    338,
    127,
    356,
    234,
    454,
    172,
    397,
    148,
    377,
    152,  # face outline
    70,
    63,
    105,
    107,
    336,
    334,
    293,
    300,  # eyebrows
    *EYE_INDICES[0],
    *EYE_INDICES[1],
    168,
    6,
    NOSE_TIP,
    98,
    327,  # nose
    61,
    37,
    0,
    267,
    291,
    314,
    17,
    84,  # lips
)
FILTER = BY_NAME["STEADY"]  # Issue #158 frozen-rule outcome
# Head-cursor signals (Issue #160): RAY is the #156 winner; NOSE (nose-tip image
# position) shifted about half as much during winks in the #169 sessions.
HEAD_SIGNALS = ("ray", "nose")
NOMINAL_PIXELS = 1500.0  # One Euro constants are in pixels; normalized points are scaled


def largest_face(faces, width, height) -> int:
    """Index of the face whose landmarks span the largest image area.

    The person controlling the computer sits closest to the camera, so their face
    is the largest; a bystander further back never steers the cursor or clicks.
    """

    def area(face):
        xs = [point.x * width for point in face]
        ys = [point.y * height for point in face]
        return (max(xs) - min(xs)) * (max(ys) - min(ys))

    return max(range(len(faces)), key=lambda i: area(faces[i]))


def eye_opening(eyes) -> list[float] | None:
    """Per-eye opening ratio (mean lid gap / width), as in the MPIIFaceGaze engine."""
    points = np.asarray(eyes, float)
    if points.shape != (2, 6, 2) or not np.isfinite(points).all():
        return None
    widths = np.linalg.norm(points[:, 0] - points[:, 3], axis=1)
    gaps = np.linalg.norm(points[:, 1] - points[:, 5], axis=1) + np.linalg.norm(
        points[:, 2] - points[:, 4], axis=1
    )
    return (gaps / (2 * np.maximum(widths, 1e-8))).tolist()


def inference_frame_size(width, height):
    """Keep the tracking input bounded and preserve the camera's aspect ratio."""
    scale = min(1, 640 / width, 480 / height)
    return max(1, round(width * scale)), max(1, round(height * scale))


def mirrored_preview_points(landmarks):
    """Show a sparse set of landmarks on the mirrored camera preview."""
    if landmarks is None:
        return []
    points = (landmarks[index] for index in PREVIEW_LANDMARK_INDICES if index < len(landmarks))
    return [
        [round(1 - point.x, 4), round(point.y, 4)]
        for point in points
        if 0 <= point.x <= 1 and 0 <= point.y <= 1
    ]


class HeadLandmarks:
    """MediaPipe Face Landmarker (VIDEO mode) with the transformation matrix."""

    def __init__(
        self, model_path: Path = DEFAULT_MODEL, blendshapes: bool = False, signal: str = "ray"
    ) -> None:
        """``blendshapes``: also produce the face-gesture scores (one landmarker per frame).

        Then up to two faces are found, and both the head signal and the gesture
        scores come from the controlling (largest) face only. ``signal`` is the
        pointer feature: ``"ray"`` (head forward axis) or ``"nose"`` (nose tip).
        """
        if signal not in HEAD_SIGNALS:
            raise ValueError(f"Unknown head signal: {signal}")
        import cv2
        import mediapipe

        if not Path(model_path).is_file():
            raise RuntimeError(f"Face Landmarker modeli bulunamadı: {model_path}")
        self.cv2, self.mp = cv2, mediapipe
        vision = mediapipe.tasks.vision
        options = vision.FaceLandmarkerOptions(
            base_options=mediapipe.tasks.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=2 if blendshapes else 1,
            output_facial_transformation_matrixes=signal == "ray",
            output_face_blendshapes=blendshapes,
        )
        self.detector = vision.FaceLandmarker.create_from_options(options)
        self.last_ms = -1
        self.blendshapes = blendshapes
        self.signal = signal
        self.last_blendshapes = None  # (captured_ns, face_blendshapes) of the last frame
        self.last_landmarks = None
        self.provenance = dict(
            signal="RAY (Issue #156)" if signal == "ray" else "NOSE (Issue #169 exploratory)",
            mediapipe=mediapipe.__version__,
            face_model=str(Path(model_path).name),
            blendshapes=blendshapes,
        )

    def observe(self, frame, captured_ns):
        height, width = frame.shape[:2]
        size = inference_frame_size(width, height)
        if size != (width, height):
            frame = self.cv2.resize(frame, size, interpolation=self.cv2.INTER_AREA)
        rgb = self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2RGB)
        stamp = max(self.last_ms + 1, captured_ns // 1_000_000)
        self.last_ms = stamp
        result = self.detector.detect_for_video(
            self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb), stamp
        )
        if self.blendshapes:
            self.last_blendshapes = (captured_ns, [])
        if not result.face_landmarks:
            self.last_landmarks = None
            return None, None, "no_face"
        index = largest_face(result.face_landmarks, width, height)
        shapes = result.face_blendshapes or []
        if self.blendshapes and len(shapes) > index:
            self.last_blendshapes = (captured_ns, [shapes[index]])
        landmarks = self.last_landmarks = result.face_landmarks[index]
        eyes = [[[landmarks[i].x * width, landmarks[i].y * height] for i in e] for e in EYE_INDICES]
        if self.signal == "nose":
            tip = landmarks[NOSE_TIP]
            return [float(tip.x), float(tip.y)], eyes, "valid"
        matrices = result.facial_transformation_matrixes or []
        ray = ray_signal(matrices[index]) if len(matrices) > index else None
        if ray is None:
            return None, eyes, "invalid_head_pose"
        return [float(ray[0]), float(ray[1])], eyes, "valid"

    def close(self) -> None:
        if self.detector is not None:
            self.detector.close()
            self.detector = None


class RecentredMapping:
    """A fitted mapping plus an offset; ``recentre`` puts the last input on the centre."""

    def __init__(self, mapping) -> None:
        self.mapping = mapping
        self.offset = np.zeros(2)
        self.last = None

    @property
    def weights(self):
        return self.mapping.weights

    def fit(self, x, y):
        self.mapping.fit(x, y)
        self.offset = np.zeros(2)
        self.last = None
        return self

    def predict(self, x):
        mapped = np.asarray(self.mapping.predict(x), float)
        self.last = mapped
        return mapped + self.offset

    def recentre(self) -> bool:
        if self.weights is None or self.last is None:
            return False
        self.offset = np.array([0.5, 0.5]) - self.last
        return True


class HeadFilter:
    """The #158 One Euro filter with the StreamFilter interface (value, lag)."""

    def __init__(self) -> None:
        self.filter = OneEuroFilter2D(FILTER.min_cutoff, FILTER.beta)

    def reset(self) -> None:
        self.filter.reset()

    def update(self, value, timestamp_ns):
        if value is None or np.asarray(value).shape != (2,) or not np.isfinite(value).all():
            self.reset()
            return None, None
        scaled = (value[0] * NOMINAL_PIXELS, value[1] * NOMINAL_PIXELS)
        x, y = self.filter.update(timestamp_ns / 1e9, scaled)
        return [x / NOMINAL_PIXELS, y / NOMINAL_PIXELS], None
