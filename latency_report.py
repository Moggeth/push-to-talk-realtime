"""Read-only duration-matched transcription latency report, without transcript access."""

import math
import sqlite3
from collections import defaultdict
from contextlib import closing
from datetime import datetime
from statistics import median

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


if __name__ == "__main__":
    path = resolve_runtime_paths().log.parent / "transcription_timings.db"
    if not path.is_file():
        raise SystemExit("No timing database available.")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        print(report(db.execute("SELECT key,audio,elapsed,at FROM timings")))
