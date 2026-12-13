"""Single-writer delivery order for overlapping dictations."""

import threading
import time

import session_latency


class OutputOrder:
    def __init__(self):
        self.condition = threading.Condition()
        self.next_id = 1
        self._active = None
        self._waiting = set()
        self._abandoned = set()

    def wake(self):
        with self.condition:
            self.condition.notify_all()

    def _advance(self):
        while self.next_id in self._abandoned:
            self._abandoned.remove(self.next_id)
            self.next_id += 1
        self.condition.notify_all()

    def abandon(self, session_id):
        with self.condition:
            if session_id >= self.next_id and session_id != self._active:
                self._abandoned.add(session_id)
                self._advance()

    def finish(self, session_id):
        with self.condition:
            if self._active != session_id:
                return
            self._active = None
            self.next_id += 1
            self._advance()

    @session_latency.stage("output_wait_ms")
    def acquire(self, session_id, shutdown, timeout):
        deadline = time.monotonic() + timeout
        with self.condition:
            if session_id == self._active or session_id in self._waiting:
                return False
            self._waiting.add(session_id)
            observed = self.next_id
            try:
                while not shutdown.is_set():
                    if session_id < self.next_id or session_id in self._abandoned:
                        return False
                    if session_id == self.next_id:
                        self._active = session_id
                        return True
                    if observed != self.next_id:
                        observed = self.next_id
                        deadline = time.monotonic() + timeout
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        # Only skip missing workers. Do not overtake another
                        # ready result or allow two clipboard writers at once.
                        if self._active is not None:
                            session_latency.mark(output_busy_timeout=True)
                            self.abandon(session_id)
                            return False
                        earliest = min(self._waiting)
                        if earliest > self.next_id:
                            session_latency.mark(skipped_slots=earliest - self.next_id)
                            self.next_id = earliest
                            self._abandoned = {n for n in self._abandoned if n >= earliest}
                            self.condition.notify_all()
                            continue
                        # A woken earlier waiter still has to take its turn.
                        remaining = 0.25
                    self.condition.wait(timeout=min(remaining, 0.25))
                return False
            finally:
                self._waiting.discard(session_id)
                self.condition.notify_all()
