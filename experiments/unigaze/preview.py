"""Display-only eye crops from the same raw frame as the measured landmarks."""

import base64

import numpy as np


def jpeg_url(cv2, image):
    ok, data = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii") if ok else None


def camera_jpeg_url(cv2, image):
    # Reserve room for base64 expansion and the other fields in the wire header.
    budget = 740_000
    while True:
        for quality in (92, 84, 72, 60, 48):
            ok, data = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
            if not ok:
                return None
            if data.nbytes <= budget:
                return "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii")
        height, width = image.shape[:2]
        image = cv2.resize(
            image, (max(1, width * 3 // 4), max(1, height * 3 // 4)), interpolation=cv2.INTER_AREA
        )


def eye_view(cv2, frame, eyes):
    tiles = []
    for points in eyes or []:
        p = np.asarray(points, float)
        if p.shape not in ((6, 2), (8, 2)) or not np.isfinite(p).all():
            return None
        center = (p.max(axis=0) + p.min(axis=0)) / 2
        width = max(42, 1.85 * (p[:, 0].max() - p[:, 0].min()))
        height = width * 0.60
        lo = np.floor(center - [width / 2, height / 2]).astype(int)
        hi = np.ceil(center + [width / 2, height / 2]).astype(int)
        x0, y0 = np.maximum(lo, 0)
        x1, y1 = np.minimum(hi, [frame.shape[1], frame.shape[0]])
        if x1 <= x0 or y1 <= y0:
            return None
        tile = cv2.resize(frame[y0:y1, x0:x1], (220, 132), interpolation=cv2.INTER_CUBIC)
        tiles.append(tile)
    if len(tiles) != 2:
        return None
    return jpeg_url(cv2, np.concatenate(tiles, axis=1)[:, ::-1])
