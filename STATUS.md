# Status gbrief

<!-- prozess:stand:anfang -->
| | |
|---|---|
| Version | **1.1.0** (`version.py`) |
| Nachweis | 25 Anforderungen: 24 mit Test, 1 von Hand, 0 ohne (Altbestand) |
| Ebenen | erfordernis `E`, nutzungsanforderung `NA`, systemanforderung `SWR` |
| Tests | die Zahl nennt der Lauf (`tools/prozess vorbedingungen`, CI), nicht diese Datei |
| Vorgehen | Stufe 2, Prozess v1.2.0 (`prozess.toml`) |
<!-- prozess:stand:ende -->

## Was läuft

Desktop-App, verteilt als `.deb` über GitHub-Releases (Workflow `build-deb.yml` bei Tag `v*`).

## Was nicht geprüft ist

Siehe `docs/nachweise.md` (Arten `durchsicht` und `offen`). Die Oberflächentests in
`tests/test_oberflaeche.py` brauchen eine grafische Sitzung und werden in der CI übersprungen; dort laufen
nur die Tests ohne Anzeige. Die Satz-Tests mit `latexmk` laufen nur, wenn TeX Live installiert ist.

## Offen

- Test mit Bildschirmleser (Orca), E-10.
- Feinere DIN-5008-Prüfung (Maße des Anschriftfelds), SWR-1.
