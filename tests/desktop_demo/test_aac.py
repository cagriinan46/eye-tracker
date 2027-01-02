from types import SimpleNamespace

import pytest

from experiments.desktop_demo.runtime import DesktopAPI


def test_phrases_are_local_to_profile_and_reject_stale_editor(tmp_path):
    path = tmp_path / "prefs.json"
    api = DesktopAPI(preferences_path=path)
    epoch = api.profile_epoch
    assert api._aac_phrases(epoch, [" Su lütfen "]) == ["Su lütfen"]
    assert api.command("preferences", {"theme": "dark"})["ok"]
    assert api.command("profile_create", {"name": "Ada"})["ok"]
    assert api._aac_phrases(api.profile_epoch) == []
    with pytest.raises(ValueError):
        api._aac_phrases(epoch, ["Yanlış profil"])
    assert api.command("profile_switch", {"id": "default"})["ok"]
    other = DesktopAPI(preferences_path=path)
    assert other._aac_phrases(other.profile_epoch) == ["Su lütfen"]
    assert other._aac_phrases(other.profile_epoch, ["Su istiyorum"]) == ["Su istiyorum"]
    assert other._aac_phrases(other.profile_epoch, []) == []
    assert not DesktopAPI(preferences_path=path)._aac_phrases(0)


@pytest.mark.parametrize("bad", [[" "], ["a" * 121], ["test", " test "], [3], "su"])
def test_invalid_phrases_preserve_existing_cards(tmp_path, bad):
    api = DesktopAPI(preferences_path=tmp_path / "prefs.json")
    api._aac_phrases(0, ["Çay"])
    with pytest.raises(ValueError):
        api._aac_phrases(0, bad)
    assert api._aac_phrases(0) == ["Çay"]


def test_voice_selection_requires_turkish(monkeypatch):
    module = pytest.importorskip("experiments.desktop_demo.macos_aac")
    voices = "Samantha           en_US   # Hello"
    monkeypatch.setattr(
        module.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stdout=voices)
    )
    assert module.turkish_voice() is None
    voices += "\nYelda               tr_TR    # Merhaba"
    assert module.turkish_voice() == "Yelda"


def test_speech_uses_stdin_and_terminates_on_cancel(monkeypatch):
    import io

    module = pytest.importorskip("experiments.desktop_demo.macos_aac")
    calls = []

    class Pipe(io.BytesIO):
        def close(self):
            if not self.closed:
                calls.append(self.getvalue())
            super().close()

    def launch(args, **kwargs):
        calls.append(args)
        return SimpleNamespace(
            stdin=Pipe(), wait=lambda: 0, poll=lambda: None, terminate=lambda: calls.append("stop")
        )

    monkeypatch.setattr(module.subprocess, "Popen", launch)
    speech = module.Speech.__new__(module.Speech)
    speech.process = None
    speech.name = "Yelda"
    assert speech.start("-o [[rate 10]] çay")
    speech.stop()
    assert calls == [
        ["/usr/bin/say", "-v", "Yelda", "-f", "-"],
        "-o ［［rate 10]] çay".encode(),
        "stop",
    ]


def test_editor_keeps_text_private_and_supports_turkish(monkeypatch):
    module = pytest.importorskip("experiments.desktop_demo.macos_aac")
    monkeypatch.setattr(module.SentenceKeyboard, "build", lambda *a, **kw: None)
    spoken = []
    owner = SimpleNamespace(
        bar=SimpleNamespace(keyboard=SimpleNamespace(size=lambda: "small"), theme=lambda: "dark"),
        speak=spoken.append,
        show_text=lambda: None,
    )
    keyboard = module.SentenceKeyboard(owner, "")
    for key in ["i", "ç", "e", "r", "i", "space", "g", "ü", "n", "backspace", "speak"]:
        keyboard.press(key)
    assert spoken == ["İçeri gü"]
    keyboard.press("delete_word")
    assert keyboard.editor.text == "İçeri "
    keyboard.press("clear")
    assert keyboard.editor.text == ""
    keyboard.dispose()
    keyboard.press("a")
    assert keyboard.editor.text == ""


def test_builtin_card_art_is_available_locally():
    module = pytest.importorskip("experiments.desktop_demo.macos_aac")
    names = {"star"}
    for _, category_icon, cards in module.CATEGORIES.values():
        names.add(category_icon)
        names.update(icon for _, icon in cards)
    for name in names:
        image = module.card_image(name)
        assert image and image.isValid(), name
        assert tuple(image.size()) == (44, 44)
