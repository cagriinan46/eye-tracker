"""Local communication cards and a private editor for the native desktop panel."""

import re
import subprocess
import threading
import time
from pathlib import Path

import AppKit as UI

from .keyboard import LETTER_ROWS, SYMBOL_ROWS, Keyboard
from .macos_keyboard import FocusKeyboard

CATEGORIES = {
    "needs": (
        "Temel ihtiyaçlar",
        "house",
        (
            ("Su istiyorum", "droplet"),
            ("Acıktım", "fork_and_knife"),
            ("Tuvalete gitmeliyim", "toilet"),
            ("Dinlenmek istiyorum", "bed"),
            ("Üşüyorum", "cold_face"),
            ("Sıcakladım", "hot_face"),
        ),
    ),
    "health": (
        "Sağlık",
        "red_heart",
        (
            ("Yardıma ihtiyacım var", "sos_button"),
            ("Ağrım var", "face_with_head-bandage"),
            ("İyi hissetmiyorum", "nauseated_face"),
            ("Başım dönüyor", "face_with_spiral_eyes"),
            ("Pozisyonumu değiştir", "left-right_arrow"),
            ("Yanımda kal", "busts_in_silhouette"),
        ),
    ),
    "daily": (
        "Günlük iletişim",
        "speech_balloon",
        (
            ("Evet", "check_mark_button"),
            ("Hayır", "cross_mark"),
            ("Teşekkür ederim", "heart_hands"),
            ("Merhaba", "waving_hand"),
            ("Bir dakika lütfen", "hourglass_not_done"),
            ("Tekrar eder misin?", "repeat_button"),
        ),
    ),
}


# Microsoft Fluent Emoji, distributed locally under fluent/LICENSE.
def card_image(name):
    path = Path(__file__).with_name("fluent") / (name + ".png")
    image = UI.NSImage.alloc().initWithContentsOfFile_(str(path))
    if image:
        image.setSize_((44, 44))
    return image


STOP = ("aac-stop", "Okumayı durdur", "stop.fill")
BACK = ("aac-home", "Geri", "chevron.left")
WRITE = ("aac-write", "Cümle yaz", "keyboard")
MISSING = "Türkçe ses bulunamadı. macOS erişilebilirlik ayarlarından Türkçe ses ekle."


def turkish_voice():
    listing = subprocess.run(
        ["/usr/bin/say", "-v", "?"], capture_output=True, text=True, timeout=6, check=True
    ).stdout
    match = re.search(r"^(.+?)\s+tr[_-]TR\s+#", listing, re.MULTILINE)
    return match[1].strip() if match else None


class Speech:
    def __init__(self):
        self.name = None
        self.ready = False
        self.process = None
        threading.Thread(target=self._discover, daemon=True).start()

    def _discover(self):
        try:
            self.name = turkish_voice()
        except (OSError, subprocess.SubprocessError):
            self.name = None
        finally:
            self.ready = True

    def playing(self):
        return self.process is not None and self.process.poll() is None

    def stop(self):
        if self.playing():
            self.process.terminate()
            threading.Thread(target=self.process.wait, daemon=True).start()
        self.process = None

    def start(self, text):
        self.stop()
        # One bounded sentence fits in the stdin pipe. Keep it out of argv
        # and disable embedded speech directives in user-entered text.
        try:
            self.process = subprocess.Popen(
                ["/usr/bin/say", "-v", self.name, "-f", "-"],
                stdin=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            with self.process.stdin as stream:
                stream.write(text.replace("[[", "［［").encode("utf-8"))
            return True
        except OSError:
            self.stop()
            return False


class SentenceKeyboard(FocusKeyboard):
    """Use the existing key layout and text state without sending OS events."""

    dictation_key = ("clear", "Temizle", 1.3)
    enter_key = ("speak", "Seslendir", 1.6)

    def __init__(self, owner, text):
        super().__init__(
            None, lambda: False, owner.bar.keyboard.size, lambda: "bottom", owner.bar.theme
        )
        self.owner = owner
        self.editor = Keyboard()
        self.editor.insert_text(text, time.monotonic())
        self.shift = self.editor.shift
        self.target = (None, None)
        self.fallback = UI.NSEvent.mouseLocation()
        self.build(reposition=True)

    def press(self, key):
        if self.stopped:
            return
        if key == "hide":
            self.owner.command("aac-personal")
            return
        if key == "speak":
            self.owner.speak(self.editor.text)
            return
        if key == "clear":
            self.editor.reset()
        else:
            if len(key) == 1:
                for r, row in enumerate(SYMBOL_ROWS if self.symbols else LETTER_ROWS):
                    if key in row:
                        key = f"r{r}c{row.index(key)}"
                        break
            if len(self.editor.text) >= 120 and key not in (
                "backspace",
                "delete_word",
                "page",
                "shift",
            ):
                self.owner.bar.show_hint("En fazla 120 karakter.")
                return
            self.editor.press(key, time.monotonic())
        self.owner.show_text()
        if self.shift != self.editor.shift or self.symbols != (self.editor.page == "symbols"):
            self.shift = self.editor.shift
            self.symbols = self.editor.page == "symbols"
            self.build()


class CommunicationPanel:
    def __init__(self, bar, phrases):
        self.bar = bar
        self.phrases = phrases
        self.saved = phrases()
        self.speaker = Speech()
        self.warned = False
        self.last_text = None
        self.last_time = 0
        self.keyboard = None
        self.index = None
        self.page = 0
        self.cards = ()
        self.editing = False
        self.closed = False

    def speak(self, text):
        text = text.strip()
        if self.closed or not text:
            return
        if not self.speaker.ready:
            self.bar.show_hint("Türkçe ses hazırlanıyor. Tekrar seç.")
            return
        if not self.speaker.name:
            self.bar.show_hint(MISSING)
            return
        now = time.monotonic()
        if self.last_text == text and (self.speaker.playing() or now - self.last_time < 2):
            return
        if self.speaker.start(text):
            self.last_text, self.last_time = text, now
        else:
            self.bar.show_hint("Seslendirme başlatılamadı.")

    def poll(self):
        if self.speaker.ready and not self.speaker.name and not self.warned:
            self.warned = True
            self.bar.show_hint(MISSING)
        if self.speaker.process and not self.speaker.playing():
            if self.speaker.process.returncode:
                self.bar.show_hint("Seslendirme başarısız. Türkçe sesi kontrol et.")
            self.speaker.process = None

    def stop(self):
        self.speaker.stop()

    def close(self):
        self.closed = True
        self.stop()
        self.close_keyboard()

    def close_keyboard(self):
        if self.keyboard:
            self.keyboard.dispose()
            self.keyboard = None

    def show_text(self):
        self.bar.status.setStringValue_(self.keyboard.editor.text or "Klavyeden cümleni yaz.")

    def render(self, title, items, subtitle="Bir karta bakarak seslendir.", columns=2):
        self.bar.dwell.reset()
        self.bar.key_dwell.reset()
        self.bar.render(
            title,
            MISSING if self.speaker.ready and not self.speaker.name else subtitle,
            items,
            icons={
                key: card_image(icon)
                for key, _, icon in items
                if key.startswith("aac-card-") or key[4:] in CATEGORIES or icon == "star"
            },
            columns=columns,
        )
        self.bar.open()

    def home(self):
        self.close_keyboard()
        self.page = 0
        items = [("aac-" + key, title, icon) for key, (title, icon, _) in CATEGORIES.items()]
        items += [
            ("aac-personal", "İfadelerim", "star"),
            WRITE,
            STOP,
            ("aac-close", "Kapat", "xmark"),
        ]
        self.render("İletişim asistanı", items, "Bir kategori seç veya kendi cümleni yaz.")

    def show_cards(self, category):
        self.close_keyboard()
        self.editing = category == "edit"
        if category in CATEGORIES:
            title, _, self.cards = CATEGORIES[category]
            extra = []
        else:
            self.page = min(self.page, max(0, (len(self.saved) - 1) // 4))
            title = "İfadelerim"
            self.cards = [(text, "star") for text in self.saved[self.page * 4 : self.page * 4 + 4]]
            extra = [WRITE]
            if self.saved:
                extra.append(
                    ("aac-personal", "Kartlara dön", "rectangle.grid.2x2")
                    if self.editing
                    else ("aac-edit", "Düzenle veya sil", "pencil")
                )
            if len(self.saved) > 4:
                extra.append(("aac-next", "Sonraki sayfa", "arrow.right"))
        items = [(f"aac-card-{i}", text, icon) for i, (text, icon) in enumerate(self.cards)]
        caption = (
            "Düzenlemek veya silmek için bir kart seç."
            if self.editing
            else "Bir karta bakarak seslendir."
        )
        if not self.cards:
            caption = "Cümle yazıp kaydederek ilk kartını oluştur."
        self.render(title, items + extra + [STOP, BACK], caption)

    def compose(self, index=None):
        self.index = index
        text = self.saved[index] if index is not None else ""
        self.keyboard = SentenceKeyboard(self, text)
        items = [
            ("aac-speak", "Seslendir", "speaker.wave.2.fill"),
            STOP,
            ("aac-save", "Cümleyi kaydet", "checkmark"),
        ]
        if index is not None:
            items.append(("aac-delete", "Sil", "trash"))
        items.append(("aac-personal", "Geri", "chevron.left"))
        self.render("Cümle yaz", items, columns=len(items))
        self.show_text()

    def save(self, delete=False):
        values = self.saved.copy()
        if delete:
            del values[self.index]
        elif self.index is None:
            values.append(self.keyboard.editor.text)
        else:
            values[self.index] = self.keyboard.editor.text
        try:
            self.saved = self.phrases(values)
        except (ValueError, OSError) as error:
            self.bar.show_hint(
                str(error) if isinstance(error, ValueError) else "İfade kaydedilemedi."
            )
            return
        if not delete and self.index is None:
            self.page = (len(values) - 1) // 4
        self.show_cards("personal")

    def command(self, key):
        if self.closed:
            return
        action = key.removeprefix("aac-")
        if action == "close":
            self.bar.close_aac()
        elif action == "home":
            self.home()
        elif action == "stop":
            self.stop()
        elif action in CATEGORIES or action in ("personal", "edit"):
            self.show_cards(action)
        elif action == "next":
            self.page = (self.page + 1) % ((len(self.saved) + 3) // 4)
            self.show_cards("edit" if self.editing else "personal")
        elif action.startswith("card-"):
            i = int(action.split("-")[1])
            if self.editing:
                self.compose(self.page * 4 + i)
            else:
                self.speak(self.cards[i][0])
        elif action == "write":
            self.compose()
        elif action == "speak":
            self.speak(self.keyboard.editor.text)
        elif action == "save":
            self.save()
        elif action == "delete":
            self.close_keyboard()
            self.render(
                "İfade silinsin mi?",
                [("aac-confirm", "Evet, sil", "trash"), ("aac-personal", "Vazgeç", "xmark"), STOP],
                self.saved[self.index],
            )
        elif action == "confirm":
            self.save(delete=True)
