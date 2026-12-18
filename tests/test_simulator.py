import unittest

from maserati_ecu_reader.simulator import SimulatedEcu


class SimulatedEcuTests(unittest.TestCase):
    def test_read_once_returns_expected_parameters(self) -> None:
        ecu = SimulatedEcu("ECU A", clock=lambda: 1.0)
        values = ecu.read_once()
        self.assertEqual(
            set(values),
            {"rpm", "throttle_pct", "coolant_temp_c", "battery_v"},
        )
        self.assertTrue(all(isinstance(value, float) for value in values.values()))

    def test_phase_changes_values(self) -> None:
        first = SimulatedEcu("ECU A", phase=0.0, clock=lambda: 1.0)
        second = SimulatedEcu("ECU B", phase=1.0, clock=lambda: 1.0)
        self.assertNotEqual(first.read_once(), second.read_once())


if __name__ == "__main__":
    unittest.main()
