import json
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

import session_latency as latency
from capture_audio import CaptureBuffer
from latency_report import recent, report
from runtime_diagnostics import safe_fields


@pytest.mark.parametrize("live", [False, True])
def test_audio_summary_is_bounded_and_correct_for_min_int_and_empty(live):
    zero = np.zeros(160, dtype=np.int16)
    capture = CaptureBuffer(live=live, threshold=0.01)
    assert capture.summary(16000) == {"audio_chunks": 0}
    capture.append(zero)
    assert capture.summary(16000)["digital_silence"]
    capture.extend([zero] * 64 + [np.full(160, -32768, dtype=np.int16), zero[:0]])
    summary = capture.summary(16000)
    assert capture.samples == 66 * 160
    assert len(capture.chunks) == (0 if live else 66)
    assert summary["audio_peak"] == 1
    assert summary["audio_rms"] == pytest.approx(1 / 66**0.5)
    assert summary["active_audio_ms"] == 10
    assert not summary["digital_silence"]
    assert safe_fields(summary) == summary


@pytest.mark.parametrize(
    "case", ["digital_silence", "empty_response", "engine_error", "transcribed"]
)
def test_zero_only_shortcut_and_empty_result_classification(monkeypatch, tmp_path, case):
    import push_to_talk_realtime as app
    import usage_tracking

    monkeypatch.setattr(usage_tracking, "usage_path", lambda: tmp_path / "usage.db")
    mock = Mock()
    monkeypatch.setattr(app, "openai_client_with_timeout", mock)
    monkeypatch.setattr(app, "log", Mock())
    for name in (
        "mark_transcription_started",
        "archive_raw_transcript",
        "archive_final_transcript",
        "TRANSCRIPTION_TIMINGS",
    ):
        monkeypatch.setattr(app, name, Mock())
    app.TRANSCRIPTION_TIMINGS.predict.return_value = None
    create = mock.return_value.audio.transcriptions.create
    create.return_value = SimpleNamespace(text="secret" if case == "transcribed" else "")
    if case == "engine_error":
        create.side_effect = TimeoutError("sensitive")
    chunk = np.zeros(160, dtype=np.int16)
    if case != "digital_silence":
        chunk[-1] = 1
    rows = []
    with latency.session(lambda event, **fields: rows.append((event, safe_fields(fields)))):
        latency.begin()
        latency.stopped(42)
        result = app.finalize_session_transcription(
            chunks=[chunk],
            mode="dictation",
            audio_source="microphone",
            transcription_engine=app.TRANSCRIPTION_ENGINE_RECORDED,
            recorded_model="gpt-transcribe",
            post_processing_enabled=False,
            post_process_model="",
            post_process_instruction_profile="",
        )
        assert (result.error is not None) == (case == "engine_error")
    event, row = rows[-1]
    assert event == "session_latency"
    assert row["session_result"] == case
    assert "secret" not in str(rows) and "sensitive" not in str(rows)
    if case == "digital_silence":
        mock.assert_not_called()
        assert not (tmp_path / "usage.db").exists()
    else:
        create.assert_called_once()
        assert row["ledger_started"] and row["ledger_finished"]
        assert {
            "wav_ms",
            "client_setup_ms",
            "sdk_ms",
            "ledger_open_ms",
            "ledger_finish_ms",
        } <= row.keys()


def test_aborted_worker_and_report_with_rotated_and_torn_rows(tmp_path):
    rows = []
    with latency.session(
        lambda event, **fields: rows.append({"event": event, "epoch": 100, **fields})
    ):
        latency.begin(session_result="capture_failed")
    assert "worker_ms" in rows[0] and "stop_to_finish_ms" not in rows[0]
    (tmp_path / "app.events.jsonl.1").write_text(json.dumps(rows[0]) + "\n")
    (tmp_path / "app.events.jsonl").write_text(
        json.dumps(dict(rows[0], session_result="empty_response", transcript="private", sdk_ms=123))
        + "\n{"
    )
    output = recent(tmp_path, 2)
    assert "capture_failed" in output and "empty_response" in output
    assert "request=123" in output and "private" not in output and "total=" not in output


def test_trace_isolates_overlapping_sessions_and_keeps_failed_stage(monkeypatch):
    clock = iter([1, 2, 3, 4, 5, 6])
    monkeypatch.setattr(latency, "perf_counter", lambda: next(clock))
    rows = []

    def emit(event, **fields):
        assert event == "session_latency"
        rows.append(safe_fields(fields))

    with latency.session(emit):
        latency.stopped(10)
        latency.mark(audio_s=2, engine_ms=5000, latency_model="gpt-transcribe", transcript="secret")
        with pytest.raises(ValueError), latency.session(emit):
            latency.stopped(11)
            with latency.stage("sdk_ms"):
                raise ValueError("secret")
    assert rows == [
        {"session_id": 11, "sdk_ms": 1000, "stop_to_finish_ms": 3000, "trace_failed": True},
        {
            "session_id": 10,
            "audio_s": 2,
            "engine_ms": 5000,
            "latency_model": "gpt-transcribe",
            "realtime_factor": 2.5,
            "stop_to_finish_ms": 5000,
        },
    ]


def test_report_compares_like_lengths_and_engines():
    rows = [
        ("recorded", 2, 5, 1),
        ("recorded", 2, 1, 2),
        ("recorded", 10, 1, 3),
        ("live", 1, 4, 4),
        ("live", 0, 1, 5),
    ]
    rendered = report(rows)
    assert "n=2; median=3.00s; p95=5.00s; median wait/audio=1.50" in rendered
    assert "live: 1 retained" in rendered


def test_stop_to_paste_return_includes_queue_and_dispatch(monkeypatch):
    clock = iter([7, 9, 9.5, 10])
    monkeypatch.setattr(latency, "perf_counter", lambda: next(clock))
    rows = []
    with latency.session(lambda event, **fields: rows.append(safe_fields(fields))):
        latency.stopped(1)
        with latency.stage("paste_ms"):
            latency.mark(insertion_id=17)
    assert rows[0]["stop_to_paste_return_ms"] == 2500
    assert rows[0]["paste_ms"] == 500
    assert rows[0]["insertion_id"] == 17
