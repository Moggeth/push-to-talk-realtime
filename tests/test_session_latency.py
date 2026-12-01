import pytest

import session_latency as latency
from latency_report import report
from runtime_diagnostics import safe_fields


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
        {"session_id": 11, "sdk_ms": 1000, "stop_to_finish_ms": 3000},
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
