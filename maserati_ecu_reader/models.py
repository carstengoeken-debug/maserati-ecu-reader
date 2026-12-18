from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class EcuReading:
    ecu_id: str
    values: Mapping[str, float]
    started_at: float | None = None
    finished_at: float | None = None


@dataclass(frozen=True)
class DualReading:
    timestamp: float
    readings: tuple[EcuReading, EcuReading]
