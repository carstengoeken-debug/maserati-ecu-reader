# Maserati ECU Reader

Python-Werkzeug zur parallelen, synchronisierten Auslesung von zwei ECUs über CH340-KKL-USB-Adapter mit Kurvendarstellung und JSONL-Protokollierung.

## Funktionen

- Zwei unabhängige ECU-Kanäle
- Synchronisierte Parallelabfrage über eine gemeinsame Startbarriere
- Live-Kurvendarstellung mit tkinter
- Simulator für zwei Magneti-Marelli-IAW04C/40-ECUs
- Read-only-Serielltreiber auf Basis des IAW-04K.P8-Protokolls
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

Beide Steuergeräte sind als **Magneti Marelli IAW04C/40** identifiziert. Der Read-only-Treiber verwendet das von IAW Scan 3 bestätigte **IAW-04K.P8-Profil** mit CH340/KKL 409.1 und 7680 Baud. Er liest Identifikation und Live-Daten und protokolliert zusätzlich die Rohbytes. Aktivtests, Anpassungen und das Löschen von Fehlercodes sind nicht enthalten.

Zuerst eine ECU testen und die Verkabelung prüfen; nicht beide Kabel gleichzeitig an denselben Diagnosibus klemmen.

Einzelner Port für den ersten Read-only-Test:

```bash
python -m maserati_ecu_reader --port COM3 --headless --cycles 5 --log-file logs/single.jsonl
python -m maserati_ecu_reader --analyze logs/single.jsonl
```

Danach zwei ECUs mit zwei Ports:

```bash
python -m maserati_ecu_reader --port-a COM3 --port-b COM4 --headless --cycles 10 --log-file logs/real.jsonl
python -m maserati_ecu_reader --analyze logs/real.jsonl
```

Ohne `--headless` startet die Kurvenoberfläche. Die COM-Ports sind beispielsweise unter Windows `COM3` und `COM4`; unter Linux typischerweise `/dev/ttyUSB0` und `/dev/ttyUSB1`.
