"""Offline comparison of head-pose signals during expressions (Issue #169).

Signals per frame, each mapped to screen pixels by its own affine calibration on
the neutral segments of the five poses:

- MP: yaw/pitch of MediaPipe's facial transformation matrix (production pose).
- RIGID: yaw/pitch of the rotation that best aligns the rigid landmarks to their
  centre-pose neutral median (Kabsch), so lids, brows, cheeks and mouth are ignored.
- NOSE: image position of the nose tip (descriptive only).

The metrics and the decision rule are preregistered in this folder's README.
"""

import json
from math import atan2, degrees, sqrt
from pathlib import Path

import numpy as np

from experiments.rigid_head_pose import protocol

SIGNALS = ("MP", "RIGID", "NOSE")
# Amendment 1 (2026-12-01 14:12, before any outcome was computed): winks only.
# Smile and mouth open stayed below their thresholds in session A (library).
PRIMARY = ("wink_right", "wink_left")
EXPRESSIONS = ("wink_right", "wink_left", "smile", "mouth_open", "brows")
SETTLE_SECONDS = 0.5  # skipped at the start of a neutral segment
BASELINE = (-0.6, -0.2)  # seconds relative to an event's first active frame
SHIFT_MARGIN = 0.2  # seconds before the start and after the end of an event
MERGE_GAP_FRAMES = 2
MIN_EVENT_FRAMES = 3
MIN_BASELINE_FRAMES = 5
MIN_EVENTS = 10
SHIFT_RATIO = 0.5  # RIGID pooled shift must be at most this fraction of MP's
JITTER_RATIO = 1.2  # RIGID neutral jitter must be at most this multiple of MP's
VALID_MARGIN = 0.05  # RIGID valid-frame share may be at most this much below MP's


def load(path):
    path = Path(path)
    with np.load(path, allow_pickle=False) as data:
        record = {key: data[key] for key in data.files}
    record["meta"] = json.loads(str(record["meta"]))
    return record


def kabsch(reference, points):
    """Rotation ``R`` minimising ``|R @ reference_i - points_i|`` after centring."""
    a = reference - reference.mean(axis=0)
    b = points - points.mean(axis=0)
    u, _, vt = np.linalg.svd(a.T @ b)
    d = np.sign(np.linalg.det(vt.T @ u.T)) or 1.0
    return vt.T @ np.diag([1.0, 1.0, d]) @ u.T


def euler(rotation):
    """(yaw, pitch) in degrees with the head_pointer ``angle_signal`` convention."""
    r = rotation
    pitch = degrees(atan2(r[2][1], r[2][2]))
    yaw = degrees(atan2(-r[2][0], sqrt(r[0][0] ** 2 + r[1][0] ** 2)))
    return yaw, pitch


def pixels(landmarks, image_size):
    """Normalized MediaPipe landmarks to pixels (z shares the x scale)."""
    width, height = image_size
    return landmarks * np.array([width, height, width], dtype=float)


def segment_names(record):
    names = [(pose, segment) for pose, _, segment, _, _ in protocol.schedule()]
    return [names[int(i)] for i in record["segment"]]


def signals(record):
    """name -> (n, 2) array of raw signal values (NaN where unavailable)."""
    n = len(record["t"])
    out = {name: np.full((n, 2), np.nan) for name in SIGNALS}
    names = segment_names(record)
    points = pixels(record["landmarks"].astype(float), record["meta"]["image_size"])
    rigid = list(protocol.RIGID)
    reference_rows = [
        i
        for i, (pose, segment) in enumerate(names)
        if pose == "centre" and segment == "neutral" and np.isfinite(points[i, rigid]).all()
    ]
    reference = np.median(points[reference_rows][:, rigid], axis=0) if reference_rows else None
    for i in range(n):
        matrix = record["matrix"][i]
        if np.isfinite(matrix).all():
            out["MP"][i] = euler(matrix[:3, :3])
        if reference is not None and np.isfinite(points[i, rigid]).all():
            out["RIGID"][i] = euler(kabsch(reference, points[i, rigid]))
        nose = record["landmarks"][i, protocol.NOSE_TIP, :2]
        if np.isfinite(nose).all():
            out["NOSE"][i] = nose
    return out


def neutral_rows(record, pose):
    names = segment_names(record)
    t = record["t"]
    rows = [i for i, name in enumerate(names) if name == (pose, "neutral")]
    if not rows:
        return []
    return [i for i in rows if t[i] >= t[rows[0]] + SETTLE_SECONDS]


def calibrate(values, record):
    """Affine map of one signal to screen pixels from the five neutral medians."""
    width, height = record["meta"]["screen_size"]
    sources, targets = [], []
    for pose, (fx, fy) in protocol.POSES:
        rows = [i for i in neutral_rows(record, pose) if np.isfinite(values[i]).all()]
        if rows:
            sources.append(np.median(values[rows], axis=0))
            targets.append((fx * width, fy * height))
    if len(sources) < 4:
        return None, None
    design = np.hstack([np.asarray(sources), np.ones((len(sources), 1))])
    target = np.asarray(targets, float)
    transform, *_ = np.linalg.lstsq(design, target, rcond=None)
    residual = float(np.sqrt(np.mean(np.sum((design @ transform - target) ** 2, axis=1))))
    return transform, residual


def apply(transform, values):
    return np.hstack([values, np.ones((len(values), 1))]) @ transform


def active(record, expression):
    """Per-frame bool: the instructed expression is visibly on (frozen thresholds)."""
    names = list(protocol.BLENDSHAPES)
    b = record["blend"]
    left, right = b[:, names.index("eyeBlinkLeft")], b[:, names.index("eyeBlinkRight")]
    if expression == "wink_right":
        return (right >= 0.45) & (right > left)
    if expression == "wink_left":
        return (left >= 0.45) & (left > right)
    if expression == "smile":
        smile = (b[:, names.index("mouthSmileLeft")] + b[:, names.index("mouthSmileRight")]) / 2
        return smile >= 0.5
    if expression == "mouth_open":
        return b[:, names.index("jawOpen")] >= 0.5
    if expression == "brows":
        return b[:, names.index("browInnerUp")] >= 0.6
    raise ValueError(expression)


def events(record):
    """(expression, pose, first row, last row) of each expression run in its segment."""
    names = segment_names(record)
    found = []
    for expression in EXPRESSIONS:
        on = np.nan_to_num(active(record, expression).astype(float)) > 0
        run = None
        gap = 0
        for i, (pose, segment) in enumerate(names):
            inside = segment == expression and on[i]
            if inside:
                if run is None:
                    run = [pose, i, i]
                run[2], gap = i, 0
            elif run is not None:
                gap += 1
                if gap > MERGE_GAP_FRAMES or segment != expression:
                    if run[2] - run[1] + 1 >= MIN_EVENT_FRAMES:
                        found.append((expression, run[0], run[1], run[2]))
                    run, gap = None, 0
        if run is not None and run[2] - run[1] + 1 >= MIN_EVENT_FRAMES:
            found.append((expression, run[0], run[1], run[2]))
    return found


def shift(positions, t, first, last):
    """Largest distance (px) from the pre-event baseline, or None without a baseline."""
    start = t[first]
    base = (t >= start + BASELINE[0]) & (t <= start + BASELINE[1])
    base &= np.isfinite(positions).all(axis=1)
    if base.sum() < MIN_BASELINE_FRAMES:
        return None
    origin = np.median(positions[base], axis=0)
    window = (t >= start - SHIFT_MARGIN) & (t <= t[last] + SHIFT_MARGIN)
    window &= np.isfinite(positions).all(axis=1)
    if not window.any():
        return None
    return float(np.max(np.linalg.norm(positions[window] - origin, axis=1)))


def jitter(positions, record):
    """Median over poses of the RMS distance from the neutral segment's median (px)."""
    values = []
    for pose, _ in protocol.POSES:
        rows = [i for i in neutral_rows(record, pose) if np.isfinite(positions[i]).all()]
        if len(rows) >= MIN_BASELINE_FRAMES:
            p = positions[rows]
            values.append(float(np.sqrt(np.mean(np.sum((p - np.median(p, axis=0)) ** 2, 1)))))
    return float(np.median(values)) if values else None


def summarize(record):
    raw = signals(record)
    found = events(record)
    t = record["t"].astype(float)
    summary = {"events": len(found), "signals": {}}
    for name in SIGNALS:
        transform, residual = calibrate(raw[name], record)
        entry = {"valid": float(np.isfinite(raw[name]).all(axis=1).mean())}
        if transform is None:
            summary["signals"][name] = entry | {"calibrated": False}
            continue
        positions = apply(transform, raw[name])
        shifts = {}
        for expression, pose, first, last in found:
            value = shift(positions, t, first, last)
            if value is not None:
                shifts.setdefault(expression, []).append((pose, value))
        pooled = [v for e in PRIMARY for _, v in shifts.get(e, [])]
        entry |= {
            "calibrated": True,
            "calibration_rms_px": residual,
            "jitter_px": jitter(positions, record),
            "pooled_events": len(pooled),
            "pooled_shift_px": float(np.median(pooled)) if pooled else None,
            "by_expression": {e: float(np.median([v for _, v in shifts[e]])) for e in shifts},
            "by_expression_pose": {
                f"{e}/{pose}": float(np.median([v for p, v in shifts[e] if p == pose]))
                for e in shifts
                for pose in {p for p, _ in shifts[e]}
            },
        }
        summary["signals"][name] = entry
    return summary


def session_verdict(summary):
    """PASS, FAIL or INCONCLUSIVE for one session by the preregistered rule."""
    mp, rigid = summary["signals"]["MP"], summary["signals"]["RIGID"]
    if not mp.get("calibrated") or mp.get("pooled_events", 0) < MIN_EVENTS:
        return "INCONCLUSIVE"
    if not rigid.get("calibrated") or rigid.get("pooled_shift_px") is None:
        return "FAIL"
    if rigid["pooled_events"] < MIN_EVENTS or mp["pooled_shift_px"] is None:
        return "INCONCLUSIVE"
    ok = (
        rigid["pooled_shift_px"] <= SHIFT_RATIO * mp["pooled_shift_px"]
        and rigid["jitter_px"] is not None
        and mp["jitter_px"] is not None
        and rigid["jitter_px"] <= JITTER_RATIO * mp["jitter_px"]
        and rigid["valid"] >= mp["valid"] - VALID_MARGIN
    )
    return "PASS" if ok else "FAIL"


def verdict(verdicts):
    """Overall: PASS only if every required session passes."""
    if len(verdicts) < protocol.SESSIONS_REQUIRED or "INCONCLUSIVE" in verdicts:
        return "INCONCLUSIVE"
    return "PASS" if all(v == "PASS" for v in verdicts) else "FAIL"


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="+", type=Path)
    args = parser.parse_args(argv)
    verdicts = []
    for path in args.records:
        summary = summarize(load(path))
        summary["verdict"] = session_verdict(summary)
        verdicts.append(summary["verdict"])
        print(path.name, json.dumps(summary, indent=1))
    print("OVERALL", verdict(verdicts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
