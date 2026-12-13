import sys
from dataclasses import asdict
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PIL import Image, ImageDraw

import push_to_talk_realtime as app
from magic_reveal import Reveal, analyze, inserted_lines
from tests.test_rewrite_review import Document, Range

TARGET = app.PasteTarget("Windows", 11, 12, "Edit", 13, 14)


def test_inserted_range_checks_text_caret_bounds_and_editor(monkeypatch):
    doc = Document()
    doc.text = "before test"
    caret = Range(doc, 11, 11)
    monkeypatch.setattr(
        Range,
        "MoveEndpointByUnit",
        lambda self, which, unit, n: setattr(self, "start", self.start + n),
        raising=False,
    )
    monkeypatch.setattr(Range, "GetBoundingRectangles", lambda _: [10, 12, 25, 15], raising=False)
    bounds = SimpleNamespace(left=1, top=2, right=45, bottom=60)
    element = SimpleNamespace(CurrentBoundingRectangle=bounds)
    backend = SimpleNamespace(
        _focused=lambda: (TARGET, (1,), doc, caret),
        automation=SimpleNamespace(GetFocusedElement=lambda: element),
    )

    def probe():
        return inserted_lines(backend, asdict(TARGET), "test")

    assert probe() == [(10, 12, 35, 27)]
    assert not inserted_lines(backend, asdict(TARGET), "next")
    bounds.right = 30
    assert not probe()
    bounds.right = 45
    caret.start = 8
    assert not probe()
    caret.start = 11
    backend._focused = Mock(side_effect=[(TARGET, (1,), doc, caret), (TARGET, (2,), doc, caret)])
    assert not probe()


def test_adaptive_reveal_masks_then_clears_without_modifying_original():
    img = Image.new("RGB", (820, 24), "black")
    draw = ImageDraw.Draw(img)
    for i in range(100):
        draw.rectangle((8 * i, 4, 8 * i + 3, 18), fill="white")
    line = analyze(img, 8, 12)
    reveal = Reveal((840, 48), [line])
    assert reveal.count == 100
    assert reveal.duration <= 1
    assert reveal.frame(0).getpixel((8, 20)) == (0, 0, 0, 255)
    half = reveal.frame(0.45)
    assert not half.getpixel((8, 20))[3]
    assert half.getpixel((800, 20))[3] == 255
    assert reveal.frame(reveal.duration).getbbox() is None
    assert img.getpixel((0, 8)) == (255, 255, 255)
    with pytest.raises(ValueError):
        Reveal((40, 24), [analyze(Image.new("RGB", (20, 20)), 0, 0)])


@pytest.mark.parametrize("enabled,direct", [(False, True), (True, True), (True, False)])
def test_magic_never_retries_paste_on_renderer_failure(monkeypatch, enabled, direct):
    monkeypatch.setattr(
        app, "state", app.SessionState(insertion_mode="standalone", magic_enabled=enabled)
    )
    monkeypatch.setattr(app, "IS_WINDOWS", True)
    monkeypatch.setattr(app, "shutdown_event", Mock(is_set=lambda: False))
    monkeypatch.setattr(app, "APP_DIAGNOSTICS", Mock())
    monkeypatch.setattr(app, "log", Mock())
    manager = Mock()
    manager.reveal.side_effect = RuntimeError
    monkeypatch.setattr(app, "rewrite_review_manager", manager)
    monkeypatch.setattr(app, "try_insert_text_into_target", Mock(return_value=direct))
    monkeypatch.setattr(app, "foreground_matches_paste_target", lambda _: True)
    monkeypatch.setattr(app, "send_paste_shortcut", Mock())
    monkeypatch.setattr(app.pyperclip, "copy", Mock())
    monkeypatch.setattr(app.pyperclip, "paste", lambda: "Hello. ")
    assert app.paste_text("Hello.", TARGET)
    assert manager.reveal.call_count == int(enabled)
    assert app.send_paste_shortcut.call_count == int(not direct)
    app.pyperclip.copy.assert_called_once_with("Hello. ")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows layered window")
def test_offscreen_native_surface_and_interruption(monkeypatch):
    import threading
    import time

    import magic_surface as native
    from magic_reveal import play

    img = Image.new("RGB", (80, 22), "black")
    ImageDraw.Draw(img).text((3, 1), "Magic", fill="white")
    events = []
    monkeypatch.setattr(native.Surface, "read", lambda self, rect: img)
    monkeypatch.setattr(native, "still_focused", lambda _: True)
    monkeypatch.setattr(native, "last_input", Mock(side_effect=[1, 1, 1, 2]))
    play(
        [(-30000, -30000, -29920, -29978)],
        1,
        threading.Event(),
        time.monotonic() + 1,
        events.append,
    )
    assert events == ["magic_shown"]
    assert native.last_input.call_count == 4
