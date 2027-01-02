"""Validated appearance and keyboard preferences, independent of calibration records."""

import json
import os
import tempfile
from pathlib import Path
from uuid import uuid4

DEFAULTS = {
    "theme": "lavender",
    "reduced_motion": False,
    "word_suggestions": True,
    "keyboard_size": "medium",
    "desktop_keyboard_size": "small",
    "keyboard_position": "auto",
    "wink_left": "left",
    "wink_right": "right",
    "smile": "left",
    "mouth_open": "scroll",
    "pucker": "recentre",
    "brows": "double",
    # Issue #160: a switched-off gesture is not detected at all (its action is kept).
    "wink_right_enabled": True,
    "wink_left_enabled": True,
    "smile_enabled": True,
    "mouth_open_enabled": True,
    "pucker_enabled": False,
    "brows_enabled": True,
    "calibration_check": False,
    "magnet_strength": "medium",
    "face_hold": True,
    # Issue #179: the eyes move the cursor while the head is still (head mode). Off
    # starts no gaze model at all.
    "eye_assist": False,
    "preferred_mode": "head",
    "microphone": "",
    "browser_fields": True,
    "wink_sensitivity": "medium",
    "wink_right_min_ms": 250,
    "wink_left_min_ms": 550,
    "wink_max_ms": 1000,
    "long_blink_ms": 1000,
    "smile_hold_ms": 400,
    "mouth_open_hold_ms": 500,
    "pucker_hold_ms": 800,
    "brows_hold_ms": 400,
}
# What a face gesture does (Issue #160).
GESTURE_KEYS = ("wink_right", "wink_left", "smile", "mouth_open", "pucker", "brows")
ACTIONS = ("left", "right", "double", "drag", "scroll", "keyboard", "menu", "recentre")
ENABLED_KEYS = tuple(f"{key}_enabled" for key in GESTURE_KEYS)
# Per-user detection times (Issue #160): (minimum, maximum) in ms, 50 ms steps.
GESTURE_TIMES = {
    "wink_right_min_ms": (100, 800),
    "wink_left_min_ms": (200, 1000),
    "wink_max_ms": (500, 2000),
    "long_blink_ms": (500, 3000),
    "smile_hold_ms": (200, 1500),
    "mouth_open_hold_ms": (200, 2000),
    "pucker_hold_ms": (300, 2000),
    "brows_hold_ms": (200, 1500),
}
SENSITIVITIES = ("low", "medium", "high")
# Desktop magnet strength (Issue #160): "off" or a RingMagnet level.
MAGNET_STRENGTHS = ("off", "weak", "medium", "strong")
KEYBOARD_SIZES = ("small", "medium", "large")
THEMES = ("lavender", "sage", "dark", "copper")
DEFAULT_PATH = Path.home() / ".eye-tracker" / "desktop-preferences.json"


def validated(values):
    if not isinstance(values, dict):
        raise ValueError("Geçersiz görünüm ayarı.")
    values = dict(values)
    if "magnet" in values:
        # Before the strength setting the magnet was a switch: off stays off, and on
        # becomes the new default level.
        magnet = values.pop("magnet")
        if type(magnet) is not bool:
            raise ValueError("Bu ayar açık veya kapalı olmalı.")
        values.setdefault("magnet_strength", "medium" if magnet else "off")
    # The head-pointer choice left Settings (Fatih, 2026-12-01: nose tip for now).
    values.pop("head_signal", None)
    values.pop("scroll_stop", None)  # replaced by the scroll toggle and long closure
    if set(values) - DEFAULTS.keys():
        raise ValueError("Geçersiz görünüm ayarı.")
    for key in GESTURE_KEYS:
        # Before the per-gesture switches an action of "off" meant switched off, and
        # every other saved action meant switched on.
        if key in values and f"{key}_enabled" not in values:
            values[f"{key}_enabled"] = values[key] != "off"
        if values.get(key) == "off":
            values[key], values[f"{key}_enabled"] = DEFAULTS[key], False
    # Earlier releases shared the size setting and saved Medium by default.
    if values.get("keyboard_size") in ("small", "large"):
        values.setdefault("desktop_keyboard_size", values["keyboard_size"])
    result = DEFAULTS | values
    device = result["microphone"]
    if not isinstance(device, str) or len(device) > 256 or (device and not device.isprintable()):
        raise ValueError("Geçersiz mikrofon.")
    if result["theme"] not in THEMES:
        raise ValueError("Geçersiz renk teması.")
    if type(result["reduced_motion"]) is not bool:
        raise ValueError("Hareket ayarı açık veya kapalı olmalı.")
    if type(result["word_suggestions"]) is not bool:
        raise ValueError("Kelime önerisi ayarı açık veya kapalı olmalı.")
    if any(result[key] not in KEYBOARD_SIZES for key in ("keyboard_size", "desktop_keyboard_size")):
        raise ValueError("Geçersiz klavye boyutu.")
    if result["keyboard_position"] not in ("auto", "top", "bottom"):
        raise ValueError("Geçersiz klavye konumu.")
    if any(result[key] not in ACTIONS for key in GESTURE_KEYS):
        raise ValueError("Geçersiz yüz hareketi eylemi.")
    for key in ("calibration_check", "face_hold", "eye_assist", "browser_fields", *ENABLED_KEYS):
        if type(result[key]) is not bool:
            raise ValueError("Bu ayar açık veya kapalı olmalı.")
    if "preferred_mode" not in values and result["eye_assist"]:
        result["preferred_mode"] = "hybrid"
    if result["preferred_mode"] not in ("head", "eye", "hybrid"):
        raise ValueError("Geçersiz kontrol yöntemi.")
    result["eye_assist"] = result["preferred_mode"] == "hybrid"
    if result["magnet_strength"] not in MAGNET_STRENGTHS:
        raise ValueError("Geçersiz mıknatıs gücü.")
    if result["wink_sensitivity"] not in SENSITIVITIES:
        raise ValueError("Geçersiz göz kırpma hassasiyeti.")
    for key, (low, high) in GESTURE_TIMES.items():
        value = result[key]
        if type(value) is not int or not low <= value <= high or value % 50:
            raise ValueError("Algılama süresi geçersiz.")
    return result


def _name(value):
    if (
        not isinstance(value, str)
        or not 1 <= len(value.strip()) <= 40
        or not value.strip().isprintable()
    ):
        raise ValueError("Profil adı 1–40 karakter olmalı.")
    return value.strip()


def _phrases(values):
    if not isinstance(values, list) or any(
        not isinstance(text, str) or not text.strip() or not text.isprintable() or len(text) > 120
        for text in values
    ):
        raise ValueError("İfade 1–120 karakter olmalı.")
    phrases = [text.strip() for text in values]
    if len(set(phrases)) != len(phrases):
        raise ValueError("Bu ifade zaten kayıtlı.")
    return phrases


def _saved_settings(values):
    if isinstance(values, dict) and values.get("theme") in ("sunflower", "atlas", "ocean", "plum"):
        values = values | {"theme": DEFAULTS["theme"]}
    return validated(values)


class Profiles:
    """Keep the active ID and all settings in one atomic local write."""

    def __init__(self, path):
        self.path = path
        self.active = "default"
        self.entries = {"default": {"name": "Varsayılan", "settings": dict(DEFAULTS)}}
        self.read_error = False
        try:
            data = json.loads(path.read_text())
            if isinstance(data, dict) and "profiles" in data:
                if data["version"] != 1 or data["active"] not in data["profiles"]:
                    raise ValueError
                entries = {}
                for key, entry in data["profiles"].items():
                    if key != "default" and (
                        len(key) != 32 or any(c not in "0123456789abcdef" for c in key)
                    ):
                        raise ValueError
                    entries[key] = {
                        "name": _name(entry["name"]),
                        "settings": _saved_settings(entry["settings"]),
                    }
                    if "phrases" in entry:
                        entries[key]["phrases"] = _phrases(entry["phrases"])
                    for field in ("assessment", "undo"):
                        if field in entry and isinstance(entry[field], dict):
                            entries[key][field] = entry[field]
                self.entries, self.active = entries, data["active"]
            else:
                # Upgrade the flat file on the first successful write.
                self.entries["default"]["settings"] = _saved_settings(data)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.read_error = True

    @property
    def settings(self):
        return self.entries[self.active]["settings"]

    @property
    def assessment(self):
        entry = self.entries[self.active]
        return entry.get("assessment"), entry.get("undo")

    def update(self, action, payload):
        if self.read_error:
            raise ValueError("Ayar dosyası okunamadı. Mevcut dosya korunuyor.")
        active = self.active
        entries = self.entries.copy()
        entry = entries[active].copy()
        entries[active] = entry
        if action == "aac_phrases":
            entry["phrases"] = _phrases(payload)
        elif action == "movement_save":
            entry["assessment"] = payload
        elif action in ("movement_apply", "movement_undo"):
            report, undo = self.assessment
            applying = action == "movement_apply"
            source = report if applying else undo
            if not source or source["id"] != payload["id"] or not source["patch"]:
                raise ValueError("Öneri artık geçerli değil.")
            patch = source["patch"]
            allowed = {*GESTURE_KEYS, *ENABLED_KEYS, *GESTURE_TIMES, "wink_sensitivity"}
            if set(patch) - allowed:
                raise ValueError("Geçersiz hareket ayarı.")
            entry["settings"] = validated(self.settings | patch)
            if applying:
                entry["undo"] = {"id": report["id"], "patch": {k: self.settings[k] for k in patch}}
                entry["assessment"] = report | {"patch": {}, "reasons": []}
            else:
                del entry["undo"]
                if report:
                    entry["assessment"] = report | {"patch": {}, "reasons": []}
        elif action == "preferences":
            values = self.settings | payload
            if "eye_assist" in payload and "preferred_mode" not in payload:
                values.pop("preferred_mode")
            entry["settings"] = validated(values)
            if payload.keys() & {*GESTURE_KEYS, *ENABLED_KEYS, *GESTURE_TIMES, "wink_sensitivity"}:
                if "assessment" in entry:
                    entry["assessment"] = entry["assessment"] | {"patch": {}, "reasons": []}
                if "undo" in entry and payload.keys() & entry["undo"]["patch"].keys():
                    del entry["undo"]
        elif action in ("profile_create", "profile_rename"):
            name = _name(payload["name"])
            if any(
                e["name"].casefold() == name.casefold()
                for k, e in entries.items()
                if action == "profile_create" or k != active
            ):
                raise ValueError("Bu profil adı zaten kullanılıyor.")
            if action == "profile_create":
                active = uuid4().hex
                entries[active] = {"name": name, "settings": dict(DEFAULTS)}
            else:
                entries[active] = entries[active] | {"name": name}
        elif action == "profile_switch":
            active = payload["id"]
            if active not in entries:
                raise ValueError("Profil bulunamadı.")
        elif action == "profile_delete":
            if len(entries) == 1 or payload["id"] != active:
                raise ValueError("Bu profil silinemez.")
            del entries[active]
            active = next(iter(entries))
        else:
            raise ValueError("Geçersiz profil işlemi.")
        _save(self.path, {"version": 1, "active": active, "profiles": entries})
        self.active, self.entries = active, entries


def load(path):
    return Profiles(path).settings


def _save(path, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
            name = f.name
            json.dump(values, f)
        os.replace(name, path)
    finally:
        if name is not None and os.path.exists(name):
            os.unlink(name)
