"""Validated appearance and keyboard preferences, independent of calibration records."""

import json
import os
import tempfile
from pathlib import Path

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
THEMES = ("lavender", "sunflower", "sage", "dark", "atlas", "copper", "ocean", "plum")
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
    if result["magnet_strength"] not in MAGNET_STRENGTHS:
        raise ValueError("Geçersiz mıknatıs gücü.")
    if result["wink_sensitivity"] not in SENSITIVITIES:
        raise ValueError("Geçersiz göz kırpma hassasiyeti.")
    for key, (low, high) in GESTURE_TIMES.items():
        value = result[key]
        if type(value) is not int or not low <= value <= high or value % 50:
            raise ValueError("Algılama süresi geçersiz.")
    return result


def load(path):
    try:
        return validated(json.loads(path.read_text()))
    except (OSError, ValueError, TypeError):
        return dict(DEFAULTS)


def save(path, values):
    values = validated(values)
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
    return values
