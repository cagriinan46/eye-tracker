import sys
from types import SimpleNamespace

import pytest

from experiments.desktop_demo import dictation


@pytest.mark.parametrize("small_contents", [None, b"abc", b"modified checkpoint"])
def test_transcription_loads_the_best_verified_checkpoint(
    tmp_path, monkeypatch, capsys, small_contents
):
    # Synthetic checkpoints exercise selection and verification without loading torch or Whisper.
    checksum = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    monkeypatch.setattr(dictation, "ASSETS", tmp_path)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setattr(dictation, "CHECKPOINT_SHA256", {"small.pt": checksum, "tiny.pt": checksum})
    (tmp_path / "tiny.pt").write_bytes(b"abc")
    if small_contents is not None:
        (tmp_path / "small.pt").write_bytes(small_contents)
    expected = tmp_path / ("small.pt" if small_contents == b"abc" else "tiny.pt")

    def load_local_model(filename, *, device):
        assert filename == str(expected)
        assert device == "cpu"

        def transcribe(audio, *, language, **options):
            assert len(audio) == 8000
            assert language == "tr"
            return {"text": " Özgür, görüşürüz. "}

        return SimpleNamespace(transcribe=transcribe)

    monkeypatch.setitem(sys.modules, "whisper", SimpleNamespace(load_model=load_local_model))

    assert dictation.transcribe_audio(b"\x00\x10" * 8000) == "Özgür, görüşürüz."
    diagnostic = capsys.readouterr().err
    if small_contents == b"modified checkpoint":
        assert "small.pt" in diagnostic and "tiny.pt" in diagnostic
    else:
        assert not diagnostic


@pytest.mark.parametrize("checkpoint", ["small.pt", "tiny.pt"])
def test_transcription_rejects_a_modified_checkpoint_before_loading_whisper(
    tmp_path, monkeypatch, checkpoint
):
    monkeypatch.setattr(dictation, "ASSETS", tmp_path)
    (tmp_path / "tiny.pt").write_bytes(b"modified checkpoint")
    (tmp_path / checkpoint).write_bytes(b"modified checkpoint")

    def unexpected_load(*args, **kwargs):
        pytest.fail("Whisper received an unverified checkpoint")

    monkeypatch.setitem(sys.modules, "whisper", SimpleNamespace(load_model=unexpected_load))

    with pytest.raises(RuntimeError, match=rf"{checkpoint}.*doğrulanamadı"):
        dictation.transcribe_audio(b"\x00\x10" * 8000)


@pytest.mark.parametrize(
    "silence,score,accepted", [(0.05, -0.3, True), (0.7, -0.3, False), (0.05, -1.2, False)]
)
def test_voice_vocabulary_and_uncertain_audio(silence, score, accepted):
    def transcribe(audio, **options):
        assert "Sol tık" in options["initial_prompt"]
        assert "Tarayıcıyı aç" in options["initial_prompt"]
        return {
            "text": "Sol tık.",
            "segments": [{"no_speech_prob": silence, "avg_logprob": score}],
        }

    model = SimpleNamespace(transcribe=transcribe)
    audio = b"\x00\x10" * 8000
    if accepted:
        assert dictation.transcribe_audio(audio, command_model=model) == "Sol tık."
    else:
        with pytest.raises(RuntimeError, match="Ses net değil"):
            dictation.transcribe_audio(audio, command_model=model)
