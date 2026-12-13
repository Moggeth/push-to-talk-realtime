"""PCM ownership and bounded streaming statistics, independent of device APIs."""

from __future__ import annotations

import queue
import threading

import numpy as np


def float_audio_block_to_pcm(indata) -> tuple[np.ndarray, float]:
    samples = np.asarray(indata)
    if not samples.size:
        return np.empty(0, dtype=np.int16), 0.0
    mono = samples if samples.ndim == 1 else samples[:, 0]
    # A fresh allocation outlives the device callback. Never modify its input.
    pcm = np.clip(mono.astype(np.float32, copy=False), -1.0, 1.0)
    rms = float(np.sqrt(np.dot(pcm, pcm) / pcm.size))
    pcm *= 32767.0
    return pcm.astype(np.int16), rms


class CaptureBuffer:
    """Keep samples only for recorded uploads. Live sessions retain aggregates."""

    def __init__(self, *, live: bool, threshold: float):
        self.live = live
        self.threshold = threshold * 32768
        self.samples = 0
        self.blocks = 0
        self.low = 32767
        self.high = -32768
        self.power = 0.0
        self.active = 0
        self.chunks = []

    def append(self, block):
        if not block.size:
            return
        self.blocks += 1
        self.samples += block.size
        if not self.live:
            self.chunks.append(block)
        self.low = min(self.low, int(block.min()))
        self.high = max(self.high, int(block.max()))
        values = block.astype(np.float32)
        energy = float(np.dot(values, values))
        self.power += energy
        if energy >= block.size * self.threshold**2:
            self.active += block.size

    def extend(self, blocks):
        for block in blocks:
            self.append(block)

    def skip_reason(self):
        # A DC offset carries no information. Never gate on loudness, and
        # always finalize a live stream that may already have sent audio.
        if self.live:
            return None
        if not self.samples:
            return "no_audio"
        if self.low == self.high:
            return "digital_silence" if self.low == 0 else "flat_signal"
        return None

    def summary(self, rate):
        result = {"audio_chunks": self.blocks}
        if self.samples:
            peak = max(-self.low, self.high)
            result.update(
                audio_peak=round(peak / 32768, 6),
                audio_rms=round((self.power / self.samples) ** 0.5 / 32768, 7),
                digital_silence=peak == 0,
                active_audio_ms=round(self.active * 1000 / rate, 1),
            )
        return result


class RealtimeAudioBuffer:
    def __init__(self, max_chunks: int):
        self.queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=max_chunks)
        self.dropped_chunks = 0
        self.lock = threading.Lock()

    def put(self, chunk: np.ndarray) -> bool:
        try:
            self.queue.put_nowait(chunk)
            return True
        except queue.Full:
            with self.lock:
                self.dropped_chunks += 1
            return False

    def drop_count(self) -> int:
        with self.lock:
            return self.dropped_chunks
