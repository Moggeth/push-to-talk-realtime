import threading
from unittest.mock import Mock

import numpy as np
import pytest

import push_to_talk_realtime as app


@pytest.fixture
def state(monkeypatch):
    state = app.SessionState(session_start_pending=True)
    monkeypatch.setattr(app, "state", state)
    monkeypatch.setattr(app, "shutdown_event", threading.Event())
    monkeypatch.setattr(app, "OPENAI_API_KEY", "test")
    monkeypatch.setattr(app, "enforce_transcription_engine_dependencies", Mock())
    monkeypatch.setattr(app, "capture_paste_target", Mock(return_value=None))
    monkeypatch.setattr(app, "log", Mock())
    monkeypatch.setattr(app, "update_tray_status", Mock())
    return state


def start():
    app.start_listening(app.MODE_DICTATION, "F13", "keyboard", ("F13",), None, "Default")


def test_dependency_error_releases_pending_start(state, monkeypatch):
    monkeypatch.setattr(
        app,
        "enforce_transcription_engine_dependencies",
        Mock(side_effect=RuntimeError("setup failed")),
    )
    start()
    assert not state.session_start_pending
    assert not state.is_listening


def test_hotkey_release_wakes_monitor_and_next_recording_resets_signal(state):
    tokens = ("F13",)
    active = app.activate_session(app.MODE_DICTATION, "F13", "keyboard", tokens, "Default")
    assert not state.capture_wake.is_set()
    key = Mock()
    key.name = "f13"
    app.on_release(key)
    assert state.capture_wake.is_set()
    app.finish_capture_session(active.session_id)
    app.activate_session(app.MODE_DICTATION, "F13", "keyboard", tokens, "Default")
    assert not state.capture_wake.is_set()
    app.request_shutdown()
    assert state.capture_wake.is_set()


@pytest.mark.parametrize("stage", ["build", "start"])
def test_recorder_preparation_exception_releases_capture_and_output(state, monkeypatch, stage):
    recorder = Mock()
    monkeypatch.setattr(
        app,
        "build_session_recorder",
        Mock(
            return_value=(recorder, 0),
            side_effect=RuntimeError("build failed") if stage == "build" else None,
        ),
    )
    monkeypatch.setattr(
        app, "start_recorder_with_fallback", Mock(side_effect=RuntimeError("start failed"))
    )
    start()
    assert not state.is_listening
    assert not state.session_start_pending
    assert state.output_order.next_id == 2
    if stage == "start":
        recorder.stop.assert_called_once()


@pytest.mark.parametrize("reason", ["shutdown", "superseded", "inactive"])
def test_capture_monitor_exits_without_a_key_release(state, monkeypatch, reason):
    state.is_listening = reason != "inactive"
    state.active_session_id = 2 if reason == "superseded" else 1
    if reason == "shutdown":
        app.shutdown_event.set()
    sleep = Mock(side_effect=[None, AssertionError("monitor did not exit")])
    monkeypatch.setattr(app.time, "sleep", sleep)
    app.monitor_active_session(1)
    sleep.assert_not_called()


def test_shutdown_stops_capture_without_sending_transcription(state, monkeypatch):
    recorder = Mock()
    monkeypatch.setattr(app, "build_session_recorder", Mock(return_value=(recorder, 0)))
    monkeypatch.setattr(
        app, "start_recorder_with_fallback", Mock(return_value=(True, None, "Default"))
    )
    monkeypatch.setattr(app, "monitor_active_session", lambda _: app.shutdown_event.set())
    monkeypatch.setattr(app, "maybe_beep", Mock())
    transcribe = Mock()
    monkeypatch.setattr(app, "finalize_session_transcription", transcribe)
    start()
    recorder.stop.assert_called_once()
    transcribe.assert_not_called()
    assert not state.is_listening
    assert state.output_order.next_id == 2


@pytest.mark.parametrize("value", [None, 0, 1, -32768])
def test_flat_capture_skips_processing_and_releases_output_turn(state, monkeypatch, value):
    state.transcription_engine = app.TRANSCRIPTION_ENGINE_RECORDED
    state.transcribing_session_count = 1
    state.indicator_jobs[0] = app.JobView(0)

    def start_flat(recorder, *args, **kwargs):
        if value is not None:
            recorder.buffer.append(np.full(640, value, dtype=np.int16))
        return True, None, "Default"

    monkeypatch.setattr(app, "start_recorder_with_fallback", start_flat)
    monkeypatch.setattr(app, "monitor_active_session", Mock())
    monkeypatch.setattr(app, "maybe_beep", Mock())
    monkeypatch.setattr(app, "finalize_session_transcription", Mock())
    start()
    app.finalize_session_transcription.assert_not_called()
    assert state.output_order.next_id == 2
    assert state.transcribing_session_count == 1
    assert list(state.indicator_jobs) == [0]


def test_quiet_changes_and_live_sessions_are_never_filtered():
    capture = app.CaptureBuffer(live=False, threshold=0.01)
    capture.extend([np.zeros(640, dtype=np.int16), np.ones(640, dtype=np.int16)])
    assert capture.skip_reason() is None
    live = app.CaptureBuffer(live=True, threshold=0.01)
    live.append(np.zeros(640, dtype=np.int16))
    assert live.skip_reason() is None
