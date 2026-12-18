# Maserati ECU Reader

Python-Werkzeug zur parallelen, synchronisierten Auslesung von zwei ECUs über CH340-KKL-USB-Adapter mit Kurvendarstellung.

## Funktionen

- Zwei unabhängige ECU-Kanäle
- Synchronisierte Parallelabfrage über eine gemeinsame Startbarriere
- Live-Kurvendarstellung mit tkinter
- Simulator für zwei Magneti-Marelli-IAW04C/40-ECUs

## Installation

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
```

## Simulator starten

```bash
python -m maserati_ecu_reader --simulate
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Reale ECUs

Beide Steuergeräte sind als **Magneti Marelli IAW04C/40** identifiziert. Für diesen Typ ist kein öffentliches Diagnoseprotokoll bekannt. Der reale serielle Treiber ist daher noch nicht implementiert; `--port-a` und `--port-b` werden deshalb mit einer klaren Fehlermeldung abgelehnt. Die Protokoll-Schnittstelle befindet sich in `maserati_ecu_reader/protocol.py`.
