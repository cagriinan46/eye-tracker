"""Native controls for the local desktop gaze trial."""

import logging
import math
import plistlib
import queue
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit

import AppKit as UI
import ApplicationServices as AX
import objc
import Quartz

from eye_tracker.intent.region_dwell import RegionDwell

from .confirmation import Confirmation
from .desktop_gaze_filter import HeldDirection
from .dictation import Dictation
from .eye_gestures import scroll_step
from .macos_aac import CommunicationPanel
from .macos_context import BROWSERS, post_shortcut
from .macos_keyboard import attribute
from .macos_theme import palette_for
from .voice import TARGETS, VoiceCommand

logger = logging.getLogger(__name__)

RECENTRE = ("recentre", "Kafa ortala", "dot.viewfinder")
WORKSPACE_SWITCH = ("switch_workspace", "Mission Control", "rectangle.3.group")
MODE_LABELS = {"head": "Baş", "eye": "Göz", "hybrid": "Hibrit"}
CONTROL = ("control", "Kontrol yöntemi", "switch.2")
METHODS = (
    ("mode-head", "Baş kontrolü", "person.fill"),
    ("mode-eye", "Göz kontrolü", "eye"),
    ("mode-hybrid", "Hibrit kontrol", "person.and.background.dotted"),
)
CALIBRATIONS = (
    ("calibration-head", "Baş kalibrasyonu", "person.fill"),
    ("calibration-eye", "Göz kalibrasyonu", "eye"),
    ("calibration-full", "Hibrit kalibrasyon", "viewfinder"),
)
COMMANDS = (
    ("left", "Sol tık", "cursorarrow.click"),
    ("right", "Sağ tık", "contextualmenu.and.cursorarrow"),
    ("drag", "Sürükle", "hand.draw"),
    ("scroll", "Kaydır", "arrow.up.and.down"),
    ("precise", "Hassas imleç", "scope"),
    ("keyboard", "Klavye", "keyboard"),
    ("dictation", "Türkçe dikte", "mic"),
    ("voice", "Sesli komut", "waveform"),
    ("aac", "İletişim asistanı", "bubble.left.and.bubble.right.fill"),
    CONTROL,
    ("calibrate", "Kalibrasyon", "viewfinder"),
    RECENTRE,
    ("settings", "Ayarlar", "gearshape"),
    WORKSPACE_SWITCH,
    ("pause", "Duraklat", "pause.fill"),
)
DIRECTIONS = (
    ("up", "Yukarı", "arrow.up"),
    ("down", "Aşağı", "arrow.down"),
    ("left", "Sola", "arrow.left"),
    ("right", "Sağa", "arrow.right"),
)
VECTORS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
BACK = ("back", "Geri", "chevron.left")
RAIL_EDGE_DWELL = 0.40
RAIL_OPEN_DWELL = 1.2
RAIL_SLIDE_SECONDS = 0.24
RAIL_HANDLE_WIDTH = 38
RAIL_COLUMN_WIDTH = 156
RAIL_HEADER_HEIGHT = 36
RAIL_SECTIONS = {
    "left": "Fare",
    "keyboard": "İletişim",
    "control": "Kontrol",
    "settings": "Sistem",
}
RAIL_CLOSE_SIZE = 28
RAIL_RESUME_WIDTH = 110
RAIL_RESUME_EDGE_WIDTH = 12
RAIL_HANDLE_HEIGHT = 58
RECENTRE_DELAY_SECONDS = 2.5  # allow time to turn back from the rail
REVEAL_KEYBOARD_AFTER_SECONDS = 0.35  # let the clicked app move focus first
# Issue #176: a woken web page took longer than 0.3 s to expose its fields
# (Fatih's log, 2026-12-08), so the keyboard looks again over about 2 s.
REVEAL_RETRY_SECONDS = (0.3, 0.6, 1.0)
SCROLL_STOP_HINTS = {
    "long_blink": "gözlerini kapalı tut",
    "smile": "gülümse",
    "wink_right": "sağ gözünü kırp",
    "wink_left": "sol gözünü kırp",
    "mouth_open": "ağzını aç",
    "pucker": "dudaklarını büz",
    "brows": "kaşlarını kaldır",
}
WIDTH = 340


class MenuTileCell(UI.NSButtonCell):
    """Keep the full hit area while centering the icon and caption together."""

    def drawInteriorWithFrame_inView_(self, frame, view):
        image = self.image()
        if image and self.title():
            (x, y), (width, height) = frame
            text = self.attributedTitle()
            lines = max(1, math.ceil(text.size().width / max(1, width - 12)))
            block = min(height, image.size().height + lines * text.size().height + 8)
            frame = ((x, y + (height - block) / 2), (width, block))
        objc.super(MenuTileCell, self).drawInteriorWithFrame_inView_(frame, view)


class BarItem(UI.NSObject):
    callback = None

    def press_(self, button):
        self.callback(str(button.identifier()))


def nonactivating_panel(size):
    panel = UI.NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
        ((0, 0), size),
        UI.NSWindowStyleMaskBorderless | UI.NSWindowStyleMaskNonactivatingPanel,
        UI.NSBackingStoreBuffered,
        False,
    )
    panel.setFloatingPanel_(True)
    panel.setAppearance_(UI.NSAppearance.appearanceNamed_(UI.NSAppearanceNameDarkAqua))
    panel.setHidesOnDeactivate_(False)
    panel.setCollectionBehavior_(
        UI.NSWindowCollectionBehaviorCanJoinAllSpaces
        | UI.NSWindowCollectionBehaviorFullScreenAuxiliary
    )
    panel.setLevel_(UI.NSStatusWindowLevel)
    panel.setReleasedWhenClosed_(False)
    panel.setOpaque_(False)
    panel.setBackgroundColor_(UI.NSColor.clearColor())
    return panel


def dock_preferences():
    """Read saved Dock tiles, including applications without an AX item."""
    try:
        result = subprocess.run(
            ["/usr/bin/defaults", "export", "com.apple.dock", "-"],
            capture_output=True,
            check=True,
            timeout=1,
        )
        state = plistlib.loads(result.stdout)
    except (OSError, ValueError, plistlib.InvalidFileException, subprocess.SubprocessError):
        return []
    entries = []
    for tile in state.get("persistent-apps", []):
        data = tile.get("tile-data", {})
        file_url = urlsplit(data.get("file-data", {}).get("_CFURLString", ""))
        title = data.get("file-label")
        path = Path(unquote(file_url.path))
        if file_url.scheme == "file" and path.suffix.lower() == ".app" and title:
            entries.append((title, path))
    return entries


def dock_applications():
    entries = [(title, path, None) for title, path in dock_preferences()]
    pinned_titles = {title for title, _, _ in entries}
    applications = UI.NSRunningApplication.runningApplicationsWithBundleIdentifier_(
        "com.apple.dock"
    )
    if applications:
        root = AX.AXUIElementCreateApplication(applications[0].processIdentifier())
        AX.AXUIElementSetMessagingTimeout(root, 0.08)
        for container in attribute(root, "AXChildren") or []:
            if attribute(container, "AXRole") != "AXList":
                continue
            for item in attribute(container, "AXChildren") or []:
                if attribute(item, "AXSubrole") not in (
                    "AXApplicationDockItem",
                    "AXRecentApplicationDockItem",
                ):
                    continue
                title = attribute(item, "AXTitle")
                if title and title not in pinned_titles:
                    entries.append((str(title), None, item))
                    pinned_titles.add(title)
    return entries


class ScrollRepeat:
    """Emit only while fresh gaze samples stay on one scroll button."""

    def reset(self):
        self.key = self.started = self.last = self.emitted = None

    def __init__(self):
        self.reset()

    def update(self, stamp, key):
        if key is None:
            self.reset()
            return 0
        if key != self.key or not 0 <= stamp - self.last <= 0.22:
            self.key, self.started, self.emitted = key, stamp, None
        self.last = stamp
        duration = stamp - self.started
        if duration < 0.32 or (self.emitted is not None and stamp - self.emitted < 0.09):
            return 0
        self.emitted = stamp
        return round(24 + 78 * min(1, (duration - 0.32) / 1.5))


class Toolbar:
    context = None
    context_open = False
    context_tracked = False
    context_rearm = False
    aac = None
    listen_after = 0
    voice = None
    control_mode = "head"
    select_control = None
    drag_up = drag_point = drag_closed_at = None
    wake_web = None
    reveal_point = None
    reveal_retries = 0

    def __init__(
        self,
        size,
        recalibrate,
        open_settings,
        keyboard,
        recentre=None,
        head_mode=False,
        scroll_stop_hint=lambda: SCROLL_STOP_HINTS["long_blink"],
        theme=lambda: "lavender",
        reduced_motion=lambda: False,
        mouth_scroll=lambda: False,
        switch_workspace=None,
        wake_web=None,
        select_control=None,
        control_mode="head",
        microphone=lambda: "",
        phrases=None,
        app_dictating=lambda: False,
        context=None,
    ):
        self.context = context
        self.phrases = phrases
        self.app_dictating = app_dictating
        self.microphone = microphone
        self.scroll_stop_hint = scroll_stop_hint
        # Issue #176: asks a Chromium page under a point to expose its content.
        self.wake_web = wake_web
        self.reveal_point, self.reveal_retries = None, 0
        self.mouth_scroll = mouth_scroll
        self.theme = theme
        self.reduced_motion = reduced_motion
        self.width, self.height = size
        # Issue #160: head-cursor extras. ``recentre`` asks the model to recentre.
        self.recentre = recentre
        self.head_mode = head_mode
        self.switch_workspace = switch_workspace
        self.select_control = select_control
        self.control_mode = control_mode
        optional = {RECENTRE: recentre, WORKSPACE_SWITCH: switch_workspace, CONTROL: select_control}
        self.commands = tuple(item for item in COMMANDS if optional.get(item, True) is not None)
        self.recentre_at = self.reveal_after = self.head_scroll = None
        self.head_scroll_pending = self.face_holding = False
        self.on_rail = self.rail_expanded = False
        self.rail_require_exit = False
        self.rail_slide = None
        self.recalibrate = recalibrate
        self.open_settings = open_settings
        self.panel = nonactivating_panel((WIDTH, 500))
        self.panel.setTitle_("Göz kontrolü")
        self.rail = nonactivating_panel((200, 500))
        self.rail.setTitle_("Masaüstü komutları")
        self.hint = nonactivating_panel((260, 62))
        self.hint.setIgnoresMouseEvents_(True)
        self.hint_until = 0
        self.reticle = nonactivating_panel((44, 44))
        self.reticle.setIgnoresMouseEvents_(True)
        self.palette = palette_for(self.theme())
        self.delegate = BarItem.alloc().init()
        self.delegate.callback = self.command
        self.dwell = RegionDwell(seconds=0.88)
        self.rail_dwell = RegionDwell(seconds=RAIL_EDGE_DWELL)
        self.direction = HeldDirection()
        self.key_dwell = RegionDwell(seconds=1.0)
        self.confirm = Confirmation()
        self.scrolling = ScrollRepeat()
        self.results = queue.Queue()
        self.dock_results = queue.Queue()
        self.dock_loading = False
        self.dock_entries = []
        self.dictation = Dictation(self.results)
        self.keyboard = keyboard
        self.keyboard.dictate = self.dictate
        self.visible = self.paused = self.tools_ready = False
        self.status = self.panel_title = self.panel_view = self.hint_label = None
        self.active_mode = self.anchor = self.aim_since = self.front_pid = None
        self.last_keyboard_poll = 0
        self.last_stamp = self.last_action_stamp = self.last_frame = None
        self.progress_mark = -1
        self.latest_point = self.mode_origin = self.blocked_rect = None
        self.keyboard_owned = False
        self.hover = self.marker_state = None
        self.center_left = False
        self.home()
        marker = UI.NSView.alloc().initWithFrame_(((0, 0), (44, 44)))
        for x, y, w, h in ((20, 0, 4, 14), (20, 30, 4, 14), (0, 20, 14, 4), (30, 20, 14, 4)):
            line = self.surface((w, h), self.palette.accent, 2)
            line.setFrameOrigin_((x, y))
            marker.addSubview_(line)
        self.reticle.setContentView_(marker)

    def surface(self, size, fill, radius):
        view = UI.NSView.alloc().initWithFrame_(((0, 0), size))
        view.setWantsLayer_(True)
        view.layer().setCornerRadius_(radius)
        view.layer().setBackgroundColor_(fill.CGColor())
        return view

    def button(self, key, title, icon, rect, app_icon=None, *, rail=False):
        button = UI.NSButton.buttonWithTitle_target_action_(title, self.delegate, "press:")
        if title and not rail:
            button.setCell_(MenuTileCell.alloc().initTextCell_(title))
            button.setTarget_(self.delegate)
            button.setAction_("press:")
            button.setAlignment_(UI.NSTextAlignmentCenter)
        button.setIdentifier_(key)
        button.setBordered_(False)
        button.setAccessibilityLabel_(title)
        button.setFrame_(rect)
        button.setWantsLayer_(True)
        button.layer().setBackgroundColor_(self.palette.surface.CGColor())
        button.layer().setCornerRadius_(13)
        button.setFont_(
            UI.NSFont.systemFontOfSize_weight_(13 if rail else 15, UI.NSFontWeightSemibold)
        )
        self.style_button_title(button)
        image = app_icon
        if image is None:
            image = UI.NSImage.imageWithSystemSymbolName_accessibilityDescription_(icon, title)
            if image:
                config = UI.NSImageSymbolConfiguration.configurationWithPointSize_weight_(
                    16 if rail else 23, UI.NSFontWeightMedium
                )
                image = image.imageWithSymbolConfiguration_(config)
        if image:
            button.setImage_(image)
            position = UI.NSImageLeft if rail else UI.NSImageAbove
            button.setImagePosition_(position if title else UI.NSImageOnly)
            if rail and title:
                button.setImageHugsTitle_(True)
        return button

    def style_button_title(self, button):
        button.setContentTintColor_(self.palette.accent)
        button.setAttributedTitle_(
            UI.NSAttributedString.alloc().initWithString_attributes_(
                button.title(),
                {
                    UI.NSForegroundColorAttributeName: self.palette.text,
                    UI.NSFontAttributeName: button.font(),
                },
            )
        )

    def label(self, parent, title, rect, size, ink, weight=UI.NSFontWeightRegular):
        label = UI.NSTextField.wrappingLabelWithString_(title)
        label.setFont_(UI.NSFont.systemFontOfSize_weight_(size, weight))
        label.setTextColor_(ink)
        label.setFrame_(rect)
        parent.addSubview_(label)
        return label

    @property
    def rail_width(self):
        if self.paused:
            return RAIL_RESUME_WIDTH
        return RAIL_COLUMN_WIDTH if self.rail_expanded else RAIL_HANDLE_WIDTH

    def render_rail(self, width=None):
        width = self.rail_width if width is None else width
        height = RAIL_HANDLE_HEIGHT * (2 if self.paused else 1)
        expanded = self.rail_expanded and not self.paused
        self.rail_panel_expanded = expanded
        self.rail_top = round((self.height - height) / 2)
        if expanded:
            gap, pad = 3, 6
            commands = self.commands
            if self.context and self.context.target:
                commands += (("context", "Uygulama", "rectangle.stack"),)
            # Reserve room below Pause so an app switch never moves the main buttons.
            rows = len(self.commands) + int(self.context is not None)
            section_height = 20 if self.height < 820 else 23
            header = RAIL_HEADER_HEIGHT + section_height * sum(
                key in RAIL_SECTIONS for key, _, _ in commands
            )
            tile_height = min(48, (self.height - header - 2 * pad + gap) // rows - gap)
            step = tile_height + gap
            main_height = header + len(self.commands) * step - gap + 2 * pad
            self.rail_top = min(
                round((self.height - main_height) / 2),
                self.height - main_height - (rows - len(self.commands)) * step,
            )
            height = main_height + (len(commands) - len(self.commands)) * step

        self.rail_view = self.surface((width, height), self.palette.background, 14)
        self.rail_view.layer().setMasksToBounds_(True)
        self.rail_view.layer().setBorderWidth_(1)
        self.rail_column = UI.NSView.alloc().initWithFrame_(((0, 0), (0, height)))
        self.rail_column.setWantsLayer_(True)
        self.rail_column.layer().setMasksToBounds_(True)
        self.rail_view.addSubview_(self.rail_column)
        self.rail_items = {}
        self.rail_rects = {}
        self.rail_hover = None
        self.rail_heading = None
        self.rail_sections = []
        self.rail_progress = self.surface((0, 3), self.palette.accent, 1.5)
        self.rail_progress.setHidden_(True)

        if self.paused:
            key, label, icon = "pause", "Devam et", "play.fill"
        elif expanded:
            key, label, icon = "menu", "Komutları kapat", "chevron.right"
        else:
            key, label, icon = "menu", "Komutları aç", "chevron.left"
        rect = ((0, 0), (width, RAIL_HANDLE_HEIGHT))
        self.rail_handle = self.button(key, label if self.paused else "", icon, rect, rail=True)
        self.rail_handle.setAccessibilityLabel_(label)
        self.rail_handle.setToolTip_(
            "Devam etmek için sağ kenarda bekle." if self.paused else label
        )
        self.rail_view.addSubview_(self.rail_handle)
        self.rail_items[key] = self.rail_handle
        self.rail_rects[key] = rect

        if self.paused:
            rect = ((0, RAIL_HANDLE_HEIGHT), (width, RAIL_HANDLE_HEIGHT))
            button = self.button("voice", "Sesli komut", "waveform", rect, rail=True)
            self.rail_view.addSubview_(button)
            self.rail_items["voice"] = button
            self.rail_rects["voice"] = rect

        if expanded:
            self.rail_heading = self.label(
                self.rail_column,
                MODE_LABELS[self.control_mode] if self.select_control else "Komutlar",
                ((13, height - 29), (90, 19)),
                12,
                self.palette.muted,
                UI.NSFontWeightSemibold,
            )
            y = height - RAIL_HEADER_HEIGHT - pad
            for key, label, icon in commands:
                if key in RAIL_SECTIONS:
                    y -= section_height
                    heading = self.label(
                        self.rail_column,
                        RAIL_SECTIONS[key],
                        ((11, y), (60, section_height - 2)),
                        12,
                        self.palette.muted,
                        UI.NSFontWeightSemibold,
                    )
                    line = self.surface((RAIL_COLUMN_WIDTH - 78, 1), self.palette.line, 0)
                    line.setFrameOrigin_((67, y + section_height // 2))
                    self.rail_column.addSubview_(line)
                    self.rail_sections.append((heading, line))
                y -= tile_height
                rect = ((pad, y), (RAIL_COLUMN_WIDTH - 2 * pad, tile_height))
                button = self.button(key, label, icon, rect, rail=True)
                button.setToolTip_(label)
                self.rail_column.addSubview_(button)
                self.rail_items[key] = button
                self.rail_rects[key] = rect
                y -= gap

        self.rail_view.addSubview_(self.rail_progress)
        self.style_rail()
        self.rail.setContentView_(self.rail_view)
        self.rail_height = height
        self.position_rail(width)
        self.rail.orderFrontRegardless()

    def position_rail(self, width):
        height = self.rail_height
        self.rail_origin = (self.width - width, self.height - self.rail_top - height)
        self.rail_size = (width, height)
        if self.rail_panel_expanded:
            handle_rect = (
                (width - RAIL_CLOSE_SIZE - 5, height - RAIL_CLOSE_SIZE - 6),
                (RAIL_CLOSE_SIZE, RAIL_CLOSE_SIZE),
            )
        else:
            handle_rect = ((0, 0), (width, RAIL_HANDLE_HEIGHT))
        self.rail_handle.setFrame_(handle_rect)
        self.rail_rects[str(self.rail_handle.identifier())] = handle_rect
        self.rail_column.setFrame_(((0, 0), (width, height)))
        self.rail.setFrame_display_((self.rail_origin, self.rail_size), False)
        self.rail_view.setFrameSize_(self.rail_size)

    def apply_theme(self):
        palette = palette_for(self.theme())
        if self.palette is palette:
            return
        self.palette = palette
        self.style_rail()
        if self.panel_view is not None:
            self.style_tool_panel()
        if self.hint_label is not None:
            self.style_hint()
        if self.marker_state is not None:
            self.style_reticle(self.marker_state[2])

    def style_rail(self):
        palette = self.palette
        self.rail_view.layer().setBackgroundColor_(palette.background.CGColor())
        self.rail_view.layer().setBorderColor_(palette.line.CGColor())
        self.rail_progress.layer().setBackgroundColor_(palette.accent.CGColor())
        if self.rail_heading is not None:
            self.rail_heading.setTextColor_(palette.muted)
        for heading, line in self.rail_sections:
            heading.setTextColor_(palette.muted)
            line.layer().setBackgroundColor_(palette.line.CGColor())
        for key, button in self.rail_items.items():
            self.style_button_title(button)
            fill = palette.selected if key == self.rail_hover else palette.surface
            button.layer().setBackgroundColor_(fill.CGColor())

    def set_rail_expanded(self, expanded, now=None):
        if expanded != self.rail_expanded:
            previous_width, _ = self.rail_size
            if self.context:
                self.context_tracked = False
                if expanded:
                    self.context.refresh()
                elif self.context_open:
                    self.hide()
            self.rail_expanded = expanded
            self.rail_require_exit = True
            self.rail_dwell = RegionDwell(seconds=RAIL_OPEN_DWELL if expanded else RAIL_EDGE_DWELL)
            self.rail_slide = None
            if self.reduced_motion() or previous_width == self.rail_width:
                self.render_rail()
                return
            start = time.monotonic() if now is None else now
            self.rail_slide = (start, previous_width)
            if expanded:
                self.render_rail(previous_width)
            self.rail_feedback(None)
            for button in self.rail_items.values():
                button.setEnabled_(False)

    def animate_rail(self, now):
        if self.rail_slide is None:
            return
        start, initial_width = self.rail_slide
        progress = max(0, (now - start) / RAIL_SLIDE_SECONDS)
        if self.reduced_motion() or progress >= 1:
            self.rail_slide = None
            self.render_rail()
        else:
            eased = 1 - (1 - progress) ** 3
            width = round(initial_width + (self.rail_width - initial_width) * eased)
            if width != self.rail_size[0]:
                self.position_rail(width)

    def update_rail(self, stamp, now, point, cursor, fresh):
        self.animate_rail(now)
        self.apply_theme()
        if self.context and self.rail_expanded and self.rail_slide is None:
            self.update_context(point is not None and 0 <= now - stamp <= 0.3)
        frame = (self.rail_origin, self.rail_size)
        self.on_rail, key = self.hit_test(point, frame, self.rail_rects)
        if self.rail_slide is not None:
            return False
        if self.paused and self.on_rail_activation_edge(point):
            self.on_rail, key = True, "pause"
        _, pointer_key = self.hit_test(cursor, frame, self.rail_rects)
        if self.rail_require_exit:
            if (
                key in ("menu", "pause")
                or (self.paused and key == "voice")
                or pointer_key == "menu"
                or self.on_rail_activation_edge(point)
                or self.on_rail_activation_edge(cursor)
            ):
                key = None
                pointer_key = None
            elif point is not None or cursor is not None:
                self.rail_require_exit = False

        if not self.rail_expanded and pointer_key == "menu":
            key, source = pointer_key, "cursor"
        else:
            source = "camera"
        if source == "cursor" or (fresh and point is not None):
            target = (source, key) if key is not None else None
            fired = self.rail_dwell.update(now if source == "cursor" else stamp, target)
        else:
            fired = False
            if self.rail_dwell.target == ("cursor", "menu"):
                self.rail_dwell.reset()
            elif point is None:
                if self.rail_expanded or self.paused:
                    self.rail_dwell.missing(now)
                else:
                    self.rail_dwell.reset()
            key = self.rail_dwell.target[1] if self.rail_dwell.target is not None else None
        self.rail_feedback(key)
        if fired:
            if key == "menu":
                self.set_rail_expanded(not self.rail_expanded, now)
            else:
                self.command(key)
        return fired

    def on_rail_activation_edge(self, point):
        if point is None:
            return False
        x, y = point
        if self.paused:
            return self.width - RAIL_RESUME_EDGE_WIDTH <= x < self.width and 0 <= y < self.height
        return (
            self.width - RAIL_HANDLE_WIDTH <= x < self.width
            and abs(y - self.height / 2) < RAIL_HANDLE_HEIGHT / 2
        )

    def show_hint(self, text):
        size = (260, 70)
        view = self.surface(size, self.palette.background, 14)
        view.layer().setBorderWidth_(1)
        self.hint_label = self.label(view, text, ((12, 6), (236, 57)), 14, self.palette.text)
        self.hint.setContentView_(view)
        self.style_hint()
        self.hint.setFrame_display_(
            ((self.width - self.rail_width - size[0] - 12, (self.height - size[1]) / 2), size),
            False,
        )
        self.hint.orderFrontRegardless()
        self.hint_until = time.monotonic() + 3

    def style_hint(self):
        layer = self.hint_label.superview().layer()
        layer.setBackgroundColor_(self.palette.background.CGColor())
        layer.setBorderColor_(self.palette.line.CGColor())
        self.hint_label.setTextColor_(self.palette.text)

    def rail_feedback(self, key):
        if key != self.rail_hover:
            for target, fill in (
                (self.rail_hover, self.palette.surface),
                (key, self.palette.selected),
            ):
                if target in self.rail_items:
                    self.rail_items[target].layer().setBackgroundColor_(fill.CGColor())
            self.rail_hover = key
        if key:
            (x, y), (width, _) = self.rail_rects[key]
            self.rail_progress.setFrame_(
                ((x + 8, y + 4), ((width - 16) * self.rail_dwell.progress, 3))
            )
        self.rail_progress.setHidden_(not key)

    def render(self, title, subtitle, commands, icons=None, *, columns=2):
        self.hover = None
        self.progress_mark = -1
        rows = math.ceil(len(commands) / columns)
        panel_width = min(820, self.width - 64) if self.aac else WIDTH
        top = 101
        tile_height = max(
            48, min(108 if self.aac else 81, (self.height - top - 30) // max(1, rows) - 8)
        )
        gap = 8
        self.panel_height = top + rows * (tile_height + gap) + 15
        view = self.surface((panel_width, self.panel_height), self.palette.background, 23)
        view.layer().setBorderWidth_(1)
        view.layer().setBorderColor_(self.palette.line.CGColor())
        self.panel_title = self.label(
            view,
            title,
            ((17, self.panel_height - 48), (panel_width - 34, 34)),
            25,
            self.palette.text,
            UI.NSFontWeightBold,
        )
        self.status = self.label(
            view,
            subtitle,
            ((18, self.panel_height - 95), (panel_width - 36, 42)),
            14,
            self.palette.muted,
        )
        self.rows = {}
        self.rects = {}
        tile_width = (panel_width - 32 - gap * (columns - 1)) / columns
        for index, (key, label, icon) in enumerate(commands):
            row, column = divmod(index, columns)
            x = 16 + column * (tile_width + gap)
            y = self.panel_height - top - row * (tile_height + gap) - tile_height
            width = panel_width - 32 if index == len(commands) - 1 and column == 0 else tile_width
            rect = ((x, y), (width, tile_height))
            button = self.button(key, label, icon, rect, (icons or {}).get(key))
            if self.aac:
                button.cell().setWraps_(True)
                button.setFont_(UI.NSFont.systemFontOfSize_weight_(17, UI.NSFontWeightSemibold))
                self.style_button_title(button)
                button.setToolTip_(label)
            view.addSubview_(button)
            self.rows[key] = button
            self.rects[key] = rect
        self.progress = self.surface((0, 3), self.palette.accent, 1.5)
        view.addSubview_(self.progress)
        self.panel_view = view
        self.panel.setContentView_(view)
        if self.visible:
            self.position()

    def style_tool_panel(self):
        palette = self.palette
        if self.panel_title is not None:
            layer = self.panel_view.layer()
            layer.setBackgroundColor_(palette.background.CGColor())
            layer.setBorderColor_(palette.line.CGColor())
            self.panel_title.setTextColor_(palette.text)
        if self.status is not None:
            self.status.setTextColor_(palette.muted)
        self.progress.layer().setBackgroundColor_(palette.accent.CGColor())
        for key, button in self.rows.items():
            self.style_button_title(button)
            fill = palette.selected if key == self.hover else palette.surface
            button.layer().setBackgroundColor_(fill.CGColor())

    def position(self):
        if self.aac:
            width = min(820, self.width - 64)
            y = (
                self.height - self.panel_height - 48
                if self.aac.keyboard
                else (self.height - self.panel_height) / 2
            )
            frame = (((self.width - width) / 2, y), (width, self.panel_height))
        elif self.tools_ready and self.active_mode == "precise":
            frame = self.precision_frame
        else:
            x = self.width - self.rail_width - WIDTH - 10
            y = self.rail_origin[1] if self.context_open else (self.height - self.panel_height) / 2
            origin = (max(8, x), round(max(9, y)))
            frame = (origin, (WIDTH, self.panel_height))
        if frame != self.last_frame:
            self.last_frame = frame
            self.panel.setFrame_display_(frame, False)

    def open(self):
        self.visible = True
        self.last_frame = None
        self.position()
        self.panel.orderFrontRegardless()
        if not self.aac:
            self.rail.orderFrontRegardless()

    def hide(self, caption=None):
        self.context_open = self.context_rearm = False
        self.visible = False
        self.dwell.reset()
        self.direction.reset()
        self.blocked_rect = None
        self.panel.orderOut_(None)
        self.status = None
        if caption:
            self.show_hint(caption)

    def mark(self, point, state):
        if point is None:
            if self.marker_state is not None:
                self.reticle.orderOut_(None)
                self.marker_state = None
            return
        marker = (*map(round, point), state)
        if self.marker_state == marker:
            return
        x, y, _ = marker
        self.style_reticle(state)
        self.reticle.setFrame_display_(((x - 22, self.height - y - 22), (44, 44)), False)
        if self.marker_state is None:
            self.reticle.orderFrontRegardless()
        self.marker_state = marker

    def style_reticle(self, state):
        ink = self.palette.accent if state == "armed" else self.palette.text
        for line in self.reticle.contentView().subviews():
            line.layer().setBackgroundColor_(ink.CGColor())

    def set_hover(self, key, progress=0):
        if key != self.hover:
            for name in (self.hover, key):
                if name in self.rows:
                    fill = self.palette.selected if name == key else self.palette.surface
                    self.rows[name].layer().setBackgroundColor_(fill.CGColor())
            self.hover = key
            self.progress_mark = -1
        mark = min(20, int(progress * 20))
        if mark != self.progress_mark:
            self.progress_mark = mark
            if key in self.rects:
                (x, y), (width, _) = self.rects[key]
                self.progress.setFrame_(((x + 9, y + 4), ((width - 18) * mark / 20, 3)))
            self.progress.setHidden_(key is None or mark == 0)

    def show_key_dwell(self, keyboard):
        # A finished selection shows no line until the next dwell starts.
        key = None if self.key_dwell.fired else self.key_dwell.target
        keyboard.show_dwell(key, self.key_dwell.progress)

    def render_dock(self):
        per_page = 8
        pages = max(1, math.ceil(len(self.dock_entries) / per_page))
        self.dock_page = max(0, min(self.dock_page, pages - 1))
        start = self.dock_page * per_page
        rows, icons = [], {}
        workspace = UI.NSWorkspace.sharedWorkspace()
        for i, (title, path, _) in enumerate(self.dock_entries[start : start + per_page], start):
            key = f"dock-item-{i}"
            rows.append((key, title, "app"))
            if path and path.exists():
                image = workspace.iconForFile_(str(path)).copy()
                image.setSize_((28, 28))
                icons[key] = image
        if pages > 1:
            rows.extend(
                (
                    ("dock-previous", "Önceki", "chevron.left"),
                    ("dock-next", "Sonraki", "chevron.right"),
                )
            )
        rows.append(BACK)
        subtitle = (
            f"{len(self.dock_entries)} uygulama  ·  Sayfa {self.dock_page + 1}/{pages}"
            if self.dock_entries
            else "Dock uygulamaları bulunamadı."
        )
        self.render("Dock", subtitle, rows, icons)

    def load_dock(self):
        self.dock_page = 0
        self.page = "dock"
        self.render("Dock", "Uygulamalar yükleniyor…", (BACK,))
        if self.dock_loading:
            return
        self.dock_loading = True

        def read():
            try:
                with objc.autorelease_pool():
                    entries = dock_applications()
            except Exception as error:
                print(f"Dock listesi okunamadı: {error}", flush=True)
                entries = []
            self.dock_results.put(entries)

        threading.Thread(target=read, daemon=True).start()

    def message(self, text):
        if self.visible and self.status is not None:
            self.status.setStringValue_(text)
        elif not self.paused:
            self.show_hint(text)

    def dictate(self):
        if self.voice or self.aac or time.monotonic() < self.listen_after:
            return
        target = self.keyboard.focused()
        if target is None:
            self.message("Önce yazılabilir bir metin alanına tıkla.")
            return
        self.dictation.device = self.microphone()
        recording = self.dictation.start(target)
        self.message(
            "Dinleniyor. Bitirmek için Dikte’yi tekrar seç."
            if recording
            else "Konuşma yazıya çevriliyor…"
        )

    def process_results(self):
        if self.dock_loading:
            try:
                self.dock_entries = self.dock_results.get_nowait()
            except queue.Empty:
                pass
            else:
                self.dock_loading = False
                if self.page == "dock":
                    self.render_dock()
        try:
            target, text, error = self.results.get_nowait()
        except queue.Empty:
            return
        if error or not text or self.paused or self.keyboard.focused() != target:
            self.message(error or "Dikte durdu veya metin alanı değişti.")
            return
        for down in (True, False):
            event = Quartz.CGEventCreateKeyboardEvent(None, 0, down)
            Quartz.CGEventSetFlags(event, 0)
            Quartz.CGEventKeyboardSetUnicodeString(event, len(text.encode("utf-16-le")) // 2, text)
            Quartz.CGEventPostToPid(target[0], event)
        self.message("Dikte metne eklendi.")

    def begin_drag(self, point):
        if self.aac or self.paused or self.drag_up is not None or point is None:
            return
        state = Quartz.kCGEventSourceStateCombinedSessionState
        if any(Quartz.CGEventSourceButtonState(state, button) for button in (0, 1, 2)):
            return
        # Allocate the matching release before pressing, even for shutdown/error paths.
        down, up = [
            Quartz.CGEventCreateMouseEvent(None, kind, point, Quartz.kCGMouseButtonLeft)
            for kind in (Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp)
        ]
        if down is None or up is None:
            raise RuntimeError("Sürükleme başlatılamadı.")
        for event in (down, up):
            Quartz.CGEventSetIntegerValueField(event, Quartz.kCGMouseEventClickState, 1)
        self.cancel_mode()
        self.set_rail_expanded(False)
        self.rail_dwell.reset()
        self.key_dwell.reset()
        self.keyboard.show_dwell(None)
        self.reveal_after = None
        self.hide()
        self.show_hint("Sol tuş basılı\nBırakmak için gözlerini 1 sn kapat.")
        self.hint_until = 0
        self.drag_point, self.drag_up = point, up
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)

    def release_drag(self):
        if self.drag_up is None:
            return
        # Use the release time, not the timestamp of the initial press.
        Quartz.CGEventSetTimestamp(self.drag_up, time.monotonic_ns())
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, self.drag_up)
        self.drag_up = self.drag_point = self.drag_closed_at = None
        self.hint.orderOut_(None)

    def click(self, side, point, count=1):
        if self.aac or point is None or self.paused or self.drag_up is not None:
            return
        if side == "left" and count == 1 and self.keyboard.target is not None:
            key = self.keyboard.key_at(*point, self.height)
            if key in ("backspace", "delete_word"):
                self.keyboard.press(key)
                return
        button, down, up = (
            (Quartz.kCGMouseButtonLeft, Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp)
            if side == "left"
            else (
                Quartz.kCGMouseButtonRight,
                Quartz.kCGEventRightMouseDown,
                Quartz.kCGEventRightMouseUp,
            )
        )
        for clicks in range(1, count + 1):
            events = [
                Quartz.CGEventCreateMouseEvent(None, event, point, button) for event in (down, up)
            ]
            if not all(event is not None for event in events):
                return
            for event in events:
                # A double click must carry click state 2 on its second press.
                Quartz.CGEventSetIntegerValueField(event, Quartz.kCGMouseEventClickState, clicks)
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)
        # A click into a text field opens the keyboard (Issue #160); a click outside
        # an open keyboard may close it (Issue #176). Its own keys change neither.
        covers = getattr(self.keyboard, "covers", None)
        if covers is None or not covers(*point, self.height):
            self.reveal_after = time.monotonic() + REVEAL_KEYBOARD_AFTER_SECONDS
            self.reveal_point, self.reveal_retries = point, 0

    def scroll(self, direction, amount):
        if self.anchor is None or self.paused:
            return
        dx, dy = VECTORS[direction]
        event = Quartz.CGEventCreateScrollWheelEvent(
            None,
            Quartz.kCGScrollEventUnitPixel,
            2,
            -dy * amount,
            -dx * amount,
        )
        if event is not None:
            Quartz.CGEventSetLocation(event, self.anchor)
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)

    def cancel_mode(self):
        self.head_scroll = None
        self.head_scroll_pending = False
        self.active_mode = self.anchor = self.aim_since = self.front_pid = None
        self.tools_ready = self.center_left = False
        self.confirm.reset()
        self.scrolling.reset()
        self.direction.reset()
        self.mark(None, None)

    def start_mode(self, key):
        self.cancel_mode()
        self.active_mode = key
        self.mode_origin = self.latest_point
        if self.mode_origin is None:
            position = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
            self.mode_origin = (position.x, position.y)
        caption = {
            "left": "Sol tık\nHedefe bak. Ses gelince iki kez kırp.",
            "right": "Sağ tık\nHedefe bak. Ses gelince iki kez kırp.",
            "drag": "Sürükle\nİmleci hedefte 1,2 sn sabit tut.",
            "precise": "Hassas imleç\nİmleci koymak istediğin yere bak.",
            "scroll": "Kaydır\nKaydırmak istediğin alana imleci getir."
            if self.head_mode
            else "Kaydır\nKaydırmak istediğin alana bak.",
        }[key]
        if self.head_mode and key in ("left", "right"):
            caption = f"{'Sol tık' if key == 'left' else 'Sağ tık'}\nİmleci hedefin üzerinde 1,2 sn sabit tut."
        self.hide(caption)

    def render_precision(self):
        self.status = self.panel_title = None
        tile, gap, pad = 78, 9, 10
        pitch = tile + gap
        width, height = pitch * 3 + 11, pitch * 4 + 11
        x, y = self.anchor
        self.precision_frame = (
            (
                round(max(8, min(self.width - self.rail_width - width - 8, x - width / 2))),
                round(max(8, min(self.height - height - 8, self.height - y - (2 * pitch + 39)))),
            ),
            (width, height),
        )
        view = UI.NSView.alloc().initWithFrame_(((0, 0), (width, height)))
        self.hover = None
        self.progress_mark = -1
        self.rows, self.rects = {}, {}
        controls = [
            ("precise-up", "Yukarı", "arrow.up", 1, 3),
            ("precise-left", "Sola", "arrow.left", 0, 2),
            ("precise-right", "Sağa", "arrow.right", 2, 2),
            ("precise-down", "Aşağı", "arrow.down", 1, 1),
            ("fine-click-left", "Sol tık", "cursorarrow.click", 0, 0),
            ("fine-click-right", "Sağ tık", "contextualmenu.and.cursorarrow", 1, 0),
            ("cancel", "Kapat", "xmark", 2, 0),
        ]
        for key, label, icon, col, row in controls:
            rect = ((pad + pitch * col, pad + pitch * row), (tile, tile))
            button = self.button(key, "", icon, rect)
            button.setAccessibilityLabel_(label)
            button.setToolTip_(label)
            view.addSubview_(button)
            self.rects[key], self.rows[key] = rect, button
        self.progress = self.surface((0, 3), self.palette.accent, 1.5)
        view.addSubview_(self.progress)
        self.panel_view = view
        self.panel.setContentView_(view)

    def move_precisely(self, now, direction):
        delta = self.direction.step(now, direction)
        if not delta:
            return
        dx, dy = VECTORS[direction]
        x, y = self.anchor
        self.anchor = (
            max(0, min(self.width - 1, x + dx * delta)),
            max(0, min(self.height - 1, y + dy * delta)),
        )
        Quartz.CGWarpMouseCursorPosition(self.anchor)
        self.mark(self.anchor, "armed")

    def render_tools(self):
        mode = self.active_mode
        if mode == "precise":
            self.render_precision()
            return
        commands = tuple((f"{mode}-{key}", title, icon) for key, title, icon in DIRECTIONS)
        self.render(
            "Kaydır", "Bir yön okuna bakılı tut.", commands + (("cancel", "Bitir", "xmark"),)
        )

    def home(self):
        self.page = "home"
        self.hide()
        self.rail_slide = None
        self.render_rail()

    def calibration_allowed(self, key):
        kind = "full" if self.control_mode == "hybrid" else self.control_mode
        return key == "calibration-" + kind

    def control_menu(self, key):
        self.cancel_mode()
        self.keyboard.stow()
        self.hide()
        self.recentre_at = self.reveal_after = None
        self.key_dwell.reset()
        self.rail_dwell.reset()
        if key == "control":
            options = tuple(
                (name, title + (" · Etkin" if name == "mode-" + self.control_mode else ""), icon)
                for name, title, icon in METHODS
            )
            title = "Kontrol yöntemi"
            subtitle = "İmleci nasıl yönlendirmek istediğini seç."
        else:
            options = CALIBRATIONS
            title = "Kalibrasyon"
            subtitle = "Diğer seçenekler için önce kontrol yöntemini değiştir."
        self.render(title, subtitle, options + (("cancel", "Kapat", "xmark"),), columns=1)
        if key != "control":
            for name, _, _ in options:
                if not self.calibration_allowed(name):
                    self.rows[name].setEnabled_(False)
                    self.rows[name].setAlphaValue_(0.8)
                    del self.rects[name]  # Exclude disabled buttons from gaze dwell.
        self.open()

    def open_aac(self):
        if self.phrases is None:
            self.show_hint("Etkin profil bulunamadı.")
            return
        if self.dictation.busy or not self.results.empty() or self.app_dictating():
            self.show_hint("Önce diktenin bitmesini bekle.")
            return
        self.cancel_mode()
        self.keyboard.stow()
        self.recentre_at = self.reveal_after = None
        self.rail_slide = None
        self.rail_expanded = self.on_rail = False
        self.rail.orderOut_(None)
        self.hint.orderOut_(None)
        self.hide()
        self.aac = CommunicationPanel(self, self.phrases)
        self.aac.home()

    def close_aac(self):
        self.aac.close()
        self.aac = None
        self.listen_after = time.monotonic() + 0.6
        self.key_dwell.reset()
        self.rail_dwell.reset()
        self.rail_require_exit = True
        self.home()

    def start_voice(self):
        if self.aac or time.monotonic() < self.listen_after:
            self.show_hint("Seslendirme bitince tekrar dene.")
            return
        if (
            self.drag_up is not None
            or self.active_mode
            or self.dictation.busy
            or not self.results.empty()
        ):
            self.show_hint("Önce etkin işlemi bitir.")
            return
        app = UI.NSWorkspace.sharedWorkspace().frontmostApplication()
        if not app:
            self.show_hint("Etkin uygulama bulunamadı.")
            return
        self.recentre_at = self.reveal_after = None
        self.cancel_mode()
        self.key_dwell.reset()
        self.keyboard.show_dwell(None)
        self.rail_expanded = False
        self.home()
        self.voice = VoiceCommand(self.microphone(), app.processIdentifier(), time.monotonic())
        self.voice.can_recentre = self.recentre is not None and self.control_mode != "eye"
        self.voice_status = None
        self.voice_left_rail = False

    def cancel_voice(self, reason="Sesli komut iptal edildi."):
        if self.voice:
            self.voice.cancel(reason)
            self.voice = None
            self.mark(None, None)
            self.rail_dwell.reset()
            self.rail_require_exit = True
            self.show_hint(reason)

    def poll_voice(self, now, stamp, point):
        request = self.voice
        app = UI.NSWorkspace.sharedWorkspace().frontmostApplication()
        pid = app.processIdentifier() if app else None
        if point is not None:
            x, y = point
            if x < self.width - RAIL_COLUMN_WIDTH:
                self.voice_left_rail = True
            over_hint = (
                self.width - self.rail_width - 272 <= x <= self.width - self.rail_width - 12
                and abs(y - self.height / 2) <= 35
            )
            if (
                not self.voice_left_rail
                or over_hint
                or self.hit_test(point, (self.rail_origin, self.rail_size), {})[0]
            ):
                point = None
        result = request.poll(now, stamp, pid, self.paused, point)
        if request.done:
            self.voice = None
            self.mark(None, None)
            self.rail_dwell.reset()
            self.rail_require_exit = True
            if result:
                self.execute_voice(*result, app)
            else:
                self.show_hint(request.status)
            return
        if request.status != self.voice_status:
            self.voice_status = request.status
            self.show_hint(request.status)
        self.mark(request.anchor, "armed")

    def execute_voice(self, action, point, app):
        if self.drag_up is not None or self.active_mode or self.paused != (action == "resume"):
            self.show_hint("Bu durumda komut kullanılamıyor.")
            return
        if action in TARGETS and point is not None:
            if action in ("up", "down"):
                self.anchor = point
                try:
                    self.scroll(action, 300)
                finally:
                    self.anchor = None
            else:
                self.click(
                    "right" if action == "right" else "left", point, 2 if action == "double" else 1
                )
            self.show_hint(TARGETS[action] + " gönderildi.")
        elif action in ("pause", "resume"):
            self.command("pause")
            self.show_hint("Duraklatıldı." if self.paused else "Kontrol devam ediyor.")
        elif action == "recentre":
            if self.recentre is None or self.control_mode == "eye":
                self.show_hint("Kafa ortalama baş ve hibrit modda çalışır.")
            else:
                self.show_hint("Kafa ortalandı." if self.recentre() else "Ortalanamadı.")
        elif action == "keyboard_open":
            if self.keyboard.target is not None:
                self.show_hint("Klavye zaten açık.")
            elif self.open_keyboard() and not getattr(self.keyboard, "free", False):
                self.show_hint("Klavye açıldı.")
        elif action == "keyboard_close":
            self.keyboard.stow()
            self.show_hint("Klavye kapalı.")
        elif action == "browser":
            workspace = UI.NSWorkspace.sharedWorkspace()
            browser = workspace.URLForApplicationToOpenURL_(
                UI.NSURL.URLWithString_("https://example.com")
            )
            opened = browser and workspace.openURL_(browser)
            self.show_hint("Tarayıcı açıldı." if opened else "Tarayıcı açılamadı.")
        elif action in ("back", "forward", "reload"):
            if app.bundleIdentifier() not in BROWSERS:
                self.show_hint("Bu komut desteklenen bir tarayıcı gerektirir.")
                return
            sent = post_shortcut(app.processIdentifier(), action)
            self.show_hint("Tarayıcı komutu gönderildi." if sent else "Komut gönderilemedi.")

    def show_context(self):
        self.context_open = True
        self.page = "context"
        self.dwell.reset()
        self.render(
            self.context.target.name,
            "Uygulama komutları",
            self.context.buttons + (("ctx-close", "Kapat", "xmark"),),
        )
        self.open()

    def update_context(self, tracked):
        self.context_tracked = tracked
        if not tracked:
            if self.rail_dwell.target == ("camera", "context"):
                self.rail_dwell.reset()
            if self.context_open and self.dwell.target is not None:
                self.dwell.reset()
                self.set_hover(None)
        if not self.context.dirty:
            return
        self.context.refresh()
        self.rail_dwell.reset()
        self.rail_feedback(None)
        if ("context" in self.rail_rects) != bool(self.context.target):
            self.render_rail()
        if self.context_open:
            if self.context.target:
                self.context_rearm = True
                self.show_context()
            else:
                self.hide()

    def context_command(self, key):
        if not self.context or not self.rail_expanded:
            return
        if self.context_open and key in ("context", "ctx-close"):
            self.hide()
            return
        if (
            not self.context_tracked
            or self.context.dirty
            or not self.context.target
            or self.paused
            or self.drag_up is not None
            or self.voice
            or self.aac
            or self.active_mode
            or self.dictation.busy
            or self.app_dictating()
            or self.recentre_at is not None
            or self.rail_slide is not None
        ):
            return
        if key == "context":
            if self.visible:
                self.hide()
            self.show_context()
        elif self.context_open and key in self.rects and not self.context_rearm:
            sent = self.context.execute(key)
            self.hide()
            if sent:
                self.set_rail_expanded(False)
            else:
                self.show_hint("Hedef değişti veya komut kullanılamıyor.")

    def command(self, key):
        if key == "context" or key.startswith("ctx-"):
            self.context_command(key)
            return
        if self.context_open:
            self.hide()
        if self.aac and key not in self.rects:
            return
        if key.startswith("aac-") and not self.aac:
            return
        if self.voice:
            self.cancel_voice()
            return
        if key == "voice":
            self.start_voice()
            return
        if self.paused and key != "pause":
            return
        if key.startswith("calibration-") and not self.calibration_allowed(key):
            return
        if key.startswith(("mode-", "calibration-")) and self.select_control:
            self.release_drag()
            self.cancel_mode()
            self.hide()
            self.select_control(*key.split("-", 1))
            return
        if self.drag_up is not None:
            if key not in ("drag", "pause"):
                return
            self.release_drag()
            if key == "drag":
                return
        if key == "menu":
            self.set_rail_expanded(not self.rail_expanded)
            return
        if self.rail_expanded and key in self.rail_rects:
            self.set_rail_expanded(False)
        if self.visible and key in self.rects and not key.startswith("precise-"):
            (left, bottom), (width, height) = self.rects[key]
            origin, _ = self.last_frame
            self.blocked_rect = ((origin[0] + left, origin[1] + bottom), (width, height))
        if key == "aac":
            self.open_aac()
        elif self.aac:
            self.aac.command(key)
        elif key in ("control", "calibrate") and self.select_control:
            self.control_menu(key)
        elif key in ("left", "right", "drag", "precise", "scroll"):
            self.start_mode(key)
        elif key == "pause":
            self.paused = not self.paused
            self.rail_expanded = False
            self.rail_require_exit = True
            self.rail_dwell = RegionDwell(
                seconds=RAIL_OPEN_DWELL if self.paused else RAIL_EDGE_DWELL
            )
            self.cancel_mode()
            self.keyboard.stow()
            if self.paused:
                self.dictation.close()
            self.home()
            self.hide()
        elif key == "keyboard":
            self.cancel_mode()
            if self.open_keyboard():
                self.hide()
        elif key == "dictation":
            self.cancel_mode()
            self.dictate()
        elif key == "dock":
            self.cancel_mode()
            self.load_dock()
            self.open()
        elif key in ("dock-next", "dock-previous"):
            self.dock_page += 1 if key == "dock-next" else -1
            self.render_dock()
        elif key.startswith("dock-item-"):
            i = int(key.removeprefix("dock-item-"))
            _, path, item = self.dock_entries[i]
            if path:
                opened = UI.NSWorkspace.sharedWorkspace().openURL_(
                    UI.NSURL.fileURLWithPath_(str(path))
                )
            else:
                opened = AX.AXUIElementPerformAction(item, "AXPress") == 0
            if opened:
                self.home()
                self.hide()
            else:
                self.message("Bu uygulama açılamadı.")
        elif key.startswith("fine-click-") and self.tools_ready:
            point = self.anchor
            self.cancel_mode()
            self.hide()
            self.click(key.removeprefix("fine-click-"), point)
        elif key.startswith("scroll-") and self.tools_ready:
            self.scroll(key.removeprefix("scroll-"), 108)
        elif key == "calibrate":
            self.recalibrate()
        elif key == "switch_workspace" and self.switch_workspace is not None:
            self.cancel_mode()
            self.keyboard.stow()
            self.hide()
            if not self.switch_workspace():
                self.show_hint("Mission Control açılamadı.")
        elif key == "settings":
            self.cancel_mode()
            self.hide()
            self.open_settings()
        elif key == "back":
            self.home()
        elif key == "recentre" and self.recentre is not None:
            self.cancel_mode()
            self.recentre_at = time.monotonic() + RECENTRE_DELAY_SECONDS
            self.show_hint("Kafanı rahat, orta bir duruşa getir.\n2,5 sn sonra ortalanacak.")
        elif key == "cancel":
            self.cancel_mode()
            self.hide()

    def hit_test(self, point, frame, controls):
        if point is None:
            return False, None
        (origin_x, origin_y), (width, height) = frame
        x, y = point[0] - origin_x, self.height - point[1] - origin_y
        inside = 0 <= x < width and 0 <= y < height
        if inside:
            for key, ((left, bottom), (w, h)) in controls.items():
                if left <= x < left + w and bottom <= y < bottom + h:
                    return True, key
        return inside, None

    def start_head_scroll(self, point):
        """A face gesture starts head scrolling at ``point`` (Issue #160).

        The neutral height is taken once the gesture has ended, because the
        gesture itself shifts the head-pose reading.
        """
        self.cancel_mode()
        logger.info("head scroll start")
        self.active_mode, self.anchor, self.tools_ready = "scroll", point, True
        # tick() measures how far the cursor left the mode origin; without one it
        # crashed ("'NoneType' object is not iterable", Fatih 2026-11-28).
        self.mode_origin, self.center_left = point, True
        self.head_scroll_pending = True
        Quartz.CGWarpMouseCursorPosition(point)
        self.mark(point, "armed")
        self.show_head_scroll_hint()

    def show_head_scroll_hint(self):
        stop = self.scroll_stop_hint()
        if self.mouth_scroll():
            stop = f"ağzını aç veya {stop}"
        self.show_hint(f"Kafanı eğerek kaydır.\nDurdurmak için {stop}.")

    def toggle_keyboard(self):
        if self.keyboard.target is not None:
            self.keyboard.stow()
        else:
            self.open_keyboard()

    def open_keyboard(self):
        """The rail and the keyboard gesture open it even without a seen text field.

        Issue #176: some apps (Spotify) expose no text field, so the keyboard then
        types into the frontmost app.
        """
        if self.keyboard.reveal(any_app=True):
            if getattr(self.keyboard, "free", False):
                self.show_hint("Metin alanı görülmedi.\nTuşlar öndeki uygulamaya gider.")
            return True
        reason = getattr(self.keyboard, "reason", "")
        if reason == "secure":
            self.show_hint("Şifre alanında klavye açılmaz.")
        elif reason == "untrusted":
            self.show_hint("Erişilebilirlik izni gerekli.")
        else:
            self.show_hint("Önce yazmak istediğin uygulamaya tıkla.")
        return False

    def stop_head_scroll(self):
        """The stop gesture ends head scrolling (Issue #160)."""
        if self.head_scroll is None and not self.head_scroll_pending:
            return False
        logger.info("head scroll stop")
        self.cancel_mode()
        self.show_hint("Kaydırma durdu.")
        return True

    @property
    def pointer_free(self):
        """The cursor may follow the head/gaze smoothly over our own panels."""
        return (
            self.confirm.phase != "armed"
            and self.head_scroll is None
            and not self.head_scroll_pending
            and (self.keyboard_owned or self.on_rail or (self.visible and not self.tools_ready))
        )

    def pending_actions(self, now):
        if self.recentre_at is not None and now >= self.recentre_at:
            self.recentre_at = None
            self.show_hint("Kafa ortalandı." if self.recentre() else "Ortalanamadı.")
        if self.reveal_after is not None and now >= self.reveal_after:
            self.reveal_after = None
            if not self.paused and self.keyboard.target is not None:
                self.keyboard.sync(clicked_at=self.reveal_point)
            elif not self.paused:
                started = time.perf_counter()
                revealed = self.keyboard.reveal()
                reason = getattr(self.keyboard, "reason", "?")
                logger.info(
                    "keyboard after click: %s (%s) in %.0f ms%s",
                    "opened" if revealed else "not opened",
                    reason,
                    (time.perf_counter() - started) * 1000,
                    f" (retry {self.reveal_retries})" if self.reveal_retries else "",
                )
                if revealed:
                    self.hide()
                elif (
                    reason == "no_focus"
                    and self.reveal_retries < len(REVEAL_RETRY_SECONDS)
                    and self.wake_web is not None
                    # Wake the page once; later tries only look again.
                    and (self.reveal_retries or self.wake_web(self.reveal_point))
                ):
                    delay = REVEAL_RETRY_SECONDS[self.reveal_retries]
                    self.reveal_retries += 1
                    # The reveal itself may take 100+ ms, so count from now.
                    self.reveal_after = time.monotonic() + delay

    def tick(self, stamp, now, point, closed, assisted=None):
        self.process_results()
        self.pending_actions(now)
        if self.keyboard.target and now - self.last_keyboard_poll >= 0.2:
            self.last_keyboard_poll = now
            self.keyboard.refresh()
        self.latest_point = point
        if self.hint_until and now >= self.hint_until:
            self.hint.orderOut_(None)
            self.hint_until = 0
        fresh = stamp != self.last_stamp
        if fresh:
            self.last_stamp = stamp
            # Redrawn below in the same pass only if a key still owns this sample;
            # the rail, a panel or a mouse button may take it instead.
            if self.keyboard.target:
                self.keyboard.show_dwell(None)

        cursor = None
        if not self.paused and (not self.rail_expanded or self.rail_require_exit):
            mouse = UI.NSEvent.mouseLocation()
            position = (mouse.x, self.height - mouse.y)
            # Our synthetic cursor follows the same camera samples as ``point``.
            # Treat separately moved mouse input as its own dwell source.
            if assisted is None or math.dist(position, assisted) > 2:
                cursor = position
        if self.aac:
            self.aac.poll()
            self.apply_theme()
            keyboard = self.aac.keyboard
            if keyboard:
                if point is None:
                    self.key_dwell.missing(now)
                    self.show_key_dwell(keyboard)
                elif fresh:
                    key = keyboard.key_at(*point, self.height)
                    fired = self.key_dwell.update(stamp, key)
                    self.show_key_dwell(keyboard)
                    if fired:
                        keyboard.press(key)
                        return True
        elif self.update_rail(stamp, now, point, cursor, fresh):
            return True
        if self.on_rail or self.paused:
            self.direction.reset()
            self.scrolling.reset()
            if self.on_rail and fresh:
                self.confirm.reset()
                if self.active_mode in ("left", "right", "drag"):
                    self.anchor = self.aim_since = None
                    self.mark(None, None)
            return True

        if point is not None and self.active_mode and not self.center_left:
            self.center_left = math.dist(point, self.mode_origin) >= 64
        if not self.visible:
            return False

        inside, key = self.hit_test(point, self.last_frame, self.rects)
        if self.context_open and (not self.context_tracked or self.context_rearm):
            if self.context_tracked and not key:
                self.context_rearm = False
            return True
        if self.blocked_rect is not None and point is not None:
            blocked, _ = self.hit_test(point, self.blocked_rect, {})
            if blocked:
                return True
            self.blocked_rect = None
            self.dwell.reset()
        if self.active_mode == "precise":
            direction = (
                key.removeprefix("precise-")
                if key and key.startswith("precise-") and now - stamp <= 0.30
                else None
            )
            self.move_precisely(now, direction)
        if point is None:
            self.dwell.missing(now)
            self.scrolling.reset()
            if self.dwell.target is None:
                self.set_hover(None)
        elif fresh:
            if key and key.startswith("scroll-"):
                amount = self.scrolling.update(stamp, key)
                if amount:
                    self.scroll(key.removeprefix("scroll-"), amount)
                self.dwell.reset()
                self.set_hover(key, min(1, (stamp - self.scrolling.started) / 0.32))
            elif key and key.startswith("precise-"):
                self.dwell.reset()
                elapsed = now - self.direction.since if self.direction.since is not None else 0
                self.set_hover(key, min(1, elapsed / 0.30))
            else:
                self.scrolling.reset()
                fired = self.dwell.update(stamp, key)
                self.set_hover(key, self.dwell.progress)
                if fired:
                    self.command(key)
        return self.context_open or self.aac is not None or inside or self.tools_ready

    def desktop_gaze(
        self, stamp, point, closed, valid, assisted, blink_samples=None, keyboard_point=None
    ):
        if self.drag_up is not None:
            return True
        if self.head_scroll_pending:
            if point is not None and not closed and not self.face_holding:
                self.head_scroll = point[1]
                self.head_scroll_pending = False
                logger.info("head scroll neutral y=%.0f", self.head_scroll)
            return True
        if self.head_scroll is not None:
            # Blinks and missing frames pause scrolling but keep the anchor.
            if point is not None and not closed and stamp != self.last_action_stamp:
                self.last_action_stamp = stamp
                amount = scroll_step(point[1] - self.head_scroll)
                if amount:
                    self.scroll("down" if amount > 0 else "up", abs(amount))
            return True
        fast_armed = self.confirm.phase == "armed" and blink_samples is not None
        if fast_armed and time.monotonic() - self.confirm.last > 0.40:
            fast_armed = False
            valid = False
        if not valid and not fast_armed:
            self.keyboard_owned = False
            if self.confirm.phase == "armed":
                self.show_hint("Hedefe tekrar bak.")
            self.confirm.reset()
            self.anchor = self.aim_since = None
            self.key_dwell.missing(time.monotonic())
            self.show_key_dwell(self.keyboard)
            self.mark(None, None)
            return False
        if stamp == self.last_action_stamp:
            return self.confirm.phase == "armed" or self.keyboard_owned
        self.last_action_stamp = stamp
        self.keyboard_owned = False
        if self.active_mode is None:
            if point is None:
                self.key_dwell.missing(stamp)
                self.show_key_dwell(self.keyboard)
                return False
            key = self.keyboard.key_at(*(keyboard_point or point), self.height)
            fired = self.key_dwell.update(stamp, key)
            self.show_key_dwell(self.keyboard)
            if fired:
                self.keyboard.press(key)
            self.keyboard_owned = key is not None
            return self.keyboard_owned

        if not self.center_left:
            return False
        if not closed and point is None and not fast_armed:
            self.confirm.reset()
            self.anchor = self.aim_since = None
            self.mark(None, None)
            return False
        app = UI.NSWorkspace.sharedWorkspace().frontmostApplication()
        pid = app.processIdentifier() if app else None
        distance = 58 if self.confirm.phase == "armed" else 38
        if pid != self.front_pid or (
            point is not None
            and self.anchor is not None
            and math.dist(point, self.anchor) > distance
        ):
            if self.confirm.phase == "armed":
                self.show_hint("Hedefe tekrar bak.")
            self.anchor = self.aim_since = None
            self.confirm.reset()
            self.mark(None, None)
        self.front_pid = pid
        if pid is None:
            return False
        if point is not None and self.anchor is None:
            self.anchor, self.aim_since = point, stamp
        if self.active_mode in ("precise", "scroll"):
            if closed or point is None:
                self.anchor = self.aim_since = None
            elif stamp - self.aim_since >= 0.55:
                self.anchor = (
                    0.65 * self.anchor[0] + 0.35 * point[0],
                    0.65 * self.anchor[1] + 0.35 * point[1],
                )
                self.tools_ready = True
                Quartz.CGWarpMouseCursorPosition(self.anchor)
                if self.active_mode == "scroll" and self.head_mode:
                    # Issue #160: head tilt scrolls; a long blink stops.
                    self.head_scroll = point[1]
                    self.mark(self.anchor, "armed")
                    self.show_head_scroll_hint()
                    return True
                self.mark(self.anchor if self.active_mode == "precise" else None, "armed")
                self.render_tools()
                self.open()
                return True
            return False

        old = self.confirm.phase
        previous_blink = self.confirm.first
        target = pid if self.anchor is not None else None
        if fast_armed and old == "armed":
            phase = old
            for seen_at, observed in blink_samples:
                if self.confirm.last is not None and seen_at <= self.confirm.last:
                    continue
                phase = self.confirm.update(seen_at, target, observed)
                if phase in ("confirmed", "idle"):
                    break
        else:
            phase = self.confirm.update(stamp, target, closed)
        if phase == "armed" and old != "armed":
            self.click_point = (
                assisted
                if assisted is not None and math.dist(assisted, self.anchor) <= 45
                else self.anchor
            )
            if self.active_mode == "drag":
                self.begin_drag(self.click_point)
                return True
            if self.head_mode:
                self.click(self.active_mode, self.click_point)
                self.cancel_mode()
                self.hide()
                return True
            Quartz.CGWarpMouseCursorPosition(self.click_point)
            self.mark(self.click_point, "armed")
            self.show_hint("Tık hazır\nŞimdi iki kez kırp.")
            UI.NSBeep()
        elif phase == "armed" and previous_blink != self.confirm.first:
            self.show_hint(
                "1/2 kırpma algılandı."
                if self.confirm.first is not None
                else "Tık hazır. İki kez kırp."
            )
        elif phase == "confirmed":
            self.click(self.active_mode, self.click_point)
            self.cancel_mode()
            self.hide()
        elif phase != "armed" and old == "armed":
            self.mark(None, None)
            self.show_hint("Hedefe tekrar bak.")
        return phase == "armed"

    def close(self):
        if self.context:
            self.context.close()
        if self.aac:
            self.aac.close()
            self.aac = None
        if self.voice:
            self.voice.cancel()
            self.voice = None
        self.release_drag()
        self.dictation.close()
        self.keyboard.dispose()
        for panel in (self.reticle, self.hint, self.rail, self.panel):
            panel.close()
