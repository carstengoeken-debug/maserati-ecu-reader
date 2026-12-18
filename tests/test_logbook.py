import json
import tempfile
import unittest
from pathlib import Path

from maserati_ecu_reader.logbook import JsonlLogger
from maserati_ecu_reader.models import DualReading, EcuReading


class JsonlLoggerTests(unittest.TestCase):
    def test_logs_all_values_errors_and_session_events(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.jsonl"
            with JsonlLogger(path, ("ECU A", "ECU B"), "test") as logger:
                reading = DualReading(
                    timestamp=10.0,
                    readings=(
                        EcuReading("ECU A", {"rpm": 1000.0, "battery_v": 14.0}, 1.0, 1.1),
                        EcuReading("ECU B", {"rpm": 2000.0, "battery_v": 14.1}, 1.0, 1.2),
                    ),
                )
                logger.log_reading(reading)
                logger.log_error("test error")
            events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([event["event"] for event in events], ["session_start", "reading", "error", "session_end"])
        reading_event = events[1]
        self.assertEqual(reading_event["ecus"][0]["values"]["rpm"], 1000.0)
        self.assertEqual(reading_event["ecus"][1]["values"]["battery_v"], 14.1)
        self.assertEqual(reading_event["ecus"][1]["finished_at"], 1.2)
        self.assertEqual(events[-1]["readings"], 1)
        self.assertEqual(events[-1]["errors"], 1)


if __name__ == "__main__":
    unittest.main()
