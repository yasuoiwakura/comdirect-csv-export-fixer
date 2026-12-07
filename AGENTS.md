# Projektregeln

## Hart

- **NIEMALS Git-Schreibbefehle ausführen.** Kein `git add`, `commit`, `push`,
  `pull`, `fetch`, `merge`, `rebase`, `reset`, `restore`, `checkout`, `switch`,
  `stash`, `tag`, `clean` und keine schreibenden `branch`/`remote`/`config`-
  Befehle. Lesen (`status`, `log`, `diff`) ist okay. Commits macht der Mensch.
- **KISS.** Erst das Minimum lösen, keine generischen Frameworks oder Optionen
  auf Vorrat.
- Echte Daten bleiben in `localdata/` und werden nicht versioniert.
- `.md`-Dateien und `.bat`-Dateien enthalten keine persönlichen Daten: keine
  echten Dateinamen, Kontonummern, Namen, IBANs, BICs oder Beträge. Beispiele
  sind generisch (`export.csv`).
- Standardbibliothek zuerst. `.venv` und externe Pakete nur nach Freigabe.
  Freigegeben ist `openpyxl` für die XLSX-Ausgabe.
- Windows/CMD ist die Zielplattform; Pfade mit Leerzeichen müssen funktionieren.
- `SPEC.md` ist die kurze Source of Truth. Erst Spec ändern, dann Code.
