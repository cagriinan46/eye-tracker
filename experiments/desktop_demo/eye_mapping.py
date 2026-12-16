"""Personal gaze mapping for a head that moves (Issue #179).

Two calibration rounds show the same 13 points. In the nose round the head turns to
each point; in the eye round it rests and only the eyes move. Fitting both together
teaches the mapping what a head turn does to the gaze estimate.
"""

import numpy as np

from experiments.unigaze.mapping import Ridge

FEATURES = 6  # see experiments.unigaze.gaze_geometry.gaze_features
RAY = slice(0, 2)  # gaze ray only
USED = slice(0, 4)  # gaze ray and head angles
ANGLES = slice(4, 6)  # the first version's features, for the comparison only
NOSE_ROUND_SAMPLES = 10
MIN_POINT_SAMPLES = 4
MIN_NOSE_POINTS = 9
# In the nose round someone may not look at the dot; such points are left out.
MAX_NOSE_ERROR = 0.3


def errors(model, x, y):
    return np.array([np.linalg.norm(model.predict(a) - b) for a, b in zip(x, y, strict=True)])


class EyeMapping:
    def __init__(self):
        self.model = self.low = self.high = None
        self.columns = USED
        self.report = {}

    def fit(self, x, y, nose_round=None):
        """``x, y``: eye round. ``nose_round``: ``{target: [features, ...]}``."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        nose_x, nose_y, dropped = self._usable(x, y, nose_round or {})
        both = len(nose_x) > 0
        # Without head turns in the data the head angles cannot be learned, and noisy
        # head angles can do more harm than good: the left-out points decide.
        comparison = self._turned_head_errors(x, y, nose_x, nose_y) if both else {}
        with_head = both and comparison["ray_head"] < comparison["ray"]
        self.columns = USED if with_head else RAY
        all_x, all_y = (np.r_[x, nose_x], np.r_[y, nose_y]) if both else (x, y)
        self.model = Ridge(standardize=True).fit(all_x[:, self.columns], all_y)
        self.low = all_x[:, self.columns].min(0)
        self.high = all_x[:, self.columns].max(0)
        self.report = dict(
            fit_normalized=float(errors(self.model, all_x[:, self.columns], all_y).mean()),
            nose_round_points=len(np.unique(nose_y, axis=0)) if both else 0,
            nose_round_points_dropped=dropped,
            uses_head_angles=bool(with_head),
            **{f"turned_head_{name}": value for name, value in comparison.items()},
        )
        return self

    def _usable(self, x, y, nose_round):
        ray = Ridge(standardize=True).fit(x[:, :2], y)
        kept, dropped = [], 0
        for target, rows in nose_round.items():
            rows = np.asarray(rows, float)
            if len(rows) < MIN_POINT_SAMPLES:
                dropped += 1
                continue
            rows = rows[
                np.linspace(0, len(rows) - 1, min(len(rows), NOSE_ROUND_SAMPLES), dtype=int)
            ]
            middle = np.median(rows, axis=0)
            if np.linalg.norm(ray.predict(middle[:2]) - target) > MAX_NOSE_ERROR:
                dropped += 1
                continue
            kept += [(row, target) for row in rows]
        if len({target for _, target in kept}) < MIN_NOSE_POINTS:
            return np.empty((0, FEATURES)), np.empty((0, 2)), dropped
        return np.array([row for row, _ in kept]), np.array([t for _, t in kept], float), dropped

    def _turned_head_errors(self, x, y, nose_x, nose_y):
        """Mean normalized error with a turned head, at points left out of each fit.

        ``angles`` is the first version: gaze angles fitted on the eye round alone.
        """
        result = dict(ray_head=[], ray=[], angles=[])
        for target in np.unique(nose_y, axis=0):
            test = np.all(nose_y == target, axis=1)
            keep, keep_eye = ~test, ~np.all(np.isclose(y, target), axis=1)
            both_x, both_y = np.r_[x[keep_eye], nose_x[keep]], np.r_[y[keep_eye], nose_y[keep]]
            for name, columns, fit_x, fit_y in (
                ("ray_head", USED, both_x, both_y),
                ("ray", RAY, both_x, both_y),
                ("angles", ANGLES, x[keep_eye], y[keep_eye]),
            ):
                model = Ridge(standardize=True).fit(fit_x[:, columns], fit_y)
                result[name].append(errors(model, nose_x[test][:, columns], nose_y[test]).mean())
        return {name: float(np.mean(values)) for name, values in result.items()}

    def predict(self, features):
        values = np.asarray(features, float)[self.columns].copy()
        # Head angles outside the calibrated range are not extrapolated.
        values[2:] = np.clip(values[2:], self.low[2:], self.high[2:])
        return self.model.predict(values)
