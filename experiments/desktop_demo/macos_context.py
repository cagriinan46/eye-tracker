"""Allowlisted shortcuts for the foreground macOS application."""

import os
from dataclasses import dataclass

import AppKit as UI
import Quartz

from .macos_keyboard import CHROMIUM_BROWSERS

CMD = Quartz.kCGEventFlagMaskCommand
SHIFT_CMD = CMD | Quartz.kCGEventFlagMaskShift
BROWSERS = CHROMIUM_BROWSERS | {"com.apple.Safari", "org.mozilla.firefox"}

# macOS virtual key codes. Labels and icons belong to the native tool panel.
SHORTCUTS = {
    "new-tab": ("Yeni sekme", "plus.square", 17, CMD),
    "close-tab": ("Sekmeyi kapat", "xmark.square", 13, CMD),
    "back": ("Geri", "chevron.left", 33, CMD),
    "forward": ("İleri", "chevron.right", 30, CMD),
    "reload": ("Sayfayı yenile", "arrow.clockwise", 15, CMD),
    "address": ("Adres çubuğu", "link", 37, CMD),
    "new-folder": ("Yeni klasör", "folder.badge.plus", 45, SHIFT_CMD),
    "rename": ("Yeniden adlandır", "pencil", 36, 0),
    "copy": ("Kopyala", "doc.on.doc", 8, CMD),
    "paste": ("Yapıştır", "doc.on.clipboard", 9, CMD),
    "parent": ("Üst klasör", "arrow.up", 126, CMD),
    "find": ("Ara", "magnifyingglass", 3, CMD),
    "cut": ("Kes", "scissors", 7, CMD),
    "undo": ("Geri al", "arrow.uturn.backward", 6, CMD),
    "redo": ("Yinele", "arrow.uturn.forward", 6, SHIFT_CMD),
    "save": ("Kaydet", "square.and.arrow.down", 1, CMD),
}
EDITOR = ("copy", "cut", "paste", "undo", "redo", "save")
APPLICATIONS = {
    **{
        bundle: ("new-tab", "close-tab", "back", "forward", "reload", "address")
        for bundle in (
            "com.apple.Safari",
            "org.mozilla.firefox",
            "com.google.Chrome",
            "com.microsoft.edgemac",
            "com.brave.Browser",
            "org.chromium.Chromium",
        )
    },
    "com.apple.finder": ("new-folder", "rename", "copy", "paste", "parent", "find"),
    "com.apple.TextEdit": EDITOR,
    "com.coteditor.CotEditor": EDITOR,
    "com.apple.Preview": ("copy", "find"),
}


def post_shortcut(pid, action):
    _, _, code, flags = SHORTCUTS[action]
    events = [Quartz.CGEventCreateKeyboardEvent(None, code, down) for down in (True, False)]
    if any(event is None for event in events):
        return False
    for event in events:
        Quartz.CGEventSetFlags(event, flags)
        Quartz.CGEventPostToPid(pid, event)
    return True


@dataclass(frozen=True)
class Target:
    pid: int
    bundle: str
    name: str


class AppContext:
    """Workspace notifications invalidate even a quick switch away and back."""

    def __init__(self, can_execute, workspace=None):
        self.can_execute = can_execute
        self.workspace = workspace or UI.NSWorkspace.sharedWorkspace()
        self.target = None
        self.dirty = True
        self.generation = 0
        self.center = self.workspace.notificationCenter()
        self.observer = self.center.addObserverForName_object_queue_usingBlock_(
            UI.NSWorkspaceDidActivateApplicationNotification, None, None, self._activated
        )

    def _activated(self, notification):
        self.dirty = True

    def current(self):
        app = self.workspace.frontmostApplication()
        if not app or app.isTerminated():
            return None
        pid, bundle = app.processIdentifier(), app.bundleIdentifier()
        if pid <= 0 or pid == os.getpid() or bundle not in APPLICATIONS:
            return None
        return Target(pid, bundle, app.localizedName() or bundle)

    def refresh(self):
        self.dirty = False
        self.generation += 1
        self.target = self.current()

    @property
    def buttons(self):
        return tuple(
            (f"ctx-{self.generation}-{action}", *SHORTCUTS[action][:2])
            for action in APPLICATIONS[self.target.bundle]
        )

    def execute(self, key):
        target = self.target
        if not target or self.dirty or not self.can_execute():
            return False
        action = key.removeprefix(f"ctx-{self.generation}-")
        if action == key or action not in APPLICATIONS[target.bundle]:
            return False
        if self.current() != target or self.dirty:
            self.dirty = True
            return False
        return post_shortcut(target.pid, action)

    def close(self):
        self.center.removeObserver_(self.observer)
        self.observer = None
        self.target = None
        self.dirty = True
