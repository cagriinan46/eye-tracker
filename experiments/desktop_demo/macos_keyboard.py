"""Click keyboard for the focused macOS accessibility text control."""

import os

import AppKit as UI
import ApplicationServices as AX
import Quartz

from .keyboard import LETTER_ROWS, SUGGESTION_SLOTS, SYMBOL_ROWS, is_word_character, turkish_upper
from .macos_theme import palette_for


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
    position = ax_geometry(attribute(element, "AXPosition"), AX.kAXValueCGPointType)
    field_size = ax_geometry(attribute(element, "AXSize"), AX.kAXValueCGSizeType)
    field = caret = None
    if position is not None and field_size is not None:
        field = UI.NSMakeRect(
            position.x, top - position.y - field_size.height, field_size.width, field_size.height
        )
    selected = attribute(element, "AXSelectedTextRange")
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


def needs_web_accessibility(bundle_id):
    return str(bundle_id) in CHROMIUM_BROWSERS


class WebAccessibility:
    """Ask each frontmost Chromium browser process once to expose its web content."""

    def __init__(self):
        self.enabled = set()

    def update(self, app):
        if app is None or not needs_web_accessibility(app.bundleIdentifier()):
            return False
        pid = app.processIdentifier()
        if pid in self.enabled:
            return False
        self.enabled.add(pid)
        # Chromium applies the setting even though the call reports -25208.
        AX.AXUIElementSetAttributeValue(
            AX.AXUIElementCreateApplication(pid), "AXEnhancedUserInterface", True
        )
        return True

    def disable_all(self):
        """Hand web accessibility back (Settings switch off, or desktop control ends)."""
        for pid in self.enabled:
            AX.AXUIElementSetAttributeValue(
                AX.AXUIElementCreateApplication(pid), "AXEnhancedUserInterface", False
            )
        self.enabled.clear()


class KeyboardPanel(UI.NSPanel):
    def canBecomeKeyWindow(self):
        return False

    def canBecomeMainWindow(self):
        return False

    def keyClicked_(self, sender):
        self.controller.press(sender.identifier())


class FocusKeyboard:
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
        context = self.caret_word()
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

    def reveal(self):
        target = self.focused()
        if target is None:
            return False
        self.target = target
        self.prefix = ""
        self.shift = self.symbols = False
        self.fallback = UI.NSEvent.mouseLocation()
        self.build(reposition=True)
        return True

    def stow(self):
        self.target = None
        self.prefix = ""
        if self.panel is not None:
            self.panel.orderOut_(None)

    def refresh(self):
        if not self.target:
            return
        if self.focused() != self.target:
            self.stow()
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
                ("dictation", "Dikte", 1.3),
                ("space", "Boşluk", 3.2),
                ("period", ".", 0.8),
                ("delete_word", "Kelime sil", 1.6),
                ("enter", "↵ Enter", 1.6),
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
        if (
            key == "current-word"
            or self.stopped
            or not self.target
            or self.focused() != self.target
        ):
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
            if self.current_word == self.prefix:
                self.suggester.remember(word)
            self.prefix = ""
        elif key in ("backspace", "delete_word"):
            char = ""
            if key == "delete_word" or not self.suggestions_enabled() or not self.prefix_at_caret():
                self.prefix = ""
            else:
                self.prefix = self.prefix[:-1]
        elif key == "enter":
            char = "\r"
            self.prefix = ""
        else:
            char = {"space": " ", "period": "."}.get(key, key)
            char = turkish_upper(char) if self.shift else char
            if not self.suggestions_enabled() or not self.prefix_at_caret():
                self.prefix = ""
            elif is_word_character(char):
                self.prefix += char
            else:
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
