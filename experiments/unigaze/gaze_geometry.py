"""Gaze features that stay valid when the head moves (Issue #179).

Gaze angles alone say where the eyes point, not from where, so moving the head
shifts the gaze point although the angles stay the same. The replay in
``experiments/comfortable_gaze`` measured 330 px mean error after a sideways shift
with angles and 59 px with the gaze ray used here.
"""

import numpy as np

MIN_FORWARD = 0.2  # rejects rays nearly parallel to the camera plane


def plane_point(origin, direction):
    """Where the line through ``origin`` meets the camera plane (z = 0), or None.

    Only the line matters: UniGaze's vector points away from the camera (+z).
    """
    origin, direction = np.asarray(origin, float), np.asarray(direction, float)
    if origin.shape != (3,) or direction.shape != (3,) or origin[2] <= 0:
        return None
    if not abs(direction[2]) > MIN_FORWARD:
        return None
    point = origin - origin[2] / direction[2] * direction
    return point[:2] if np.isfinite(point).all() else None


def rotation_matrix(vector):
    """Rodrigues rotation vector to matrix."""
    vector = np.asarray(vector, float)
    angle = np.linalg.norm(vector)
    if angle < 1e-12:
        return np.eye(3)
    x, y, z = vector / angle
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k)


def gaze_features(row):
    """``[ray x, ray y, head yaw, head pitch, gaze pitch, gaze yaw]`` or None.

    Ray: the gaze point on the camera plane, in face-model units. Head angles let the
    personal fit remove the part of the model's error that follows the head pose. The
    last two are the plain model angles, kept for comparison only.
    """
    ray = plane_point(row["unigaze_face_center"], row["unigaze_vector"])
    if ray is None:
        return None
    # The sign of the face's own z axis does not matter; its tilt against the view does.
    forward = rotation_matrix(row["unigaze_head_rotation"])[:, 2]
    if forward[2] > 0:
        forward = -forward
    head = [np.arctan2(forward[0], -forward[2]), np.arcsin(np.clip(forward[1], -1, 1))]
    values = np.r_[ray, head, row["unigaze_angles"]]
    return values.tolist() if np.isfinite(values).all() else None
