# comdirect-csv-export-fixer

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Lizenz](https://img.shields.io/badge/Lizenz-MIT-green)
![Ausgabe](https://img.shields.io/badge/Ausgabe-CSV%20%7C%20XLSX-brightgreen)
![Plattform](https://img.shields.io/badge/Plattform-Windows-0078D4?logo=windows&logoColor=white)

**ComDirect-CSV-Exporte automatisch aufbereiten: die kombinierte
`Buchungstext`-Spalte in Name, Verwendungszweck, IBAN und BIC aufteilen – als
saubere CSV und Excel-XLSX mit echten Datums-/Zahlenwerten,
Kategorie-Dropdown und Pivot-Auswertung.**

## Das Problem mit dem ComDirect-Export

ComDirect exportiert Umsätze als semikolongetrennte CSV. Die eigentlichen
Buchungsdaten stecken dabei in einer einzigen Spalte `Buchungstext`, vermischt
mit Markern:

```text
Auftraggeber: … Kto/IBAN: … BLZ/BIC: … Buchungstext: … Ref. …
```

Dazu kommen ein Vorspann vor der Kopfzeile, Leerzeilen, cp1252-Kodierung sowie
deutsche Datums- und Betragsformate. Für Excel, GridCraft, pandas oder eine
ETL-Pipeline ist das ohne manuelle Nacharbeit kaum brauchbar: Spalten müssen
getrennt, Datums- und Zahlenwerte erkannt und die Daten für Auswertungen
aggregiert werden.

## Was dieses Skript löst

- Liest ComDirect-CSV-Exporte mit Semikolon und cp1252 oder UTF-8.
- Entfernt Vorspann und Leerzeilen.
- Trennt `Buchungstext` in `Name`, `Verwendungszweck`, `IBAN` und `BIC`.
- Schreibt eine bereinigte CSV **und** eine typisierte Excel-Datei.
- Liefert echte Datums- und Zahlenzellen statt Text für Excel und GridCraft.
- Formatiert Beträge als Euro und aktiviert den Zeilenumbruch im
  Verwendungszweck.
- Ergänzt eine leere `Kategorie`-Spalte mit Dropdown.
- Erstellt eine Pivot-Auswertung nach `Name` mit Summe und Anzahl der Umsätze.
- Lässt die Originaldatei unverändert.

## Quick Start

Voraussetzungen: Windows und Python 3.10+.

```bat
setup.bat
fix-csv.bat "localdata\export.csv"
```

`setup.bat` legt `.venv` an und installiert `openpyxl` aus
`requirements.txt`. Der Schritt ist idempotent und kann erneut ausgeführt
werden. Manuell geht es auch:

```bat
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
fix-csv.bat "localdata\export.csv"
```

Alternativ per Drag-and-drop: eine oder mehrere `.csv`-Dateien auf
`fix-csv.bat` ziehen. Das Skript kann auch direkt aufgerufen werden:

```bat
.venv\Scripts\python fix_csv.py "localdata\export.csv"
```

## Ausgabe

Für `localdata\export.csv` entstehen:

| Datei | Inhalt |
| --- | --- |
| `export_fixed.csv` | Semikolon, ISO-Datum (`YYYY-MM-DD`), deutsche Beträge |
| `export_fixed.xlsx` | Typisierte Excel-Datei mit drei Sheets |

Die XLSX enthält:

- `Daten` – Umsätze mit echtem Excel-Datum, Euro-Beträgen, `Kategorie`-Dropdown
  und umgebrochenem `Verwendungszweck`.
- `Pivot` – Aggregation nach `Name` mit `Summe Betrag` und `# TX` (Anzahl der
  Umsätze), inklusive Gesamtzeile.
- `Kategorien` – editierbare Werteliste für das Dropdown in `Daten!D2:D154`.

Die CSV enthält keine Formatierung und keine Datenüberprüfung; diese Features
gibt es nur in der XLSX.

## Spalten

```text
Buchungstag;Wertstellung (Valuta);Vorgang;Kategorie;Name;Verwendungszweck;IBAN;BIC;Umsatz in EUR
```

`Kategorie` ist zunächst leer. Die Auswahlliste lässt sich im Sheet
`Kategorien` erweitern; die Datenüberprüfung übernimmt neue Werte automatisch.
Beim erneuten Erzeugen der XLSX werden die Startwerte aus `KATEGORIEN` in
`fix_csv.py` verwendet.

## Grenzen

- Bei Lastschriften enthält der ComDirect-Export keine IBAN/BIC; die Spalten
  bleiben dort leer.
- `Ref.` und der ComDirect-Vorspann werden bewusst nicht übernommen.
- Das `Pivot`-Sheet ist eine statische Aggregation als Werte, keine
  interaktive Excel-PivotTable.
- Das Format ist auf ComDirect-Exporte ausgelegt, nicht auf andere Banken.
- Echte Exporte gehören nach `localdata/` (bereits in `.gitignore`) und werden
  nicht versioniert.

## Projektstruktur

| Datei | Zweck |
| --- | --- |
| `fix_csv.py` | Einlesen, transformieren, CSV und XLSX schreiben |
| `fix-csv.bat` | Drag-and-drop- und CMD-Einstieg unter Windows |
| `setup.bat` | Legt `.venv` an und installiert die Abhängigkeiten |
| `requirements.txt` | Externe Abhängigkeit (`openpyxl`) |
| `SPEC.md` | Kurze Spezifikation und Akzeptanzkriterien |
| `AGENTS.md` | Projektregeln, u. a. keine Git-Schreibbefehle |
| `localdata/` | Lokale Exporte, nicht versioniert |

## Entwicklung prüfen

```bat
.venv\Scripts\python fix_csv.py "localdata\export.csv"
```

Ein erfolgreicher Lauf meldet die Anzahl der verarbeiteten Zeilen und die
erzeugten Dateien.

## Stichworte

`comdirect` · `comdirect-csv` · `csv-export` · `csv-fixer` ·
`buchungstext-aufteilen` · `iban-bic` · `xlsx` · `openpyxl` · `excel` ·
`pivot` · `etl` · `datenanalyse` · `python` · `windows`

## Lizenz

[MIT](LICENSE)
