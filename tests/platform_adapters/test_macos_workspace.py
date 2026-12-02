from types import SimpleNamespace

import pytest


def test_mission_control_opens_the_system_application(monkeypatch):
    adapter = pytest.importorskip("eye_tracker.platform_adapters.macos_workspace")
    opened = []
    workspace = SimpleNamespace(openURL_=lambda url: opened.append(url.path()) or True)
    monkeypatch.setattr(
        adapter.UI, "NSWorkspace", SimpleNamespace(sharedWorkspace=lambda: workspace)
    )

    assert adapter.open_mission_control()
    assert opened == ["/System/Applications/Mission Control.app"]
