"""comdirect CSV export fixer (MVP).

Reads a comdirect CSV export and writes a clean CSV plus an XLSX next to it.
The combined ``Buchungstext`` column is split into name, purpose, IBAN and BIC.
The CSV uses ISO dates; the XLSX contains real date and number cells and a
second sheet with an aggregated pivot summary. With ``--csv-only`` the script
writes only the CSV and needs nothing beyond the standard library. The original
file is never modified.
"""

from __future__ import annotations

import argparse
import codecs
import csv
import io
import os
import re
import sys
import tempfile
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

SUFFIX = "_fixed"
MISSING_OPENPYXL = (
    "openpyxl fehlt. Bitte setup.bat ausführen oder fix-csv-lite.bat "
    "für CSV-only verwenden."
)
EURO_FORMAT = '#,##0.00 "€"'
KATEGORIEN = (
    "Arzt",
    "Energie",
    "Kommunikation",
    "Miete/BK",
    "Spende",
    "Steuerberater",
    "Versicherung",
    "Zinsen",
    "_Privat",
    "_andere",
)
OUTPUT_HEADER = [
    "Buchungstag",
    "Wertstellung (Valuta)",
    "Vorgang",
    "Kategorie",
    "Name",
    "Verwendungszweck",
    "IBAN",
    "BIC",
    "Umsatz in EUR",
]

_DATE_RE = re.compile(r"^\d{2}\.\d{2}\.\d{4}$")
_NAME_RE = re.compile(
    r"(?:Auftraggeber|Empfänger):\s*(.*?)"
    r"(?=\s*(?:Kto/IBAN|BLZ/BIC|Buchungstext|Ref\.)|$)",
    re.DOTALL,
)
_PURPOSE_RE = re.compile(r"Buchungstext:\s*(.*?)(?=\s*Ref\.|$)", re.DOTALL)
_IBAN_RE = re.compile(
    r"(?:Kto/)?IBAN:\s*([A-Z]{2}\d{2}[A-Z0-9 ]{10,30}?)"
    r"(?=\s*(?:BLZ/BIC|Buchungstext|Ref\.)|$)",
    re.DOTALL,
)
_BIC_RE = re.compile(r"BLZ/BIC:\s*([A-Z0-9]{8,11})(?=\s|$)")


def _decode(raw: bytes) -> tuple[str, str]:
    if raw.startswith(codecs.BOM_UTF8):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252"), "cp1252"


def _search(pattern: re.Pattern[str], text: str) -> str:
    match = pattern.search(text)
    return match.group(1).strip() if match else ""


def _to_iso_date(value: str) -> str:
    text = value.strip()
    if not text:
        return ""
    try:
        return datetime.strptime(text, "%d.%m.%Y").date().isoformat()
    except ValueError:
        raise ValueError(f"Ungültiges Datum: {text!r}") from None


def _parse_amount(value: str) -> Decimal:
    text = value.strip().replace(" ", "")
    if not text:
        raise ValueError("Betrag fehlt")
    try:
        return Decimal(text.replace(".", "").replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"Ungültiger Betrag: {value!r}") from None


def split_buchungstext(value: str) -> tuple[str, str, str, str]:
    """Return name, purpose, IBAN and BIC from one combined cell."""

    text = value.strip()
    name = _search(_NAME_RE, text)
    purpose = _search(_PURPOSE_RE, text)
    iban = _search(_IBAN_RE, text).replace(" ", "")
    bic = _search(_BIC_RE, text)
    if text and not any((name, purpose, iban, bic)):
        purpose = text
    return name, purpose, iban, bic


def read_export(path: Path) -> tuple[list[list[str]], str]:
    raw = path.read_bytes()
    if not raw.strip():
        raise ValueError("Datei ist leer")

    text, encoding = _decode(raw)
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=";"))

    header_index = next(
        (
            index
            for index, row in enumerate(rows)
            if row and row[0].strip() == "Buchungstag"
        ),
        None,
    )
    if header_index is None:
        raise ValueError("Kopfzeile mit 'Buchungstag' nicht gefunden")

    output_rows: list[list[str]] = []
    for row in rows[header_index + 1 :]:
        if len(row) < 5 or not _DATE_RE.fullmatch(row[0].strip()):
            continue
        name, purpose, iban, bic = split_buchungstext(row[3])
        output_rows.append(
            [
                _to_iso_date(row[0]),
                _to_iso_date(row[1]),
                row[2].strip(),
                "",
                name,
                purpose,
                iban,
                bic,
                row[4].strip(),
            ]
        )

    if not output_rows:
        raise ValueError("Keine Umsatzzeilen gefunden")
    return output_rows, encoding


def write_export(input_path: Path, rows: list[list[str]], encoding: str) -> Path:
    output_path = input_path.with_name(
        f"{input_path.stem}{SUFFIX}{input_path.suffix}"
    )
    if output_path.resolve() == input_path.resolve():
        raise ValueError("Ausgabedatei würde die Eingabedatei überschreiben")

    fd, temporary_path = tempfile.mkstemp(
        prefix=f".{output_path.name}.", suffix=".tmp", dir=input_path.parent
    )
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="") as handle:
            writer = csv.writer(handle, delimiter=";", lineterminator="\r\n")
            writer.writerow(OUTPUT_HEADER)
            writer.writerows(rows)
        os.replace(temporary_path, output_path)
    except BaseException:
        try:
            os.unlink(temporary_path)
        except OSError:
            pass
        raise
    return output_path


def write_xlsx(path: Path, rows: list[list[str]]) -> Path:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
        from openpyxl.utils import get_column_letter
        from openpyxl.workbook.defined_name import DefinedName
        from openpyxl.worksheet.datavalidation import DataValidation
    except ImportError as exc:
        raise RuntimeError(MISSING_OPENPYXL) from exc

    workbook = Workbook()
    data_sheet = workbook.active
    data_sheet.title = "Daten"
    data_sheet.append(OUTPUT_HEADER)

    for row_number, row in enumerate(rows, start=2):
        data_sheet.append(
            [
                date.fromisoformat(row[0]),
                date.fromisoformat(row[1]) if row[1] else None,
                row[2],
                row[3],
                row[4],
                row[5],
                row[6],
                row[7],
                float(_parse_amount(row[8])),
            ]
        )
        # openpyxl doesn't auto-fit wrapped rows, so reserve enough height.
        line_count = max(1, (len(row[5]) + 49) // 50)
        if line_count > 1:
            data_sheet.row_dimensions[row_number].height = 15 * line_count

    header_font = Font(bold=True)
    for cell in data_sheet[1]:
        cell.font = header_font
    data_sheet.freeze_panes = "A2"
    data_sheet.auto_filter.ref = data_sheet.dimensions
    for cells in data_sheet.iter_rows(min_row=2, max_col=9):
        cells[0].number_format = "DD.MM.YYYY"
        cells[1].number_format = "DD.MM.YYYY"
        cells[5].alignment = Alignment(wrap_text=True, vertical="top")
        cells[8].number_format = EURO_FORMAT
    for index, width in enumerate((12, 12, 24, 16, 34, 60, 26, 14, 14), start=1):
        data_sheet.column_dimensions[get_column_letter(index)].width = width

    group_totals: dict[str, Decimal] = {}
    group_counts: dict[str, int] = {}
    for row in rows:
        name = row[4]
        group_totals[name] = group_totals.get(name, Decimal("0")) + _parse_amount(
            row[8]
        )
        group_counts[name] = group_counts.get(name, 0) + 1

    pivot_sheet = workbook.create_sheet("Pivot")
    pivot_sheet.append(["Name", "Summe Betrag", "# TX"])
    for cell in pivot_sheet[1]:
        cell.font = header_font

    for name in sorted(group_totals, key=str.casefold):
        pivot_sheet.append(
            [name, float(group_totals[name]), group_counts[name]]
        )

    last_data_row = 1 + len(group_totals)
    total_row = last_data_row + 1
    pivot_sheet.append(
        [
            "Gesamt",
            float(sum(group_totals.values(), Decimal("0"))),
            sum(group_counts.values()),
        ]
    )
    for cell in pivot_sheet[total_row]:
        cell.font = header_font

    pivot_sheet.freeze_panes = "A2"
    pivot_sheet.auto_filter.ref = f"A1:C{last_data_row}"
    for cells in pivot_sheet.iter_rows(
        min_row=2, max_row=last_data_row, min_col=2, max_col=2
    ):
        cells[0].number_format = EURO_FORMAT
    for cells in pivot_sheet.iter_rows(
        min_row=2, max_row=last_data_row, min_col=3, max_col=3
    ):
        cells[0].number_format = "0"
    pivot_sheet.cell(row=total_row, column=2).number_format = EURO_FORMAT
    pivot_sheet.cell(row=total_row, column=3).number_format = "0"
    pivot_sheet.column_dimensions["A"].width = 34
    pivot_sheet.column_dimensions["B"].width = 16
    pivot_sheet.column_dimensions["C"].width = 10

    categories_sheet = workbook.create_sheet("Kategorien")
    categories_sheet.append(["Kategorie"])
    for category in KATEGORIEN:
        categories_sheet.append([category])
    for cell in categories_sheet[1]:
        cell.font = header_font
    categories_sheet.freeze_panes = "A2"
    categories_sheet.column_dimensions["A"].width = 24

    workbook.defined_names.add(
        DefinedName(
            "KategorieListe",
            attr_text=(
                "OFFSET(Kategorien!$A$2,0,0,"
                "COUNTA(Kategorien!$A:$A)-1,1)"
            ),
        )
    )
    category_validation = DataValidation(
        type="list",
        formula1="KategorieListe",
        allow_blank=True,
        showErrorMessage=True,
        errorTitle="Ungültige Kategorie",
        error="Bitte einen Wert aus der Liste wählen.",
        showInputMessage=True,
        promptTitle="Kategorie",
        prompt="Kategorie auswählen oder im Sheet Kategorien ergänzen.",
    )
    data_sheet.add_data_validation(category_validation)
    category_validation.add(f"D2:D{data_sheet.max_row}")

    fd, temporary_path = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    os.close(fd)
    try:
        workbook.save(temporary_path)
        os.replace(temporary_path, path)
    except BaseException:
        try:
            os.unlink(temporary_path)
        except OSError:
            pass
        raise
    return path


def _openpyxl_available() -> bool:
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        return False
    return True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fix_csv.py",
        description=(
            "comdirect-CSV-Exporte aufbereiten: Buchungstext in Name, "
            "Verwendungszweck, IBAN und BIC aufteilen."
        ),
    )
    parser.add_argument(
        "files",
        nargs="+",
        metavar="CSV",
        help="Eine oder mehrere zu verarbeitende .csv-Dateien.",
    )
    parser.add_argument(
        "--csv-only",
        action="store_true",
        help="Nur CSV schreiben; kein openpyxl und kein .venv nötig.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not args.csv_only and not _openpyxl_available():
        print(f"FEHLER: {MISSING_OPENPYXL}", file=sys.stderr)
        return 1

    failures = 0
    for argument in args.files:
        path = Path(argument)
        try:
            if path.suffix.casefold() != ".csv":
                raise ValueError("Nur .csv-Dateien werden verarbeitet")
            rows, encoding = read_export(path)
            csv_path = write_export(path, rows, encoding)
            xlsx_path = (
                None
                if args.csv_only
                else write_xlsx(csv_path.with_suffix(".xlsx"), rows)
            )
        except (OSError, ValueError, csv.Error, UnicodeError, RuntimeError) as exc:
            print(f"FEHLER {path}: {exc}", file=sys.stderr)
            failures += 1
        else:
            outputs = str(csv_path)
            if xlsx_path is not None:
                outputs += f", {xlsx_path}"
            mode = ", CSV-only" if args.csv_only else ""
            print(f"OK  {path} -> {outputs} ({len(rows)} Zeilen{mode})")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
