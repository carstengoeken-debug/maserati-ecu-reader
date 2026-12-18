from __future__ import annotations

import threading
import time
from pathlib import Path

from .curves import CurveStore
from .iaw04c import IAW04CSerialEcu
from .logbook import JsonlLogger
from .models import DualReading, EcuReading
from .polling import SynchronizedDualPoller
from .protocol import PyserialPort
from .simulator import SimulatedEcu


class CurveApp:
    def __init__(
        self,
        poller: SynchronizedDualPoller,
        store: CurveStore,
        logger: JsonlLogger | None = None,
    ) -> None:
        import tkinter as tk

        self.poller = poller
        self.store = store
        self.logger = logger
        self.root = tk.Tk()
        self.root.title("Maserati Dual ECU Reader")
        self.canvas = tk.Canvas(self.root, width=900, height=420, bg="white")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.status = tk.Label(self.root, text="Starting synchronized polling...")
        self.status.pack(fill=tk.X)
        self._stop = threading.Event()
        self._error: str | None = None
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        threading.Thread(target=self._poll_loop, daemon=True).start()
        self.root.after(100, self._draw)

    def _poll_loop(self) -> None:
        while not self._stop.is_set():
            try:
                reading = self.poller.poll_once()
                self.store.append(reading)
                if self.logger is not None:
                    self.logger.log_reading(reading)
            except Exception as exc:
                self._error = str(exc)
                if self.logger is not None:
                    self.logger.log_error(exc)
                return
            self._stop.wait(0.1)

    def _draw(self) -> None:
        if self._stop.is_set():
            return
        self.canvas.delete("all")
        series = {ecu_id: self.store.series(ecu_id) for ecu_id in self.store.ecu_ids()}
        if series:
            self._draw_plot(series)
        else:
            self.canvas.create_text(450, 210, text="Waiting for synchronized data...")
        if self._error:
            self.status.config(text=f"Error: {self._error}")
        else:
            counts = ", ".join(f"{ecu_id}: {len(points)}" for ecu_id, points in series.items())
            self.status.config(text=f"{self.store.parameter} | {counts or 'no samples'}")
        self.root.after(100, self._draw)

    def _draw_plot(self, series: dict[str, list[tuple[float, float]]]) -> None:
        width = max(int(self.canvas.winfo_width()), 400)
        height = max(int(self.canvas.winfo_height()), 300)
        left, right, top, bottom = 60, width - 20, 20, height - 40
        points = [point for values in series.values() for point in values]
        if not points:
            return
        min_x = min(point[0] for point in points)
        max_x = max(point[0] for point in points)
        min_y = min(point[1] for point in points)
        max_y = max(point[1] for point in points)
        if max_x == min_x:
            max_x = min_x + 1.0
        if max_y == min_y:
            max_y = min_y + 1.0
        self.canvas.create_line(left, bottom, right, bottom, fill="black")
        self.canvas.create_line(left, top, left, bottom, fill="black")
        self.canvas.create_text(left, bottom + 20, text=f"{min_y:.2f}")
        self.canvas.create_text(left, top, text=f"{max_y:.2f}")
        colors = ("#d62728", "#1f77b4")
        for index, (ecu_id, values) in enumerate(series.items()):
            if len(values) < 2:
                continue
            coordinates: list[float] = []
            for x, y in values:
                px = left + (x - min_x) / (max_x - min_x) * (right - left)
                py = bottom - (y - min_y) / (max_y - min_y) * (bottom - top)
                coordinates.extend((px, py))
            color = colors[index % len(colors)]
            self.canvas.create_line(*coordinates, fill=color, width=2)
            self.canvas.create_text(right - 80, top + 20 + index * 20, text=ecu_id, fill=color)

    def close(self) -> None:
        self._stop.set()
        self.root.destroy()


def _run_headless(
    poller: SynchronizedDualPoller,
    logger: JsonlLogger,
    cycles: int,
    interval: float,
) -> None:
    for _ in range(cycles):
        try:
            reading = poller.poll_once()
        except Exception as exc:
            logger.log_error(exc)
        else:
            logger.log_reading(reading)
        time.sleep(interval)


def _run_gui(poller: SynchronizedDualPoller, logger: JsonlLogger) -> None:
    store = CurveStore("rpm")
    app = CurveApp(poller, store, logger)
    app.root.mainloop()


def run_simulation(log_file: str | Path) -> None:
    ecu_a = SimulatedEcu("ECU A", phase=0.0)
    ecu_b = SimulatedEcu("ECU B", phase=1.0)
    poller = SynchronizedDualPoller(ecu_a, ecu_b)
    logger: JsonlLogger | None = None
    try:
        logger = JsonlLogger(log_file, ("ECU A", "ECU B"), "simulator-gui")
        _run_gui(poller, logger)
    finally:
        poller.close()
        if logger is not None:
            logger.close()


def run_headless(log_file: str | Path, cycles: int = 10, interval: float = 0.1) -> None:
    ecu_a = SimulatedEcu("ECU A", phase=0.0)
    ecu_b = SimulatedEcu("ECU B", phase=1.0)
    poller = SynchronizedDualPoller(ecu_a, ecu_b)
    logger: JsonlLogger | None = None
    try:
        logger = JsonlLogger(log_file, ("ECU A", "ECU B"), "simulator-headless")
        _run_headless(poller, logger, cycles, interval)
    finally:
        poller.close()
        if logger is not None:
            logger.close()


def run_real(
    port_a: str,
    port_b: str,
    log_file: str | Path,
    headless: bool = False,
    cycles: int = 10,
    interval: float = 0.1,
) -> None:
    ecu_a: IAW04CSerialEcu | None = None
    ecu_b: IAW04CSerialEcu | None = None
    poller: SynchronizedDualPoller | None = None
    logger: JsonlLogger | None = None
    try:
        ecu_a = IAW04CSerialEcu("ECU A", PyserialPort(port_a))
        ecu_b = IAW04CSerialEcu("ECU B", PyserialPort(port_b))
        logger = JsonlLogger(log_file, ("ECU A", "ECU B"), "real-iaw04k")
        try:
            ecu_a.read_identification()
            ecu_b.read_identification()
        except Exception as exc:
            logger.log_error(exc)
            raise
        poller = SynchronizedDualPoller(ecu_a, ecu_b)
        if headless:
            _run_headless(poller, logger, cycles, interval)
        else:
            _run_gui(poller, logger)
    finally:
        if poller is not None:
            poller.close()
        if logger is not None:
            logger.close()
        if ecu_a is not None:
            ecu_a.close()
        if ecu_b is not None:
            ecu_b.close()


def run_single_real(port: str, log_file: str | Path, cycles: int = 10, interval: float = 0.1) -> None:
    ecu: IAW04CSerialEcu | None = None
    logger: JsonlLogger | None = None
    try:
        ecu = IAW04CSerialEcu("ECU A", PyserialPort(port))
        logger = JsonlLogger(log_file, ("ECU A",), "real-iaw04k-single")
        try:
            ecu.read_identification()
        except Exception as exc:
            logger.log_error(exc)
            raise
        for _ in range(cycles):
            try:
                started_at = time.monotonic()
                values = ecu.read_once()
                finished_at = time.monotonic()
                reading = EcuReading(ecu.ecu_id, values, started_at, finished_at)
                logger.log_reading(DualReading(time.monotonic(), (reading,)))
            except Exception as exc:
                logger.log_error(exc)
            time.sleep(interval)
    finally:
        if logger is not None:
            logger.close()
        if ecu is not None:
            ecu.close()
