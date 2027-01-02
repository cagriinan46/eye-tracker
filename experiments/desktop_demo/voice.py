"""One local, explicitly requested Turkish voice command."""

import math
import queue
import unicodedata

from .dictation import Dictation

PHRASES = {
    "sol tık": "left",
    "sol klik": "left",
    "sola tıkla": "left",
    "sol tıkla": "left",
    "sağ klik": "right",
    "sağa tıkla": "right",
    "sağ tık": "right",
    "sağ tıkla": "right",
    "çift tık": "double",
    "çift tıkla": "double",
    "yukarı kaydır": "up",
    "aşağı kaydır": "down",
    "klavyeyi aç": "keyboard_open",
    "klavyeyi kapat": "keyboard_close",
    "tarayıcı aç": "browser",
    "tarayıcıyı aç": "browser",
    "varsayılan tarayıcıyı aç": "browser",
    "kafa ortala": "recentre",
    "kafayı ortala": "recentre",
    "geri git": "back",
    "ileri git": "forward",
    "sayfayı yenile": "reload",
    "duraklat": "pause",
    "devam et": "resume",
}
TARGETS = {
    "left": "Sol tık",
    "right": "Sağ tık",
    "double": "Çift tık",
    "up": "Yukarı kaydır",
    "down": "Aşağı kaydır",
}
STATUS = {
    "opening": "Mikrofon açılıyor…",
    "listening": "Dinleniyor · 2 sn",
    "processing": "Sesli komut işleniyor…",
}


def match_command(text):
    text = unicodedata.normalize("NFC", text).translate(str.maketrans("Iİ", "ıi")).lower()
    text = " ".join(text.split()).rstrip(".!")
    return PHRASES.get(text.replace("tik", "tık"))


class VoiceCommand:
    def __init__(self, device, pid, now):
        self.pid = pid
        self.deadline = now + 58
        self.results = queue.Queue()
        self.recorder = Dictation(self.results, seconds=2)
        self.recorder.device = device
        self.action = None
        self.can_recentre = False
        self.recentre_at = None
        self.anchor = None
        self.done = False
        self.status = STATUS["opening"]
        self.recorder.start("voice")

    def cancel(self, reason="Sesli komut iptal edildi."):
        self.recorder.close()
        self.done = True
        self.status = reason

    def poll(self, now, stamp, pid, paused, point):
        if self.done:
            return
        if now >= self.deadline or self.pid is None or pid != self.pid:
            self.cancel("Süre doldu veya uygulama değişti.")
            return
        if self.action is None:
            try:
                _, text, error = self.results.get_nowait()
            except queue.Empty:
                self.status = STATUS[self.recorder.phase]
                return
            self.action = match_command(text or "")
            if error or not self.action:
                self.cancel(error or "Komut anlaşılmadı.")
                return
            if paused != (self.action == "resume"):
                self.cancel(
                    "Duraklatıldı. “Devam et” diyebilirsin." if paused else "Kontrol zaten açık."
                )
                return
            if self.action == "recentre" and self.can_recentre:
                self.recentre_at = now + 2.5
                self.status = "Kafanı rahat, orta bir duruşa getir.\n2,5 sn sonra ortalanacak."
                return
            if self.action in TARGETS:
                self.status = TARGETS[self.action] + "\nHedefte 1 sn sabit kal."
                self.deadline = now + 12
                return
        if self.recentre_at is not None and now < self.recentre_at:
            return
        if self.action in TARGETS:
            if point is None:
                self.anchor = None
                return
            if self.anchor is None or math.dist(point, self.anchor) > 22:
                self.anchor = point
                self.since = stamp
                return
            if stamp - self.since < 1.0:
                return
        self.done = True
        return self.action, self.anchor
