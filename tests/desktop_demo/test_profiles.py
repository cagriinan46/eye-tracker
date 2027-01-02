import json

import pytest

from experiments.desktop_demo import preferences
from experiments.desktop_demo.runtime import DesktopAPI


def test_legacy_settings_migrate_and_profiles_survive_restart(tmp_path):
    path = tmp_path / "prefs.json"
    legacy = dict(
        theme="dark",
        wink_left="off",
        eye_assist=True,
        magnet=False,
        keyboard_size="large",
        smile_hold_ms=650,
        wink_sensitivity="high",
        calibration_check=True,
        word_suggestions=False,
        brows="drag",
    )
    path.write_text(json.dumps(legacy))
    api = DesktopAPI(preferences_path=path)
    old = api.snapshot()["preferences"]
    assert old == preferences.validated(legacy)
    assert old["preferred_mode"] == "hybrid" and not old["wink_left_enabled"]
    assert api.command("profile_create", {"name": " Deniz "})["ok"]
    new_id = api.snapshot()["active_profile"]
    assert api.snapshot()["preferences"] == preferences.DEFAULTS
    assert api.command("preferences", {"theme": "sage", "preferred_mode": "eye"})["ok"]
    assert api.command("profile_rename", {"name": "Ada"})["ok"]
    api.close()
    api = DesktopAPI(preferences_path=path)
    assert api.snapshot()["active_profile"] == new_id
    assert api.snapshot()["profiles"][-1] == {"id": new_id, "name": "Ada"}
    assert api.snapshot()["preferences"] == preferences.DEFAULTS | {
        "theme": "sage",
        "preferred_mode": "eye",
    }
    assert api.command("profile_switch", {"id": "default"})["ok"]
    assert api.snapshot()["preferences"] == old == preferences.load(path)
    assert not api.command("preferences", {"profile_id": new_id, "theme": "copper"})["ok"]
    assert preferences.load(path) == old


def test_profile_guards_and_personal_dictionary(tmp_path):
    path = tmp_path / "prefs.json"
    api = DesktopAPI(preferences_path=path)
    assert not api.command("profile_delete", {"id": "default"})["ok"]
    assert not api.command("profile_switch", {"id": "missing"})["ok"]
    for name in ("   ", "a" * 41, "Varsayılan"):
        assert not api.command("profile_create", {"name": name})["ok"]
    first = api._keyboard_suggester().personal_path
    assert first.name == "keyboard-words.sqlite3"
    assert api.command("profile_create", {"name": "Ada"})["ok"]
    key = api.snapshot()["active_profile"]
    second = api._keyboard_suggester()
    second.remember("deneme")
    assert second.personal_path != first and second.personal_path.exists()
    assert not api.command("profile_rename", {"name": "Varsayılan"})["ok"]
    assert not api.command("profile_delete", {"id": "default"})["ok"]
    assert api.command("profile_delete", {"id": key})["ok"]
    assert not second.personal_path.exists()
    assert DesktopAPI(preferences_path=path).snapshot()["profiles"] == [
        {"id": "default", "name": "Varsayılan"}
    ]
    assert not api.command("profile_delete", {"id": "default"})["ok"]


def test_switch_clears_old_calibrations_commands_and_measurements(tmp_path):
    api = DesktopAPI(model_name="head", preferences_path=tmp_path / "prefs.json")
    assert api.command("profile_create", {"name": "Ada"})["ok"]
    api._camera = "ready"
    api._desktop_active = api._desktop_handoff = api._recentre_requested = True
    api._head_valid = api._session.calibrated = True
    api._pure_mapping = api._eye_mapping = object()
    api._nose_round_eyes = {1: [1]}
    api._eye_samples.append(1)
    api._eye_points.append(1)
    api._native_page = "calibration"
    api._session.quality["head"] = {}
    api._dictation_results.put(("app", "old", None))
    api.control_mode = "hybrid"
    before = api.control_epoch
    assert api.command("profile_switch", {"id": "default"})["ok"]
    s = api.snapshot()
    assert api.control_epoch > before and api._stop.is_set()
    assert s["camera"] == "off" and not s["desktop_active"] and not s["can_demo"]
    assert not any(
        s[k]
        for k in (
            "head_calibrated",
            "eye_calibrated",
            "hybrid_calibrated",
            "native_page",
            "quality",
        )
    )
    assert not api._recentre_requested and not api._desktop_handoff
    assert not api._nose_round_eyes and not api._eye_samples and not api._eye_points
    assert api._dictation_results.empty()
    assert not api.command("desktop_start")["ok"]


@pytest.mark.parametrize(("mode", "kind"), [("head", "head"), ("hybrid", "full"), ("eye", "eye")])
def test_preference_routes_first_calibration_without_granting_control(tmp_path, mode, kind):
    path = tmp_path / "prefs.json"
    api = DesktopAPI(model_name="head", preferences_path=path)
    assert api.command("preferences", {"preferred_mode": mode})["ok"]
    api = DesktopAPI(model_name="head", preferences_path=path, output=tmp_path)
    api._camera = "ready"
    assert api._eye_wanted() == (mode != "head")
    assert not api.command("desktop_start")["ok"]
    api._eye_status = "ready"
    assert api.command("calibrate", {"geometry": [1200, 800, 0, 0, 1]})["ok"]
    assert api.snapshot()["calibration_kind"] == kind
    assert api._target_mode == mode
    api.close()


def test_failed_profile_write_preserves_session_and_file(tmp_path, monkeypatch):
    path = tmp_path / "prefs.json"
    path.write_text('{"theme":"dark"}')
    api = DesktopAPI(preferences_path=path)
    api._session.calibrated = True

    def fail(*args):
        raise OSError

    monkeypatch.setattr(preferences.os, "replace", fail)
    assert not api.command("profile_create", {"name": "Ada"})["ok"]
    assert api.snapshot()["active_profile"] == "default"
    assert api.snapshot()["can_demo"]
    assert path.read_text() == '{"theme":"dark"}'
