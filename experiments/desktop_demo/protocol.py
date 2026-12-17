"""Measured desktop-demo protocol, independent of camera and GUI APIs."""

import math

import numpy as np

from eye_tracker.intent.gaze_stabilizer import GazeStabilizer
from eye_tracker.intent.region_dwell import RegionDwell
from eye_tracker.intent.region_magnet import RegionMagnet

from .desktop_gaze_filter import DesktopGazeFilter
from .eye_mapping import FEATURES as EYE_FEATURES
from .keyboard import KEY_IDS, Keyboard

DWELL_SECONDS = 1.2
# Development values for the keyboard, set by trial; not validated thresholds.
KEYBOARD_DWELL_SECONDS = 0.8
KEYBOARD_PULL_SECONDS = 0.3
SHAPES = ["circle", "square", "triangle", "diamond"]
WEB_TARGETS = ["overview", "notes", "search", "title", "reminder", "save", "details", "clear"]
WEB_ORDER = [
    "overview",
    "title",
    "reminder",
    "save",
    "details",
    "search",
    "notes",
    "clear",
    "reminder",
    "details",
    "title",
    "save",
]
# One instruction per WEB_ORDER task; each names the control and where it sits.
WEB_INSTRUCTIONS = [
    "Üstteki sekmelerden en soldaki “Genel bakış” sekmesini seç.",
    "Sol sütunda, en üstteki “Başlık” metin alanını seç.",
    "Sol sütunda, “Başlık”ın altındaki “Hatırlatıcı ekle” kutusunu seç.",
    "Sol sütunun altındaki büyük “Notu kaydet” düğmesini seç.",
    "Sağdaki not kartının sağ üst köşesindeki “Ayrıntı” düğmesini seç.",
    "Sağ üst köşedeki “Notlarda ara” arama alanını seç.",
    "Üstteki sekmelerden “Genel bakış”ın sağındaki “Notlar” sekmesini seç.",
    "Sol altta, “Notu kaydet”in sağındaki küçük “Temizle” bağlantısını seç.",
    "Sol sütundaki “Hatırlatıcı ekle” kutusunu yeniden seç.",
    "Sağdaki not kartında yer alan küçük “Ayrıntı” düğmesini yeniden seç.",
    "Sol sütunun üst kısmındaki “Başlık” metin alanını yeniden seç.",
    "Sol sütunun altındaki büyük “Notu kaydet” düğmesini yeniden seç.",
]
# Same normalized13-point layout as upstream CalibrationController.
_X = [50 / 1920, (50 / 1920 + 0.5) / 2, 0.5, (0.5 + 1870 / 1920) / 2, 1870 / 1920]
_Y = [50 / 1080, (50 / 1080 + 0.5) / 2, 0.5, (0.5 + 1030 / 1080) / 2, 1030 / 1080]
CALIBRATION_POINTS = [
    (_X[x], _Y[y])
    for x, y in [
        (0, 0),
        (2, 0),
        (4, 0),
        (1, 1),
        (3, 1),
        (0, 2),
        (4, 2),
        (1, 3),
        (3, 3),
        (0, 4),
        (2, 4),
        (4, 4),
        (2, 2),
    ]
]
CHECK_POINTS = [(0.25, 0.25), (0.75, 0.25), (0.5, 0.38), (0.25, 0.75), (0.75, 0.75)]
TRIAL_ORDER = [
    "circle",
    "diamond",
    "square",
    "triangle",
    "square",
    "circle",
    "triangle",
    "diamond",
    "triangle",
    "square",
    "diamond",
    "circle",
]


def finite_pair(value):
    return value is not None and len(value) == 2 and all(math.isfinite(v) for v in value)


def fixation_errors(offsets):
    if not offsets:
        return None
    values = np.asarray(offsets, dtype=float)
    bias = values.mean(axis=0)
    return dict(
        bias_px=bias.tolist(),
        jitter_rms_px=float(np.sqrt(np.mean(np.sum((values - bias) ** 2, axis=1)))),
    )


UNIGAZE_POINTS = [
    (0.5, 0.5),
    (0.1, 0.1),
    (0.5, 0.1),
    (0.9, 0.1),
    (0.9, 0.5),
    (0.9, 0.9),
    (0.5, 0.9),
    (0.1, 0.9),
    (0.1, 0.5),
    (0.3, 0.3),
    (0.7, 0.3),
    (0.7, 0.7),
    (0.3, 0.7),
]


class Session:
    def __init__(self, model_name="mgaze", scenario="shapes"):
        if model_name not in ("mpiifacegaze", "unigaze", "mgaze", "head"):
            raise ValueError("Unknown gaze model")
        if scenario not in ("shapes", "web"):
            raise ValueError("Unknown interaction scenario")
        self.scenario = scenario
        self.targets = WEB_TARGETS if scenario == "web" else SHAPES
        self.trial_order = WEB_ORDER if scenario == "web" else TRIAL_ORDER
        self.model_name = model_name
        self.feature_count = 2 if model_name != "mgaze" else 258
        self.sample_count = 20 if model_name != "mgaze" else 45
        self.calibration_variant = "standard"
        self.calibration_started = self.calibration_seconds = None
        self.calibration_sample_start = None
        self.calibration_points = UNIGAZE_POINTS if model_name != "mgaze" else CALIBRATION_POINTS
        self.raw_check_samples = []
        self.check_offsets, self.raw_check_offsets, self.stabilized_check_offsets = [], [], []
        self.check_gaze = DesktopGazeFilter()
        self.phase = "preparation"
        self.calibrated = False
        # Issue #179: an optional second round fits the eyes after the head.
        self.calibration_stage = "head"
        self.eye_calibrated = False
        self.check_methods = []
        self.quality = {}
        self.skip_check = False  # set from the "calibration_check" preference
        self.message = ""
        self.token = 0
        self.onset = None
        self.index = 0
        self.geometry = None
        self.samples, self.training, self.check_results, self.trials = [], [], [], []
        self.regions = {}
        self.dwell = RegionDwell(seconds=DWELL_SECONDS)
        self.magnet = RegionMagnet()
        self.keyboard = None
        self.key_dwell = RegionDwell(seconds=KEYBOARD_DWELL_SECONDS)
        self.key_magnet = RegionMagnet(pull_seconds=KEYBOARD_PULL_SECONDS)
        self.stabilizer = GazeStabilizer()
        self.ring_point = self.ring_seen = None
        self.paused_at = None
        self.last_point = None
        self.last_sample = None
        self.trial_errors = []

    def transition(self, phase):
        self.phase = phase
        self.calibration_sample_start = None
        self.raw_check_samples = []
        self.check_offsets, self.raw_check_offsets, self.stabilized_check_offsets = [], [], []
        self.check_gaze.reset()
        self.trial_errors = []
        self.token += 1
        self.onset = None
        self.last_sample = None
        self.dwell.reset()
        self.magnet.reset()
        self.key_dwell.reset()
        self.key_magnet.reset()

    @property
    def active_dwell(self):
        return self.key_dwell if self.phase == "keyboard" else self.dwell

    @property
    def active_magnet(self):
        return self.key_magnet if self.phase == "keyboard" else self.magnet

    @property
    def point(self):
        if self.phase == "calibration":
            return self.calibration_points[self.index]
        if self.phase == "check":
            return CHECK_POINTS[self.index]
        return None

    @property
    def expected(self):
        return self.trial_order[self.index] if self.phase == "demo" else None

    @property
    def instruction(self):
        if self.phase != "demo" or self.scenario != "web":
            return None
        return WEB_INSTRUCTIONS[self.index]

    def start_calibration(self, geometry, variant="standard"):
        if variant not in ("standard", "quick") or (
            variant == "quick" and self.model_name == "mgaze"
        ):
            raise ValueError("Bu kalibrasyon seçeneği seçili model için kullanılamıyor.")
        if (
            len(geometry) != 5
            or not all(math.isfinite(x) for x in geometry)
            or geometry[0] < 640
            or geometry[1] < 480
            or geometry[4] <= 0
        ):
            raise ValueError("Invalid window geometry")
        self.calibrated = self.eye_calibrated = False
        self.calibration_stage = "head"
        self.geometry = list(geometry)
        self.calibration_variant = variant
        self.calibration_started = self.calibration_seconds = None
        self.sample_count = 45 if self.model_name == "mgaze" else 10 if variant == "quick" else 20
        self.samples, self.training, self.check_results, self.trials = [], [], [], []
        self.index, self.paused_at = 0, None
        self.message = ""
        self.transition("calibration")

    def ack(self, token, now):
        if token == self.token and self.onset is None and self.paused_at is None:
            self.onset = now
            if self.phase == "calibration" and self.calibration_started is None:
                self.calibration_started = now

    def fail(self, message):
        self.message = message
        self.transition("error")

    def retry_calibration(self):
        if self.phase != "calibration_retry":
            raise ValueError("Tekrar beklenecek kalibrasyon noktası yok.")
        self.samples = []
        self.message = ""
        self.transition("calibration")

    def insufficient_calibration(self):
        self.message = (
            f"{self.index + 1}. noktada {len(self.samples)}/{self.sample_count} geçerli örnek alındı. "
            "Tamamlanan noktalar korundu. Hazır olduğunda bu noktayı tekrar dene."
        )
        self.transition("calibration_retry")

    def geometry_changed(self, geometry):
        if self.geometry is not None and list(geometry) != self.geometry:
            self.calibrated = False
            self.fail("Pencerenin yeri değişti. Bakışlarını yeniden ayarlayalım.")

    def calibration_arrays(self):
        return np.concatenate(self.training), np.repeat(
            self.calibration_points, self.sample_count, axis=0
        )

    def fitted(self):
        self.index = 0
        self.samples = []
        if self.skip_check:
            # Issue #160: Fatih asked to drop the 5-point check after calibration.
            self.calibrated = True
            self.transition("ready")
            return
        self.start_checks(["head" if self.model_name == "head" else "eye"])

    @property
    def check_method(self):
        return self.check_methods[0] if self.phase == "check" and self.check_methods else None

    def start_checks(self, methods):
        self.check_methods = list(methods)
        self.index, self.samples, self.check_results = 0, [], []
        for method in methods:
            self.quality.pop(method, None)
        self.transition("check")

    def finish_check(self, skipped=False):
        method = self.check_method
        if not method:
            return
        rows = [row for row in self.check_results if row["method"] == method]
        count = sum(row["n"] for row in rows)
        total = sum(row["n"] * row["mean_px"] for row in rows if row["n"])
        enough = len(rows) == len(CHECK_POINTS) and all(row["n"] >= 5 for row in rows)
        self.quality[method] = dict(
            skipped=skipped, sufficient=enough, n=count, mean_px=total / count if count else None
        )
        self.check_methods.pop(0)
        self.index, self.samples = 0, []
        self.calibrated = True
        self.transition("check" if self.check_methods else "ready")

    def start_eye_calibration(self):
        """The same points again, now with a still head and only the eyes (Issue #179)."""
        if not self.calibrated or self.geometry is None:
            raise ValueError("Önce kafa kalibrasyonunu tamamla.")
        self.calibration_stage, self.eye_calibrated = "eye", False
        self.index, self.samples, self.training = 0, [], []
        self.message = ""
        self.transition("calibration")

    def finish_eye_calibration(self, fitted):
        """End the eye round; the head calibration stays valid either way."""
        self.eye_calibrated = bool(fitted)
        self.index, self.samples = 0, []
        self.message = ""
        self.transition("ready")

    @property
    def calibrating_eyes(self):
        return self.calibration_stage == "eye" and self.phase in (
            "calibration",
            "calibration_retry",
            "fitting",
        )

    def set_regions(self, regions):
        if self.phase == "keyboard":
            if not regions or not set(regions) <= KEY_IDS:
                raise ValueError("Registered keyboard regions required")
        elif set(regions) != set(self.targets):
            raise ValueError("Registered control regions required")
        clean = {}
        for name, rect in regions.items():
            if len(rect) != 4 or not all(math.isfinite(x) for x in rect):
                raise ValueError("Invalid region")
            x, y, w, h = rect
            if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > 1.00001 or y + h > 1.00001:
                raise ValueError("Region outside viewport")
            for a, b, c, d in clean.values():
                if min(x + w, a + c) > max(x, a) and min(y + h, b + d) > max(y, b):
                    raise ValueError("Overlapping regions")
            clean[name] = list(rect)
        if clean != self.regions:
            self.active_dwell.reset()
            self.active_magnet.reset()
        self.regions = clean

    def start_keyboard(self, suggester=None):
        """Open the keyboard. Uncalibrated use is allowed: keys then need a manual press."""
        if self.phase not in ("preparation", "ready", "results"):
            raise ValueError("Klavye şu anda açılamaz.")
        if self.keyboard is None:
            self.keyboard = Keyboard(suggester)
        else:
            self.keyboard.reset()
        self.regions = {}
        self.paused_at = None
        self.stabilizer.reset()
        self.ring_point = self.ring_seen = None
        self.transition("keyboard")

    def press_key(self, key, now, modality):
        if self.phase != "keyboard" or self.keyboard is None:
            raise ValueError("Klavye açık değil.")
        if not self.keyboard.press(key, now, modality):
            return False
        # The next key needs a fresh pull and dwell, also for a repeated letter.
        self.key_dwell.reset()
        self.key_magnet.reset()
        return True

    def start_demo(self):
        if self.phase not in ("ready", "results") and not self.calibrated:
            raise ValueError("Önce göz ayarını tamamla.")
        self.index = 0
        self.trials = []
        self.paused_at = None
        self.stabilizer.reset()
        self.ring_point = self.ring_seen = None
        self.transition("demo")

    def pause(self, now):
        self.dwell.reset()
        self.magnet.reset()
        self.key_dwell.reset()
        self.key_magnet.reset()
        self.stabilizer.reset()
        if self.phase in ("demo", "keyboard") and self.paused_at is None:
            self.paused_at = now
        elif self.check_method:
            while self.check_method:
                self.finish_check(skipped=True)
        elif self.calibrating_eyes:
            self.finish_eye_calibration(False)
        elif self.phase in ("calibration", "calibration_retry", "check", "fitting"):
            self.calibrated = False
            self.fail("Göz ayarı yarıda kaldı. Hazır olduğunda yeniden başlayabilirsin.")

    def resume(self, now):
        if self.phase in ("demo", "keyboard") and self.paused_at is not None:
            if self.onset is not None:
                self.onset += now - self.paused_at
            else:
                self.token += 1
            self.paused_at = None
            self.dwell.reset()
            self.magnet.reset()
            self.key_dwell.reset()
            self.key_magnet.reset()

    def record_trial_error(self, point):
        """Display/record-only distance to the requested control; never affects dwell."""
        rect = self.regions.get(self.expected)
        if rect is None or not self.geometry:
            return
        center = np.array([rect[0] + rect[2] / 2, rect[1] + rect[3] / 2])
        self.trial_errors.append(
            float(np.linalg.norm((np.array(point) - center) * self.geometry[:2]))
        )

    def update_ring(self, now, point):
        """Keep the ring steady through a blink instead of hiding and reshowing it."""
        if finite_pair(point):
            self.ring_point, self.ring_seen = list(point), now
        elif self.ring_seen is not None and now - self.ring_seen > self.active_magnet.max_gap:
            self.ring_point = self.ring_seen = None

    def finish_trial(self, selected, elapsed):
        self.trials.append(
            dict(
                expected=self.expected,
                selected=selected,
                outcome="timeout"
                if selected is None
                else "correct"
                if selected == self.expected
                else "incorrect",
                elapsed_s=elapsed,
                mean_error_px=float(np.mean(self.trial_errors)) if self.trial_errors else None,
                error_samples=len(self.trial_errors),
                modality="gaze",
                scenario=self.scenario,
                target_size_px=[
                    self.regions[self.expected][2] * self.geometry[0],
                    self.regions[self.expected][3] * self.geometry[1],
                ]
                if self.expected in self.regions and self.geometry
                else None,
            )
        )
        self.index += 1
        self.transition("results" if self.index == len(self.trial_order) else "demo")

    def sample(self, now, features, point, raw_point=None):
        self.last_point = list(point) if finite_pair(point) else None
        if self.paused_at is not None or self.onset is None:
            return
        if self.last_sample is not None and now <= self.last_sample:
            self.dwell.reset()
            return
        self.last_sample = now
        elapsed = now - self.onset
        if self.phase == "calibration":
            quick = self.calibration_variant == "quick"
            timed = self.model_name != "mgaze" and not quick
            settle = 1.0 if quick else 1.5
            if elapsed > (5.0 if quick else 15.0):
                self.insufficient_calibration()
                return
            accepted = False
            if elapsed >= settle and (not timed or elapsed < 7.5) and features is not None:
                a = np.asarray(features, dtype=np.float32)
                count = self.feature_count if self.calibration_stage == "head" else EYE_FEATURES
                if a.shape == (count,) and np.isfinite(a).all():
                    accepted = True
                    self.samples.append(a.copy())
                    if self.calibration_sample_start is None:
                        self.calibration_sample_start = now
            enough = len(self.samples) >= self.sample_count
            if quick:
                finished = enough and accepted and now - self.calibration_sample_start >= 1.0
            else:
                finished = elapsed >= 7.5 if timed else enough
            if finished:
                if not enough:
                    self.insufficient_calibration()
                    return
                indices = np.linspace(0, len(self.samples) - 1, self.sample_count, dtype=int)
                self.training.append(np.array(self.samples)[indices])
                self.samples = []
                self.index += 1
                final = self.index == len(self.calibration_points)
                if (
                    final
                    and self.calibration_stage == "head"
                    and self.calibration_started is not None
                ):
                    self.calibration_seconds = now - self.calibration_started
                self.transition("fitting" if final else "calibration")
        elif self.phase == "check":
            if 1 <= elapsed < 3 and finite_pair(point):
                offset = (np.asarray(point) - self.point) * self.geometry[:2]
                self.check_offsets.append(offset)
                self.samples.append(float(np.linalg.norm(offset)))
                if finite_pair(raw_point):
                    raw_offset = (np.asarray(raw_point) - self.point) * self.geometry[:2]
                    self.raw_check_offsets.append(raw_offset)
                    self.raw_check_samples.append(float(np.linalg.norm(raw_offset)))
                    self.stabilized_check_offsets.append(self.check_gaze.update(now, raw_offset))
            if elapsed >= 3:
                self.check_results.append(
                    dict(
                        target=list(self.point),
                        method=self.check_method,
                        n=len(self.samples),
                        mean_px=float(np.mean(self.samples)) if self.samples else None,
                        filtered_fixation=fixation_errors(self.check_offsets),
                        raw_fixation=fixation_errors(self.raw_check_offsets),
                        desktop_fixation=fixation_errors(self.stabilized_check_offsets),
                        raw_n=len(self.raw_check_samples),
                        raw_mean_px=float(np.mean(self.raw_check_samples))
                        if self.raw_check_samples
                        else None,
                    )
                )
                self.samples = []
                self.index += 1
                if self.index == len(CHECK_POINTS):
                    self.finish_check()
                else:
                    self.transition("check")
        elif self.phase == "demo":
            if elapsed >= 15:
                self.finish_trial(None, 15.0)
                return
            gaze = point
            if finite_pair(point):
                point = self.stabilizer.update(now, point, self.geometry[:2])
                self.last_point = point
            else:
                self.stabilizer.missing()
            if elapsed >= 1 and not finite_pair(point):
                # A brief measurement gap holds, but never advances, the dwell.
                self.dwell.missing(now)
                self.update_ring(now, None)
                return
            target = None
            if elapsed >= 1:
                # Error stays on the unassisted gaze; selection uses the assisted point.
                self.record_trial_error(gaze)
                point = self.magnet.update(now, point, self.regions, self.geometry[:2])
                self.last_point = point
                # Dwell starts only once the pull has settled, so a passing glance
                # that merely attracts the cursor can never select a control.
                if self.magnet.settled:
                    target = self.magnet.target
            self.update_ring(now, self.last_point)
            if self.dwell.update(now, target):
                self.finish_trial(target, elapsed)
        elif self.phase == "keyboard":
            if not self.calibrated or not self.geometry or not self.regions:
                return
            if not finite_pair(point):
                self.stabilizer.missing()
                self.key_dwell.missing(now)
                self.update_ring(now, None)
                return
            point = self.stabilizer.update(now, point, self.geometry[:2])
            point = self.key_magnet.update(now, point, self.regions, self.geometry[:2])
            self.last_point = point
            self.update_ring(now, point)
            # As in the selection tasks, a key is chosen only after the pull settles.
            target = self.key_magnet.target if self.key_magnet.settled else None
            if self.key_dwell.update(now, target):
                self.press_key(target, now, "gaze")

    def measurement_progress(self, now):
        if self.phase not in ("calibration", "check"):
            return None
        calibrating = self.phase == "calibration"
        quick = self.calibration_variant == "quick"
        sample_based = calibrating and (quick or self.model_name == "mgaze")
        duration = (5.0 if quick else 7.5) if calibrating else 3.0
        settle = 1.5 if calibrating and not quick else 1.0
        elapsed = max(0, now - self.onset) if self.onset is not None else 0
        fraction = max(0, 1 - elapsed / duration)
        samples = len(self.samples)
        if sample_based:
            samples = min(samples, self.sample_count)
            fraction = 1 - samples / self.sample_count
            if quick and self.calibration_sample_start is not None:
                fraction = max(fraction, 1 - (self.last_sample - self.calibration_sample_start))
        return dict(
            index=self.index + 1,
            total=len(self.calibration_points) if calibrating else len(CHECK_POINTS),
            remaining_s=max(0, duration - elapsed),
            sample_based=sample_based,
            samples=samples,
            required_samples=self.sample_count,
            remaining_fraction=fraction,
            settling=elapsed < settle,
            phase=self.phase,
        )

    def snapshot(self):
        return dict(
            phase=self.phase,
            calibration_variant=self.calibration_variant,
            calibration_seconds=self.calibration_seconds,
            calibration_stage=self.calibration_stage,
            eye_calibrated=self.calibrated and self.eye_calibrated,
            scenario=self.scenario,
            can_demo=self.calibrated or self.phase in ("ready", "results"),
            message=self.message,
            token=self.token,
            index=self.index,
            point=self.point,
            expected=self.expected,
            instruction=self.instruction,
            paused=self.paused_at is not None,
            dwell_target=self.active_dwell.target,
            dwell_progress=self.active_dwell.progress,
            sample_count=len(self.samples),
            checks=list(self.check_results),
            check_method=self.check_method,
            quality=dict(self.quality),
            trials=list(self.trials),
            total_trials=len(self.trial_order),
            gaze_ring=dict(
                point=self.ring_point,
                radius_px=self.active_magnet.radius,
                target=self.active_magnet.target,
                strength=self.active_magnet.strength,
            )
            if self.phase in ("demo", "keyboard")
            and self.paused_at is None
            and self.ring_point is not None
            else None,
            keyboard=self.keyboard.snapshot()
            if self.phase == "keyboard" and self.keyboard is not None
            else None,
        )
