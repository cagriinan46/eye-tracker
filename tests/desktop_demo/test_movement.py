import json
from types import SimpleNamespace

import pytest

from experiments.desktop_demo.movement import NAMES, MovementTest, evaluate
from experiments.desktop_demo.preferences import DEFAULTS, validated
from experiments.desktop_demo.runtime import DesktopAPI

CHANNEL = {"wink_left": 1, "wink_right": 2, "smile": 3, "mouth_open": 4, "pucker": 5, "brows": 6}


def window(name=None, duration=0.9, repeat=False):
    frames = []
    for i in range(81):
        t = i / 20
        sample = [t, 0, 0, 0, 0, 0, 0]
        if name and (0.5 <= t < 0.5 + duration or (repeat and 2.5 <= t < 2.5 + duration)):
            sample[CHANNEL[name]] = 0.95
        frames.append(sample)
    return frames


def test_duration_disabled_gesture_and_duplicate_command():
    settings = DEFAULTS | {"smile_enabled": False}
    result = evaluate(settings, window(), {"smile": [window("smile")] * 3}, set())
    row = result["rows"]["smile"]
    assert row["hits"] == 3 and row["duration_ms"] == 900
    assert result["patch"] == {"smile_enabled": True, "smile_hold_ms": 650, "smile": "menu"}
    assert validated(settings | result["patch"])["smile_enabled"]


def test_short_hold_is_retested_and_neutral_events_veto_it():
    trials = {"smile": [window("smile", 0.35)] * 3}
    result = evaluate(DEFAULTS, window(), trials, set())
    assert result["rows"]["smile"]["hits"] == 0
    assert result["patch"]["smile_hold_ms"] == 250
    assert not evaluate(DEFAULTS, window("smile", 0.35), trials, set())["patch"]
    false = evaluate(DEFAULTS, window("smile", repeat=True), trials, set())
    assert false["rows"]["smile"]["false"] == 2
    assert false["patch"] == {"smile_enabled": False}


def test_sensitivity_must_work_for_both_eyes():
    right = window("wink_right", 0.7)
    for sample in right:
        if sample[2]:
            sample[1] = 0.89
    trials = {"wink_right": [right] * 3, "wink_left": [window("wink_left", 0.7)] * 3}
    assert evaluate(DEFAULTS, window(), trials, set())["patch"] == {"wink_sensitivity": "high"}
    assert "wink_sensitivity" not in evaluate(DEFAULTS, window(), trials, {"wink_left"})["patch"]
    assert "wink_sensitivity" not in evaluate(DEFAULTS, right, trials, set())["patch"]


def test_incomplete_skipped_or_untracked_trials_are_not_failures():
    trials = {
        "smile": [window("smile")] * 2,
        "brows": [window("brows")] * 3,
        "pucker": [window("pucker")[:12]] * 3,
    }
    report = evaluate(DEFAULTS, window(), trials, {"brows"})
    assert report["rows"]["smile"]["valid"] == 2
    assert report["rows"]["brows"]["skipped"]
    assert report["rows"]["pucker"]["valid"] == 0
    assert not report["patch"]
    assert not evaluate(DEFAULTS, [], trials, set())["patch"]


@pytest.mark.parametrize(
    "bad", [[], [None], [[0.2, 0, 0, 0, None, 0, 0]], [[0.2, 0, 0, 0, float("nan"), 0, 0]]]
)
def test_tracking_loss_restarts_the_same_step(bad):
    test = MovementTest(DEFAULTS, 0)
    test.feed([window()[0]], 0)
    test.feed(bad, 0.5)
    assert test.warning and not test.samples and not test.trials
    assert test.snapshot()["name"] is None


def start(api):
    api._active_model = SimpleNamespace(desktop_blink=False)
    api._camera = "ready"
    api._desktop_active = True
    assert api.command("movement_start", {"profile_id": "default"})["ok"]
    assert not api.desktop_running()
    assert not api.command("desktop_start")["ok"]
    assert not api.command("preferences", {"theme": "dark"})["ok"]
    return api._movement


def run_step(test, name):
    previous = test.after
    start_time = previous + 1
    for i, sample in enumerate(window() + window(name) + window()):
        stamp = start_time + i / 20
        sample[0] = stamp
        test.feed([sample], stamp)
        if test.after != previous:
            break


def test_guided_order_approval_undo_and_profile_isolation(tmp_path):
    path = tmp_path / "settings.json"
    api = DesktopAPI(preferences_path=path)
    test = start(api)
    run_step(test, None)
    for name in NAMES:
        for i in range(3):
            assert test.snapshot()["name"] == name and test.snapshot()["repeat"] == i + 1
            run_step(test, name)
    assert test.result and not test.trials
    assert api.command("movement_finish", {"profile_id": "default"})["ok"]
    state = api.snapshot()
    assert state["preferences"] == DEFAULTS
    report = state["assessment"]
    assert all(row["hits"] == 3 for row in report["rows"].values())
    assert report["patch"]["smile"] == "menu"
    assert "wink_left" not in report["patch"]
    assert set(json.loads(path.read_text())["profiles"]["default"]["assessment"]) == {
        "id",
        "rows",
        "patch",
        "reasons",
    }
    approval = {"profile_id": "default", "id": report["id"]}
    assert api.command("movement_apply", approval)["ok"]
    assert not api.command("movement_apply", approval)["ok"]
    assert api.snapshot()["preferences"]["pucker_enabled"]
    assert api.command("profile_create", {"name": "Ada"})["ok"]
    assert not api.snapshot()["assessment"] and not api.snapshot()["movement_undo"]
    assert not api.command("movement_undo", approval)["ok"]
    assert api.command("profile_switch", {"id": "default"})["ok"]
    api = DesktopAPI(preferences_path=path)
    assert api.command("preferences", {"theme": "dark"})["ok"]
    assert api.command("movement_undo", approval)["ok"]
    assert api.snapshot()["preferences"] == DEFAULTS | {"theme": "dark"}


def test_skip_and_cancel_leave_profile_untouched(tmp_path):
    api = DesktopAPI(preferences_path=tmp_path / "settings.json")
    test = start(api)
    run_step(test, None)
    skip = {"profile_id": "default", "name": "wink_right"}
    assert api.command("movement_skip", skip)["ok"]
    assert not api.command("movement_skip", skip)["ok"]
    assert test.skipped == {"wink_right"}
    assert api.command("movement_cancel", skip)["ok"]
    assert not api.snapshot()["assessment"]
    assert api.snapshot()["preferences"] == DEFAULTS


def test_no_gesture_does_not_consume_a_repetition():
    test = MovementTest(DEFAULTS, 0)
    run_step(test, None)
    start_time = test.after
    for i in range(165):
        t = start_time + i / 20
        test.feed([[t, 0, 0, 0, 0, 0, 0]], t)
    assert test.snapshot()["repeat"] == 1
    assert test.snapshot()["warning"] and not test.trials


def test_live_feedback_waits_for_release_and_replays_short_holds():
    test = MovementTest(DEFAULTS, 0)
    run_step(test, None)
    for _ in range(2):
        test.advance(test.after, skip=True)
    assert test.snapshot()["name"] == "smile"
    for repeat in range(3):
        start_time = test.after
        for i in range(61):
            t = start_time + i / 20
            smile = 0.95 if 25 <= i < 32 else 0
            test.feed([[t, 0, 0, smile, 0, 0, 0]], t)
            if i == 30:
                assert 0 < test.snapshot()["progress"] < 100
            if i == 33:
                assert test.snapshot()["detected"]
                assert test.snapshot()["repeat"] == repeat + 1
            if test.after != start_time:
                break
        assert test.after > start_time
        assert len(test.trials["smile"]) == repeat + 1
    while not test.result:
        test.advance(test.after, skip=True)
    assert test.result["patch"]["smile_hold_ms"] == 250
    assert test.snapshot()["done"] and not test.snapshot()["reliable"]
