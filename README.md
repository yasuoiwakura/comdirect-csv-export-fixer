# comdirect-csv-export-fixer

comdirect-CSV-Exporte nutzen eine einzige Spalte für mehrere Werte. Dieses
Skript teilt `Buchungstext` in `Name`, `Verwendungszweck`, `IBAN` und `BIC` auf
und schreibt eine saubere CSV sowie eine XLSX daneben.

## Setup

Einmalig im Projektordner:

```bat
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

`fix-csv.bat` nutzt `.venv` automatisch, sofern vorhanden.

## Nutzung

Datei(en) auf `fix-csv.bat` ziehen oder in CMD:

```bat
fix-csv.bat "localdata\export.csv"
```

Alternativ direkt mit Python:

```bat
.venv\Scripts\python fix_csv.py "localdata\export.csv"
```

Ergebnisse:

- `localdata\export_fixed.csv` – Semikolon, Datum als ISO `YYYY-MM-DD`
- `localdata\export_fixed.xlsx` – echte Datums- und Zahlenzellen

Die XLSX enthält drei Sheets:

- `Daten`: Umsätze mit Excel-Datum (`TT.MM.JJJJ`), Spalte `Kategorie` mit
  Dropdown, numerischem Betrag in Euro-Anzeige (`... €`) und Zeilenumbruch im
  `Verwendungszweck`
- `Pivot`: aggregiert nach `Name`, mit `Summe Betrag` in Euro-Anzeige und
  `# TX` (Anzahl der Umsätze), sortiert, mit Gesamtzeile
- `Kategorien`: editierbare Liste für das Dropdown in `Daten!D2:D154`

Die CSV kann keine Datenüberprüfung enthalten. Die Originaldatei wird nicht
verändert. Benötigt Python 3.10+ und `openpyxl`.
