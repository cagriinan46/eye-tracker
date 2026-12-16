"""UniGaze process for the optional eye control of head mode (Issue #179).

It never opens the camera: 640x480 BGR pictures of the face arrive over a local
socket from the head worker, and only a few gaze numbers go back. No image is stored.
"""

import socket
import sys

import numpy as np

from .wire import receive, send


def main(fd):
    sock = socket.socket(fileno=fd)
    try:
        from .eye_extractor import EyeExtractor, window_camera
        from .gaze_geometry import gaze_features
        from .geometry import camera_parameters

        extractor = EyeExtractor()
        matrix, _ = camera_parameters()
        send(sock, dict(status="ready"))
        while True:
            request, payload = receive(sock)
            if request.get("command") == "close":
                break
            picture = np.frombuffer(payload, np.uint8).reshape(480, 640, 3)
            camera = window_camera(matrix, request["shape"], request["window"])
            row, reason = extractor.process(picture, camera, request["points"])
            features = None if row is None else gaze_features(row)
            if row is not None and features is None:
                reason = "invalid_ray"
            send(sock, dict(status="ok", features=features, reason=reason))
    except (EOFError, BrokenPipeError, ConnectionResetError):
        pass
    except Exception as exc:
        try:
            send(sock, dict(status="error", error=f"{type(exc).__name__}: {exc}"))
        except OSError:
            pass
    finally:
        sock.close()


if __name__ == "__main__":
    main(int(sys.argv[1]))
