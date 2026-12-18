from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor

from .models import DualReading, EcuReading
from .protocol import EcuProtocol


class SynchronizedDualPoller:
    def __init__(self, ecu_a: EcuProtocol, ecu_b: EcuProtocol, timeout: float = 2.0) -> None:
        if ecu_a.ecu_id == ecu_b.ecu_id:
            raise ValueError("ECU identifiers must be different")
        self._ecus = (ecu_a, ecu_b)
        self._timeout = timeout
        self._executor = ThreadPoolExecutor(max_workers=2)

    def poll_once(self) -> DualReading:
        barrier = threading.Barrier(3)

        def read(ecu: EcuProtocol) -> EcuReading:
            barrier.wait(timeout=self._timeout)
            started_at = time.monotonic()
            values = ecu.read_once()
            finished_at = time.monotonic()
            return EcuReading(ecu.ecu_id, values, started_at, finished_at)

        futures = [self._executor.submit(read, ecu) for ecu in self._ecus]
        try:
            barrier.wait(timeout=self._timeout)
            first = futures[0].result(timeout=self._timeout)
            second = futures[1].result(timeout=self._timeout)
        except (threading.BrokenBarrierError, TimeoutError) as exc:
            for future in futures:
                future.cancel()
            raise TimeoutError("Synchronized ECU polling timed out") from exc
        return DualReading(timestamp=time.monotonic(), readings=(first, second))

    def close(self) -> None:
        self._executor.shutdown(wait=True)

    def __enter__(self) -> SynchronizedDualPoller:
        return self

    def __exit__(self, exc_type: object, exc_value: object, traceback: object) -> None:
        self.close()
