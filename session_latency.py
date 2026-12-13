"""Monotonic, content-free timings scoped to a single dictation worker."""

from contextlib import contextmanager, suppress
from contextvars import ContextVar
from time import perf_counter

_active = ContextVar("dictation_latency", default=None)
_sink = ContextVar("dictation_sink", default=None)


@contextmanager
def session(emit, event="session_latency", **initial):
    fields = dict(initial)
    token = _active.set(fields)
    sink = _sink.set(emit)
    try:
        yield
    except Exception:
        fields["trace_failed"] = True
        raise
    finally:
        _active.reset(token)
        _sink.reset(sink)
        start = fields.pop("_stop", None)
        origin = fields.pop("_origin", None)
        if origin is not None:
            fields["worker_ms"] = round((perf_counter() - origin) * 1000, 2)
            if event == "session_latency" and not fields.get("trace_failed"):
                fields["trace_phase"] = "finished"
        engine_end = fields.pop("_engine_end", None)
        if engine_end is not None:
            fields["post_engine_ms"] = round((perf_counter() - engine_end) * 1000, 2)
        if start is not None:
            fields["stop_to_finish_ms"] = round((perf_counter() - start) * 1000, 2)
            if fields.get("audio_s", 0) > 0 and "engine_ms" in fields:
                fields["realtime_factor"] = round(
                    fields["engine_ms"] / (1000 * fields["audio_s"]), 4
                )
        if start is not None or origin is not None or initial:
            with suppress(Exception):
                emit(event, **fields)


def begin(**fields):
    mark(_origin=perf_counter(), trace_version=2, **fields)


def elapsed_ms():
    fields = _active.get()
    if fields is not None and "_origin" in fields:
        return round((perf_counter() - fields["_origin"]) * 1000, 2)
    return None


def checkpoint(phase, **metadata):
    fields = _active.get()
    if fields is None:
        return
    mark(trace_phase=phase, **metadata)
    with suppress(Exception):
        _sink.get()(
            "session_stage",
            session_id=fields.get("session_id"),
            trace_phase=phase,
            phase_ms=elapsed_ms(),
            **metadata,
        )


def engine_done(ms, available):
    fields = _active.get()
    if fields is None:
        return
    measured = sum(
        fields.get(key, 0)
        for key in (
            "client_setup_ms",
            "wav_ms",
            "ledger_open_ms",
            "ledger_finish_ms",
            "sdk_resource_ms",
            "sdk_ms",
            "live_join_ms",
        )
    )
    fields.setdefault("session_result", "transcribed" if available else "empty_response")
    mark(_engine_end=perf_counter(), engine_other_ms=round(max(0, ms - measured), 2))
    checkpoint("engine_done", engine_ms=ms, transcript_available=available)


def stopped(session_id):
    mark(_stop=perf_counter(), session_id=session_id)


def mark(**metadata):
    fields = _active.get()
    if fields is not None:
        fields.update(metadata)


def first(**metadata):
    fields = _active.get()
    if fields is not None:
        for key, value in metadata.items():
            fields.setdefault(key, value)


@contextmanager
def stage(key):
    fields = _active.get()
    if fields is None:
        yield
        return
    start = perf_counter()
    try:
        yield
    finally:
        finished = perf_counter()
        # A later GPT rewrite must not replace the transcription's setup/ledger timing.
        fields.setdefault(key, round((finished - start) * 1000, 2))
        if key == "paste_ms" and "_stop" in fields:
            fields["stop_to_paste_return_ms"] = round((finished - fields["_stop"]) * 1000, 2)
