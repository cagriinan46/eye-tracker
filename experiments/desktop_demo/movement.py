"""Guided gesture trials. Only aggregate results leave the in-memory assessment."""

import math
from collections import Counter
from statistics import median
from uuid import uuid4

from .eye_gestures import MAX_GAP_SECONDS, SENSITIVITY, EyeGestures
from .preferences import GESTURE_TIMES

NAMES = {
    "wink_right": "Sağ göz kırpma",
    "wink_left": "Sol göz kırpma",
    "smile": "Gülümseme",
    "mouth_open": "Ağız açma",
    "brows": "Kaş kaldırma",
    "pucker": "Dudak büzme",
}
WINKS = ("wink_right", "wink_left")
LEVELS = {"low": "düşük", "medium": "orta", "high": "yüksek"}
REPEATS = 3


def timing_key(name):
    return name + ("_min_ms" if name in WINKS else "_hold_ms")


def onset(detector, name):
    if name in WINKS:
        return detector.start
    if name == "smile":
        return detector.smile_since
    return detector.held_since[name]


def measure(settings, neutral, trials):
    """Replay each repetition with the same neutral baseline and all gestures enabled."""
    detector = EyeGestures()
    detector.configure(settings)
    false = Counter(detector.feed(neutral))
    rows = {}
    for name in NAMES:
        hits = 0
        durations = []
        for samples in trials.get(name, []):
            detector = EyeGestures()
            detector.configure(settings)
            detector.feed(neutral)
            detector.reset()
            detector.last_event = None
            events = []
            lengths = []
            for sample in samples:
                start = onset(detector, name)
                fired = detector.feed([sample])
                events.extend(fired)
                if start is not None and onset(detector, name) is None:
                    if name not in WINKS or name in fired:
                        lengths.append(round((sample[0] - start) * 1000))
            if events == [name] and lengths:
                hits += 1
                durations.append(max(lengths))
        rows[name] = dict(
            hits=hits,
            valid=len(trials.get(name, [])),
            false=false[name],
            duration_ms=round(median(durations)) if durations else None,
        )
    return rows


def evaluate(settings, neutral, trials, skipped):
    def complete(samples, minimum):
        return (
            len(samples) >= 17
            and samples[-1][0] - samples[0][0] >= minimum
            and all(
                0 < b[0] - a[0] <= MAX_GAP_SECONDS
                for a, b in zip(samples, samples[1:], strict=False)
            )
        )

    trials = (
        {k: [x for x in repeats if complete(x, 1)] for k, repeats in trials.items()}
        if complete(neutral, 4)
        else {}
    )
    rows = measure(settings, neutral, trials)
    patch, reasons = {}, []
    for name, row in rows.items():
        row["skipped"] = name in skipped
    # A single sensitivity controls both eyes. Require both sides to improve
    # collectively with no missed repetitions or neutral triggers.
    if all(rows[k]["valid"] == REPEATS and k not in skipped for k in WINKS) and any(
        rows[k]["false"] or rows[k]["hits"] < REPEATS for k in WINKS
    ):
        for level in SENSITIVITY:
            if level == settings["wink_sensitivity"]:
                continue
            alt = measure(
                settings | {"wink_sensitivity": level}, neutral, {k: trials[k] for k in WINKS}
            )
            if all(alt[k]["hits"] == REPEATS and not alt[k]["false"] for k in WINKS):
                patch["wink_sensitivity"] = level
                reasons.append(
                    f"Göz hassasiyeti → {LEVELS[level]}. Bu ayarla iki gözde toplam 6/6 tekrar ve nötr yüzde sıfır tetikleme."
                )
                break

    assigned = {settings[k] for k in NAMES if settings[k + "_enabled"]}
    reliable_actions = set()
    for name, row in rows.items():
        if row["skipped"] or row["valid"] != REPEATS:
            continue
        label = NAMES[name]
        enabled = name + "_enabled"
        if name in WINKS and "wink_sensitivity" in patch:
            continue
        if row["false"]:
            if settings[enabled] and row["false"] >= 2:
                patch[enabled] = False
                reasons.append(f"{label} → kapat. Nötr yüzde {row['false']} kez tetiklendi.")
            continue
        key = timing_key(name)
        low, high = GESTURE_TIMES[key]
        duration = row["duration_ms"]
        if row["hits"] != REPEATS:
            # A short movement can miss the current threshold. Check the supported
            # lower bound, then verify the proposed value on all three trials.
            shorter = measure(settings | {key: low}, neutral, {name: trials[name]})[name]
            if shorter["hits"] != REPEATS:
                continue
            duration = shorter["duration_ms"]
        value = max(low, min(high, 50 * int(duration * 0.75 / 50)))
        if value != settings[key]:
            result = measure(settings | {key: value}, neutral, {name: trials[name]})[name]
            if result["hits"] == REPEATS and not result["false"]:
                patch[key] = value
                reasons.append(
                    f"{label} → {value} ms. Ortanca süre {duration} ms, önerilen sürede 3/3 tekrar algılandı."
                )
        if row["hits"] != REPEATS and key not in patch:
            continue
        if not settings[enabled]:
            patch[enabled] = True
            reasons.append(f"{label} → aç. 3/3 temiz tekrar, nötr yüzde tetikleme yok.")
        # Keep one reliable gesture for each existing command before offering
        # an unused command on a duplicate gesture.
        if settings[name] in reliable_actions or (
            not settings[enabled] and settings[name] in assigned
        ):
            for action, title in (("left", "Sol tık"), ("menu", "Menü"), ("keyboard", "Klavye")):
                if action not in assigned:
                    patch[name] = action
                    reasons.append(f"{label} → {title}. Mevcut komut başka bir jeste de atanmış.")
                    break
        action = patch.get(name, settings[name])
        reliable_actions.add(action)
        assigned.add(action)
    return dict(id=uuid4().hex, rows=rows, patch=patch, reasons=reasons)


class MovementTest:
    def __init__(self, settings, now):
        self.settings = settings
        self.remaining = [None, *NAMES]
        self.trials = {}
        self.skipped = set()
        self.neutral = []
        self.result = None
        self.feedback = ""
        self.restart(now)

    def restart(self, now, warning=""):
        self.samples = []
        self.after = now
        self.warning = warning
        self.ready = False
        self.progress = 0
        self.release = None
        self.detected = False
        self.attempt = False
        self.detector = EyeGestures()
        if self.remaining and (name := self.remaining[0]):
            # Capture even brief attempts. Evaluation replays them at the user's
            # real thresholds before proposing any change.
            key = timing_key(name)
            self.detector.configure(
                self.settings | {key: GESTURE_TIMES[key][0], "wink_sensitivity": "high"}
            )
            self.detector.feed(self.neutral)
            self.detector.reset()
            self.detector.last_event = None

    def snapshot(self):
        if self.result:
            return {
                "done": True,
                "reliable": [
                    NAMES[k]
                    for k, row in self.result["rows"].items()
                    if row["hits"] == REPEATS and not row["false"] and not row["skipped"]
                ],
                "changes": len(self.result["patch"]),
            }
        name = self.remaining[0]
        return dict(
            name=name,
            step=len(NAMES) + 1 - len(self.remaining),
            total=len(NAMES),
            progress=self.progress,
            detected=self.detected,
            feedback=self.feedback,
            label=NAMES.get(name, "Nötr yüz"),
            repeat=len(self.trials.get(name, [])) + 1,
            warning=self.warning,
            ready=self.ready,
        )

    def advance(self, now, skip=False):
        name = self.remaining.pop(0)
        if skip:
            self.skipped.add(name)
            self.feedback = f"{NAMES[name]} atlandı."
        if not self.remaining:
            self.result = evaluate(self.settings, self.neutral, self.trials, self.skipped)
            self.trials.clear()
            self.neutral.clear()
        self.restart(now)

    def feed(self, samples, now):
        if self.result:
            return
        for sample in samples or ():
            if (
                not isinstance(sample, (list, tuple))
                or len(sample) != 7
                or any(type(x) not in (float, int) or not math.isfinite(x) for x in sample)
                or any(not 0 <= x <= 1 for x in sample[1:])
            ):
                self.restart(now, "Geçersiz ölçüm. Aynı adımı tekrarla.")
                return
            stamp = sample[0]
            if stamp < self.after or stamp > now or now - stamp > 0.3:
                continue
            if self.samples:
                gap = stamp - self.samples[-1][0]
                if gap <= 0:
                    continue
                if gap > MAX_GAP_SECONDS:
                    self.restart(now, "Takip kesildi. Aynı adımı tekrarla.")
                    return
            self.samples.append(sample)
            elapsed = stamp - self.samples[0][0]
            name = self.remaining[0]
            if not self.ready:
                self.progress = min(100, round(elapsed * 100))
                if elapsed >= 1:
                    self.ready = True
                    self.warning = self.feedback = ""
                    self.progress = 0
                    self.samples = [sample]
                continue
            if name is None:
                self.progress = min(100, round(elapsed * 25))
                if elapsed >= 4 and len(self.samples) >= 17:
                    self.neutral = self.samples
                    self.feedback = "Dinlenme ölçümü tamamlandı."
                    self.advance(now)
                    return
                continue

            fired = self.detector.feed([sample])
            self.attempt |= name in fired
            start = onset(self.detector, name)
            target_seconds = self.settings[timing_key(name)] / 1000
            held = stamp - start if start is not None else 0
            # Give the release cue at the profile's threshold, but retain a
            # shorter, completed attempt for replay at a lower threshold.
            if self.attempt and (start is None or held >= target_seconds):
                self.detected = True
            self.progress = 100 if self.detected else min(99, round(100 * held / target_seconds))
            if (
                self.detected
                and start is None
                and not self.detector.active
                and not self.detector.pending
            ):
                if self.release is None:
                    self.release = stamp
                if stamp - self.release >= 0.35 and elapsed >= 1 and len(self.samples) >= 17:
                    repeats = self.trials.setdefault(name, [])
                    repeats.append(self.samples)
                    self.feedback = f"{NAMES[name]} · {len(repeats)}/{REPEATS} kaydedildi."
                    if len(repeats) == REPEATS:
                        self.advance(now)
                    else:
                        self.restart(now)
                    return
            else:
                self.release = None
            if elapsed >= 7:
                self.restart(now, "Hareket tamamlanmadı. Tekrar dene veya bu hareketi atla.")
                return
        last = self.samples[-1][0] if self.samples else self.after
        if now - last > 0.3:
            self.restart(now, "Yüz takibi bekleniyor. Bu deneme sayılmadı.")
