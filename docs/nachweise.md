# Nachweise von Hand

Eine Anforderung gilt als nachgewiesen, wenn ein Test ihre ID nennt. Was sich so nicht prüfen lässt —
Verhalten gegen echte Systeme, Deployment, Betrieb, Gestaltung —, wird hier eingetragen.
`tools/prozess check` liest die Tabelle (`umsetzung.md`, Regeln 1 bis 3).

| Art | Bedeutung |
|---|---|
| `live` | gegen das echte System geprüft — mit Version und Datum, oder laufend durch eine genannte Prüfung |
| `lokal` | nur lokal bzw. gegen Attrappen geprüft; live steht aus |
| `durchsicht` | durch Lesen oder Review geprüft, weil nicht ausführbar testbar |
| `offen` | bewusst noch nicht geprüft — eine benannte Lücke, kein Nachweis |

Wird eine Anforderung revidiert, wird ihr Eintrag erneuert oder auf `offen` gesetzt. Kommt ein Test dazu,
kann die Zeile entfallen.

| ID | Art | wann/womit | Bemerkung |
|---|---|---|---|
| SWR-1 | durchsicht | 2026-12-05, Sichtprüfung mit `tools/bildschirmfoto.py` | Seitengröße und Lage der Anschrift im Test; DIN-Maße des Anschriftfelds nicht vermessen |
| SWR-7 | lokal | 2026-12-05, `tests/test_oberflaeche.py` und Bedienung | Verzögerung von 1,2 s nicht gemessen |
| SWR-9 | offen | Dateidialog und Hinweis „Öffnen“ nicht bedient | Name und Schreibfehler im Test |
| SWR-10 | offen | Druckdialog nicht bedient | |
| SWR-12 | lokal | 2026-12-05, `tests/test_oberflaeche.py` | Mit Bildschirmleser (Orca) nicht geprüft |
| SWR-25 | live | 2026-12-05, Release v1.1.0: Workflow baute `gbrief_1.1.0_all.deb` (Version 1.1.0, alle Module enthalten, per `dpkg-deb` geprüft) | |
