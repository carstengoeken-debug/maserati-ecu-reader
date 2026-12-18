from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any


def _as_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _event_timestamp(event: dict[str, Any]) -> float | None:
    return _as_float(event.get("recorded_at", event.get("timestamp")))


def analyze_log(path: str | Path) -> dict[str, Any]:
    log_path = Path(path)
    readings: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    malformed_lines = 0
    session_starts = 0
    session_ends = 0
    with log_path.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                malformed_lines += 1
                continue
            if not isinstance(event, dict):
                malformed_lines += 1
                continue
            event_type = event.get("event")
            if event_type == "reading":
                readings.append(event)
            elif event_type == "error":
                errors.append(event)
            elif event_type == "session_start":
                session_starts += 1
            elif event_type == "session_end":
                session_ends += 1
    report: dict[str, Any] = {
        "log_file": str(log_path),
        "readings": len(readings),
        "errors": len(errors),
        "malformed_lines": malformed_lines,
        "session_starts": session_starts,
        "session_ends": session_ends,
        "error_messages": [str(error.get("error", "")) for error in errors[-10:]],
    }
    if not readings:
        report["recommendations"] = [
            "No readings found; check the logging configuration and ECU connections."
        ]
        return report
    timestamps = [
        timestamp
        for reading in readings
        if (timestamp := _event_timestamp(reading)) is not None
    ]
    duration = max(timestamps) - min(timestamps) if len(timestamps) > 1 else 0.0
    sample_rate = (len(readings) - 1) / duration if duration > 0 else 0.0
    start_spreads: list[float] = []
    finish_spreads: list[float] = []
    latencies: list[float] = []
    occurrences: dict[str, int] = {}
    values: dict[str, dict[str, list[float]]] = {}
    for reading in readings:
        ecus = reading.get("ecus", [])
        if not isinstance(ecus, list):
            continue
        starts = [
            _as_float(ecu.get("started_at"))
            for ecu in ecus
            if isinstance(ecu, dict)
        ]
        finishes = [
            _as_float(ecu.get("finished_at"))
            for ecu in ecus
            if isinstance(ecu, dict)
        ]
        starts = [value for value in starts if value is not None]
        finishes = [value for value in finishes if value is not None]
        if len(starts) == 2:
            start_spreads.append((max(starts) - min(starts)) * 1000.0)
        if len(finishes) == 2:
            finish_spreads.append((max(finishes) - min(finishes)) * 1000.0)
        for ecu in ecus:
            if not isinstance(ecu, dict):
                continue
            ecu_id = str(ecu.get("ecu_id", "unknown"))
            occurrences[ecu_id] = occurrences.get(ecu_id, 0) + 1
            started = _as_float(ecu.get("started_at"))
            finished = _as_float(ecu.get("finished_at"))
            if started is not None and finished is not None:
                latencies.append((finished - started) * 1000.0)
            ecu_values = ecu.get("values", {})
            if not isinstance(ecu_values, dict):
                continue
            for name, raw_value in ecu_values.items():
                value = _as_float(raw_value)
                if value is not None:
                    values.setdefault(ecu_id, {}).setdefault(str(name), []).append(value)
    parameters = sorted({name for ecu_values in values.values() for name in ecu_values})
    ecu_reports: dict[str, Any] = {}
    for ecu_id in sorted(occurrences):
        parameter_reports: dict[str, Any] = {}
        for parameter in parameters:
            parameter_values = values.get(ecu_id, {}).get(parameter, [])
            if not parameter_values:
                parameter_reports[parameter] = {
                    "count": 0,
                    "missing": occurrences[ecu_id],
                }
                continue
            parameter_reports[parameter] = {
                "count": len(parameter_values),
                "missing": occurrences[ecu_id] - len(parameter_values),
                "min": min(parameter_values),
                "max": max(parameter_values),
                "mean": statistics.fmean(parameter_values),
                "stddev": statistics.pstdev(parameter_values) if len(parameter_values) > 1 else 0.0,
            }
        ecu_reports[ecu_id] = {
            "occurrences": occurrences[ecu_id],
            "parameters": parameter_reports,
        }
    sync_report = {
        "mean_start_spread_ms": statistics.fmean(start_spreads) if start_spreads else None,
        "max_start_spread_ms": max(start_spreads) if start_spreads else None,
        "mean_finish_spread_ms": statistics.fmean(finish_spreads) if finish_spreads else None,
        "max_finish_spread_ms": max(finish_spreads) if finish_spreads else None,
        "mean_read_latency_ms": statistics.fmean(latencies) if latencies else None,
    }
    report.update(
        {
            "duration_seconds": duration,
            "sample_rate_hz": sample_rate,
            "sync": sync_report,
            "ecus": ecu_reports,
        }
    )
    recommendations: list[str] = []
    if malformed_lines:
        recommendations.append(
            f"Review {malformed_lines} malformed log lines; the log writer may have been interrupted."
        )
    if errors:
        recommendations.append(
            f"Review {len(errors)} logged errors; check serial connections and protocol timeouts."
        )
    if duration > 0 and sample_rate < 5.0:
        recommendations.append(
            "The sample rate is below 5 Hz; reduce the polling interval or processing overhead."
        )
    max_finish_spread = sync_report["max_finish_spread_ms"]
    if max_finish_spread is not None and max_finish_spread > 50.0:
        recommendations.append(
            "The synchronization spread exceeds 50 ms; review the barrier and serial timeout settings."
        )
    missing = sum(
        parameter["missing"]
        for ecu_report in ecu_reports.values()
        for parameter in ecu_report["parameters"].values()
    )
    if missing:
        recommendations.append(
            f"Detected {missing} missing parameter values; review decoder coverage for IAW04C/40."
        )
    if not recommendations:
        recommendations.append("No obvious logging or synchronization issues detected.")
    report["recommendations"] = recommendations
    return report


def _format(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def format_report(report: dict[str, Any]) -> str:
    lines = [
        "# ECU Log Analysis",
        "",
        f"- Log: `{report['log_file']}`",
        f"- Readings: {report['readings']}",
        f"- Errors: {report['errors']}",
        f"- Malformed lines: {report['malformed_lines']}",
    ]
    if report.get("duration_seconds") is not None:
        lines.append(f"- Duration: {report['duration_seconds']:.3f} s")
        lines.append(f"- Sample rate: {report['sample_rate_hz']:.3f} Hz")
    if report.get("error_messages"):
        lines.extend(["", "## Recent errors", ""])
        lines.extend(f"- {message}" for message in report["error_messages"])
    sync = report.get("sync")
    if sync:
        lines.extend(
            [
                "",
                "## Synchronization",
                "",
                f"- Mean start spread: {_format(sync.get('mean_start_spread_ms'))} ms",
                f"- Max start spread: {_format(sync.get('max_start_spread_ms'))} ms",
                f"- Mean finish spread: {_format(sync.get('mean_finish_spread_ms'))} ms",
                f"- Max finish spread: {_format(sync.get('max_finish_spread_ms'))} ms",
                f"- Mean read latency: {_format(sync.get('mean_read_latency_ms'))} ms",
            ]
        )
    for ecu_id, ecu_report in report.get("ecus", {}).items():
        lines.extend(
            [
                "",
                f"## {ecu_id}",
                "",
                "| Parameter | Count | Missing | Min | Max | Mean | StdDev |",
                "|---|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for parameter, stats in ecu_report["parameters"].items():
            lines.append(
                f"| {parameter} | {stats['count']} | {stats['missing']} | "
                f"{_format(stats.get('min'))} | {_format(stats.get('max'))} | "
                f"{_format(stats.get('mean'))} | {_format(stats.get('stddev'))} |"
            )
    lines.extend(["", "## Improvement suggestions", ""])
    lines.extend(f"- {item}" for item in report.get("recommendations", []))
    return "\n".join(lines) + "\n"
