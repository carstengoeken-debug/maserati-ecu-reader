from __future__ import annotations

import argparse

from .analysis import analyze_log, format_report
from .app import run_headless, run_simulation
from .logbook import default_log_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Synchronized dual-ECU reader with simulator")
    parser.add_argument("--simulate", action="store_true", help="Use two simulated IAW04C/40 ECUs")
    parser.add_argument("--headless", action="store_true", help="Run the simulator without a GUI")
    parser.add_argument("--cycles", type=int, default=10, help="Number of headless polling cycles")
    parser.add_argument("--interval", type=float, default=0.1, help="Delay between headless cycles")
    parser.add_argument("--log-file", help="JSONL log file")
    parser.add_argument("--analyze", metavar="LOGFILE", help="Analyze a JSONL log and exit")
    parser.add_argument("--port-a", help="Serial device for ECU A")
    parser.add_argument("--port-b", help="Serial device for ECU B")
    args = parser.parse_args()
    if args.analyze:
        print(format_report(analyze_log(args.analyze)), end="")
        return
    if args.port_a or args.port_b:
        if not args.port_a or not args.port_b:
            parser.error("--port-a and --port-b must be provided together")
        parser.error("Real IAW04C/40 serial protocol is not available yet; use --simulate")
    if not args.simulate:
        parser.error("Use --simulate to start the simulator; real IAW04C/40 protocol is not available")
    if args.headless:
        if args.cycles < 1:
            parser.error("--cycles must be at least 1")
        if args.interval < 0:
            parser.error("--interval must not be negative")
        log_path = args.log_file or default_log_path()
        run_headless(log_path, args.cycles, args.interval)
        print(f"Log written to {log_path}")
        print(f"Analyze with: python -m maserati_ecu_reader --analyze {log_path}")
        return
    log_path = args.log_file or default_log_path()
    print(f"Logging to {log_path}")
    try:
        run_simulation(log_path)
    except ImportError as exc:
        parser.error(f"Graphical interface is unavailable: {exc}")


if __name__ == "__main__":
    main()
