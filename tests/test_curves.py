import unittest

from maserati_ecu_reader.curves import CurveStore
from maserati_ecu_reader.models import DualReading, EcuReading


class CurveStoreTests(unittest.TestCase):
    def test_store_keeps_synchronized_series_and_limit(self) -> None:
        store = CurveStore("rpm", max_points=2)
        for index in range(3):
            reading = DualReading(
                timestamp=float(index),
                readings=(
                    EcuReading("ECU A", {"rpm": float(index)}),
                    EcuReading("ECU B", {"rpm": float(index * 10)}),
                ),
            )
            store.append(reading)
        self.assertEqual(store.series("ECU A"), [(1.0, 1.0), (2.0, 2.0)])
        self.assertEqual(store.series("ECU B"), [(1.0, 10.0), (2.0, 20.0)])

    def test_missing_parameter_is_ignored(self) -> None:
        store = CurveStore("rpm")
        store.append(
            DualReading(
                timestamp=1.0,
                readings=(
                    EcuReading("ECU A", {"battery_v": 14.0}),
                    EcuReading("ECU B", {"battery_v": 14.1}),
                ),
            )
        )
        self.assertEqual(store.ecu_ids(), [])


if __name__ == "__main__":
    unittest.main()
