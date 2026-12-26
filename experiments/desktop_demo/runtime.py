"""Serialized desktop bridge with a single owner for camera/model resources."""

import hashlib
import json
import logging
import math
import queue
import sys
import threading
import time
from collections import Counter, deque
from pathlib import Path
from uuid import uuid4

from numpy.linalg import LinAlgError

from . import perf, preferences
from .eye_mapping import EyeMapping
from .keyboard import Suggester
from .movement import MovementTest
from .protocol import Session

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]

# Head mode drives the cursor with the nose tip (Fatih's decision, 2026-12-01,
# after #169: about half the wink shift of RAY). "ray" restores the #156 head pose.
HEAD_POINTER_SIGNAL = "nose"


class DesktopAPI:
    def __init__(
        self,
        output=None,
        camera_index=None,
        model_name="mpiifacegaze",
        preferences_path=None,
        perf_diagnostics=False,
    ):
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._worker = None
        self._session = Session(model_name=model_name, scenario="web")
        self._model_name = model_name
        self._reset_filter = False
        self._last_raw_point = None
        self._filter_history_ms = None
        self._camera = "off"
        self._preview = None
        self._preview_visible = True
        self._active_model = None
        self._pointer_captured = 0
        self._desktop_active = False
        self._desktop_handoff = False
        self._desktop_frame = (0, None, None, None, None)
        self._native_page = None
        self._desktop_error = None
        self._pointer_pause = threading.Event()
        self._tracking = False
        self._signal_status = "waiting"
        self._signal_counts = {}
        self._eligibility_counts = {}
        self._last_ui = time.monotonic()
        self._focused = True
        self._output = Path(output) if output is not None else ROOT / "validation/results"
        self._folder = None
        self._meta = {}
        self._camera_index = camera_index
        self._closed = False
        self._last_saved_trials = 0
        self._last_saved_token = None
        self._preferences_path = (
            Path(preferences_path) if preferences_path is not None else preferences.DEFAULT_PATH
        )
        self._profiles = preferences.Profiles(self._preferences_path)
        self._preferences = self._profiles.settings
        self.profile_epoch = 0
        self._movement = None
        # Opt-in timing aggregates (issue #145); None keeps normal runs unchanged.
        self._perf = perf.PerfRecorder(self._output, model_name) if perf_diagnostics else None
        self._suggester = None
        self._recentre_requested = False
        self._recentre_count = 0
        # Issue #160: Turkish dictation for the in-app keyboard.
        self._dictation = None
        self._dictation_results = queue.Queue()
        self._dictation_seen = 0
        # Every face-gesture sample reaches the desktop loop, even when it lags a frame.
        self._eye_samples = deque(maxlen=240)
        # Issue #179: optional eye control of head mode.
        self._eye_status, self._eye_error = "off", None
        self.control_mode = "head"
        self.control_epoch = 0
        self._control_since = 0.0
        self._calibration_kind = self._target_mode = None
        self._head_valid = False
        self._pending_nose = {}
        self._pure_mapping = None
        self._pure_frame = (0, None)
        self._eye_mapping = None
        self._eye_points = deque(maxlen=32)
        self._eye_reasons = Counter()  # outcomes of gaze frames, for the diagnostics log
        self._nose_round_eyes = {}  # gaze features while the nose points at each dot

    def _words_path(self, profile):
        suffix = "" if profile == "default" else "-" + profile
        return self._preferences_path.with_name(f"keyboard-words{suffix}.sqlite3")

    def _keyboard_suggester(self):
        with self._lock:
            if self._suggester is None:
                path = self._words_path(self._profiles.active)
                try:
                    self._suggester = Suggester.from_file(personal_path=path)
                except OSError:
                    self._suggester = Suggester([], personal_path=path)
            return self._suggester

    def _word_suggestions_enabled(self):
        return self._preferences["word_suggestions"]

    def desktop_running(self):
        with self._lock:
            return self._desktop_active

    def take_desktop_handoff(self):
        with self._lock:
            requested = self._desktop_active and self._desktop_handoff
            self._desktop_handoff = False
            return requested

    def desktop_sample(self):
        if not self._lock.acquire(blocking=False):
            return None
        try:
            active = (
                self._desktop_active
                and not self._closed
                and not self._stop.is_set()
                and self._camera == "ready"
                and self._session.calibrated
            )
            return active, self._desktop_frame, self._preferences["reduced_motion"]
        finally:
            self._lock.release()

    def supports_recentre(self):
        return self._model_name == "head" and self.control_mode != "eye"

    def _reset_control(self):
        self.control_epoch += 1
        self._control_since = time.monotonic()
        self._desktop_frame = (0, None, None, None, None)
        self._pure_frame = (0, None)
        self._eye_samples.clear()
        self._eye_points.clear()
        self._pointer_captured = 0
        self._session.last_point = None
        self._session.stabilizer.reset()
        self._session.dwell.reset()
        self._session.key_dwell.reset()
        self._recentre_requested = False
        self._reset_filter = True

    def _invalidate_controls(self):
        self._head_valid = False
        self._pure_mapping = self._eye_mapping = None
        self._nose_round_eyes = {}
        self._pending_nose = {}
        self._session.eye_calibrated = False
        self._session.quality.clear()
        self._native_page = None
        self._eye_status, self._eye_error = "off", None
        self._calibration_kind = self._target_mode = None
        self.control_mode = "head"
        self._reset_control()

    def select_control(self, menu, choice):
        """Select from the rail or settings. Return whether to show calibration."""
        with self._lock:
            if (
                self._model_name != "head"
                or self._camera != "ready"
                or self._calibration_kind
                or self._session.check_method
            ):
                return False
            if menu == "mode":
                if choice not in ("head", "eye", "hybrid"):
                    raise ValueError("Geçersiz kontrol yöntemi.")
                kind = None
                if choice == "head" and not self._head_valid:
                    kind = "head"
                elif choice == "eye" and self._pure_mapping is None:
                    kind = "eye"
                elif choice == "hybrid" and self._eye_mapping is None:
                    kind = "eye" if self._head_valid and self._nose_round_eyes else "full"
                if choice != self._preferences["preferred_mode"]:
                    self._profiles.update("preferences", {"preferred_mode": choice})
                    self._preferences = self._profiles.settings
                target = choice
            elif menu == "calibration" and choice in ("head", "eye", "full"):
                kind = choice
                target = "hybrid" if kind == "full" else kind
                if target != self.control_mode:
                    return False
            else:
                raise ValueError("Geçersiz kalibrasyon.")
            self._reset_control()
            self._desktop_error = None
            if kind is None:
                self.control_mode = target
                return False
            self._calibration_kind, self._target_mode = kind, target
            self.request_native_page("calibration")
            return True

    def _complete_fit(self, method):
        s = self._session
        methods = (
            ["head", "eye"] if method == "eye" and self._calibration_kind == "full" else [method]
        )
        self._finish_control_calibration(True)
        if self._preferences["calibration_check"]:
            s.start_checks(methods)

    def _check_eyes(self, model, captured):
        # UniGaze is asynchronous. Count each inference once, at capture time.
        s = self._session
        if s.onset is None:
            return
        token = s.token
        for stamp, features in getattr(model, "eye_results", None) or ():
            if not math.isfinite(stamp) or stamp < s.onset or features is None:
                continue
            try:
                point = self._pure_mapping.predict(features)
            except (ValueError, ArithmeticError, LinAlgError):
                # A rejected inference contributes no sample to this target.
                continue
            s.sample(stamp, None, point, raw_point=point)
            if s.token != token:
                return
        # Head frames keep the check moving even if inference supplies no usable gaze.
        if captured - s.onset >= 3:
            s.sample(captured, None, None)

    def _finish_control_calibration(self, success):
        # Only publish mappings from completed rounds. The camera worker retains
        # its previous NOSE fit until a new head round has fitted successfully.
        s = self._session
        s.eye_calibrated = self._pure_mapping is not None
        if success and self._target_mode:
            self.control_mode = self._target_mode
        if self.control_mode == "hybrid" and self._eye_mapping is None:
            self.control_mode = "head"
        s.calibrated = self._head_valid or (self.control_mode == "eye" and s.eye_calibrated)
        self._calibration_kind = self._target_mode = None
        self._pending_nose = {}
        self._reset_control()

    def _cancel_calibration(self):
        if self._calibration_kind is None:
            return
        self._native_page = None
        self._finish_control_calibration(False)
        if self._session.calibrated:
            self._session.message = ""
            self._session.transition("ready")
        elif self._session.phase == "ready":
            self._session.transition("preparation")

    def _aac_phrases(self, epoch, phrases=None):
        with self._lock:
            if self._closed or epoch != self.profile_epoch:
                raise ValueError("Etkin profil değişti.")
            if phrases is not None:
                self._profiles.update("aac_phrases", phrases)
            return list(self._profiles.entries[self._profiles.active].get("phrases", []))

    def list_microphones(self):
        from subprocess import TimeoutExpired

        from .dictation import microphones

        try:
            return [name for _, name in microphones()]
        except (OSError, TimeoutExpired):
            return []

    def _poll_app_dictation(self, keyboard):
        if keyboard.dictation_requests != self._dictation_seen:
            self._dictation_seen = keyboard.dictation_requests
            if self._dictation is None:
                from .dictation import Dictation

                self._dictation = Dictation(self._dictation_results)
            keyboard.dictation_error = None
            self._dictation.device = self._preferences["microphone"]
            started = self._dictation.start("app")
            keyboard.dictation_status = "listening" if started else "processing"
        try:
            _, text, error = self._dictation_results.get_nowait()
        except queue.Empty:
            return
        keyboard.dictation_status = None
        if text:
            keyboard.insert_text(text, time.monotonic())
        else:
            keyboard.dictation_error = error or "Konuşma algılanmadı."

    def drain_eye_samples(self):
        if not self._lock.acquire(blocking=False):
            return []
        try:
            samples = list(self._eye_samples)
            self._eye_samples.clear()
            return samples
        finally:
            self._lock.release()

    def _eye_wanted(self):
        if self._model_name != "head":
            return False
        if self._calibration_kind:
            return self._calibration_kind != "head"
        return self.control_mode != "head" or (
            not self._session.calibrated and self._preferences["preferred_mode"] != "head"
        )

    def _using_pure_gaze(self):
        return self.control_mode == "eye" and (
            self._desktop_active or self._session.phase in ("demo", "keyboard")
        )

    def _eye_mode(self):
        """What the worker's gaze model should do; "off" means it does not exist."""
        s = self._session
        if not self._eye_wanted():
            return "off"
        if (
            self._using_pure_gaze()
            or s.check_method == "eye"
            or s.phase in ("calibration", "calibration_retry")
            or (self._desktop_active and s.calibrated and s.eye_calibrated)
        ):
            return "run"
        return "idle"

    def drain_eye_points(self):
        """New ``(capture time, normalized point)`` gaze samples; None without eye control."""
        s = self._session
        if not (
            self.control_mode == "hybrid"
            and self._eye_status == "ready"
            and s.calibrated
            and s.eye_calibrated
            and self._eye_mapping is not None
        ):
            return None
        if not self._lock.acquire(blocking=False):
            return []
        try:
            points = list(self._eye_points)
            self._eye_points.clear()
            return points
        finally:
            self._lock.release()

    def drain_eye_reasons(self):
        with self._lock:
            values, self._eye_reasons = dict(self._eye_reasons), Counter()
        return values

    def _take_eyes(self, model, token):
        """Feed new gaze results to the eye round or to desktop control (lock held)."""
        s = self._session
        self._eye_status = getattr(model, "eye_status", "off")
        self._eye_error = getattr(model, "eye_error", None)
        results = getattr(model, "eye_results", None) or ()
        if self._desktop_active:
            self._eye_reasons.update(getattr(model, "eye_reasons", None) or {})
        if (
            (self._desktop_active or self._using_pure_gaze())
            and self.control_mode != "head"
            and self._eye_status == "error"
        ):
            self._desktop_error = self._eye_error or "Göz modeli çalışmadı."
            if self._head_valid:
                self.control_mode = "head"
            else:
                self._desktop_active = False
                s.transition("preparation")
            self._reset_control()
            return
        if s.calibrating_eyes and self._eye_status != "ready":
            self._desktop_error = self._eye_error or "Göz turu tamamlanamadı."
            s.finish_eye_calibration(False)
            self._finish_control_calibration(False)
            if not s.calibrated:
                s.fail(self._desktop_error)
            return
        for stamp, features in results:
            if stamp < self._control_since or token != s.token:
                continue
            if s.calibrating_eyes:
                if s.phase != "calibration":
                    break
                s.sample(stamp, features, None)
            elif s.phase == "calibration" and self._calibration_kind == "full":
                # The nose round: the eyes look at the dot too, with a turned head.
                if features is not None and s.onset is not None and stamp - s.onset >= 1.0:
                    self._pending_nose.setdefault(tuple(s.point), []).append(features)
            elif self._using_pure_gaze() and stamp > self._pure_frame[0]:
                point = (
                    self._pure_mapping.predict(features).tolist() if features is not None else None
                )
                self._pure_frame = (stamp, point)
            elif self._desktop_active and self.control_mode == "hybrid" and features is not None:
                point = self._eye_mapping.predict(features)
                self._eye_points.append((stamp, (float(point[0]), float(point[1]))))

    def _fit_eyes(self, x, y):
        pure = EyeMapping().fit(x, y)
        hybrid = EyeMapping().fit(x, y, self._nose_round_eyes) if self._nose_round_eyes else None
        self._pure_mapping, self._eye_mapping = pure, hybrid
        self._meta["eye_calibration"] = (hybrid or pure).report
        logger.info(
            "eye calibration %s",
            " ".join(
                f"{key}={value:.3f}" if isinstance(value, float) else f"{key}={value}"
                for key, value in self._meta["eye_calibration"].items()
            ),
        )

    def gesture_settings(self):
        return {
            key: self._preferences[key] for key in ("wink_sensitivity", *preferences.GESTURE_TIMES)
        }

    def scroll_stop(self):
        """Issue #160: the face gesture that ends head scrolling."""
        return "long_blink"

    def wink_actions(self):
        """Issue #160: the action of each face gesture, keyed by detector event name.

        A gesture switched off in Settings reads as ``"off"``; it is not detected.
        """
        return {
            key: self._preferences[key] if self._preferences[f"{key}_enabled"] else "off"
            for key in preferences.GESTURE_KEYS
        }

    def desktop_failed(self, message):
        with self._lock:
            self._desktop_active = False
            self._desktop_error = message

    def request_native_page(self, page):
        with self._lock:
            if page == "calibration":
                self._desktop_active = False
                self._reset_filter = True
            self._desktop_handoff = False
            self._native_page = page

    def keyboard_size(self):
        return self._preferences["keyboard_size"]

    def desktop_keyboard_size(self):
        return self._preferences["desktop_keyboard_size"]

    def keyboard_position(self):
        return self._preferences["keyboard_position"]

    def request_pointer_pause(self):
        self._pointer_pause.set()

    def pointer_sample(self):
        if not self._lock.acquire(blocking=False):
            if self._perf is not None:
                self._perf.pointer(time.monotonic(), "busy")
            return None
        try:
            point = self._pointer_point()
            if self._perf is not None:
                self._perf.pointer(
                    time.monotonic(),
                    "none" if point is None else "delivered",
                    self._pointer_captured,
                )
            return point
        finally:
            self._lock.release()

    def _pointer_point(self):
        s = self._session
        if (
            self._closed
            or self._desktop_active
            or self._pointer_pause.is_set()
            or self._stop.is_set()
            or self._camera != "ready"
            or not self._focused
            or not self._tracking
            or s.phase not in ("demo", "keyboard")
            or (s.phase == "keyboard" and not s.calibrated)
            or s.paused_at is not None
            or time.monotonic() - self._last_ui > 0.8
            or time.monotonic() - self._pointer_captured > 0.3
        ):
            return None
        return s.last_point

    def snapshot(self, preview_visible=None):
        with self._lock:
            self._last_ui = time.monotonic()
            if type(preview_visible) is bool:
                self._preview_visible = preview_visible
            if self._pointer_pause.is_set():
                self._session.pause(self._last_ui)
                if self._native_page != "calibration":
                    self._cancel_calibration()
                self._reset_filter = True
                self._pointer_pause.clear()
            if self._session.keyboard is not None:
                self._poll_app_dictation(self._session.keyboard)
            state = self._session.snapshot()
            report, undo = self._profiles.assessment
            state.update(
                camera=self._camera,
                desktop_active=self._desktop_active,
                desktop_error=self._desktop_error,
                desktop_available=sys.platform == "darwin",
                native_page=self._native_page,
                model_name=self._model_name,
                control_mode=self.control_mode,
                control_epoch=self.control_epoch,
                calibration_kind=self._calibration_kind,
                target_mode=self._target_mode,
                head_calibrated=self._head_valid,
                hybrid_calibrated=self._eye_mapping is not None,
                preview=self._preview if self._preview_visible else None,
                tracking=self._tracking,
                signal_status=self._signal_status,
                eye_status=self._eye_status if self._eye_wanted() else "off",
                eye_error=self._eye_error,
                record_path=str(self._folder) if self._folder else None,
                preferences=dict(self._preferences),
                movement=self._movement.snapshot() if self._movement else None,
                assessment=report,
                movement_undo=undo["id"] if undo else None,
                active_profile=self._profiles.active,
                profiles=[
                    {"id": key, "name": entry["name"]}
                    for key, entry in self._profiles.entries.items()
                ],
            )
            if self._model_name == "head":
                state["eye_calibrated"] = self._pure_mapping is not None
            if self._preview_visible and self._camera == "ready" and self._active_model is not None:
                preview_snapshot = getattr(self._active_model, "preview_snapshot", None)
                if preview_snapshot is not None:
                    state.update(preview_snapshot())
            state["measurement"] = self._session.measurement_progress(time.monotonic())
            return state

    def _reset_profile_session(self):
        # Stop the old camera model too: it owns the fitted head mapping.
        self._stop.set()
        self._camera = "stopping" if self._worker and self._worker.is_alive() else "off"
        self._desktop_active = self._desktop_handoff = False
        self._desktop_error = self._preview = self._folder = None
        self._tracking = False
        self._signal_status = "waiting"
        self._pointer_pause.clear()
        self._last_raw_point = self._filter_history_ms = None
        self._recentre_count = 0
        self._meta = {}
        self._eye_reasons.clear()
        self._suggester = None
        if self._dictation is not None:
            self._dictation.close()
        self._dictation = None
        self._dictation_results = queue.Queue()
        self._dictation_seen = 0
        token = self._session.token
        self._session = Session(model_name=self._model_name, scenario="web")
        self._session.token = token + 1
        self.profile_epoch += 1
        self._invalidate_controls()

    def _movement_command(self, action, payload, now):
        if payload.get("profile_id") != self._profiles.active:
            raise ValueError("Etkin profil değişti.")
        test = self._movement
        if action == "movement_start" and not test:
            if self._camera != "ready" or not hasattr(self._active_model, "desktop_blink"):
                raise ValueError(
                    "Önce ana sayfadan kamerayı aç. Yüz hareketleri için baş modelini kullan."
                )
            if not self._focused or self._session.phase not in ("preparation", "ready", "results"):
                raise ValueError("Önce ana sayfaya dön.")
            self._desktop_active = self._desktop_handoff = False
            self._native_page = None
            self._reset_control()
            self._movement = MovementTest(self._preferences, now)
        elif action == "movement_skip" and test and not test.result:
            if not test.remaining[0] or test.remaining[0] != payload.get("name"):
                raise ValueError("Geçerli hareketi seç.")
            test.advance(now, skip=True)
        elif action == "movement_cancel" and test:
            self._movement = None
            self._reset_control()
        elif action == "movement_finish" and test and test.result:
            self._profiles.update("movement_save", test.result)
            self._movement = None
            self._reset_control()
        elif action in ("movement_apply", "movement_undo") and not test:
            self._profiles.update(action, payload)
            self._preferences = self._profiles.settings
            self._reset_control()
        else:
            raise ValueError("Hareket testi adımı geçersiz.")
        return {"ok": True}

    def command(self, action, payload=None):
        payload = payload or {}
        try:
            with self._lock:
                if self._closed:
                    raise ValueError("Uygulama kapalı.")
                now = time.monotonic()
                s = self._session
                if action.startswith("movement_"):
                    try:
                        return self._movement_command(action, payload, now)
                    except OSError:
                        return {
                            "ok": False,
                            "message": "Hareket ayarları kaydedilemedi. Tekrar dene.",
                        }
                if self._movement:
                    if action in ("stop_camera", "home", "pause") or (
                        action == "focus" and not payload["active"]
                    ):
                        self._movement = None
                        self._reset_control()
                    elif action not in ("geometry", "focus", "native_page_ready"):
                        raise ValueError("Önce hareket testini bitir.")
                if action == "desktop_start":
                    if sys.platform != "darwin" or self._camera != "ready" or not s.calibrated:
                        raise ValueError("Masaüstü kontrolü için kalibrasyonu tamamla.")
                    if s.phase not in ("ready", "results", "preparation"):
                        raise ValueError("Önce mevcut denemeden çık.")
                    if not self._focused or s.geometry is None:
                        raise ValueError("Eye Tracker penceresine dön.")
                    if self._native_page == "calibration":
                        self._cancel_calibration()
                    self._reset_control()
                    self._desktop_error = None
                    self._desktop_active = True
                    self._desktop_handoff = True
                elif action == "desktop_stop":
                    self._desktop_active = False
                elif action == "recentre":
                    if not self.supports_recentre() or self._camera != "ready" or not s.calibrated:
                        raise ValueError("Ortalama kafa imleci kalibrasyonundan sonra çalışır.")
                    self._recentre_requested = True
                elif action == "native_page_ready":
                    if payload["page"] == self._native_page:
                        self._native_page = None
                elif action == "preferences" or action.startswith("profile_"):
                    if not isinstance(payload, dict):
                        raise ValueError("Geçersiz profil ayarı.")
                    previous = self._profiles.active
                    if payload.get("profile_id", previous) != previous:
                        raise ValueError("Etkin profil değişti.")
                    payload = {k: v for k, v in payload.items() if k != "profile_id"}
                    try:
                        self._profiles.update(action, payload)
                    except OSError:
                        return {
                            "ok": False,
                            "message": "Ayarlar kaydedilemedi. Önceki ayarlar korundu.",
                        }
                    if previous != self._profiles.active:
                        try:
                            self._save("completed" if len(s.trials) == 12 else "aborted")
                        except OSError:
                            logger.warning("Could not finalize previous session")
                        self._reset_profile_session()
                    self._preferences = self._profiles.settings
                    if action == "profile_delete":
                        try:
                            self._words_path(previous).unlink(missing_ok=True)
                        except OSError:
                            return {
                                "ok": True,
                                "message": "Profil silindi, kişisel sözlük silinemedi.",
                            }
                    if action == "preferences":
                        if (
                            ("eye_assist" in payload or "preferred_mode" in payload)
                            and self._model_name == "head"
                            and s.calibrated
                        ):
                            self.select_control("mode", self._preferences["preferred_mode"])
                        if s.keyboard is not None:
                            s.keyboard.suggestions_on = self._preferences["word_suggestions"]
                elif action == "camera":
                    if self._camera in ("loading", "ready", "stopping"):
                        return {"ok": True, "camera": self._camera}
                    if self._worker is not None and self._worker.is_alive():
                        raise ValueError("Kamera kapanıyor. Biraz sonra tekrar dene.")
                    self._stop.clear()
                    self._camera = "loading"
                    self._invalidate_controls()
                    s.calibrated = False
                    s.geometry = None
                    s.transition("preparation")
                    s.message = ""
                    self._worker = threading.Thread(
                        target=self._run, name="gaze-camera", daemon=True
                    )
                    self._worker.start()
                elif action == "stop_camera":
                    if self._camera in ("off", "stopping"):
                        return {"ok": True, "camera": self._camera}
                    self._desktop_active = False
                    try:
                        self._save("completed" if len(s.trials) == 12 else "aborted")
                    finally:
                        self._stop.set()
                        self._camera = (
                            "stopping" if self._worker and self._worker.is_alive() else "off"
                        )
                        self._preview = None
                        self._tracking = False
                        self._invalidate_controls()
                        s.calibrated = False
                        s.geometry = None
                        s.message = ""
                        s.transition("preparation")
                elif action == "home":
                    self._cancel_calibration()
                    self._desktop_active = False
                    self._save(
                        "completed" if s.phase == "results" or len(s.trials) == 12 else "aborted"
                    )
                    s.message = ""
                    s.paused_at = None
                    s.transition("preparation")
                elif action == "calibrate":
                    if self._camera != "ready" or not self._focused:
                        raise ValueError("Önce kamerayı başlat ve uygulama penceresine dön.")
                    if "request_epoch" in payload and (
                        self._native_page != "calibration"
                        or payload["request_epoch"] != self.control_epoch
                    ):
                        raise ValueError("Kalibrasyon isteği sona erdi.")
                    self._desktop_active = False
                    if not s.calibrated and self._native_page is None and s.phase == "preparation":
                        self._calibration_kind = self._target_mode = None
                    if self._model_name == "head" and self._calibration_kind is None:
                        mode = (
                            self.control_mode
                            if s.calibrated
                            else self._preferences["preferred_mode"]
                        )
                        if mode == "eye":
                            self._calibration_kind = self._target_mode = "eye"
                        elif mode == "hybrid":
                            self._calibration_kind, self._target_mode = "full", "hybrid"
                        else:
                            self._calibration_kind = self._target_mode = "head"
                    if (
                        (self._head_valid or self._calibration_kind == "eye")
                        and self._eye_wanted()
                        and self._eye_status == "error"
                    ):
                        self._cancel_calibration()
                        raise ValueError(self._eye_error or "Göz modeli çalışmadı.")
                    if self._eye_wanted() and self._eye_status in ("off", "loading"):
                        raise ValueError("Göz modeli hazırlanıyor. Hazır olunca tekrar dene.")
                    self._save("aborted" if s.phase != "results" else "completed")
                    self._folder = None
                    if s.calibrated and list(payload["geometry"]) != s.geometry:
                        self._invalidate_controls()
                        s.geometry_changed(payload["geometry"])
                        raise ValueError(s.message)
                    s.start_calibration(payload["geometry"], payload.get("variant", "standard"))
                    self._signal_counts = {}
                    self._eligibility_counts = {}
                    if self._calibration_kind == "eye":
                        s.calibration_stage = "eye"
                    self._pending_nose = {}
                    self._reset_control()
                    self._last_raw_point = self._filter_history_ms = None
                    self._reset_filter = True
                    self._begin_record()
                elif action == "skip_check":
                    if s.check_method and payload.get("token") == s.token:
                        s.finish_check(skipped=True)
                        self._save("in_progress")
                elif action == "retry_quality":
                    method = payload.get("method")
                    if s.phase != "ready" or method not in s.quality or self._desktop_active:
                        raise ValueError("Kalibrasyon sonucu bulunamadı.")
                    if not self.select_control("calibration", method):
                        raise ValueError("Önce kontrol yöntemini değiştir.")
                elif action == "retry_calibration":
                    self._desktop_active = False
                    if self._camera != "ready" or not self._focused:
                        raise ValueError("Önce uygulama penceresine dön.")
                    s.retry_calibration()
                    self._reset_filter = True
                elif action == "ack":
                    s.ack(payload["token"], now)
                elif action == "regions":
                    s.set_regions(payload["regions"])
                elif action == "geometry":
                    if not self._desktop_active:
                        s.geometry_changed(payload["geometry"])
                        if s.phase == "error" and not s.calibrated:
                            self._invalidate_controls()
                elif action == "demo":
                    self._desktop_active = False
                    if not self._focused:
                        raise ValueError("Önce uygulama penceresine dön.")
                    retry = s.phase == "results" or bool(s.trials)
                    if retry:
                        self._save(
                            "completed"
                            if s.phase == "results" or len(s.trials) == 12
                            else "aborted"
                        )
                        self._folder = None
                    s.start_demo()
                    if retry:
                        self._begin_record()
                elif action == "keyboard":
                    self._desktop_active = False
                    if s.phase == "results" or len(s.trials) == 12:
                        self._save("completed")
                    s.start_keyboard(self._keyboard_suggester())
                    s.keyboard.suggestions_on = self._preferences["word_suggestions"]
                    self._reset_filter = True
                elif action == "key":
                    # A physical click or tap; counted apart from gaze selections.
                    s.press_key(payload["key"], now, "manual")
                elif action == "pause":
                    s.pause(now)
                    self._cancel_calibration()
                    self._reset_filter = True
                elif action == "resume":
                    if self._focused:
                        s.resume(now)
                        self._reset_filter = True
                elif action == "focus":
                    self._focused = bool(payload["active"])
                    if not self._focused and not self._desktop_active:
                        s.pause(now)
                        if self._native_page != "calibration":
                            self._cancel_calibration()
                        self._reset_filter = True
                else:
                    raise ValueError("Bilinmeyen komut.")
                self._perf_phase(now)
                if action in ("camera", "stop_camera"):
                    return {"ok": True, "camera": self._camera}
                return {"ok": True}
        except OSError as error:
            with self._lock:
                self._session.fail("Oturum kaydı yazılamadı. Kayıt klasörünü kontrol et.")
            return {"ok": False, "message": self._session.message + " " + str(error)}
        except (ValueError, KeyError, TypeError) as error:
            return {"ok": False, "message": str(error)}

    def _perf_phase(self, now):
        if self._perf is not None:
            self._perf.phase(self._session.phase, now)

    def _begin_record(self):
        self._output.mkdir(parents=True, exist_ok=True)
        self._folder = self._output / ("desktop-gaze-" + uuid4().hex)
        self._folder.mkdir()
        self._last_saved_trials = 0
        self._last_saved_token = None
        self._save("in_progress")

    def _save(self, status):
        if self._folder is None:
            return
        s = self._session
        record = dict(
            status="completed" if len(s.trials) == 12 else status,
            phase=s.phase,
            message=s.message,
            calibration_index=s.index,
            completed_calibration_points=len(s.training),
            current_samples=len(s.samples),
            signal_counts=dict(self._signal_counts),
            eligibility_counts=dict(self._eligibility_counts),
            modality="gaze",
            camera_images_saved=False,
            os_control=True,
            os_actions=["move_pointer_in_focused_demo"],
            os_clicks=False,
            geometry=s.geometry,
            checks=s.check_results,
            quality=s.quality,
            trials=s.trials,
            keyboard=None
            if s.keyboard is None
            else dict(
                s.keyboard.stats(),
                dwell_seconds=s.key_dwell.seconds,
                magnet_pull_seconds=s.key_magnet.pull_seconds,
                text_saved=False,
            ),
            completed_trials=len(s.trials),
            planned_trials=12,
            dwell_seconds=s.dwell.seconds,
            magnet_radius_px=s.magnet.radius,
            magnet_pull_seconds=s.magnet.pull_seconds,
            stabilizer_jump_px=s.stabilizer.jump_px,
            stabilizer_confirm_px=s.stabilizer.confirm_px,
            dwell_max_interruption_seconds=s.dwell.max_interruption,
            trial_timeout_seconds=15,
            model=self._meta,
            protocol=(
                "fresh13x10-quick"
                if s.calibration_variant == "quick"
                else "fresh13x20-window6s"
                if self._model_name != "mgaze"
                else "fresh13x45"
            )
            + ";5point-independent-check;12-web-control-trials-v3-magnet",
            calibration_variant=s.calibration_variant,
            calibration_seconds=s.calibration_seconds,
            calibration_stage=s.calibration_stage,
            eye_calibrated=s.eye_calibrated,
            selected_model=self._model_name,
            head_recentres=self._recentre_count if self._model_name == "head" else None,
            scenario=self._session.scenario,
            appearance=dict(self._preferences),
            latest_raw_point=self._last_raw_point,
            latest_filter_history_ms=self._filter_history_ms,
            source_sha256={
                str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in list(Path(__file__).parent.glob("*.py"))
                + list((ROOT / "experiments/unigaze").glob("*.py"))
                + list((ROOT / "experiments/unigaze").glob("*.json"))
            },
            limitation="Single-user prototype. Calibration fit is not selection accuracy.",
        )
        temp = self._folder / "session.tmp"
        temp.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
        temp.replace(self._folder / "session.json")

    def _run(self):
        model = None
        try:
            if self._model_name == "mgaze":
                from .model import CameraModel

                model = CameraModel(self._camera_index)
            else:
                from .unigaze_model import CameraModel

                options = (
                    {"model_name": self._model_name}
                    if self._model_name in ("mpiifacegaze", "head")
                    else {}
                )
                if self._model_name == "head":
                    options["head_signal"] = HEAD_POINTER_SIGNAL
                model = CameraModel(self._camera_index, stop_event=self._stop, **options)
            with self._lock:
                if self._stop.is_set():
                    return
                self._active_model = model
                self._meta = model.metadata()
                self._camera = "ready"
                if self._perf is not None:
                    model.collect_timing = True
                    self._perf.set_model(self._meta, self._camera_index)
            while not self._stop.is_set():
                with self._lock:
                    token = self._session.token
                    epoch = self.control_epoch
                    if hasattr(model, "desktop_blink"):
                        model.desktop_blink = self._desktop_active or self._movement is not None
                    if self._model_name == "head":
                        model.eye_mode = self._eye_mode()
                    reset_filter = self._reset_filter
                    self._reset_filter = False
                    recentre = self._recentre_requested
                    self._recentre_requested = False
                    preview = (
                        self._preview_visible
                        and not self._desktop_active
                        and time.monotonic() - self._last_ui <= 0.8
                        and self._session.phase in ("preparation", "error")
                    )
                reset_started = time.perf_counter()
                if reset_filter and hasattr(model, "reset_filter"):
                    model.reset_filter()
                if recentre and hasattr(model, "recentre") and model.recentre():
                    with self._lock:
                        self._recentre_count += 1
                    logger.info("head recentred")
                read_started = time.perf_counter()
                captured, features, point, jpeg = model.read(preview=preview)
                read_done = time.perf_counter()
                raw_point = getattr(model, "raw_point", point)
                now = time.monotonic()
                with self._lock:
                    locked = time.perf_counter()
                    if self._stop.is_set():
                        break
                    if epoch != self.control_epoch or captured < self._control_since:
                        continue
                    s = self._session
                    self._tracking = features is not None and 0 <= now - captured <= 0.3
                    self._signal_status = (
                        "tracking"
                        if self._tracking
                        else "processing_delayed"
                        if features is not None
                        else "no_gaze"
                    )
                    self._signal_counts[self._signal_status] = (
                        self._signal_counts.get(self._signal_status, 0) + 1
                    )
                    reason = getattr(model, "eligibility_reason", "unknown")
                    self._eligibility_counts[reason] = self._eligibility_counts.get(reason, 0) + 1
                    if self._perf is not None:
                        self._perf_frame(
                            model,
                            now,
                            captured,
                            reason,
                            reset_ms=(read_started - reset_started) * 1000
                            if reset_filter
                            else None,
                            request_ms=(read_done - read_started) * 1000,
                            lock_wait_ms=(locked - read_done) * 1000,
                        )
                    if jpeg is not None:
                        self._preview = jpeg
                    if not self._desktop_active and (
                        now - self._last_ui > 0.8 or not self._focused
                    ):
                        s.pause(now)
                        if self._native_page != "calibration":
                            self._cancel_calibration()
                        self._reset_filter = True
                    if self._movement:
                        if self._focused and now - self._last_ui <= 0.8:
                            self._movement.feed(getattr(model, "eye_samples", None), now)
                        else:
                            self._movement.restart(now)
                        continue
                    if self._model_name == "head":
                        self._take_eyes(model, token)
                    if token != s.token or self._reset_filter:
                        continue
                    if not self._tracking:
                        # Calibration is indexed by capture time, as in the research runner.
                        # Late features must never move the live pointer or accrue dwell.
                        if s.phase not in ("calibration", "check"):
                            features = None
                        if s.phase != "check":
                            point = raw_point = None
                        if features is None or s.phase != "check":
                            self._reset_filter = True
                    frame_stamp = captured
                    if self._using_pure_gaze():
                        frame_stamp, raw_point = self._pure_frame
                        if not self._tracking or not 0 <= now - frame_stamp <= 0.3:
                            self._pure_frame = (frame_stamp, None)
                            raw_point = None
                        point = raw_point
                    self._last_raw_point = raw_point
                    self._filter_history_ms = getattr(model, "filter_history_ms", None)
                    self._pointer_captured = frame_stamp
                    if s.check_method and self._model_name == "head":
                        if s.check_method == "eye":
                            self._check_eyes(model, captured)
                        else:
                            nose = (
                                raw_point if self._tracking and model.eyes_closed is False else None
                            )
                            s.sample(captured, None, nose, raw_point=nose)
                        if s.phase == "ready":
                            self._save("in_progress")
                    elif s.calibrating_eyes:
                        pass  # this round takes gaze samples only, see _take_eyes
                    elif not self._desktop_active:
                        phase_before_sample = s.phase
                        if (
                            not self._using_pure_gaze()
                            or frame_stamp != s.last_sample
                            or point is None
                        ):
                            sample_time = frame_stamp if point is not None else captured
                            s.sample(sample_time, features, point, raw_point=raw_point)
                        if phase_before_sample == "check" and s.phase == "ready":
                            self._save("in_progress")
                    else:
                        closed = getattr(model, "eyes_closed", None)
                        if self._model_name == "mgaze" and self._tracking:
                            closed = False
                        self._desktop_frame = (
                            frame_stamp,
                            raw_point,
                            closed,
                            getattr(model, "blink_samples", None),
                            getattr(model, "eye_samples", None),
                        )
                        self._eye_samples.extend(
                            sample
                            for sample in getattr(model, "eye_samples", None) or ()
                            if sample[0] >= self._control_since
                        )
                    if s.phase == "fitting" and s.calibrating_eyes:
                        try:
                            self._fit_eyes(*s.calibration_arrays())
                        except (ValueError, ArithmeticError, LinAlgError) as error:
                            self._desktop_error = str(error)
                            s.finish_eye_calibration(False)
                            self._finish_control_calibration(False)
                            if not s.calibrated:
                                s.fail(self._desktop_error)
                        else:
                            s.quality.pop("eye", None)
                            s.finish_eye_calibration(True)
                            self._complete_fit("eye")
                        self._save("in_progress")
                    elif s.phase == "fitting":
                        x, y = s.calibration_arrays()
                        try:
                            self._meta["training_fit_normalized"] = model.fit(x, y)
                        except (ValueError, ArithmeticError, LinAlgError) as error:
                            if self._model_name != "head":
                                raise
                            s.fail(str(error))
                            self._desktop_error = str(error)
                            self._cancel_calibration()
                            self._save("failed")
                            continue
                        # The shared head worker schedules checks after the last fitted round.
                        s.skip_check = (
                            self._model_name == "head" or not self._preferences["calibration_check"]
                        )
                        if self._model_name != "head":
                            s.quality.clear()
                        s.fitted()
                        if self._model_name == "head":
                            s.quality.pop("head", None)
                            self._head_valid = True
                            self._eye_mapping = None
                            self._meta.pop("eye_calibration", None)
                            self._nose_round_eyes = self._pending_nose
                            if self._calibration_kind == "full" and self._eye_status == "ready":
                                s.start_eye_calibration()
                            else:
                                self._complete_fit("head")
                        self._save("in_progress")
                    if len(s.trials) != self._last_saved_trials or (
                        s.phase in ("error", "calibration_retry")
                        and s.token != self._last_saved_token
                    ):
                        self._save(
                            "completed"
                            if s.phase == "results"
                            else "interrupted"
                            if s.phase == "error"
                            else "in_progress"
                        )
                        self._last_saved_trials = len(s.trials)
                        self._last_saved_token = s.token
                    if self._perf is not None:
                        self._perf.gui_done((time.perf_counter() - locked) * 1000)
                        self._perf_phase(now)
                self._stop.wait(0.005)
        except Exception as error:
            if self._stop.is_set():
                return
            with self._lock:
                self._movement = None
                self._camera = "error"
                self._desktop_active = False
                self._tracking = False
                self._session.fail(str(error))
                try:
                    self._save("failed")
                except OSError:
                    pass
        finally:
            if model is not None:
                model.close()
            with self._lock:
                self._active_model = None
                self._eye_status = "off"
                self._preview = None
                if self._camera != "error":
                    self._camera = "off"

    def _perf_frame(self, model, now, captured, reason, **gui):
        s = self._session
        timing = getattr(model, "last_timing", None) or {}
        values = dict(timing, **gui)
        if timing.get("wait_ms") is not None and timing.get("worker_ms") is not None:
            values["transport_ms"] = gui["request_ms"] - timing["wait_ms"] - timing["worker_ms"]
        self._perf.frame(
            now,
            captured=captured,
            age_ms=(now - captured) * 1000,
            status=self._signal_status,
            eligibility=reason,
            paused=s.paused_at is not None,
            **values,
        )

    def close(self):
        with self._lock:
            if not self._closed:
                self._closed = True
                self._stop.set()
                if self._dictation is not None:
                    self._dictation.close()
                try:
                    self._save("completed" if self._session.phase == "results" else "aborted")
                except OSError:
                    pass
        # Every caller waits, including the main-thread finalizer after a native
        # closing event. Otherwise Python can shut down MediaPipe's executor early.
        if self._worker is not None and self._worker is not threading.current_thread():
            self._worker.join(timeout=10)
        if self._perf is not None:
            self._perf.close()
