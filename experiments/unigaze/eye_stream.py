"""Runs UniGaze beside the head pointer without delaying it (Issue #179).

The object exists only while the user's eye-control setting is on. Its thread owns
the UniGaze process, hands it the newest frame the head pointer has seen, with the
face found there, and keeps the results. A slow gaze model never holds up a head frame.
"""

import os
import socket
import subprocess
import threading
from collections import Counter, deque

import numpy as np

from .eye_extractor import FACE_POINTS, HEIGHT, WIDTH, FaceWindow
from .settings import PYTHON, ROOT, validate_assets
from .wire import receive, send

START_TIMEOUT = 120
FRAME_TIMEOUT = 15


def face_picture(cv2, frame, landmarks, window):
    """The 640x480 picture around the face and what the gaze process needs with it."""
    height, width = frame.shape[:2]
    points = np.array([[p.x * width, p.y * height] for p in landmarks[:FACE_POINTS]], float)
    if points.shape != (FACE_POINTS, 2) or not np.isfinite(points).all():
        return None
    left, top, w, h = window.update(frame.shape, points)
    picture = cv2.resize(
        frame[top : top + h, left : left + w], (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA
    )
    points = (points - [left, top]) * [WIDTH / w, HEIGHT / h]
    details = dict(shape=[height, width], window=[left, top, w, h], points=points.round(2).tolist())
    return picture, details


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
    def __init__(self, cv2, start=spawn):
        self.cv2, self.start_worker = cv2, start
        self.window = FaceWindow()
        self.fresh = threading.Condition()
        self.latest = None  # (capture time ns, frame, landmarks or None)
        self.status, self.error = "loading", None
        self.stop = threading.Event()
        self.running = threading.Event()
        self.lock = threading.Lock()
        self.results = deque(maxlen=32)  # (capture time s, gaze features or None)
        self.reasons = Counter()
        self.thread = threading.Thread(target=self._run, name="eye-assist", daemon=True)
        self.thread.start()

    def offer(self, stamp_ns, frame, landmarks):
        """The head pointer's newest frame; only the latest one is kept."""
        if self.running.is_set():
            with self.fresh:
                self.latest = (stamp_ns, frame, landmarks)
                self.fresh.notify()

    def _take(self):
        with self.fresh:
            if self.latest is None:
                self.fresh.wait(0.1)
            latest, self.latest = self.latest, None
        return latest

    def run(self, active):
        """Infer only while gaze is needed; the loaded model idles otherwise."""
        if active:
            self.running.set()
        else:
            self.running.clear()
            with self.fresh:
                self.latest = None
            with self.lock:
                self.results.clear()

    def drain(self):
        with self.lock:
            values = list(self.results)
            self.results.clear()
        return values

    def drain_reasons(self):
        """How often each outcome happened, for the diagnostics log."""
        with self.lock:
            values = dict(self.reasons)
            self.reasons.clear()
        return values

    def _gaze(self, sock, stamp, frame, landmarks):
        sent = None
        if landmarks is not None:
            sent = face_picture(self.cv2, frame, landmarks, self.window)
        if sent is None:
            return None, "no_face"
        picture, details = sent
        send(sock, dict(details, stamp_ns=stamp), picture.tobytes())
        reply, _ = receive(sock, cancelled=self.stop.is_set, timeout=FRAME_TIMEOUT)
        if reply.get("status") != "ok":
            raise RuntimeError(reply.get("error", "UniGaze işlem hatası"))
        return reply["features"], reply["reason"]

    def _run(self):
        worker = sock = None
        try:
            worker, sock = self.start_worker()
            ready, _ = receive(sock, cancelled=self.stop.is_set, timeout=START_TIMEOUT)
            if ready.get("status") != "ready":
                raise RuntimeError(ready.get("error", "UniGaze başlatılamadı"))
            self.status = "ready"
            while not self.stop.is_set():
                if not self.running.wait(0.1) or self.stop.is_set():
                    continue
                latest = self._take()
                if latest is None:
                    continue
                features, reason = self._gaze(sock, *latest)
                with self.lock:
                    if self.running.is_set():
                        self.results.append((latest[0] / 1e9, features))
                        self.reasons[reason] += 1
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
