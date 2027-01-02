"""Main-thread desktop pointer and command panels for the calibrated session."""

import logging
import math
import threading
import time
from collections import deque
from math import isfinite

import AppKit as UI
import ApplicationServices as AX
import Foundation
import objc
import Quartz
from PyObjCTools import AppHelper

from eye_tracker.actions.window_pointer import PointerSmoother
from eye_tracker.app.semantic_preview import PreviewFeed
from eye_tracker.intent.targets import TargetRect
from eye_tracker.platform_adapters.macos_accessibility import MacOSAccessibility
from eye_tracker.platform_adapters.macos_outline import _screen_matches
from eye_tracker.platform_adapters.macos_workspace import open_mission_control

from .desktop_gaze_filter import DesktopGazeFilter
from .eye_assist import HeadEyePointer
from .eye_gestures import FACE_GESTURES, EyeGestures
from .hold_key import R_KEY_CODE, HoldKey
from .macos_context import AppContext
from .macos_keyboard import FocusKeyboard, WebAccessibility
from .macos_targets import Dock, window_targets
from .macos_theme import palette_for
from .macos_toolbar import MODE_LABELS, SCROLL_STOP_HINTS, Toolbar, nonactivating_panel
from .ring_magnet import RingMagnet

logger = logging.getLogger(__name__)
HID = Quartz.kCGEventSourceStateCombinedSessionState
HOLD_RELEASE_SECONDS = 0.3
MAX_HOLD_SECONDS = 2.0
# The aim ring keeps its size; the magnet's pull radius is a separate user setting.
RING_RADIUS = 45
# Issue #160: a wink turns the head reading 0.1-0.2 s before the closure is seen
# (Fatih's recordings), so a wink clicks where the cursor was this long before.
WINK_REWIND_SECONDS = 0.2
# A wink itself moves the cursor about 0.6 degrees (~30 px) before the closure is
# seen. A larger move in those 0.2 s is the user arriving at a target, so the
# click then stays where the closure began (Fatih, 2026-12-01: YouTube search).
WINK_REWIND_MAX_PX = 60.0
# The main loop normally runs every ~17 ms; longer gaps are logged.
TICK_GAP_SECONDS = 0.5
GESTURE_LABELS = {
    "wink_right": "Sağ göz kırpma",
    "wink_left": "Sol göz kırpma",
    "smile": "Gülümseme",
    "mouth_open": "Ağız açma",
    "pucker": "Dudak büzme",
    "brows": "Kaş kaldırma",
}
ACTION_LABELS = {
    "left": "sol tık",
    "right": "sağ tık",
    "double": "çift tık",
    "scroll": "kaydırma",
    "keyboard": "klavye",
    "menu": "menü",
    "off": "kapalı",
}


def desktop_point(point, viewport, size):
    if point is None or len(point) != 2 or not all(isfinite(v) for v in point):
        return None
    x, y, width, height = viewport
    return (
        max(0, min(size[0] - 1, x + point[0] * width)),
        max(0, min(size[1] - 1, y + point[1] * height)),
    )


def move_cursor(point, previous=None, *, dragging=False):
    """Move the system cursor the way a real mouse does (Issue #176).

    CGWarpMouseCursorPosition moves the cursor without a mouse-moved event, so
    hover never reacted: YouTube's player controls, the auto-hidden Dock, the
    Mission Control Spaces bar and hot corners. A mouse-moved event posted at
    the HID tap moves the cursor and is seen like a physical mouse's. The warp
    remains the fallback if the event cannot be created.
    """
    kind = Quartz.kCGEventLeftMouseDragged if dragging else Quartz.kCGEventMouseMoved
    event = Quartz.CGEventCreateMouseEvent(None, kind, point, Quartz.kCGMouseButtonLeft)
    if event is None:
        if dragging:
            raise RuntimeError("Sürükleme olayı oluşturulamadı.")
        if Quartz.CGWarpMouseCursorPosition(point) != 0:
            raise RuntimeError("macOS imleci hareket ettiremedi.")
        return
    if previous is not None:
        Quartz.CGEventSetIntegerValueField(
            event, Quartz.kCGMouseEventDeltaX, round(point[0] - previous[0])
        )
        Quartz.CGEventSetIntegerValueField(
            event, Quartz.kCGMouseEventDeltaY, round(point[1] - previous[1])
        )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)


def call_later(delay, func):
    """Run ``func`` on the main thread after ``delay`` s, also while a menu is open.

    ``AppHelper.callLater`` waits for the default run-loop mode. An open menu of this
    app (such as the Apple menu) keeps the loop in another mode, which froze the
    cursor and the gestures for 30.8 s (Issue #179, fourth live run).
    """

    def fire(_timer):
        func()

    timer = Foundation.NSTimer.timerWithTimeInterval_repeats_block_(delay, False, fire)
    Foundation.NSRunLoop.mainRunLoop().addTimer_forMode_(timer, Foundation.NSRunLoopCommonModes)


class DesktopStats:
    """Every 5 s, log aggregate desktop-loop numbers (no images, no positions)."""

    def __init__(self, period=5.0):
        self.period = period
        self.reset(None)

    def reset(self, now):
        self.since = now
        self.ticks = self.locked = self.held = self.owned = 0
        self.held_by = {}
        self.update_ms = []
        self.frames = set()
        self.valid = 0

    def tick(self, now, update_ms, desktop):
        if self.since is None:
            self.reset(now)
        self.ticks += 1
        self.update_ms.append(update_ms)
        self.frames.add(getattr(desktop, "last_stamp", None))
        self.valid += getattr(desktop, "last_valid", False)
        self.locked += desktop.magnet.locked is not None
        self.held += desktop.smile_point is not None
        if desktop.smile_point is not None:
            for name in getattr(getattr(desktop, "gestures", None), "active", ()) or ("?",):
                self.held_by[name] = self.held_by.get(name, 0) + 1
        self.owned += desktop.last_cursor is None
        if now - self.since >= self.period:
            ordered = sorted(self.update_ms)
            toolbar = desktop.toolbar
            gestures = getattr(desktop, "gestures", None)
            levels = gestures.levels() if hasattr(gestures, "levels") else ({}, {})
            logger.info(
                "stats %.0fs frames=%d (%.1f fps) valid=%.0f%% ticks=%d update_ms p50=%.1f p95=%.1f max=%.1f magnet=%s magnet_locked=%.0f%% "
                "cursor_held=%.0f%% by=%s cursor_hidden=%.0f%% head_scroll=%s pending=%s holding=%s "
                "level_shift=%s peak=%s",
                now - self.since,
                len(self.frames),
                len(self.frames) / max(1e-6, now - self.since),
                100 * self.valid / self.ticks,
                self.ticks,
                ordered[len(ordered) // 2],
                ordered[int(0.95 * (len(ordered) - 1))],
                ordered[-1],
                desktop.api_pref("magnet_strength", "medium")
                if hasattr(desktop, "api_pref")
                else None,
                100 * self.locked / self.ticks,
                100 * self.held / self.ticks,
                self.held_by,
                100 * self.owned / self.ticks,
                None if toolbar is None else toolbar.head_scroll,
                None if toolbar is None else toolbar.head_scroll_pending,
                None if toolbar is None else toolbar.face_holding,
                *levels,
            )
            assist = getattr(desktop, "eye_assist", None)
            if assist is not None:
                looks, samples, offset_samples, gaze = assist.counts()
                logger.info(
                    "eye assist %.0fs gaze=%d (%.1f fps) looks=%d offset=%.0f%% corrections=%d "
                    "outcomes=%s",
                    now - self.since,
                    gaze,
                    gaze / max(1e-6, now - self.since),
                    looks,
                    100 * offset_samples / max(1, samples),
                    len(assist.corrections),
                    getattr(desktop.api, "drain_eye_reasons", dict)(),
                )
            self.reset(now)


class MacOSDesktop:
    def __init__(self, window, api):
        self.window, self.api = window, api
        self.toolbar = self.ring = self.feed = None
        self.closed = False
        self.can_drag = False
        self.control_epoch = 0
        self.awaiting_cursor = False
        self.window_hidden_for_desktop = False
        self.escape_down = False
        self.recentre_key = HoldKey()
        self.profile_epoch = 0
        self.gestures = EyeGestures()
        self.wink_point = self.smile_point = None
        self.cursor_trail = deque(maxlen=60)  # (time, shown cursor) for wink rewind
        self.web_accessibility = WebAccessibility()
        self.stats = DesktopStats()
        self.magnet = RingMagnet()
        self.fixation = DesktopGazeFilter()
        self.eye_assist = None  # exists only while the eyes may move the cursor (#179)
        self.aim = PointerSmoother(fast=0.065, slow=0.16)
        self.cursor = PointerSmoother(fast=0.055, slow=0.12)

    def start(self):
        AppHelper.callAfter(self.tick)

    def native_page(self, page):
        self.api.request_native_page(page)
        self.show_app_window()

    def show_app_window(self):
        self.window.native.makeKeyAndOrderFront_(None)
        self.window_hidden_for_desktop = False
        UI.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)

    def handoff_to_desktop(self):
        self.window.native.orderOut_(None)
        self.window_hidden_for_desktop = True

    def select_control(self, menu, choice):
        try:
            calibrate = self.api.select_control(menu, choice)
        except OSError:
            self.toolbar.show_hint("Kontrol yöntemi kaydedilemedi. Önceki yöntem korunuyor.")
            return
        if calibrate:
            self.show_app_window()

    def prepare(self):
        if not AX.AXIsProcessTrusted():
            raise RuntimeError("Masaüstü kontrolü için macOS Erişilebilirlik iznini aç.")
        screens = UI.NSScreen.screens()
        self.size = tuple(screens[0].frame().size)
        if not _screen_matches(UI, self.size):
            raise RuntimeError("Masaüstü kontrolü tek ekranla çalışır.")
        native = self.window.native
        if native is None:
            raise RuntimeError("Eye Tracker penceresi hazır değil.")
        content = native.convertRectToScreen_(native.contentView().frame())
        width, height = content.size
        self.viewport = (content.origin.x, self.size[1] - UI.NSMaxY(content), width, height)
        self.desktop_rect = TargetRect(0, 0, *self.size)

        diameter = RING_RADIUS * 2
        self.ring = nonactivating_panel((diameter, diameter))
        self.ring.setHasShadow_(False)
        self.ring.setIgnoresMouseEvents_(True)
        self.ring.setAccessibilityElement_(False)
        self.ring.setAccessibilityChildren_([])
        view = UI.NSView.alloc().initWithFrame_(((0, 0), (diameter, diameter)))
        view.setWantsLayer_(True)
        self.ring_layer = view.layer()
        self.ring_layer.setCornerRadius_(RING_RADIUS)

        def theme():
            return self.api_pref("theme", "lavender")

        self.ring_palette = palette_for(theme())
        self.ring_layer.setBorderColor_(self.ring_palette.accent.CGColor())
        self.ring_layer.setBorderWidth_(2)
        self.ring.setContentView_(view)

        keyboard = FocusKeyboard(
            self.api._keyboard_suggester(),
            self.api._word_suggestions_enabled,
            self.api.desktop_keyboard_size,
            self.api.keyboard_position,
            theme=theme,
        )
        head = getattr(self.api, "supports_recentre", lambda: False)()
        epoch = self.api.profile_epoch
        self.toolbar = Toolbar(
            self.size,
            lambda: self.native_page("calibration"),
            lambda: self.native_page("settings"),
            keyboard,
            recentre=(lambda: self.api.command("recentre").get("ok", False)) if head else None,
            head_mode=self.api._model_name == "head",
            select_control=self.select_control if self.api._model_name == "head" else None,
            control_mode=self.api.control_mode,
            theme=theme,
            switch_workspace=open_mission_control,
            reduced_motion=lambda: self.api_pref("reduced_motion", False),
            mouth_scroll=lambda: self.api.wink_actions().get("mouth_open") == "scroll",
            scroll_stop_hint=lambda: SCROLL_STOP_HINTS[self.api.scroll_stop()],
            wake_web=self.wake_web,
            microphone=lambda: self.api_pref("microphone", ""),
            context=AppContext(self.context_available),
            phrases=lambda values=None: self.api._aac_phrases(epoch, values),
            app_dictating=lambda: self.api._dictation is not None and self.api._dictation.busy,
        )
        self.control_epoch = self.api.control_epoch
        self.awaiting_cursor = self.api._model_name == "head"
        if self.api.control_mode == "eye" and self.api._eye_status != "ready":
            self.toolbar.show_hint("Göz modeli hazırlanıyor…\nÇıkmak için Esc.")
        if self.profile_epoch != self.api.profile_epoch:
            self.gestures = EyeGestures()
            self.profile_epoch = self.api.profile_epoch
        self.gestures.reset()
        self.recentre_key = HoldKey()
        self.wink_point = self.smile_point = self.hold_started = None
        self.hold_release = 0
        self.cursor_trail.clear()
        self.feed = PreviewFeed(MacOSAccessibility())
        self.dock_stop = threading.Event()
        self.dock_values = []
        self.dock_thread = threading.Thread(
            target=self.poll_dock,
            args=(self.dock_stop, self.dock_values, self.desktop_rect),
            daemon=True,
        )
        self.feed.start()
        self.dock_thread.start()
        self.last_cursor = self.last_ring = None
        self.last_sample = None
        self.assisted = None
        self.next_screen_check = 0
        self.ring_locked = False

    @staticmethod
    def poll_dock(stop, values, screen):
        dock = Dock(screen)
        while not stop.is_set():
            with objc.autorelease_pool():
                try:
                    now = time.monotonic()
                    values[:] = [(now, tuple(dock.latest(now)))]
                except Exception:
                    values.clear()
            stop.wait(0.22)

    def stop(self, *, switching=False):
        if self.toolbar:
            self.toolbar.release_drag()
        self.web_accessibility.disable_all()
        if self.feed:
            self.dock_stop.set()
            if self.dock_thread.ident is not None:
                self.dock_thread.join(0.1)
            self.feed.close()
        if self.toolbar:
            self.toolbar.close()
        if self.ring:
            self.ring.close()
        self.toolbar = self.ring = self.feed = None
        self.fixation.reset()
        self.eye_assist = None
        self.aim.reset()
        self.cursor.reset()
        self.magnet.reset()
        if self.window_hidden_for_desktop and not self.closed and not switching:
            self.show_app_window()

    def display(self, now, aim, assisted, *, dragging=False):
        cursor = self.cursor.update(now, assisted)
        if cursor is not None:
            self.cursor_trail.append((now, cursor))
        if dragging:
            if cursor is not None and cursor != self.toolbar.drag_point:
                move_cursor(cursor, self.toolbar.drag_point, dragging=True)
                Quartz.CGEventSetLocation(self.toolbar.drag_up, cursor)
                self.toolbar.drag_point = cursor
            self.last_cursor = cursor
        elif cursor != self.last_cursor:
            move_cursor(cursor, self.last_cursor)
            self.last_cursor = cursor
        center = tuple(map(round, aim))
        if self.last_ring != center:
            x, y = center
            radius = RING_RADIUS
            self.ring.setFrame_display_(
                ((x - radius, self.size[1] - y - radius), (radius * 2, radius * 2)), False
            )
            self.last_ring = center
        locked = self.magnet.locked is not None
        if locked != self.ring_locked:
            self.ring_layer.setBorderWidth_(4 if locked else 2)
            self.ring_locked = locked
        if not self.ring.isVisible():
            self.ring.orderFrontRegardless()

    def wake_web(self, point):
        """Issue #176: wake the web page under a click that found no text field."""
        if point is None or not self.api_pref("browser_fields", True):
            return False
        app = UI.NSWorkspace.sharedWorkspace().frontmostApplication()
        return self.web_accessibility.wake(app, point)

    def mouse_location(self):
        position = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
        return (position.x, position.y)

    def eye_gestures(self, eye_samples):
        """Issue #160: face gestures act where the cursor was when they began."""
        drain = getattr(self.api, "drain_eye_samples", None)
        if drain is not None:
            eye_samples = drain()
        settings = getattr(self.api, "gesture_settings", None)
        if settings is not None:
            self.gestures.configure(settings())
        actions = self.api.wink_actions()
        stop = self.api.scroll_stop()
        # A gesture switched off in Settings is not detected, except the chosen stop
        # gesture while a head scroll runs, so a scroll can always be ended.
        enabled = {name for name, action in actions.items() if action != "off"}
        if self.toolbar.head_scroll is not None or self.toolbar.head_scroll_pending:
            enabled.add(stop)
        self.gestures.enabled = enabled
        events = self.gestures.feed(eye_samples)
        if self.gestures.pending and self.wink_point is None:
            self.wink_point = self.rewound_point(time.monotonic())
        # Smiles, an open mouth, a pucker or raised brows reshape the face mesh and
        # read as head tilts (up to 11 degrees for an open mouth in Fatih's
        # recordings), so the cursor is held while an enabled one is in progress.
        active = getattr(self.gestures, "active", None)
        if active is None:
            active = {"smile"} if self.gestures.smiling else set()
        raw = any(actions.get(name, "off") != "off" for name in active)
        now = time.monotonic()
        if raw:
            if getattr(self, "hold_started", None) is None:
                self.hold_started = now
        else:
            self.hold_started = None
        # Never freeze longer than a deliberate gesture needs; after that the
        # cursor follows again until the expression ends.
        capped = raw and now - self.hold_started <= MAX_HOLD_SECONDS
        # The face mesh relaxes after the score drops, so keep holding briefly.
        if capped:
            self.hold_release = now + HOLD_RELEASE_SECONDS
        expressing = capped or (not raw and now < getattr(self, "hold_release", 0.0))
        # A gesture-started head scroll always waits for the expression to end
        # before taking its neutral height (the log showed it taken 2-5 ms after
        # the mouth opened when the cursor hold was switched off).
        self.toolbar.face_holding = expressing
        holding = expressing and self.api_pref("face_hold", True)
        if holding and self.smile_point is None:
            self.smile_point = self.mouse_location()
        elif not holding and not any(e in FACE_GESTURES for e in events):
            self.smile_point = None
        for event in events:
            logger.info(
                "gesture %s scroll=%s pending=%s",
                event,
                self.toolbar.head_scroll,
                self.toolbar.head_scroll_pending,
            )
            if self.toolbar.head_scroll is not None or self.toolbar.head_scroll_pending:
                # While head scrolling only the stop gesture (or a scroll toggle) acts.
                if event == stop or actions.get(event) == "scroll":
                    self.toolbar.stop_head_scroll()
                continue
            if event == "long_blink" and getattr(self.toolbar, "drag_up", None) is not None:
                self.toolbar.release_drag()
                break
            if event == "long_blink" or self.toolbar.paused or actions.get(event, "off") == "off":
                continue
            point = self.smile_point if event in FACE_GESTURES else self.wink_point
            action = actions[event]
            self.perform(event, action, point or self.mouse_location())
            if action == "drag":
                break
        if not self.gestures.pending:
            self.wink_point = None
        if events and not holding:
            self.smile_point = None

    def rewound_point(self, now):
        """Where a wink clicks: the shown cursor ``WINK_REWIND_SECONDS`` ago.

        If the cursor moved more than ``WINK_REWIND_MAX_PX`` since then, the user
        was still moving onto a target, so the current position is used.
        """
        trail = getattr(self, "cursor_trail", ())
        current = trail[-1][1] if trail else self.mouse_location()
        before = now - WINK_REWIND_SECONDS
        point = None
        for stamp, shown in trail:
            if stamp > before:
                break
            point = shown
        moved = None if point is None else math.dist(point, current)
        self.last_rewind = moved
        if moved is None or moved > WINK_REWIND_MAX_PX:
            return current
        return point

    def api_pref(self, key, default):
        values = getattr(self.api, "_preferences", None)
        return values.get(key, default) if isinstance(values, dict) else default

    def perform(self, gesture, action, point):
        if getattr(self.toolbar, "drag_up", None) is not None:
            if action == "drag":
                self.toolbar.release_drag()
            return
        if action == "drag":
            if self.can_drag:
                self.toolbar.begin_drag(point)
            return
        label = GESTURE_LABELS[gesture]
        cursor = getattr(self, "last_cursor", None)
        rewind = getattr(self, "last_rewind", None) if gesture.startswith("wink") else None
        logger.info(
            "action %s -> %s at %s (cursor %s, rewind %s px)",
            gesture,
            action,
            None if point is None else tuple(round(v) for v in point),
            None if cursor is None else tuple(round(v) for v in cursor),
            None if rewind is None else round(rewind),
        )
        if (
            action in ("left", "right", "double")
            and self.toolbar.head_mode
            and self.toolbar.active_mode in ("left", "right", "drag")
        ):
            # A gesture click supersedes the pending dwell click.
            self.toolbar.cancel_mode()
        assist = getattr(self, "eye_assist", None)
        if assist is not None and point is not None and action in ("left", "right", "double"):
            error = assist.clicked(point)
            if error is not None:
                logger.info("gaze error at click %.0f px, corrected %.0f px", *error)
        if action in ("left", "right"):
            self.toolbar.click(action, point)
        elif action == "double":
            self.toolbar.click("left", point, count=2)
        elif action == "scroll":
            if self.toolbar.head_mode:
                self.toolbar.start_head_scroll(point)
            else:
                self.toolbar.start_mode("scroll")
        elif action == "keyboard":
            self.toolbar.toggle_keyboard()
        elif action == "menu":
            self.toolbar.command("menu")
        elif action == "recentre":
            if self.toolbar.recentre is None:
                self.toolbar.show_hint("Kafa ortalama yalnız kafa modunda.")
                return
            self.toolbar.command("recentre")
            return  # the recentre hint explains the next step
        self.toolbar.show_hint(f"{label} → {ACTION_LABELS[action]}")

    def with_eyes(self, stamp, head):
        """Issue #179: the eyes bring the cursor near, small head movements place it.

        Without the setting (or an eye calibration) this returns ``head`` untouched.
        """
        drain = getattr(self.api, "drain_eye_points", None)
        points = drain() if drain is not None else None
        if points is None:
            self.eye_assist = None
            return head
        if getattr(self, "eye_assist", None) is None:
            self.eye_assist = HeadEyePointer(self.size)
        recentres = getattr(self.api, "_recentre_count", 0)
        if recentres != getattr(self, "seen_recentres", recentres):
            self.eye_assist.reset()  # the centre the user asked for is the head point
        self.seen_recentres = recentres
        x, y, width, height = self.viewport
        toolbar = self.toolbar
        return self.eye_assist.update(
            stamp,
            head,
            [
                (seen, None if point is None else (x + point[0] * width, y + point[1] * height))
                for seen, point in points
            ],
            held=bool(self.gestures.pending or toolbar.face_holding),
            head_only=toolbar.head_scroll is not None or toolbar.head_scroll_pending,
        )

    def context_available(self):
        reading = self.api.desktop_sample()
        if (
            self.closed
            or not reading
            or not reading[0]
            or self.control_epoch != self.api.control_epoch
        ):
            return False
        stamp, point, closed, *_ = reading[1]
        return (
            self.api._tracking
            and not self.api._calibration_kind
            and closed is False
            and 0 <= time.monotonic() - stamp <= 0.3
            and desktop_point(point, self.viewport, self.size) is not None
            and not any(Quartz.CGEventSourceButtonState(HID, button) for button in (0, 1, 2))
        )

    def update_voice(self, now, stamp, normalized, raw):
        bar = self.toolbar
        self.api.drain_eye_samples()
        self.gestures.reset()
        self.wink_point = self.smile_point = None
        bar.face_holding = False
        self.magnet.reset()
        self.last_sample = self.assisted = None
        if (
            not 0 <= now - stamp <= 0.3
            or desktop_point(normalized, self.viewport, self.size) is None
        ):
            bar.cancel_voice("Yüz takibi kesildi. Komut iptal edildi.")
            return
        if any(Quartz.CGEventSourceButtonState(HID, button) for button in (0, 1, 2)):
            bar.cancel_voice()
            return
        if raw is None:
            bar.voice.anchor = None
            if now >= bar.voice.deadline:
                bar.cancel_voice()
            return
        point = self.fixation.update(stamp, raw)
        aim = self.aim.update(now, point) if point is not None else None
        if aim is not None and not bar.paused:
            self.display(now, aim, aim)
        # Serialize the final profile/desktop check and dispatch with profile changes.
        with self.api._lock:
            if (
                self.control_epoch != self.api.control_epoch
                or self.closed
                or not self.api.desktop_running()
                or self.api._closed
            ):
                bar.cancel_voice()
                return
            bar.poll_voice(now, stamp, self.last_cursor if aim is not None else None)

    def update(self, now, frame):
        stamp, normalized, closed, blink_samples, *rest = frame
        valid = 0 <= now - stamp <= 0.3 and closed is not None
        tracked = desktop_point(normalized, self.viewport, self.size) if valid else None
        raw = None if closed else tracked
        self.last_stamp, self.last_valid = stamp, valid
        if self.awaiting_cursor:
            # Consume expressions held across the switch without dispatching them.
            self.gestures.feed(self.api.drain_eye_samples())
            if raw is None or self.gestures.pending or self.gestures.active:
                return
            self.gestures.reset()
            # Glide from the physical cursor, even after a long model startup.
            self.last_cursor = self.mouse_location()
            self.cursor.update(now, self.last_cursor)
            self.awaiting_cursor = False
            self.toolbar.show_hint(f"{MODE_LABELS[self.api.control_mode]} kontrolü")
            return
        if getattr(self.toolbar, "voice", None):
            self.update_voice(now, stamp, normalized, raw)
            return
        self.can_drag = raw is not None and not self.toolbar.paused
        was_dragging = self.toolbar.drag_up is not None
        if self.toolbar.control_mode == "eye" and tracked is None:
            self.api.drain_eye_samples()
            self.gestures.reset()
            self.smile_point = self.wink_point = None
            self.toolbar.release_drag()
            self.toolbar.tick(stamp, now, None, False, self.last_cursor)
            if not getattr(self.toolbar, "aac", None):
                self.toolbar.desktop_gaze(stamp, None, False, False, None)
            return
        if getattr(self.toolbar, "aac", None) or getattr(self.toolbar, "context_open", False):
            self.api.drain_eye_samples()
            self.gestures.reset()
            self.smile_point = self.wink_point = self.hold_started = None
            self.toolbar.face_holding = False
        else:
            self.eye_gestures(rest[0] if rest else None)
        if was_dragging and self.toolbar.drag_up is None:
            return
        if self.toolbar.drag_up is not None:
            if tracked is None or self.toolbar.paused:
                self.toolbar.release_drag()
                return
            if closed:
                if self.toolbar.drag_closed_at is None:
                    self.toolbar.drag_closed_at = stamp
                elif stamp - self.toolbar.drag_closed_at >= 1.0:
                    self.toolbar.release_drag()
                return
            self.toolbar.drag_closed_at = None
        raw = self.with_eyes(stamp, raw)
        point = self.fixation.update(stamp, raw)
        aim = self.aim.update(now, point) if point is not None else None
        if self.toolbar.drag_up is not None:
            # Combined session button state includes our own left down. Keep
            # other physical buttons authoritative and bypass dwell and snapping.
            self.magnet.reset()
            self.last_sample = self.assisted = None
            if any(Quartz.CGEventSourceButtonState(HID, button) for button in (1, 2)):
                self.toolbar.release_drag()
            elif aim is not None and self.smile_point is None and not self.gestures.pending:
                self.display(now, aim, aim, dragging=True)
            return
        owned = self.toolbar.tick(stamp, now, point, closed is True, self.last_cursor)
        if self.control_epoch != self.api.control_epoch:
            return
        if self.ring_palette is not self.toolbar.palette:
            self.ring_palette = self.toolbar.palette
            self.ring_layer.setBorderColor_(self.ring_palette.accent.CGColor())
        pressed = any(Quartz.CGEventSourceButtonState(HID, button) for button in (0, 1, 2))
        if not owned and not pressed:
            owned = self.toolbar.desktop_gaze(
                stamp,
                point,
                closed,
                valid,
                self.last_cursor,
                blink_samples=blink_samples,
                keyboard_point=aim,
            )
        if owned and not pressed and self.toolbar.pointer_free:
            # Issue #160: over the keyboard and our panels the cursor keeps gliding
            # (no magnet) instead of vanishing and jumping back afterwards.
            self.magnet.reset()
            self.assisted = None
            self.last_sample = None
            if aim is not None and self.smile_point is None:
                self.display(now, aim, aim)
        elif owned or pressed:
            self.cursor.reset()
            self.magnet.reset()
            self.last_sample = None
            self.last_cursor = None
            if self.ring.isVisible():
                self.ring.orderOut_(None)
        elif point is not None:
            strength = self.api_pref("magnet_strength", "medium")
            if strength == "off":
                self.magnet.reset()
                self.assisted = aim
            elif stamp != self.last_sample or self.assisted is None:
                self.magnet.configure(strength)
                targets = window_targets(self.feed, self.desktop_rect, now)
                dock = self.dock_values[:]
                if dock and now - dock[0][0] <= 0.38:
                    targets.extend(dock[0][1])
                self.assisted = self.magnet.update(stamp, point, targets)
                self.last_sample = stamp
            if self.smile_point is None:
                self.display(now, aim, self.assisted if self.magnet.locked else aim)
        elif not valid:
            self.magnet.reset()
            self.last_sample = None
            if self.ring_locked:
                self.ring_layer.setBorderWidth_(2)
                self.ring_locked = False

    def tick(self):
        if self.closed:
            self.stop()
            return
        started_tick = time.monotonic()
        last = getattr(self, "last_tick", None)
        if self.toolbar is not None and last is not None:
            gap = started_tick - last
            if gap >= TICK_GAP_SECONDS:
                logger.info("main loop gap %.1f s (another window or a slow call)", gap)
        self.last_tick = started_tick
        try:
            if (
                not getattr(self.toolbar, "voice", None)
                and getattr(self.api, "supports_recentre", lambda: False)()
            ):
                held = bool(Quartz.CGEventSourceKeyState(HID, R_KEY_CODE))
                if self.recentre_key.update(time.monotonic(), held):
                    result = self.api.command("recentre")
                    if not result.get("ok"):
                        logger.info("Recentre ignored: %s", result.get("message"))
            reading = self.api.desktop_sample()
            if (
                reading is None
                and self.toolbar
                and getattr(self.toolbar, "voice", None)
                and started_tick - self.last_stamp > 0.3
            ):
                self.toolbar.cancel_voice("Takip kesildi. Komut iptal edildi.")
            if reading is None and self.toolbar is not None and self.toolbar.drag_up is not None:
                if started_tick - self.last_stamp > 0.3:
                    self.toolbar.release_drag()
            if reading is not None:
                active, frame, _ = reading
                if active:
                    escape = Quartz.CGEventSourceKeyState(HID, 53)
                    if escape and not self.escape_down:
                        self.api.command("desktop_stop")
                        self.stop()
                    else:
                        if self.toolbar and self.control_epoch != self.api.control_epoch:
                            self.stop(switching=True)
                        if self.toolbar is None:
                            self.prepare()
                        if self.api.take_desktop_handoff():
                            self.handoff_to_desktop()
                        now = time.monotonic()
                        if now >= self.next_screen_check:
                            self.next_screen_check = now + 0.4
                            if self.api_pref("browser_fields", True):
                                self.web_accessibility.update(
                                    UI.NSWorkspace.sharedWorkspace().frontmostApplication()
                                )
                            else:
                                self.web_accessibility.disable_all()
                            if not _screen_matches(UI, self.size):
                                raise RuntimeError("Ekran değişti. Kalibrasyonu yenile.")
                        started = time.perf_counter()
                        self.update(now, frame)
                        self.stats.tick(now, (time.perf_counter() - started) * 1000, self)
                    self.escape_down = escape
                elif self.toolbar is not None:
                    self.stop()
        except Exception as error:
            logger.exception("Desktop controls stopped")
            if self.toolbar:
                self.toolbar.release_drag()
            self.api.desktop_failed(str(error))
            self.stop()
        call_later(1 / 60 if self.toolbar else 0.1, self.tick)

    def close(self, *args):
        self.closed = True
        AppHelper.callAfter(self.stop)
