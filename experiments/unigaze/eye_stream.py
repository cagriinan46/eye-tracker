"""Runs UniGaze beside the head pointer without delaying it (Issue #179).

The object exists only while the user's eye-control setting is on. Its thread owns
the UniGaze process, hands it the newest camera frame and keeps the results, so a
slow gaze model never holds up a head frame.
"""

import os
import socket
import subprocess
import threading
from collections import deque

from .settings import PYTHON, ROOT, validate_assets
from .wire import receive, send

START_TIMEOUT = 120
FRAME_TIMEOUT = 15


def gaze_frame(cv2, frame):
    """The centre 4:3 part of a camera frame as the 640x480 image UniGaze expects."""
    height, width = frame.shape[:2]
    if (width, height) == (640, 480):
        return frame
    if width * 3 > height * 4:
        crop = height * 4 // 3
        left = (width - crop) // 2
        frame = frame[:, left : left + crop]
    elif width * 3 < height * 4:
        crop = width * 3 // 4
        top = (height - crop) // 2
        frame = frame[top : top + crop]
    return cv2.resize(frame, (640, 480), interpolation=cv2.INTER_AREA)


def spawn():
    """Start the UniGaze process; returns ``(process, socket)``."""
    validate_assets()
    sock, child = socket.socketpair()
    try:
        worker = subprocess.Popen(
            [str(PYTHON), "-m", "experiments.unigaze.eye_worker", str(child.fileno())],
            pass_fds=(child.fileno(),),
            cwd=ROOT,
            env=dict(
                os.environ,
                PYTHONPATH=str(ROOT / "src") + os.pathsep + str(ROOT),
                PYTHONDONTWRITEBYTECODE="1",
                HF_HUB_OFFLINE="1",
            ),
            stdout=subprocess.DEVNULL,
        )
    except BaseException:
        sock.close()
        raise
    finally:
        child.close()
    return worker, sock


class EyeStream:
    def __init__(self, camera, cv2, start=spawn):
        self.camera, self.cv2, self.start_worker = camera, cv2, start
        self.status, self.error = "loading", None
        self.stop = threading.Event()
        self.running = threading.Event()
        self.lock = threading.Lock()
        self.results = deque(maxlen=32)  # (capture time s, gaze features or None)
        self.thread = threading.Thread(target=self._run, name="eye-assist", daemon=True)
        self.thread.start()

    def run(self, active):
        """Infer only while gaze is needed; the loaded model idles otherwise."""
        if active:
            self.running.set()
        else:
            self.running.clear()
            with self.lock:
                self.results.clear()

    def drain(self):
        with self.lock:
            values = list(self.results)
            self.results.clear()
        return values

    def _run(self):
        worker = sock = None
        try:
            worker, sock = self.start_worker()
            ready, _ = receive(sock, cancelled=self.stop.is_set, timeout=START_TIMEOUT)
            if ready.get("status") != "ready":
                raise RuntimeError(ready.get("error", "UniGaze başlatılamadı"))
            self.status = "ready"
            sequence = -1
            while not self.stop.is_set():
                if not self.running.wait(0.1) or self.stop.is_set():
                    continue
                sequence, stamp, frame = self.camera.read_after(sequence)
                send(sock, dict(stamp_ns=stamp), gaze_frame(self.cv2, frame).tobytes())
                reply, _ = receive(sock, cancelled=self.stop.is_set, timeout=FRAME_TIMEOUT)
                if reply.get("status") != "ok":
                    raise RuntimeError(reply.get("error", "UniGaze işlem hatası"))
                with self.lock:
                    if self.running.is_set():
                        self.results.append((stamp / 1e9, reply["features"]))
        except InterruptedError:
            pass  # switched off
        except Exception as exc:
            # The head pointer must keep working without the gaze model.
            if not self.stop.is_set():
                self.error = str(exc) or type(exc).__name__
                self.status = "error"
        finally:
            if sock is not None:
                sock.close()  # the worker and its vision child exit on EOF
            if worker is not None:
                worker.terminate()
                try:
                    worker.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    worker.kill()
                    worker.wait()

    def close(self, timeout=0.0):
        """Stop without blocking the head pointer; the thread ends the process."""
        self.stop.set()
        self.running.set()
        self.thread.join(timeout=timeout)
