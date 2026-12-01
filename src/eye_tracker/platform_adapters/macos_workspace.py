"""Open the system UI for choosing a desktop Space or application window."""

import AppKit as UI

MISSION_CONTROL_APP = "/System/Applications/Mission Control.app"


def open_mission_control():
    url = UI.NSURL.fileURLWithPath_(MISSION_CONTROL_APP)
    return bool(UI.NSWorkspace.sharedWorkspace().openURL_(url))
