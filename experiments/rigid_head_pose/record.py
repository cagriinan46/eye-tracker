"""Guided recording for the rigid-landmark head-pose comparison (Issue #169).

A full-screen window shows a dot at five head poses and one instruction per
segment (neutral, winks, smile, mouth open, brows). Per frame it saves the 478
MediaPipe face landmarks, the facial transformation matrix and a few blendshape
scores to a local ``.npz``. No images are saved. Landmarks describe face shape,
so keep the file in the ignored ``.venv/`` folder and never commit or send it.
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from experiments.rigid_head_pose import protocol
from eye_tracker.vision.camera import OpenCVCameraSource
from validation.real_calibration import open_target_window

DEFAULT_MODEL = Path(".venv/models/face_landmarker.task")
LANDMARKS = 478


def largest_face(faces, width, height):
    """Index of the face whose landmarks span the largest image area."""

    def area(face):
        xs = [p.x * width for p in face]
        ys = [p.y * height for p in face]
        return (max(xs) - min(xs)) * (max(ys) - min(ys))

    return max(range(len(faces)), key=lambda i: area(faces[i]))


def frame_row(result, width, height):
    """(landmarks (478, 3), matrix (4, 4), blendshapes) of the controlling face, NaN if none."""
    landmarks = np.full((LANDMARKS, 3), np.nan, np.float32)
    matrix = np.full((4, 4), np.nan, np.float32)
    blend = np.full(len(protocol.BLENDSHAPES), np.nan, np.float32)
    if not result.face_landmarks:
        return landmarks, matrix, blend
    index = largest_face(result.face_landmarks, width, height)
    face = result.face_landmarks[index]
    count = min(LANDMARKS, len(face))
    landmarks[:count] = [(p.x, p.y, p.z) for p in face[:count]]
    matrices = result.facial_transformation_matrixes or []
    if len(matrices) > index:
        matrix[:] = np.asarray(matrices[index], np.float32)
    shapes = result.face_blendshapes or []
    if len(shapes) > index:
        scores = {c.category_name: c.score for c in shapes[index]}
        blend[:] = [scores.get(name, np.nan) for name in protocol.BLENDSHAPES]
    return landmarks, matrix, blend


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera-index", type=int, required=True)
    parser.add_argument("--screen-size", required=True, help="e.g. 1512x982")
    parser.add_argument("--output", type=Path, required=True, help="a .npz under .venv/")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args(argv)
    if args.output.exists():
        print(f"Refusing to overwrite {args.output}", file=sys.stderr)
        return 1
    if args.output.suffix != ".npz":
        print("Output must be a .npz file", file=sys.stderr)
        return 1
    width, height = (int(v) for v in args.screen_size.lower().split("x"))

    import cv2
    import mediapipe as mp

    vision = mp.tasks.vision
    # Same Face Landmarker settings as the desktop head mode (two faces, largest used).
    detector = vision.FaceLandmarker.create_from_options(
        vision.FaceLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(args.model)),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=2,
            output_face_blendshapes=True,
            output_facial_transformation_matrixes=True,
        )
    )
    source = OpenCVCameraSource(args.camera_index)
    window = "Kafa pozu olcumu - q ile cik"
    rows = {"t": [], "segment": [], "landmarks": [], "matrix": [], "blend": []}
    image_size = None
    started, last_ms, completed = time.monotonic(), -1, False
    started_local = datetime.now().astimezone().isoformat(timespec="seconds")
    steps = protocol.schedule()
    try:
        source.open()
        width, height = open_target_window(cv2, np, window, (width, height))
        for index, (pose, (fx, fy), segment, seconds, text) in enumerate(steps):
            ready_until = time.monotonic() + protocol.READY_SECONDS
            end = None
            while True:
                now = time.monotonic()
                recording = now >= ready_until
                if recording and end is None:
                    end = now + seconds
                if end is not None and now >= end:
                    break
                frame = source.read()
                found = False
                if frame is not None:
                    image = frame.payload
                    image_size = (int(image.shape[1]), int(image.shape[0]))
                    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                    last_ms = max(last_ms + 1, frame.timestamp_ns // 1_000_000)
                    result = detector.detect_for_video(
                        mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), last_ms
                    )
                    landmarks, matrix, blend = frame_row(result, *image_size)
                    found = bool(np.isfinite(landmarks).all())
                    if recording:
                        rows["t"].append(frame.timestamp_ns / 1e9)
                        rows["segment"].append(index)
                        rows["landmarks"].append(landmarks)
                        rows["matrix"].append(matrix)
                        rows["blend"].append(blend)
                canvas = np.full((height, width, 3), 24, dtype=np.uint8)
                centre = (int(fx * width), int(fy * height))
                cv2.circle(canvas, centre, 18, (80, 200, 255), -1)
                cv2.circle(canvas, centre, 4, (20, 20, 20), -1)
                color = (80, 200, 80) if recording else (0, 210, 255)
                cv2.putText(canvas, f"{index + 1}/{len(steps)}", (60, 60), 0, 0.9, (160,) * 3, 2)
                tx = 60 if fx > 0.5 else width // 2 - 200
                cv2.putText(canvas, text, (tx, height // 2), 0, 0.9, (235,) * 3, 2)
                remaining = (end - now) if end else (ready_until - now)
                label = f"Kayit: {remaining:.0f} sn" if recording else "Hazirlan..."
                cv2.putText(canvas, label, (tx, height // 2 + 50), 0, 0.8, color, 2)
                cv2.putText(
                    canvas,
                    "Yuz bulundu" if found else "Yuz bulunamadi",
                    (tx, height // 2 + 95),
                    0,
                    0.7,
                    (80, 200, 80) if found else (60, 60, 230),
                    2,
                )
                cv2.imshow(window, canvas)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    raise KeyboardInterrupt
        completed = True
    except KeyboardInterrupt:
        print("Cancelled; partial record saved.", file=sys.stderr)
    finally:
        source.close()
        detector.close()
        cv2.destroyAllWindows()
        meta = {
            "issue": 169,
            # Sessions A and B (2026-12-01) stored the save time as started_local.
            "started_local": started_local,
            "saved_local": datetime.now().astimezone().isoformat(timespec="seconds"),
            "camera_index": args.camera_index,
            "completed": completed,
            "duration_s": round(time.monotonic() - started, 1),
            "screen_size": [width, height],
            "image_size": list(image_size) if image_size else None,
            "rigid": list(protocol.RIGID),
            "blendshapes": list(protocol.BLENDSHAPES),
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            args.output,
            t=np.asarray(rows["t"], float),
            segment=np.asarray(rows["segment"], np.int16),
            landmarks=np.asarray(rows["landmarks"], np.float32).reshape(-1, LANDMARKS, 3),
            matrix=np.asarray(rows["matrix"], np.float32).reshape(-1, 4, 4),
            blend=np.asarray(rows["blend"], np.float32).reshape(-1, len(protocol.BLENDSHAPES)),
            meta=json.dumps(meta),
        )
        print(f"Saved {len(rows['t'])} frames to {args.output}")
    return 0 if completed else 2


if __name__ == "__main__":
    raise SystemExit(main())
