import unittest
from unittest.mock import patch

from maserati_ecu_reader.iaw04c import (
    CODRIC_REQUESTS,
    ISO_REQUESTS,
    LIVE_REQUESTS,
    IAW04CSerialEcu,
)


class FakePort:
    def __init__(self, responses: dict[int, int] | None = None) -> None:
        self.responses = responses or {}
        self.written: list[int] = []
        self.echo_pending = False
        self.closed = False

    def reset_input_buffer(self) -> None:
        self.echo_pending = False

    def flush(self) -> None:
        pass

    def write(self, data: bytes) -> int:
        self.written.append(data[0])
        self.echo_pending = True
        return len(data)

    def read(self, size: int) -> bytes:
        if self.echo_pending:
            self.echo_pending = False
            return bytes([self.written[-1]])
        return bytes([self.responses.get(self.written[-1], 0)])

    def close(self) -> None:
        self.closed = True


class IAW04CTests(unittest.TestCase):
    def test_query_discards_echo_and_returns_response(self) -> None:
        port = FakePort({0x01: 0xAB})
        ecu = IAW04CSerialEcu("ECU A", port)
        self.assertEqual(ecu.query(0x01), 0xAB)
        self.assertEqual(port.written, [0x01])

    def test_read_once_decodes_values_and_raw_bytes(self) -> None:
        responses = {request: 0 for request in LIVE_REQUESTS}
        responses.update({0x03: 0, 0x04: 250, 0x05: 8, 0x06: 10, 0x09: 100, 0x0A: 200})
        ecu = IAW04CSerialEcu("ECU A", FakePort(responses))
        with patch("maserati_ecu_reader.iaw04c.time.sleep", lambda _: None):
            values = ecu.read_once()
        self.assertEqual(values["rpm"], 0.0)
        self.assertEqual(values["injection_ms"], 1.0)
        self.assertEqual(values["advance_deg"], 2.0)
        self.assertAlmostEqual(values["map_hpa"], 10 * 3.8340 + 121.32)
        self.assertAlmostEqual(values["throttle_angle_deg"], 100 * 0.1848 - 1.41)
        self.assertAlmostEqual(values["battery_v"], 200 * 0.0628)
        self.assertEqual(values["raw_0A"], 200.0)

    def test_read_identification_uses_iaw04k_sequences(self) -> None:
        responses = {request: 0x55 for request in ISO_REQUESTS}
        responses.update({request: ord(char) for request, char in zip(CODRIC_REQUESTS, "6160038700")})
        ecu = IAW04CSerialEcu("ECU A", FakePort(responses))
        with patch("maserati_ecu_reader.iaw04c.time.sleep", lambda _: None):
            iso_code, rep_code = ecu.read_identification()
        self.assertEqual(iso_code, "555555555555")
        self.assertEqual(rep_code, "6160038700")


if __name__ == "__main__":
    unittest.main()
