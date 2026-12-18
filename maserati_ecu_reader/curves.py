from __future__ import annotations

import threading
from collections import deque

from .models import DualReading


class CurveStore:
    def __init__(self, parameter: str, max_points: int = 2000) -> None:
        if max_points < 2:
            raise ValueError("max_points must be at least 2")
        self.parameter = parameter
        self._max_points = max_points
        self._series: dict[str, deque[tuple[float, float]]] = {}
        self._lock = threading.Lock()

    def append(self, reading: DualReading) -> None:
        with self._lock:
            for ecu_reading in reading.readings:
                if self.parameter not in ecu_reading.values:
                    continue
                series = self._series.setdefault(
                    ecu_reading.ecu_id,
                    deque(maxlen=self._max_points),
                )
                series.append((reading.timestamp, ecu_reading.values[self.parameter]))

    def series(self, ecu_id: str) -> list[tuple[float, float]]:
        with self._lock:
            return list(self._series.get(ecu_id, ()))

    def ecu_ids(self) -> list[str]:
        with self._lock:
            return list(self._series)
