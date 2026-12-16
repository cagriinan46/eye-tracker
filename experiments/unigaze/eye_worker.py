"""UniGaze process for the optional eye control of head mode (Issue #179).

It never opens the camera: 640x480 BGR frames arrive over a local socket from the
head worker, and only two gaze angles go back. No image is stored.
"""

import socket
import sys

import numpy as np

from .wire import receive, send


def main(fd):
    sock = socket.socket(fileno=fd)
    pair = None
    try:
        from .desktop_worker import eligible_features
        from .paired import PairedExtractor

        pair = PairedExtractor()
        send(sock, dict(status="ready"))
        frame_id = 0
        while True:
            request, payload = receive(sock)
            if request.get("command") == "close":
                break
            frame = np.frombuffer(payload, np.uint8).reshape(480, 640, 3)
            row = pair.process(frame, frame_id, request["stamp_ns"])
            frame_id += 1
            send(sock, dict(status="ok", features=eligible_features(row)))
    except (EOFError, BrokenPipeError, ConnectionResetError):
        pass
    except Exception as exc:
        try:
            send(sock, dict(status="error", error=f"{type(exc).__name__}: {exc}"))
        except OSError:
            pass
    finally:
        if pair is not None:
            pair.close()
        sock.close()


if __name__ == "__main__":
    main(int(sys.argv[1]))
