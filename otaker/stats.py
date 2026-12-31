

from __future__ import annotations
from .deps import Dict, Optional, threading, time

# ═══════════════════════════════════════════════════════════════════
#   LIVE STATS
# ═══════════════════════════════════════════════════════════════════

class ScanStats:
    def __init__(self, total: int = 0):
        self._lock    = threading.Lock()
        self.saved    = 0
        self.failed   = 0
        self.skipped  = 0
        self.total    = total
        self.by_status: Dict[int, int] = {}
        self.start_time = time.time()

    def record_save(self, status: Optional[int]) -> None:
        with self._lock:
            self.saved += 1
            if status:
                self.by_status[status] = self.by_status.get(status, 0) + 1

    def count_status(self, status: int) -> None:
        with self._lock:
            self.by_status[status] = self.by_status.get(status, 0) + 1

    def record_fail(self) -> None:
        with self._lock:
            self.failed += 1

    def record_skip(self) -> None:
        with self._lock:
            self.skipped += 1

    @property
    def done(self) -> int:
        return self.saved + self.failed + self.skipped

    def elapsed(self) -> float:
        return time.time() - self.start_time

    def eta(self) -> str:
        el = self.elapsed()
        if self.done == 0:
            return "calculating..."
        rate = self.done / el
        remaining = self.total - self.done
        if rate == 0:
            return "..."
        secs = int(remaining / rate)
        if secs > 3600:
            return f"{secs // 3600}h {(secs % 3600) // 60}m"
        if secs > 60:
            return f"{secs // 60}m {secs % 60}s"
        return f"{secs}s"
