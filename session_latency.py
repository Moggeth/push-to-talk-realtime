"""Monotonic, content-free timings scoped to a single dictation worker."""

from contextlib import contextmanager, suppress
from contextvars import ContextVar
from time import perf_counter

_active = ContextVar("dictation_latency", default=None)


@contextmanager
def session(emit):
    fields = {}
    token = _active.set(fields)
    try:
        yield
    finally:
        _active.reset(token)
        start = fields.pop("_stop", None)
        if start is not None:
            fields["stop_to_finish_ms"] = round((perf_counter() - start) * 1000, 2)
            if fields.get("audio_s", 0) > 0 and "engine_ms" in fields:
                fields["realtime_factor"] = round(
                    fields["engine_ms"] / (1000 * fields["audio_s"]), 4
                )
            with suppress(Exception):
                emit("session_latency", **fields)


def stopped(session_id):
    mark(_stop=perf_counter(), session_id=session_id)


def mark(**metadata):
    fields = _active.get()
    if fields is not None:
        fields.update(metadata)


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
        fields[key] = round((finished - start) * 1000, 2)
        if key == "paste_ms" and "_stop" in fields:
            fields["stop_to_paste_return_ms"] = round((finished - fields["_stop"]) * 1000, 2)
