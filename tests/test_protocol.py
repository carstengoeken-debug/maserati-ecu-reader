import unittest

from maserati_ecu_reader.protocol import IAW04CSerialEcu, ProtocolNotAvailableError


class FakePort:
    def write(self, data: bytes) -> int:
        return len(data)

    def read(self, size: int) -> bytes:
        return b""

    def close(self) -> None:
        pass


class ProtocolTests(unittest.TestCase):
    def test_real_iaw04c_driver_is_explicitly_unavailable(self) -> None:
        ecu = IAW04CSerialEcu("ECU A", FakePort())
        with self.assertRaises(ProtocolNotAvailableError):
            ecu.read_once()


if __name__ == "__main__":
    unittest.main()
