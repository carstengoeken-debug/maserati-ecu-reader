from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Protocol


class ProtocolNotAvailableError(RuntimeError):
    pass


class EcuProtocol(Protocol):
    ecu_id: str

    def read_once(self) -> dict[str, float]:
        ...


class SerialPort(Protocol):
    def write(self, data: bytes) -> int:
        ...

    def read(self, size: int) -> bytes:
        ...

    def close(self) -> None:
        ...


class PyserialPort:
    def __init__(self, device: str, baudrate: int = 9600, timeout: float = 0.1) -> None:
        import serial

        self._serial = serial.Serial(port=device, baudrate=baudrate, timeout=timeout)

    def write(self, data: bytes) -> int:
        return self._serial.write(data)

    def read(self, size: int) -> bytes:
        return self._serial.read(size)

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


class IAW04CSerialEcu(SerialEcu):
    def read_once(self) -> dict[str, float]:
        raise ProtocolNotAvailableError(
            "IAW04C/40 protocol is not available; provide a protocol driver before real serial use."
        )
