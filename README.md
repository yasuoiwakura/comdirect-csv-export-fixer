# comdirect-csv-export-fixer

comdirect-CSV-Exporte nutzen eine einzige Spalte für mehrere Werte. Dieses
Skript teilt `Buchungstext` in `Name`, `Verwendungszweck`, `IBAN` und `BIC` auf
und schreibt eine saubere CSV daneben.

## Nutzung

Datei(en) auf `fix-csv.bat` ziehen oder in CMD:

```bat
fix-csv.bat "localdata\export.csv"
```

Alternativ direkt mit Python:

```bat
python fix_csv.py "localdata\export.csv"
```

Ergebnis: `localdata\export_fixed.csv`

Ausgabespalten:

```text
Buchungstag;Wertstellung (Valuta);Vorgang;Name;Verwendungszweck;IBAN;BIC;Umsatz in EUR
```

Die Datumsspalten werden als ISO 8601 (`YYYY-MM-DD`) ausgegeben, z. B.
`2025-12-31`.

Die Originaldatei wird nicht verändert. Es werden keine externen Pakete und
kein `.venv` benötigt (Python 3.10+).
