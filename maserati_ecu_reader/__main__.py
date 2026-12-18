from __future__ import annotations

import argparse

from .analysis import analyze_log, format_report
from .app import run_headless, run_real, run_simulation, run_single_real
from .logbook import default_log_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Synchronized dual-ECU reader with simulator")
    parser.add_argument("--simulate", action="store_true", help="Use two simulated IAW04C/40 ECUs")
    parser.add_argument("--headless", action="store_true", help="Run without a GUI")
    parser.add_argument("--cycles", type=int, default=10, help="Number of headless polling cycles")
    parser.add_argument("--interval", type=float, default=0.1, help="Delay between headless cycles")
    parser.add_argument("--log-file", help="JSONL log file")
    parser.add_argument("--analyze", metavar="LOGFILE", help="Analyze a JSONL log and exit")
    parser.add_argument("--port", help="Single serial device for a read-only test")
    parser.add_argument("--port-a", help="Serial device for ECU A")
    parser.add_argument("--port-b", help="Serial device for ECU B")
    args = parser.parse_args()
    if args.analyze:
        print(format_report(analyze_log(args.analyze)), end="")
        return
    if args.headless:
        if args.cycles < 1:
            parser.error("--cycles must be at least 1")
        if args.interval < 0:
            parser.error("--interval must not be negative")
    if args.port:
        if args.simulate or args.port_a or args.port_b:
            parser.error("--port cannot be combined with --simulate, --port-a or --port-b")
        if not args.headless:
            parser.error("--port currently requires --headless")
        log_path = args.log_file or default_log_path()
        print(f"Logging to {log_path}")
        try:
            run_single_real(args.port, log_path, args.cycles, args.interval)
        except ImportError as exc:
            parser.error(f"Missing serial dependency: {exc}")
        except Exception as exc:
            parser.error(str(exc))
        print(f"Log written to {log_path}")
        print(f"Analyze with: python -m maserati_ecu_reader --analyze {log_path}")
        return
    if args.port_a or args.port_b:
        if not args.port_a or not args.port_b:
            parser.error("--port-a and --port-b must be provided together")
        if args.simulate:
            parser.error("--simulate cannot be combined with real serial ports")
        log_path = args.log_file or default_log_path()
        print(f"Logging to {log_path}")
        try:
            run_real(
                args.port_a,
                args.port_b,
                log_path,
                headless=args.headless,
                cycles=args.cycles,
                interval=args.interval,
            )
        except ImportError as exc:
            parser.error(f"Missing serial or GUI dependency: {exc}")
        except Exception as exc:
            parser.error(str(exc))
        if args.headless:
            print(f"Log written to {log_path}")
            print(f"Analyze with: python -m maserati_ecu_reader --analyze {log_path}")
        return
    if not args.simulate:
        parser.error("Use --simulate or provide --port-a and --port-b")
    log_path = args.log_file or default_log_path()
    if args.headless:
        run_headless(log_path, args.cycles, args.interval)
        print(f"Log written to {log_path}")
        print(f"Analyze with: python -m maserati_ecu_reader --analyze {log_path}")
        return
    print(f"Logging to {log_path}")
    try:
        run_simulation(log_path)
    except ImportError as exc:
        parser.error(f"Graphical interface is unavailable: {exc}")


if __name__ == "__main__":
    main()
