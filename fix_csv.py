"""comdirect CSV export fixer (MVP).

Reads a comdirect CSV export and writes a clean copy next to it. The combined
``Buchungstext`` column is split into name, purpose, IBAN and BIC, and dates are
written as ISO 8601 (YYYY-MM-DD). The original file is never modified. No
external dependencies.
"""

from __future__ import annotations

import codecs
import csv
import io
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

SUFFIX = "_fixed"
OUTPUT_HEADER = [
    "Buchungstag",
    "Wertstellung (Valuta)",
    "Vorgang",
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


def main(argv: list[str]) -> int:
    if not argv:
        print("Aufruf: fix_csv.py DATEI.csv [weitere.csv ...]", file=sys.stderr)
        return 2

    failures = 0
    for argument in argv:
        path = Path(argument)
        try:
            if path.suffix.casefold() != ".csv":
                raise ValueError("Nur .csv-Dateien werden verarbeitet")
            rows, encoding = read_export(path)
            output_path = write_export(path, rows, encoding)
        except (OSError, ValueError, csv.Error, UnicodeError) as exc:
            print(f"FEHLER {path}: {exc}", file=sys.stderr)
            failures += 1
        else:
            print(f"OK  {path} -> {output_path} ({len(rows)} Zeilen)")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
