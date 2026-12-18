from __future__ import annotations

import argparse

from .app import run_simulation


def main() -> None:
    parser = argparse.ArgumentParser(description="Synchronized dual-ECU reader with simulator")
    parser.add_argument("--simulate", action="store_true", help="Use two simulated IAW04C/40 ECUs")
    parser.add_argument("--port-a", help="Serial device for ECU A")
    parser.add_argument("--port-b", help="Serial device for ECU B")
    args = parser.parse_args()
    if args.port_a or args.port_b:
        if not args.port_a or not args.port_b:
            parser.error("--port-a and --port-b must be provided together")
        parser.error("Real IAW04C/40 serial protocol is not available yet; use --simulate")
    if not args.simulate:
        parser.error("Use --simulate to start the simulator; real IAW04C/40 protocol is not available")
    try:
        run_simulation()
    except ImportError as exc:
        parser.error(f"Graphical interface is unavailable: {exc}")


if __name__ == "__main__":
    main()
