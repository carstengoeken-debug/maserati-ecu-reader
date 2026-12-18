# Maserati ECU Reader

Python-Werkzeug zur parallelen, synchronisierten Auslesung von zwei ECUs über CH340-KKL-USB-Adapter mit Kurvendarstellung und JSONL-Protokollierung.

## Funktionen

- Zwei unabhängige ECU-Kanäle
- Synchronisierte Parallelabfrage über eine gemeinsame Startbarriere
- Live-Kurvendarstellung mit tkinter
- Simulator für zwei Magneti-Marelli-IAW04C/40-ECUs
- Vollständige JSONL-Logs mit allen Parametern, Fehlern und Zeitstempeln
- Log-Analyse mit Statistik, Synchronisationswerten und Verbesserungsvorschlägen

## Installation

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
```

## Simulator mit GUI starten

```bash
python -m maserati_ecu_reader --simulate
```

## Headless Logs erstellen und analysieren

```bash
python -m maserati_ecu_reader --simulate --headless --cycles 20 --log-file logs/demo.jsonl
python -m maserati_ecu_reader --analyze logs/demo.jsonl
```

Ohne `--log-file` wird eine neue Datei unter `logs/` erstellt. Jeder Logeintrag enthält beide ECUs mit allen gelesenen Werten sowie Start- und Endzeitstempeln. Die Analyse zeigt unter anderem Sample Rate, Leselatenz, Synchronisationsabweichung, fehlende Parameter und konkrete Verbesserungsvorschläge.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Reale ECUs

Beide Steuergeräte sind als **Magneti Marelli IAW04C/40** identifiziert. Für diesen Typ ist kein öffentliches Diagnoseprotokoll bekannt. Der reale serielle Treiber ist daher noch nicht implementiert; `--port-a` und `--port-b` werden deshalb mit einer klaren Fehlermeldung abgelehnt. Die Protokoll-Schnittstelle befindet sich in `maserati_ecu_reader/protocol.py`.
