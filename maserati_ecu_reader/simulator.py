from __future__ import annotations

import math
import time
from typing import Callable


class SimulatedEcu:
    def __init__(
        self,
        ecu_id: str,
        phase: float = 0.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.ecu_id = ecu_id
        self.phase = phase
        self._clock = clock

    def read_once(self) -> dict[str, float]:
        angle = 2.0 * math.pi * 0.2 * self._clock() + self.phase
        return {
            "rpm": 1600.0 + 800.0 * math.sin(angle),
            "throttle_pct": 50.0 + 50.0 * math.sin(angle + 0.5),
            "coolant_temp_c": 90.0 + 5.0 * math.sin(angle * 0.25),
            "battery_v": 14.2 + 0.2 * math.sin(angle * 0.5),
        }
