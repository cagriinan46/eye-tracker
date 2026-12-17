"""Click keyboard for the focused macOS accessibility text control."""

import logging
import math
import os
import time
from pathlib import Path

import AppKit as UI
import ApplicationServices as AX
import Quartz

from .keyboard import LETTER_ROWS, SUGGESTION_SLOTS, SYMBOL_ROWS, is_word_character, turkish_upper
from .macos_theme import palette_for

logger = logging.getLogger(__name__)


def attribute(element, name):
    error, value = AX.AXUIElementCopyAttributeValue(element, name, None)
    return value if error == 0 else None


def ax_geometry(value, kind):
    if value is not None and AX.AXValueGetType(value) == kind:
        ok, geometry = AX.AXValueGetValue(value, kind, None)
        if ok:
            return geometry
    return None


def panel_rect(element, fallback, size="small", placement="auto"):
    # AX uses a top-left origin on the primary display; Cocoa uses bottom-left.
    screens = UI.NSScreen.screens()
    top = UI.NSMaxY(screens[0].frame())
    # A free keyboard (Issue #176) has no field and opens at the pointer.
    read = (lambda name: attribute(element, name)) if element is not None else (lambda name: None)
    position = ax_geometry(read("AXPosition"), AX.kAXValueCGPointType)
    field_size = ax_geometry(read("AXSize"), AX.kAXValueCGSizeType)
    field = caret = None
    if position is not None and field_size is not None:
        field = UI.NSMakeRect(
            position.x, top - position.y - field_size.height, field_size.width, field_size.height
        )
    selected = read("AXSelectedTextRange")
    if selected is not None:
        err, value = AX.AXUIElementCopyParameterizedAttributeValue(
            element, "AXBoundsForRange", selected, None
        )
        bounds = ax_geometry(value, AX.kAXValueCGRectType) if not err else None
        if bounds and bounds.size.height > 0:
            caret = UI.NSMakeRect(
                bounds.origin.x,
                top - bounds.origin.y - bounds.size.height,
                max(1, bounds.size.width),
                bounds.size.height,
            )
    anchor = caret or field
    screen_point = anchor or UI.NSMakeRect(fallback.x, fallback.y, 1, 1)

    def area(a, b):
        overlap = UI.NSIntersectionRect(a, b)
        return overlap.size.width * overlap.size.height

    screen = max(screens, key=lambda screen: area(screen.frame(), screen_point))
    return placement_rect(screen.visibleFrame(), anchor, size, placement)


def placement_rect(visible, anchor, size, placement):
    width_scale, height_scale = {
        "small": (0.82, 0.34),
        "medium": (0.94, 0.45),
        "large": (1.0, 0.48),
    }[size]
    # Leave space for the expanded right rail and keep the keyboard centered.
    width_budget = max(visible.size.width * 0.6, visible.size.width - 446)
    width = width_budget * width_scale
    height = visible.size.height * height_scale
    above = placement == "top" or (
        placement == "auto" and anchor is not None and UI.NSMidY(anchor) < UI.NSMidY(visible)
    )
    x = UI.NSMidX(visible) - width / 2
    y = UI.NSMaxY(visible) - height - 8 if above else UI.NSMinY(visible) + 8
    return UI.NSMakeRect(x, y, width, height)


KEY_CODES = {"backspace": 51, "delete_word": 51, "enter": 36}
MAX_WORD_LENGTH = 64
# Chromium browsers expose web-page elements (e.g. the YouTube search box) to
# Accessibility only after an assistive tool sets AXEnhancedUserInterface, as
# VoiceOver does. Verified on Brave 2026-11-28: before, only the address bar was
# visible; after, the search box appeared as a settable AXComboBox (Issue #160).
CHROMIUM_BROWSERS = frozenset(
    {
        "com.brave.Browser",
        "com.google.Chrome",
        "com.microsoft.edgemac",
        "com.vivaldi.Vivaldi",
        "com.operasoftware.Opera",
        "org.chromium.Chromium",
        "company.thebrowser.Browser",
    }
)


# Chromium browsers, Electron apps (VS Code, Claude) and CEF apps (Spotify) all
# ship a renderer helper; Safari and native apps do not (Issue #176).
RENDERER_HELPERS = (
    "* Helper (Renderer).app",
    "*.framework/Versions/*/Helpers/* Helper (Renderer).app",
)
WEB_ACCESSIBILITY_ATTRIBUTES = ("AXManualAccessibility", "AXEnhancedUserInterface")
WAKE_CHILDREN = 8
_chromium_bundles = {}


def needs_web_accessibility(bundle_id):
    return str(bundle_id) in CHROMIUM_BROWSERS


def chromium_based(app):
    """Whether an app draws its interface with Chromium, found from its bundle."""
    if needs_web_accessibility(app.bundleIdentifier()):
        return True
    url = app.bundleURL()
    path = str(url.path()) if url is not None else ""
    if not path:
        return False
    if path not in _chromium_bundles:
        frameworks = Path(path) / "Contents" / "Frameworks"
        _chromium_bundles[path] = any(
            next(frameworks.glob(pattern), None) is not None for pattern in RENDERER_HELPERS
        )
    return _chromium_bundles[path]


class WebAccessibility:
    """Keep the frontmost Chromium-based app exposing its web content.

    Issue #176: after the cursor began posting mouse-moved events, YouTube's
    search box in Brave and Chrome read as no focus, while Spotify (CEF) and a
    Brave started with ``--force-renderer-accessibility`` worked.

    Chrome (``chrome_browser_application_mac.mm``) acts on
    ``AXEnhancedUserInterface`` only after two seconds without another request;
    each request restarts that wait. So it is asked once per process, never
    repeatedly. Reading the app's ``AXRole`` also turns on basic web
    accessibility in Chromium; that read is repeated about every second, and
    ``wake`` also asks the page what lies under a click point.
    """

    def __init__(self, period=1.0, clock=time.monotonic):
        self.period, self.clock = period, clock
        self.enabled = set()
        self.last = {}

    def update(self, app, point=None, force=False):
        if app is None or not chromium_based(app):
            return False
        pid = app.processIdentifier()
        now = self.clock()
        if not force and now - self.last.get(pid, -math.inf) < self.period:
            return False
        self.last[pid] = now
        element = AX.AXUIElementCreateApplication(pid)
        AX.AXUIElementSetMessagingTimeout(element, 0.1)
        if pid not in self.enabled:
            self.enabled.add(pid)
            # Once only: a repeated request restarts Chrome's two-second wait.
            # Chromium applies the settings even though the calls report -25208.
            for name in WEB_ACCESSIBILITY_ATTRIBUTES:
                AX.AXUIElementSetAttributeValue(element, name, True)
            logger.info("web accessibility requested for pid %s", pid)
        attribute(element, "AXRole")
        attribute(element, "AXFocusedUIElement")
        if point is not None:
            error, hit = AX.AXUIElementCopyElementAtPosition(
                element, float(point[0]), float(point[1]), None
            )
            role = children = None
            if error == 0 and hit is not None:
                role = attribute(hit, "AXRole")
                # Chrome answered with the page's outer scroll area; reading one
                # level further touches the page root itself (Issue #176).
                children = [
                    attribute(child, "AXRole")
                    for child in list(attribute(hit, "AXChildren") or ())[:WAKE_CHILDREN]
                ]
            logger.info(
                "web accessibility wake: hit %s children %s (error %s)", role, children, error
            )
        return True

    def wake(self, app, point):
        """Query the page under a click point now (no field was seen there)."""
        return self.update(app, point, force=True)

    def disable_all(self):
        """Hand web accessibility back (Settings switch off, or desktop control ends)."""
        for pid in self.enabled:
            element = AX.AXUIElementCreateApplication(pid)
            AX.AXUIElementSetMessagingTimeout(element, 0.1)
            for name in WEB_ACCESSIBILITY_ATTRIBUTES:
                AX.AXUIElementSetAttributeValue(element, name, False)
        self.enabled.clear()
        self.last.clear()


class KeyboardPanel(UI.NSPanel):
    def canBecomeKeyWindow(self):
        return False

    def canBecomeMainWindow(self):
        return False

    def keyClicked_(self, sender):
        self.controller.press(sender.identifier())


class DwellLine(UI.NSView):
    def hitTest_(self, point):
        # Mouse clicks on the line belong to the key below it.
        return None


class FocusKeyboard:
    # Issue #176: opened from the rail without a readable text field, the keyboard
    # types into the frontmost app ("free"); it then has no field to read.
    free = False
    dwell_line = None

    def __init__(
        self,
        suggester,
        suggestions_enabled,
        size=lambda: "small",
        position=lambda: "auto",
        theme=lambda: "lavender",
    ):
        self.suggester = suggester
        self.suggestions_enabled = suggestions_enabled
        self.size = size
        self.position = position
        self.theme = theme
        self.dictate = None
        self.prefix = ""
        self.current_word = ""
        self.options = []
        self.system = AX.AXUIElementCreateSystemWide()
        AX.AXUIElementSetMessagingTimeout(self.system, 0.1)
        self.panel = self.target = None
        self.stopped = self.shift = self.symbols = False

    def focused(self):
        """``(pid, element)`` of a writable focused text field; ``self.reason`` says why not."""
        self.reason = "untrusted"
        if not AX.AXIsProcessTrusted():
            return None
        element = attribute(self.system, "AXFocusedUIElement")
        if element is None:
            # The frontmost app may answer directly when the system-wide query does not.
            pid = self.frontmost_pid()
            if pid is not None:
                app = AX.AXUIElementCreateApplication(pid)
                AX.AXUIElementSetMessagingTimeout(app, 0.1)
                element = attribute(app, "AXFocusedUIElement")
        self.reason = "no_focus"
        if element is None:
            return None
        role = attribute(element, "AXRole")
        self.reason = f"role={role}"
        if role not in ("AXTextField", "AXTextArea", "AXComboBox"):
            return None
        self.reason = "secure"
        if attribute(element, "AXSubrole") == "AXSecureTextField":
            return None
        error, pid = AX.AXUIElementGetPid(element, None)
        writable = any(
            AX.AXUIElementIsAttributeSettable(element, name, None) == (0, True)
            for name in ("AXSelectedText", "AXValue")
        )
        self.reason = "own_app" if not error and pid == os.getpid() else "not_writable"
        if error or pid == os.getpid() or not writable:
            return None
        self.reason = f"ok {role}"
        return pid, element

    @staticmethod
    def frontmost_pid():
        app = UI.NSWorkspace.sharedWorkspace().frontmostApplication()
        if app is None or app.processIdentifier() == os.getpid():
            return None
        return app.processIdentifier()

    def sync(self, clicked_at=None):
        """Follow the focus; return False once the keyboard has been put away.

        Another text field takes over the keyboard. A password field closes it.
        A free keyboard follows the frontmost app. Otherwise, while the same app
        stays in front, only a click outside the keyboard (``clicked_at``) closes
        it: passing over a web page's suggestion list may move the reported focus
        (Issue #176, YouTube search). A click that reads no focus closes it unless
        it landed on the field itself: Chrome's pages may read as no focus at all.
        """
        current = self.focused()
        if current is not None:
            if current != self.target:
                self.target, self.free, self.prefix = current, False, ""
            return True
        if self.reason == "secure":
            return self.close("secure")
        front = self.frontmost_pid()
        if self.free:
            if front is not None and front != self.target[0]:
                self.target, self.prefix = (front, None), ""
            return True
        if front != self.target[0]:
            return self.close("another app in front")
        if clicked_at is not None and (self.reason != "no_focus" or not self.on_field(clicked_at)):
            return self.close(f"click outside ({self.reason})")
        return True

    def on_field(self, point):
        """Whether a screen point (top-left origin, as AX uses) is on the target field."""
        element = self.target[1] if self.target else None
        if element is None:
            return False
        position = ax_geometry(attribute(element, "AXPosition"), AX.kAXValueCGPointType)
        size = ax_geometry(attribute(element, "AXSize"), AX.kAXValueCGSizeType)
        if position is None or size is None:
            return False
        x, y = point
        return (
            position.x <= x < position.x + size.width and position.y <= y < position.y + size.height
        )

    def close(self, why):
        logger.info("keyboard closed: %s", why)
        self.stow()
        return False

    def covers(self, x, y, height):
        """Whether a screen point (top-left origin) is on the open keyboard."""
        if self.target is None or not self.panel or not self.panel.isVisible():
            return False
        frame = self.panel.frame()
        y = height - y
        return frame.origin.x <= x < UI.NSMaxX(frame) and frame.origin.y <= y < UI.NSMaxY(frame)

    def prefix_valid(self):
        return self.free or self.prefix_at_caret()

    def prefix_at_caret(self):
        """Check only the panel's typed prefix and the character before it."""
        if len(self.prefix) > MAX_WORD_LENGTH:
            return False
        selected = attribute(self.target[1], "AXSelectedTextRange")
        caret = ax_geometry(selected, AX.kAXValueCFRangeType)
        if caret is None:
            return False
        location, length = caret
        if length or location < len(self.prefix):
            return False
        start = max(0, location - len(self.prefix) - 1)
        if location == 0:
            return not self.prefix
        span = AX.AXValueCreate(AX.kAXValueCFRangeType, (start, location - start))
        error, value = AX.AXUIElementCopyParameterizedAttributeValue(
            self.target[1], "AXStringForRange", span, None
        )
        if error or value is None or not value.endswith(self.prefix):
            return False
        return len(value) == len(self.prefix) or not is_word_character(value[0])

    def caret_word(self):
        """Read a bounded word fragment and tell whether a completion can append to it."""
        element = self.target[1]
        selected = attribute(element, "AXSelectedTextRange")
        caret = ax_geometry(selected, AX.kAXValueCFRangeType)
        if caret is None:
            return None
        location, length = caret
        if length or location < 0:
            return "", False
        word = ""
        if location:
            size = min(location, MAX_WORD_LENGTH + 1)
            span = AX.AXValueCreate(AX.kAXValueCFRangeType, (location - size, size))
            error, value = AX.AXUIElementCopyParameterizedAttributeValue(
                element, "AXStringForRange", span, None
            )
            if error or not isinstance(value, str):
                return None
            start = len(value)
            while start and is_word_character(value[start - 1]):
                start -= 1
            word = value[start:]
            if len(word) > MAX_WORD_LENGTH or (not start and location > size):
                return "", False
        next_span = AX.AXValueCreate(AX.kAXValueCFRangeType, (location, 1))
        error, next_character = AX.AXUIElementCopyParameterizedAttributeValue(
            element, "AXStringForRange", next_span, None
        )
        at_end = error or not isinstance(next_character, str) or not next_character
        return word, bool(at_end or not is_word_character(next_character[0]))

    def suggestion_content(self):
        if not self.suggestions_enabled():
            return "", []
        context = (self.prefix, True) if self.free else self.caret_word()
        if context is None:
            if not self.prefix_at_caret():
                return "", []
            context = self.prefix, True
        word, at_end = context
        if not at_end:
            return word, []
        options = self.suggester.suggest(word, limit=SUGGESTION_SLOTS - 1)
        if word[:1].isupper() or (not word and self.shift):
            options = [turkish_upper(word[0]) + word[1:] for word in options]
        return word, options

    def reveal(self, any_app=False):
        """Open for the focused text field; ``any_app`` also opens without one."""
        target, free = self.focused(), False
        if target is None:
            if not any_app or self.reason in ("secure", "untrusted"):
                return False
            pid = self.frontmost_pid()
            if pid is None:
                return False
            target, free = (pid, None), True
        self.target, self.free = target, free
        self.prefix = ""
        self.shift = self.symbols = False
        self.fallback = UI.NSEvent.mouseLocation()
        self.build(reposition=True)
        return True

    def stow(self):
        self.target = None
        self.free = False
        self.prefix = ""
        self.show_dwell(None)
        if self.panel is not None:
            self.panel.orderOut_(None)

    def refresh(self):
        if not self.target:
            return
        if not self.sync():
            return
        reposition = self.size() != self.panel_size or self.position() != self.panel_position
        if not self.suggestions_enabled():
            self.prefix = ""
        current_word, options = self.suggestion_content()
        if (
            reposition
            or self.suggestions_enabled() != self.show_suggestions
            or self.options != options
            or self.current_word != current_word
        ):
            self.build(suggestion_content=(current_word, options), reposition=reposition)
        else:
            self.apply_theme()

    def key_at(self, x, y, height):
        if self.target is None or not self.panel or not self.panel.isVisible():
            return None
        frame = self.panel.frame()
        x -= frame.origin.x
        y = height - y - frame.origin.y
        for button in self.keys.values():
            r = button.frame()
            if (
                button.isEnabled()
                and r.origin.x <= x < UI.NSMaxX(r)
                and r.origin.y <= y < UI.NSMaxY(r)
            ):
                return str(button.identifier())
        return None

    def show_dwell(self, key, progress=0.0):
        """Draw the caller's dwell progress under ``key``; no key or progress hides it."""
        if self.dwell_line is None:
            return
        button = self.keys.get(key)
        if button is None or progress <= 0:
            self.dwell_line.setHidden_(True)
            return
        # The enter key is filled with the accent color itself.
        ink = self.palette.accent_ink if key == "enter" else self.palette.accent
        (x, y), (width, _) = button.frame()
        self.dwell_line.layer().setBackgroundColor_(ink.CGColor())
        self.dwell_line.setFrame_(((x + 9, y + 4), ((width - 18) * min(1.0, progress), 3)))
        self.dwell_line.setHidden_(False)

    dictation_key = ("dictation", "Dikte", 1.3)
    enter_key = ("enter", "↵ Enter", 1.6)

    def build(self, suggestion_content=None, *, reposition=False):
        self.panel_size = self.size()
        self.panel_position = self.position()
        self.show_suggestions = self.suggestions_enabled()
        if reposition or self.panel is None:
            rect = panel_rect(self.target[1], self.fallback, self.panel_size, self.panel_position)
        else:
            rect = self.panel.frame()
        width, height = rect.size
        if self.panel is None:
            self.panel = KeyboardPanel.alloc().initWithContentRect_styleMask_backing_defer_(
                rect,
                UI.NSWindowStyleMaskBorderless | UI.NSWindowStyleMaskNonactivatingPanel,
                UI.NSBackingStoreBuffered,
                False,
            )
            self.panel.controller = self
            self.panel.setTitle_("Türkçe klavye")
            self.panel.setOpaque_(False)
            self.panel.setBackgroundColor_(UI.NSColor.clearColor())
            self.panel.setReleasedWhenClosed_(False)
            self.panel.setAppearance_(UI.NSAppearance.appearanceNamed_(UI.NSAppearanceNameDarkAqua))
            self.panel.setFloatingPanel_(True)
            self.panel.setLevel_(UI.NSFloatingWindowLevel)
            self.panel.setHidesOnDeactivate_(False)
            self.panel.setCollectionBehavior_(
                UI.NSWindowCollectionBehaviorCanJoinAllSpaces
                | UI.NSWindowCollectionBehaviorFullScreenAuxiliary
            )
        self.panel.setFrame_display_(rect, True)
        view = UI.NSView.alloc().initWithFrame_(UI.NSMakeRect(0, 0, width, height))
        view.setWantsLayer_(True)
        view.layer().setCornerRadius_(16)
        view.layer().setBorderWidth_(1)
        self.panel.setContentView_(view)
        rows = SYMBOL_ROWS if self.symbols else LETTER_ROWS
        lines = [[(c, turkish_upper(c) if self.shift else c, 1) for c in row] for row in rows]
        # Same control set as the in-app keyboard (Issue #160), plus Kapat.
        lines[-1].append(("backspace", "⌫", 1.6))
        lines.append(
            [
                ("page", "ABC" if self.symbols else "123", 1.3),
                ("shift", "⇧", 1),
                self.dictation_key,
                ("space", "Boşluk", 3.2),
                ("period", ".", 0.8),
                ("delete_word", "Kelime sil", 1.6),
                self.enter_key,
                ("hide", "Kapat", 1.2),
            ]
        )
        self.current_word, self.options = (
            self.suggestion_content() if suggestion_content is None else suggestion_content
        )
        if self.show_suggestions:
            padded = self.options + [""] * (SUGGESTION_SLOTS - 1 - len(self.options))
            lines.insert(
                0,
                [("current-word", self.current_word, 1)]
                + [(f"sug{i}", word, 1) for i, word in enumerate(padded)],
            )
        self.keys = {}
        self.word_label = self.word_background = None
        step = (height - 12) / len(lines)
        for index, row in enumerate(lines):
            if not row:
                continue
            unit = (width - 16) / sum(weight for _, _, weight in row)
            x = 8
            for key, label, weight in row:
                rect = UI.NSMakeRect(
                    x + 2, height - 6 - (index + 1) * step, unit * weight - 4, step - 4
                )
                x += unit * weight
                if key == "current-word":
                    self.word_background = UI.NSView.alloc().initWithFrame_(rect)
                    self.word_background.setWantsLayer_(True)
                    self.word_background.layer().setCornerRadius_(8)
                    self.word_background.layer().setBorderWidth_(1)
                    self.word_label = UI.NSTextField.labelWithString_(label or "…")
                    self.word_label.setFont_(
                        UI.NSFont.systemFontOfSize_weight_(14, UI.NSFontWeightSemibold)
                    )
                    self.word_label.setAlignment_(UI.NSTextAlignmentCenter)
                    self.word_label.cell().setLineBreakMode_(UI.NSLineBreakByTruncatingTail)
                    self.word_label.setAccessibilityLabel_(
                        f"Yazılan kelime: {label}" if label else "Yazılan kelime"
                    )
                    self.word_label.setFrame_(
                        ((5, (rect.size.height - 18) / 2), (rect.size.width - 10, 18))
                    )
                    self.word_background.addSubview_(self.word_label)
                    view.addSubview_(self.word_background)
                    continue
                button = UI.NSButton.buttonWithTitle_target_action_(
                    label, self.panel, "keyClicked:"
                )
                button.setIdentifier_(key)
                button.setEnabled_(bool(label))
                button.setBordered_(False)
                button.setWantsLayer_(True)
                button.layer().setCornerRadius_(8)
                font_size = 14 if key.startswith("sug") or len(label) > 2 else 22
                button.setFont_(
                    UI.NSFont.systemFontOfSize_weight_(font_size, UI.NSFontWeightSemibold)
                )
                button.cell().setLineBreakMode_(UI.NSLineBreakByTruncatingTail)
                button.setFrame_(rect)
                self.keys[key] = button
                view.addSubview_(button)
        # Kept across rebuilds, so refreshed suggestions do not blank a running dwell.
        if self.dwell_line is None:
            self.dwell_line = DwellLine.alloc().initWithFrame_(((0, 0), (0, 3)))
            self.dwell_line.setWantsLayer_(True)
            self.dwell_line.layer().setCornerRadius_(1.5)
            self.dwell_line.setHidden_(True)
        view.addSubview_(self.dwell_line)
        self.palette = None
        self.apply_theme()
        self.panel.orderFrontRegardless()

    def apply_theme(self):
        if not self.target or self.panel is None:
            return
        palette = palette_for(self.theme())
        if self.palette is palette:
            return
        self.palette = palette
        layer = self.panel.contentView().layer()
        layer.setBackgroundColor_(palette.background.CGColor())
        layer.setBorderColor_(palette.line.CGColor())
        if self.word_background is not None:
            self.word_background.layer().setBackgroundColor_(palette.background.CGColor())
            self.word_background.layer().setBorderColor_(palette.line.CGColor())
            self.word_label.setTextColor_(palette.muted)
        for key, button in self.keys.items():
            fill, ink = palette.surface, palette.text
            if key == "enter":
                fill, ink = palette.accent, palette.accent_ink
            elif (
                (key == "shift" and self.shift)
                or (key == "page" and self.symbols)
                or key.startswith("sug")
            ):
                fill, ink = palette.selected, palette.accent
            button.layer().setBackgroundColor_(fill.CGColor())
            button.setAttributedTitle_(
                UI.NSAttributedString.alloc().initWithString_attributes_(
                    button.title(),
                    {UI.NSForegroundColorAttributeName: ink, UI.NSFontAttributeName: button.font()},
                )
            )

    def press(self, key):
        if key == "current-word" or self.stopped or not self.target or not self.sync():
            return
        if key == "hide":
            self.stow()
            return
        if key == "dictation":
            if self.dictate:
                self.dictate()
            return
        if key in ("shift", "page"):
            if key == "shift":
                self.shift = not self.shift
            else:
                self.symbols = not self.symbols
            self.build()
            return
        # Send a normal editing event to the still-focused application. Its editor
        # owns caret position, selection replacement, undo, and deletion.
        if key.startswith("sug"):
            slot = int(key[3:])
            if (self.current_word, self.options) != self.suggestion_content() or slot >= len(
                self.options
            ):
                self.build()
                return
            word = self.options[slot]
            char = word[len(self.current_word) :] + " "
            # A free keyboard cannot see password fields, so it learns no words.
            if self.current_word == self.prefix and not self.free:
                self.suggester.remember(word)
            self.prefix = ""
        elif key in ("backspace", "delete_word"):
            char = ""
            if key == "delete_word" or not self.suggestions_enabled() or not self.prefix_valid():
                self.prefix = ""
            else:
                self.prefix = self.prefix[:-1]
        elif key == "enter":
            char = "\r"
            self.prefix = ""
        else:
            char = {"space": " ", "period": "."}.get(key, key)
            char = turkish_upper(char) if self.shift else char
            if not self.suggestions_enabled() or not self.prefix_valid():
                self.prefix = ""
            elif is_word_character(char):
                self.prefix += char
            else:
                if not self.free:
                    self.suggester.remember(self.prefix)
                self.prefix = ""
        pid, _ = self.target
        # Backspace 51, Return 36; Option+Backspace deletes the previous word on macOS.
        code = KEY_CODES.get(key, 0)
        for down in (True, False):
            event = Quartz.CGEventCreateKeyboardEvent(None, code, down)
            Quartz.CGEventSetFlags(
                event, Quartz.kCGEventFlagMaskAlternate if key == "delete_word" else 0
            )
            if key not in KEY_CODES:
                Quartz.CGEventKeyboardSetUnicodeString(event, len(char), char)
            Quartz.CGEventPostToPid(pid, event)
        if self.shift:
            self.shift = False
            self.build()

    def dispose(self):
        self.stopped = True
        self.stow()
        if self.panel:
            self.panel.close()
            self.panel = None
