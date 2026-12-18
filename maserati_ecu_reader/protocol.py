from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Protocol


class EcuProtocol(Protocol):
    ecu_id: str

    def read_once(self) -> dict[str, float]:
        ...


class SerialPort(Protocol):
    def write(self, data: bytes) -> int:
        ...

    def read(self, size: int) -> bytes:
        ...

    def reset_input_buffer(self) -> None:
        ...

    def flush(self) -> None:
        ...

    def close(self) -> None:
        ...


class PyserialPort:
    def __init__(self, device: str, baudrate: int = 7680, timeout: float = 0.3) -> None:
        import serial

        self._serial = serial.Serial(
            port=device,
            baudrate=baudrate,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=timeout,
            dsrdtr=False,
            rtscts=False,
            xonxoff=False,
        )
        self._serial.dtr = False
        self._serial.rts = False

    def write(self, data: bytes) -> int:
        return self._serial.write(data)

    def read(self, size: int) -> bytes:
        return self._serial.read(size)

    def reset_input_buffer(self) -> None:
        self._serial.reset_input_buffer()

    def flush(self) -> None:
        self._serial.flush()

    def close(self) -> None:
        self._serial.close()


class SerialEcu(ABC):
    def __init__(self, ecu_id: str, port: SerialPort) -> None:
        self.ecu_id = ecu_id
        self.port = port

    def close(self) -> None:
        self.port.close()

    @abstractmethod
    def read_once(self) -> dict[str, float]:
        ...
