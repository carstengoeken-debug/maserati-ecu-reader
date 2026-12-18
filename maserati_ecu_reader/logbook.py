from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from pathlib import Path

from .models import DualReading


def default_log_path() -> Path:
    return Path("logs") / f"dual-ecu-{datetime.now():%Y%m%d-%H%M%S-%f}.jsonl"


class JsonlLogger:
    def __init__(self, path: str | Path, ecu_ids: tuple[str, ...], mode: str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self.path.open("a", encoding="utf-8")
        self._lock = threading.Lock()
        self._sequence = 0
        self._errors = 0
        self._closed = False
        self._write(
            {
                "event": "session_start",
                "recorded_at": time.time(),
                "ecu_ids": list(ecu_ids),
                "mode": mode,
            }
        )

    def _write(self, event: dict[str, object]) -> None:
        self._file.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
        self._file.flush()

    def log_reading(self, reading: DualReading) -> None:
        with self._lock:
            if self._closed:
                raise RuntimeError("Logger is closed")
            self._sequence += 1
            self._write(
                {
                    "event": "reading",
                    "sequence": self._sequence,
                    "recorded_at": time.time(),
                    "timestamp": reading.timestamp,
                    "ecus": [
                        {
                            "ecu_id": item.ecu_id,
                            "values": dict(item.values),
                            "started_at": item.started_at,
                            "finished_at": item.finished_at,
                        }
                        for item in reading.readings
                    ],
                }
            )

    def log_error(self, error: Exception | str) -> None:
        with self._lock:
            if self._closed:
                return
            self._errors += 1
            self._write(
                {
                    "event": "error",
                    "recorded_at": time.time(),
                    "sequence": self._sequence,
                    "error_type": type(error).__name__ if isinstance(error, Exception) else "Error",
                    "error": str(error),
                }
            )

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._write(
                {
                    "event": "session_end",
                    "recorded_at": time.time(),
                    "readings": self._sequence,
                    "errors": self._errors,
                }
            )
            self._file.close()
            self._closed = True

    def __enter__(self) -> JsonlLogger:
        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        self.close()
