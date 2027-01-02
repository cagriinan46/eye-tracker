"""Bounded Turkish microphone dictation with a local Whisper checkpoint."""

import hashlib
import logging
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

from experiments.unigaze.settings import PYTHON

ASSETS = Path(
    os.environ.get("EYE_TRACKER_DICTATION_DIR", Path.home() / ".eye-tracker" / "dictation")
)
# OpenAI's multilingual checkpoint SHA-256 values, in order of preference.
CHECKPOINT_SHA256 = {
    "small.pt": "9ecf779972d90ba49c06d968637d720dd632c55bbf19d441fb42bf17a411e794",
    "tiny.pt": "65147644a518d12f04e32d6f3b26facc3f8dd46e5390956a9424a650c0ce22b9",
}
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"


def microphones():
    listing = subprocess.run(
        [FFMPEG, "-hide_banner", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
        capture_output=True,
        text=True,
        timeout=6,
    ).stderr.partition("AVFoundation audio devices:")[2]
    return [(index, name.strip()) for index, name in re.findall(r"\[(\d+)\]\s+([^\r\n]+)", listing)]


def microphone(selected=""):
    devices = microphones()
    if selected:
        matches = [index for index, name in devices if name == selected]
        if len(matches) != 1:
            raise RuntimeError("Seçili mikrofon bulunamadı veya aynı adlı cihazlar var.")
        return matches[0]
    if not devices:
        raise RuntimeError("Mikrofon bulunamadı.")
    return next((index for index, name in devices if "MacBook" in name), devices[0][0])


def _local_checkpoints():
    candidates = (ASSETS / filename for filename in CHECKPOINT_SHA256)
    checkpoints = [path for path in candidates if path.is_file()]
    if not checkpoints:
        raise RuntimeError("Yerel Türkçe dikte modeli bulunamadı (small.pt veya tiny.pt).")
    return checkpoints


def _verified_checkpoint():
    rejected = []
    for path in _local_checkpoints():
        try:
            with path.open("rb") as checkpoint:
                actual_digest = hashlib.file_digest(checkpoint, "sha256").hexdigest()
        except OSError:
            actual_digest = None
        if actual_digest == CHECKPOINT_SHA256[path.name]:
            if rejected:
                print(
                    f"{', '.join(rejected)} doğrulanamadı. {path.name} kullanılıyor.",
                    file=sys.stderr,
                )
            return path
        rejected.append(path.name)
    raise RuntimeError(f"Türkçe dikte modeli ({', '.join(rejected)}) doğrulanamadı.")


def _load_model():
    weights = _verified_checkpoint()
    sys.path.insert(0, str(ASSETS / "speech-runtime"))
    import whisper

    return whisper.load_model(str(weights), device="cpu")


def transcribe_audio(audio, *, command_model=None):
    import numpy as np

    audio = np.frombuffer(audio, dtype="<i2").astype(np.float32) / 32768
    if len(audio) < 8000 or np.abs(audio).max() < 0.008:
        raise RuntimeError("Yeterli konuşma sesi alınamadı.")
    options = {}
    if command_model is not None:
        # Supply vocabulary only for short commands. Free dictation stays unprompted.
        options["initial_prompt"] = (
            "Türkçe bilgisayar komutları. Tarayıcıyı aç. Sol tık. Sağ tık. Çift tık. "
            "Yukarı kaydır. Aşağı kaydır. Klavyeyi aç. Klavyeyi kapat. Kafa ortala. "
            "Geri git. İleri git. Sayfayı yenile. Duraklat. Devam et."
        )
    model = command_model if command_model is not None else _load_model()
    result = model.transcribe(
        audio,
        language="tr",
        fp16=False,
        temperature=0,
        condition_on_previous_text=False,
        **options,
    )
    if command_model is not None:
        segments = result.get("segments", [])
        if not segments or any(
            part["no_speech_prob"] >= 0.6 or part["avg_logprob"] < -1 for part in segments
        ):
            raise RuntimeError("Ses net değil. Komutu tekrar söyle.")
    return result["text"].strip()


class Dictation:
    def __init__(self, results, *, seconds=10):
        self.seconds = seconds
        self.device = ""
        self.phase = "idle"
        self.results = results
        self.stop = threading.Event()
        self.cancelled = threading.Event()
        self.process = None
        self.thread = None

    @property
    def busy(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self, target):
        if self.busy:
            self.stop.set()
            return False
        self.phase = "opening"
        self.stop.clear()
        self.cancelled.clear()
        self.thread = threading.Thread(target=self._run, args=(target,), daemon=True)
        self.thread.start()
        return True

    def _run(self, target):
        decoder = None
        try:
            _local_checkpoints()
            mic = microphone(self.device)
            if self.cancelled.is_set():
                return
            args = [str(PYTHON), "-m", "experiments.desktop_demo.dictation"]
            if target == "voice":
                args.append("--voice")
            decoder = subprocess.Popen(
                args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            self.process = subprocess.Popen(
                [
                    FFMPEG,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-f",
                    "avfoundation",
                    "-i",
                    f":{mic}",
                    "-t",
                    str(self.seconds),
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-f",
                    "s16le",
                    "-",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.DEVNULL,
            )
            self.phase = "listening"
            deadline = time.monotonic() + self.seconds + 2
            while True:
                try:
                    audio, error = self.process.communicate(timeout=0.15)
                    break
                except subprocess.TimeoutExpired:
                    if (
                        self.cancelled.is_set()
                        or self.stop.is_set()
                        or time.monotonic() >= deadline
                    ):
                        self.process.send_signal(signal.SIGINT)
                        audio, error = self.process.communicate(timeout=3)
                        break
            if self.cancelled.is_set():
                return
            if not audio and error:
                raise RuntimeError("Mikrofon açılamadı. macOS mikrofon iznini kontrol et.")
            self.phase = "processing"
            output, diagnostics = decoder.communicate(input=audio, timeout=45)
            details = diagnostics.decode(errors="replace").strip()
            if decoder.returncode:
                raise RuntimeError(details)
            if details:
                logging.getLogger(__name__).warning("Dikte: %s", details)
            text = output.decode().strip()
            if not self.cancelled.is_set():
                self.results.put((target, text, None))
        except Exception as error:
            if not self.cancelled.is_set():
                self.results.put((target, None, str(error)))
        finally:
            if decoder is not None and decoder.poll() is None:
                decoder.kill()
                decoder.communicate()
            if self.process is not None and self.process.poll() is None:
                self.process.kill()
                self.process.communicate()
            self.process = None

    def close(self):
        self.cancelled.set()
        self.stop.set()


if __name__ == "__main__":
    try:
        # Load during microphone capture, before waiting for the complete PCM buffer.
        model = _load_model() if sys.argv[1:] == ["--voice"] else None
        print(transcribe_audio(sys.stdin.buffer.read(), command_model=model))
    except Exception as error:
        sys.exit(str(error))
