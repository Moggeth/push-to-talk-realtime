"""Read-only duration-matched transcription latency report, without transcript access."""

import argparse
import json
import math
import sqlite3
from collections import defaultdict, deque
from contextlib import closing
from datetime import datetime
from statistics import median

from runtime_diagnostics import BACKUPS, root_directory, safe_fields
from runtime_paths import resolve_runtime_paths


def report(rows):
    models = defaultdict(list)
    for model, audio, elapsed, at in rows:
        if all(math.isfinite(v) and v > 0 for v in (audio, elapsed, at)):
            models[model].append((audio, elapsed, at))
    lines = []
    for model, samples in sorted(models.items()):
        lines.append(f"{model}: {len(samples)} retained successful timings")
        for low, high in ((0, 2), (2, 5), (5, 10), (10, 30), (30, math.inf)):
            matches = [(e, e / a) for a, e, _ in samples if low < a <= high]
            if not matches:
                continue
            waits, ratios = zip(*sorted(matches), strict=True)
            p95 = waits[math.ceil(0.95 * len(waits)) - 1]
            lines.append(
                f"  ({low}, {high}]s: n={len(waits)}; median={median(waits):.2f}s; "
                f"p95={p95:.2f}s; median wait/audio={median(ratios):.2f}"
            )
        for audio, elapsed, at in sorted((x for x in samples if x[0] <= 10), key=lambda x: -x[1])[
            :5
        ]:
            lines.append(
                f"  Short outlier candidate {datetime.fromtimestamp(at):%Y-%m-%d %H:%M:%S}: "
                f"{audio:.2f}s audio, {elapsed:.2f}s wait ({elapsed / audio:.2f}x)"
            )
    return "\n".join(lines) or "No successful timings available."


def recent(root, limit):
    """Read rotated metadata only. Never substitute a missing timing with zero."""
    lines = deque(maxlen=limit)
    for index in range(BACKUPS, -1, -1):
        path = root / ("app.events.jsonl" + (f".{index}" if index else ""))
        try:
            with path.open(encoding="utf8", errors="replace") as handle:
                for line in handle:
                    if "session_latency" not in line:
                        continue
                    try:
                        row = json.loads(line)
                        if not isinstance(row, dict) or row.get("event") != "session_latency":
                            continue
                        timestamp = datetime.fromtimestamp(row["epoch"])
                    except (ValueError, KeyError, TypeError, OSError, OverflowError):
                        continue
                    fields = safe_fields(row)
                    result = fields.get("session_result")
                    if not result:
                        result = {True: "text", False: "empty_or_error"}.get(
                            fields.get("transcript_available"), "unknown"
                        )
                    timings = " ".join(
                        f"{label}={fields[key]}"
                        for label, key in (
                            ("total", "stop_to_finish_ms"),
                            ("stop", "capture_stop_ms"),
                            ("setup", "client_setup_ms"),
                            ("lock", "client_lock_ms"),
                            ("wav", "wav_ms"),
                            ("ledger_in", "ledger_open_ms"),
                            ("request", "sdk_ms"),
                            ("ledger_out", "ledger_finish_ms"),
                            ("live_join", "live_join_ms"),
                            ("engine", "engine_ms"),
                            ("engine_other", "engine_other_ms"),
                            ("rewrite", "rewrite_ms"),
                            ("queue", "output_wait_ms"),
                            ("paste", "paste_ms"),
                        )
                        if key in fields
                    )
                    lines.append(
                        f"{timestamp:%Y-%m-%d %H:%M:%S} #{fields.get('session_id', '?')} "
                        f"{fields.get('latency_model', '?')} {fields.get('audio_s', '?')}s {result} "
                        f"peak={fields.get('audio_peak', '?')} rms={fields.get('audio_rms', '?')} {timings}"
                    )
        except FileNotFoundError:
            continue
    return "\n".join(lines) or "No session diagnostics available."


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--recent",
        type=int,
        metavar="N",
        help="Last N sessions including empty and failed attempts; times in ms",
    )
    args = parser.parse_args()
    if args.recent is not None:
        if args.recent < 1:
            parser.error("--recent must be positive")
        print(
            "Local time; durations in ms. Total starts at capture stop. Lock is inside setup. Missing fields are unknown."
        )
        print(recent(root_directory(), args.recent))
        raise SystemExit
    path = resolve_runtime_paths().log.parent / "transcription_timings.db"
    if not path.is_file():
        raise SystemExit("No timing database available.")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        print(report(db.execute("SELECT key,audio,elapsed,at FROM timings")))
