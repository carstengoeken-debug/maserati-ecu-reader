import threading
import unittest

from maserati_ecu_reader.polling import SynchronizedDualPoller


class FakeEcu:
    def __init__(self, ecu_id: str, barrier: threading.Barrier | None = None) -> None:
        self.ecu_id = ecu_id
        self.barrier = barrier

    def read_once(self) -> dict[str, float]:
        if self.barrier is not None:
            self.barrier.wait(timeout=1.0)
        return {"rpm": 1000.0 if self.ecu_id == "ECU A" else 2000.0}


class SynchronizedDualPollerTests(unittest.TestCase):
    def test_poll_once_reads_both_ecus_in_parallel(self) -> None:
        barrier = threading.Barrier(2)
        ecu_a = FakeEcu("ECU A", barrier)
        ecu_b = FakeEcu("ECU B", barrier)
        with SynchronizedDualPoller(ecu_a, ecu_b, timeout=1.0) as poller:
            reading = poller.poll_once()
        self.assertEqual([item.ecu_id for item in reading.readings], ["ECU A", "ECU B"])
        self.assertEqual(reading.readings[0].values["rpm"], 1000.0)
        self.assertEqual(reading.readings[1].values["rpm"], 2000.0)

    def test_rejects_duplicate_identifiers(self) -> None:
        with self.assertRaises(ValueError):
            SynchronizedDualPoller(FakeEcu("ECU A"), FakeEcu("ECU A"))


if __name__ == "__main__":
    unittest.main()
