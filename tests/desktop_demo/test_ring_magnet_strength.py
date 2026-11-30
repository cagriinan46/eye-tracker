"""Issue #160: user-chosen desktop magnet strength (RingMagnet)."""

import pytest

from experiments.desktop_demo import preferences
from experiments.desktop_demo.ring_magnet import STRENGTHS, RingMagnet
from eye_tracker.intent.targets import TargetRect

# A Chromium-like toolbar: address bar y 84-112 px; the tab strip above it is not a
# magnet target, so only the address bar can pull. Tab rows sit at y 44-78.
ADDRESS_BAR = TargetRect(120, 84, 900, 28)
TARGETS = [("address", ADDRESS_BAR, True)]


def pulled(strength, point, seconds=1.0):
    magnet = RingMagnet()
    magnet.configure(strength)
    result = point
    for i in range(int(seconds * 30) + 1):
        result = magnet.update(i / 30, point, TARGETS)
    return result != point


def test_levels_set_radius_and_dwell_and_strong_is_the_original() -> None:
    assert STRENGTHS["strong"] == (45, 0.22) == (RingMagnet().radius, RingMagnet().dwell)
    assert STRENGTHS["medium"] == (30, 0.30) and STRENGTHS["weak"] == (15, 0.40)
    magnet = RingMagnet()
    magnet.configure("weak")
    assert (magnet.radius, magnet.dwell, magnet.strength) == (15, 0.40, "weak")


@pytest.mark.parametrize(
    ("tab_y", "strong", "medium", "weak"),
    [
        (50, True, False, False),  # upper part of a tab: 34 px above the bar
        (61, True, True, False),  # tab centre: 23 px above the bar
        (75, True, True, True),  # tab's bottom edge: 9 px above the bar
    ],
)
def test_tab_strip_is_pulled_to_the_address_bar_only_when_close(tab_y, strong, medium, weak):
    point = (400.0, float(tab_y))
    assert pulled("strong", point) is strong
    assert pulled("medium", point) is medium
    assert pulled("weak", point) is weak


def test_weaker_levels_wait_longer_before_pulling() -> None:
    point = (400.0, 80.0)  # 4 px above the bar: inside every radius
    for strength, (_, dwell) in STRENGTHS.items():
        assert not pulled(strength, point, seconds=dwell - 0.05)
        assert pulled(strength, point, seconds=dwell + 0.05)


def test_changing_strength_drops_a_pending_pull() -> None:
    magnet = RingMagnet()
    magnet.configure("strong")
    point = (400.0, 80.0)
    for i in range(6):  # 0.17 s: still waiting
        magnet.update(i / 30, point, TARGETS)
    assert magnet.status == "waiting"
    magnet.configure("weak")
    assert magnet.status == "idle" and magnet.key is None
    magnet.configure("weak")  # the same level every tick keeps the state
    magnet.update(0.2, point, TARGETS)
    assert magnet.status == "waiting"


def test_strength_preference_default_validation_and_old_switch() -> None:
    assert preferences.DEFAULTS["magnet_strength"] == "medium"
    assert "magnet" not in preferences.DEFAULTS
    assert preferences.validated({"magnet": False})["magnet_strength"] == "off"
    assert preferences.validated({"magnet": True})["magnet_strength"] == "medium"
    assert preferences.validated({"magnet_strength": "weak"})["magnet_strength"] == "weak"
    with pytest.raises(ValueError, match="mıknatıs"):
        preferences.validated({"magnet_strength": "max"})
    with pytest.raises(ValueError, match="açık veya kapalı"):
        preferences.validated({"magnet": "yes"})


def test_saved_switch_from_before_loads_as_a_strength(tmp_path) -> None:
    path = tmp_path / "prefs.json"
    path.write_text('{"magnet": false, "theme": "dark"}')
    assert preferences.load(path)["magnet_strength"] == "off"
    path.write_text('{"magnet": true}')
    assert preferences.load(path)["magnet_strength"] == "medium"
