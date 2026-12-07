# Spezifikation (MVP)

**Status:** umgesetzt
**Stand:** 2026-12-07

## Ziel

Eine comdirect-CSV einlesen, die kombinierte Spalte `Buchungstext` in
`Name`, `Verwendungszweck`, `IBAN` und `BIC` aufteilen und eine saubere CSV
unter `<basename>_fixed.csv` daneben ablegen. Die Originaldatei bleibt
unverändert.

## Eingabe

- comdirect-CSV mit Semikolon und cp1252 (UTF-8 wird ebenfalls erkannt).
- Vorspann und Leerzeilen vor der Kopfzeile werden ignoriert.
- Datenzeilen beginnen mit einem Datum `TT.MM.JJJJ`.
- `Buchungstext` enthält Marker wie `Auftraggeber:`, `Empfänger:`,
  `Kto/IBAN:`, `BLZ/BIC:`, `Buchungstext:` und `Ref.`.

## Ausgabe

`<basename>_fixed.csv`, gleiche Kodierung, Semikolon, CRLF, Spalten:

```text
Buchungstag;Wertstellung (Valuta);Vorgang;Kategorie;Name;Verwendungszweck;IBAN;BIC;Umsatz in EUR
```

`Kategorie` wird leer ausgegeben und ist für die manuelle Pflege gedacht.

Datumsformat: ISO 8601 (`YYYY-MM-DD`), z. B. `2025-12-31`.

Im Vollmodus entsteht zusätzlich `<basename>_fixed.xlsx` mit drei Sheets:

- `Daten`: echte Datums- und Zahlenzellen, Datum angezeigt als `TT.MM.JJJJ`,
  Betrag als Zahl mit Euro-Anzeige (`... €`); `Verwendungszweck` mit
  aktiviertem Zeilenumbruch und angepasster Zeilenhöhe.
- `Pivot`: aggregiert nach `Name`, Spalten `Summe Betrag` (Euro-Anzeige) und
  `# TX` (Anzahl der aggregierten Zeilen), sortiert, mit Gesamtzeile. Es ist
  eine statische Aggregation als Werte, keine interaktive Excel-PivotTable.
- `Kategorien`: editierbare Werteliste für die Datenüberprüfung (Dropdown) in
  `Daten!D2:D154`.

## Regeln

- **R1** Nur Datenzeilen mit gültigem `Buchungstag` werden übernommen.
- **R2** `Name` kommt aus `Auftraggeber:` oder `Empfänger:`.
- **R3** `Verwendungszweck` kommt aus `Buchungstext:` bis vor `Ref.`.
- **R4** `IBAN` und `BIC` werden übernommen, wenn vorhanden; sonst leer.
- **R5** `Buchungstag` und `Wertstellung` werden von `TT.MM.JJJJ` nach
  `YYYY-MM-DD` konvertiert. Beträge bleiben als Wert unverändert; in der XLSX
  werden sie als Euro angezeigt. Die CSV enthält weiterhin reine Zahlen.
- **R6** Die Eingabedatei wird niemals überschrieben; geschrieben wird atomar.
- **R7** Für die XLSX-Ausgabe wird `openpyxl` aus `.venv` verwendet. Die
  CSV-Erzeugung selbst benötigt nur die Standardbibliothek.
- **R8** Im Vollmodus werden CSV und XLSX gemeinsam erzeugt; im CSV-only-Modus
  nur die CSV.
- **R9** Die Spalte `Kategorie` steht links von `Name` und bleibt leer.
- **R10** In der XLSX hat `Kategorie` eine Datenüberprüfung als Dropdown. Die
  Liste steht im Sheet `Kategorien` und ist dort editierbar; die Startwerte
  stehen in `fix_csv.py`. Die CSV hat keine Datenüberprüfung.
- **R11** `setup.bat` legt bei Bedarf `.venv` an und installiert
  `requirements.txt`; der Aufruf ist wiederholbar.
- **R12** `fix_csv.py --csv-only` und `fix-csv-lite.bat` erzeugen nur die CSV
  und funktionieren ohne `.venv` und ohne `openpyxl`.

## Akzeptanz

- Eine Testdatei mit Vorspann und gemischten Umsätzen wird vollständig
  verarbeitet; keine Datenzeile geht verloren.
- Datumsreihenfolge, Vorgänge, Beträge und Summe bleiben identisch; die CSV
  enthält ISO-Datumswerte.
- Die XLSX enthält echte Datums- und Zahlenzellen; Pivot-Summe und `# TX`
  stimmen mit Gesamtsumme und Zeilenanzahl überein.
- Das Dropdown in `Daten!D2:D154` bietet die Werte aus `Kategorien` an.
- `setup.bat` richtet `.venv` und `openpyxl` erfolgreich ein.
- `fix-csv-lite.bat` erzeugt ohne `.venv` ausschließlich die CSV.
- `fix-csv.bat` verarbeitet per Drag-and-drop eine oder mehrere `.csv`-Dateien.

## Bewusst weggelassen

- comdirect-Vorspann und `Ref.` werden nicht in die Ausgabe übernommen.
- Keine Umformatierung von Betrag oder Währung.
- Keine generische Unterstützung anderer Bankformate.
