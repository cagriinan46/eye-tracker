"""UniGaze for eye control: the head pointer says where the face is (Issue #179).

``PairedExtractor`` searches the face again in a small fixed picture, with two extra
models. Eye control lost the gaze completely when the user sat off-centre or farther
away. Here the picture follows the face, found by the head pointer in the full
camera frame, and the camera matrix follows the picture, so the geometry is the same.
"""

import numpy as np

WIDTH, HEIGHT = 640, 480
FACE_POINTS = 468
WINDOW_FACES = 2.4  # window height in face heights
MIN_WINDOW_HEIGHT = 240
KEEP_SCALE = (0.75, 1.3)  # the window stays until the face needs a different one
KEEP_MARGIN = 0.12
MIN_OVERLAP = 0.3
MIN_EYE_OPEN = 0.1
EYE_GAPS = ((263, 362, 386, 374), (33, 133, 159, 145))


class FaceWindow:
    """A 4:3 part of the frame around the face, steady while the face moves a little."""

    def __init__(self):
        self.window = None  # left, top, width, height in frame pixels
        self.shape = None

    def update(self, shape, points):
        height, width = shape[:2]
        low, high = points.min(0), points.max(0)
        face = float(max(high[1] - low[1], high[0] - low[0]))
        limit = min(height, width * 3 // 4)
        wanted = int(np.clip(WINDOW_FACES * face, min(MIN_WINDOW_HEIGHT, limit), limit)) // 3 * 3
        if self.shape == (height, width) and self._fits(low, high, wanted):
            return self.window
        w, h = wanted * 4 // 3, wanted
        centre = (low + high) / 2
        left = int(np.clip(round(centre[0] - w / 2), 0, width - w))
        top = int(np.clip(round(centre[1] - h / 2), 0, height - h))
        self.window, self.shape = (left, top, w, h), (height, width)
        return self.window

    def _fits(self, low, high, wanted):
        left, top, w, h = self.window
        if not KEEP_SCALE[0] <= wanted / h <= KEEP_SCALE[1]:
            return False
        frame_h, frame_w = self.shape
        # A side that already touches the frame edge cannot give more room.
        return (
            (low[0] - left >= KEEP_MARGIN * w or left == 0)
            and (low[1] - top >= KEEP_MARGIN * h or top == 0)
            and (left + w - high[0] >= KEEP_MARGIN * w or left + w == frame_w)
            and (top + h - high[1] >= KEEP_MARGIN * h or top + h == frame_h)
        )


def window_camera(matrix, shape, window):
    """Camera matrix of ``window`` scaled to 640x480.

    ``matrix`` describes the centre 4:3 part of the frame scaled to 640x480.
    """
    height, width = shape[:2]
    full_w, full_h = (height * 4 / 3, height) if width * 3 > height * 4 else (width, width * 3 / 4)
    left, top, w, h = window
    a = full_w / w
    moved = np.array(matrix, float)
    moved[0, 0] *= a
    moved[1, 1] *= a
    moved[0, 2] = a * moved[0, 2] + ((width - full_w) / 2 - left) * WIDTH / w
    moved[1, 2] = a * moved[1, 2] + ((height - full_h) / 2 - top) * HEIGHT / h
    return moved


def eye_gaps(points):
    return [
        float(
            np.linalg.norm(points[u] - points[d]) / max(np.linalg.norm(points[a] - points[b]), 1e-6)
        )
        for a, b, u, d in EYE_GAPS
    ]


def overlap(a, b):
    """Intersection over union of the bounding boxes of two point sets."""
    low, high = np.maximum(a.min(0), b.min(0)), np.minimum(a.max(0), b.max(0))
    shared = np.prod(np.maximum(high - low, 0))
    total = np.prod(np.ptp(a, axis=0)) + np.prod(np.ptp(b, axis=0)) - shared
    return float(shared / total) if total > 0 else 0.0


def matching_face(faces, points):
    """The 68-point face that is the head pointer's face, or None."""
    best, best_overlap = None, MIN_OVERLAP
    for face in faces if faces is not None else ():
        face = np.asarray(face, float)
        if face.shape != (68, 2) or not np.isfinite(face).all():
            continue
        value = overlap(face, points)
        if value >= best_overlap:
            best, best_overlap = face, value
    return best


class EyeExtractor:
    def __init__(self):
        from .adapter import Candidate

        self.candidate = Candidate()

    def process(self, picture, matrix, points):
        """``picture``: 640x480 BGR window, ``points``: its 468 MediaPipe points in pixels.

        Returns ``(row or None, reason)`` with the keys ``gaze_features`` reads.
        """
        import cv2
        import torch

        from . import geometry

        points = np.asarray(points, float)
        if points.shape != (FACE_POINTS, 2) or not np.isfinite(points).all():
            return None, "no_face"
        if min(eye_gaps(points)) < MIN_EYE_OPEN:
            return None, "eyes_closed"
        matrix = np.asarray(matrix, float)
        camera = (matrix, geometry.camera_parameters()[1])
        corrected = geometry.prepare_frame(picture, camera)
        expected = cv2.undistortPoints(points[:, None, :], *camera, P=matrix).reshape(-1, 2)
        small = cv2.resize(corrected, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        with torch.inference_mode():
            faces = self.candidate.detector.get_landmarks_from_image(
                cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
            )
            face = matching_face([np.asarray(f, float) / 0.5 for f in faces or ()], expected)
            if face is None:
                return None, "face_not_matched"
            prepared = geometry.normalize_frame(corrected, face, camera)
            if prepared is None:
                return None, "invalid_geometry"
            patch, rotation, detail = prepared
            tensor = geometry.tensor_from_patch(patch).to(self.candidate.device)
            angles = self.candidate.model(tensor)["pred_gaze"].cpu().numpy()[0]
        vector, camera_angles = geometry.denormalize(angles, rotation)
        if not np.isfinite(camera_angles).all():
            return None, "nonfinite_output"
        return dict(
            unigaze_angles=camera_angles.tolist(),
            unigaze_vector=vector.tolist(),
            unigaze_head_rotation=detail["hr"].ravel().tolist(),
            unigaze_face_center=detail["center"].ravel().tolist(),
        ), "valid"
