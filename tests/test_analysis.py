import json
import tempfile
import unittest
from pathlib import Path

from maserati_ecu_reader.analysis import analyze_log, format_report


class AnalysisTests(unittest.TestCase):
    def test_analysis_reports_statistics_and_improvements(self) -> None:
        events = [
            {"event": "session_start", "recorded_at": 0.0},
            *[
                {
                    "event": "reading",
                    "recorded_at": float(index),
                    "timestamp": float(index),
                    "ecus": [
                        {
                            "ecu_id": "ECU A",
                            "values": {"rpm": 1000.0 + index},
                            "started_at": float(index),
                            "finished_at": float(index) + 0.01,
                        },
                        {
                            "ecu_id": "ECU B",
                            "values": {"rpm": 2000.0 + index},
                            "started_at": float(index) + 0.02,
                            "finished_at": float(index) + 0.08,
                        },
                    ],
                }
                for index in range(3)
            ],
            {"event": "error", "recorded_at": 3.0, "error": "timeout"},
            {"event": "session_end", "recorded_at": 3.0},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.jsonl"
            path.write_text("\n".join(json.dumps(event) for event in events) + "\n", encoding="utf-8")
            report = analyze_log(path)
            rendered = format_report(report)
        self.assertEqual(report["readings"], 3)
        self.assertEqual(report["errors"], 1)
        self.assertEqual(report["sample_rate_hz"], 1.0)
        self.assertAlmostEqual(report["sync"]["max_finish_spread_ms"], 70.0)
        self.assertEqual(report["ecus"]["ECU A"]["parameters"]["rpm"]["mean"], 1001.0)
        self.assertTrue(report["recommendations"])
        self.assertIn("Improvement suggestions", rendered)


if __name__ == "__main__":
    unittest.main()
