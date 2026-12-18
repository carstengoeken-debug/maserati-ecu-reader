from __future__ import annotations

import time

from .protocol import SerialEcu, SerialPort

ISO_REQUESTS = tuple(range(0x30, 0x36))
CODRIC_REQUESTS = tuple(range(0x36, 0x40))
LIVE_REQUESTS = (
    0x01,
    0x02,
    0x03,
    0x04,
    0x05,
    0x06,
    0x07,
    0x08,
    0x09,
    0x0A,
    0x0B,
    0x0C,
    0x0D,
    0x12,
    0x13,
    0x14,
    0x15,
    0x19,
    0x1B,
    0x1C,
)
CONV_TAB = (
    125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0,
    125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0, 125.0,
    125.0, 122.1, 119.2, 116.3, 113.4, 110.5, 107.6, 104.7, 101.8, 98.9, 96.0, 93.1, 90.2, 87.3, 84.4, 81.5,
    78.6, 77.4, 76.2, 75.0, 73.8, 72.5, 71.3, 70.1, 68.9, 67.7, 66.5, 65.3, 64.1, 62.8, 61.6, 60.4,
    59.2, 58.5, 57.7, 57.0, 56.3, 55.5, 54.8, 54.1, 53.4, 52.6, 51.9, 51.2, 50.4, 49.7, 49.0, 48.2,
    47.5, 46.9, 46.3, 45.7, 45.1, 44.5, 43.9, 43.3, 42.7, 42.1, 41.5, 40.9, 40.3, 39.7, 39.1, 38.5,
    37.9, 37.4, 36.9, 36.3, 35.8, 35.3, 34.8, 34.2, 33.7, 33.2, 32.7, 32.1, 31.6, 31.1, 30.6, 30.0,
    29.5, 29.0, 28.6, 28.1, 27.6, 27.2, 26.7, 26.2, 25.8, 25.3, 24.8, 24.3, 23.9, 23.4, 22.9, 22.5,
    22.0, 21.5, 21.0, 20.5, 20.0, 19.5, 19.0, 18.5, 18.0, 17.5, 17.0, 16.5, 16.0, 15.5, 15.0, 14.5,
    14.0, 13.5, 13.0, 12.5, 12.1, 11.6, 11.1, 10.6, 10.1, 9.6, 9.1, 8.6, 8.2, 7.7, 7.2, 6.7,
    6.2, 5.7, 5.2, 4.7, 4.2, 3.7, 3.2, 2.7, 2.2, 1.7, 1.2, 0.7, 0.2, -0.3, -0.8, -1.3,
    -1.8, -2.4, -3.1, -3.7, -4.3, -4.9, -5.6, -6.2, -6.8, -7.4, -8.1, -8.7, -9.3, -9.9, -10.6, -11.2,
    -11.8, -12.9, -13.9, -15.0, -16.0, -17.1, -18.1, -19.2, -20.3, -21.3, -22.4, -23.4, -24.5, -25.5, -26.6, -27.6,
    -28.7, -30.3, -32.0, -33.6, -35.3, -36.9, -38.6, -40.2, -41.9, -43.5, -45.1, -46.8, -48.4, -50.1, -51.7, -53.4,
    -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0,
    -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0, -55.0,
)


class IAW04CSerialEcu(SerialEcu):
    def __init__(self, ecu_id: str, port: SerialPort) -> None:
        super().__init__(ecu_id, port)
        self.iso_code: str | None = None
        self.rep_code: str | None = None

    def query(self, request: int) -> int:
        self.port.reset_input_buffer()
        self.port.write(bytes([request]))
        self.port.flush()
        echo = self.port.read(1)
        if len(echo) != 1:
            raise TimeoutError(f"No echo for request 0x{request:02X}")
        response = self.port.read(1)
        if len(response) != 1:
            raise TimeoutError(f"No response for request 0x{request:02X}")
        return response[0]

    def read_identification(self) -> tuple[str, str]:
        iso = bytearray()
        for request in ISO_REQUESTS:
            time.sleep(0.005)
            iso.append(self.query(request))
        self.iso_code = iso.hex().upper()
        rep = bytearray()
        for request in CODRIC_REQUESTS:
            time.sleep(0.005)
            rep.append(self.query(request))
        self.rep_code = rep.decode("ascii", errors="replace")
        return self.iso_code, self.rep_code

    def read_once(self) -> dict[str, float]:
        data: dict[int, int] = {}
        for request in LIVE_REQUESTS:
            data[request] = self.query(request)
            time.sleep(0.004)
        values = decode_live_data(data)
        for request, value in data.items():
            values[f"raw_{request:02X}"] = float(value)
        return values


def decode_live_data(data: dict[int, int]) -> dict[str, float]:
    first = data[0x01]
    second = data[0x02]
    if (first | second) == 0 or (first & second) == 255:
        rpm = 0.0
    else:
        rpm = 30_000_000.0 / ((first << 8) | second)
    throttle_raw = data[0x09]
    throttle = (
        throttle_raw * 0.1848 - 1.41
        if throttle_raw < 171
        else throttle_raw * 0.7058 - 90.0
    )
    values = {
        "rpm": rpm,
        "injection_ms": ((data[0x03] << 8) | data[0x04]) / 250.0,
        "advance_deg": data[0x05] / 4.0,
        "map_hpa": data[0x06] * 3.8340 + 121.32,
        "map_turbo_hpa": data[0x06] * 8.5539 + 60.83,
        "air_temp_c": CONV_TAB[data[0x07]],
        "coolant_temp_c": CONV_TAB[data[0x08]],
        "throttle_angle_deg": throttle,
        "battery_v": data[0x0A] * 0.0628,
        "idle_stepper": float(data[0x0B] - 128),
        "trim_ram": float(data[0x19] - 128),
        "injection_timing": 720.0 - data[0x0C] * 90.0 / 4.0,
        "vae_duty_pct": data[0x0D] * 100.0 / 255.0,
        "lambda_integrator": ((data[0x12] << 8) | data[0x13]) / 8000.0,
        "flag_sm": float((data[0x14] >> 6) & 1),
        "flag_fabepat": float((data[0x1B] >> 6) & 1),
        "flag_fabeeat": float((data[0x1C] >> 6) & 1),
        "flag_fabepat_i": float((data[0x1B] >> 5) & 1),
        "flag_fabeeat_i": float((data[0x1C] >> 5) & 1),
    }
    for bit in range(1, 8):
        values[f"status_bit{bit}"] = float((data[0x15] >> bit) & 1)
    return values
