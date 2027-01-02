import json

from experiments.desktop_demo.runtime import DesktopAPI


def test_appearance_survives_restart_without_camera_or_calibration(tmp_path):
    path = tmp_path / "settings.json"
    api = DesktopAPI(preferences_path=path)
    assert api.snapshot()["preferences"] == {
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
        "wink_right_enabled": True,
        "wink_left_enabled": True,
        "smile_enabled": True,
        "mouth_open_enabled": True,
        "pucker_enabled": False,
        "brows_enabled": True,
        "calibration_check": False,
        "magnet_strength": "medium",
        "face_hold": True,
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
    assert api.command("preferences", {"theme": "copper", "reduced_motion": True})["ok"]
    other = DesktopAPI(preferences_path=path)
    assert other.snapshot()["preferences"] == {
        "theme": "copper",
        "reduced_motion": True,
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
        "wink_right_enabled": True,
        "wink_left_enabled": True,
        "smile_enabled": True,
        "mouth_open_enabled": True,
        "pucker_enabled": False,
        "brows_enabled": True,
        "calibration_check": False,
        "magnet_strength": "medium",
        "face_hold": True,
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
    assert other.snapshot()["camera"] == "off"
    assert not other.snapshot()["can_demo"]
    assert (
        json.loads(path.read_text())["profiles"]["default"]["settings"]
        == other.snapshot()["preferences"]
    )


def test_invalid_preferences_do_not_change_disk_or_session(tmp_path):
    api = DesktopAPI(preferences_path=tmp_path / "settings.json")
    for payload in ({"theme": "unknown"}, {"reduced_motion": "false"}, {"model": "mgaze"}):
        assert not api.command("preferences", payload)["ok"]
    assert not (tmp_path / "settings.json").exists()
    assert api.snapshot()["phase"] == "preparation"


def test_damaged_preferences_fall_back_safely(tmp_path):
    path = tmp_path / "settings.json"
    for value in ("broken", "null", "[]", '{"theme": "bad"}'):
        path.write_text(value)
        api = DesktopAPI(preferences_path=path)
        assert api.snapshot()["preferences"]["theme"] == "lavender"
        assert path.read_text() == value


def test_preferences_write_failure_keeps_previous_settings_and_calibration(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("occupied")
    api = DesktopAPI(preferences_path=blocker / "settings.json")
    api._session.phase = "ready"
    api._session.calibrated = True
    result = api.command("preferences", {"theme": "sage"})
    assert not result["ok"]
    assert api.snapshot()["preferences"]["theme"] == "lavender"
    assert api.snapshot()["phase"] == "ready"
    assert api.snapshot()["can_demo"]


def test_legacy_explicit_large_size_is_preserved_for_desktop(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"keyboard_size":"large"}')
    api = DesktopAPI(preferences_path=path)
    assert api.desktop_keyboard_size() == "large"
    assert api.command("preferences", {"desktop_keyboard_size": "small"})["ok"]
    assert api.desktop_keyboard_size() == "small"
    assert api.keyboard_size() == "large"
    api.close()


def test_new_desktop_themes_can_be_saved_and_reloaded(tmp_path):
    path = tmp_path / "settings.json"
    api = DesktopAPI(preferences_path=path)
    try:
        for theme in ("lavender", "sage", "copper", "dark"):
            assert api.command("preferences", {"theme": theme})["ok"]
            assert json.loads(path.read_text())["profiles"]["default"]["settings"]["theme"] == theme
    finally:
        api.close()
    reloaded = DesktopAPI(preferences_path=path)
    assert reloaded.snapshot()["preferences"]["theme"] == "dark"
    reloaded.close()


def test_removed_themes_fall_back_without_losing_settings(tmp_path):
    path = tmp_path / "settings.json"
    for theme in ("sunflower", "atlas", "ocean", "plum"):
        path.write_text(json.dumps({"theme": theme, "reduced_motion": True}))
        api = DesktopAPI(preferences_path=path)
        try:
            settings = api.snapshot()["preferences"]
            assert settings["theme"] == "lavender"
            assert settings["reduced_motion"]
            assert not api.command("preferences", {"theme": theme})["ok"]
        finally:
            api.close()
