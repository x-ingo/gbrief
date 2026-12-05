# Architektur gbrief

Ist-Zustand ab Version 1.1. Anforderungen: [`anforderungen.md`](anforderungen.md).

## 1 Systemkontext

```
 Nutzerin ──GTK──▶ gbrief ──Prozess──▶ latexmk / pdfLaTeX (lokal, KOMA-Script scrlttr2)
                     │  └──Dateien───▶ $XDG_DATA_HOME/gbrief (SQLite, JSON)
                     │  └──Druck─────▶ Druckdialog des Systems (GTK)
                     └──HTTPS (nur auf Wunsch)──▶ Google Gemini API
```

Vertrauensgrenzen: die Gemini-API (fremder Dienst, erhält nur Stichpunkte und Ton, SWR-18) und
LaTeX (führt die erzeugte `.tex`-Datei aus; alle Nutzereingaben werden vorher maskiert, SWR-2).

## 2 Komponenten

| Modul | Zuständig für |
|---|---|
| `version.py` | Versionsnummer (einzige Quelle, ADR-2) |
| `main.py` | Einstieg, `Adw.Application`, Tastenkürzel, Einrichtung von Icon/.desktop beim Start aus dem Quellverzeichnis |
| `window.py` | `BriefFenster`: Oberfläche, Dialoge, Zustand, Verdrahtung |
| `auszeichnung.py` | Maskieren für LaTeX, Auszeichnung → LaTeX (SWR-2, SWR-3), Überführung alter LaTeX-Texte (SWR-16), Einfügen von Markierungen (SWR-24) |
| `latex_builder.py` | Vorlage füllen, `latexmk` im Hintergrund, Arbeitsverzeichnisse, Dateinamen-Vorschlag |
| `preview.py` | `PdfVorschau`: Poppler-Darstellung mit Zoom, Info-/Fehleranzeige |
| `database.py` | SQLite: Absender, Empfänger |
| `session.py` | Sitzungszustand |
| `ai_generator.py` | Gemini-Anfrage, Schlüsselablage |

## 3 Schnittstellen

- **latexmk:** `latexmk -pdf -interaction=nonstopmode -halt-on-error brief.tex` im eigenen
  Arbeitsverzeichnis, Zeitlimit 30 s.
- **Gemini:** `POST https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash-lite:generateContent`,
  Kopf `x-goog-api-key`, Rumpf `contents[].parts[].text`; Zeitlimit 60 s.

## 4 Daten

| Datei | Inhalt | Schutz |
|---|---|---|
| `gbrief.db` | Absender (Name, Anschrift, Telefon, E-Mail, Logo-Pfad), Empfänger | Benutzerrechte |
| `session.json` | letzter Brief und Fensterzustand; `format = 2` kennzeichnet Auszeichnung nach SWR-3 | Benutzerrechte |
| `config.json` | Gemini-Schlüssel | Rechte 600 (SWR-19) |

## 5 Qualitätsanforderungen

- Sicherheit: Maskierung aller Eingaben (SWR-2), Logo wird als Datei kopiert statt als Pfad eingesetzt
  (SWR-6), Schlüssel im Kopf statt in der URL (SWR-18), Dateirechte (SWR-19).
- Benutzbarkeit/Barrierefreiheit: SWR-11 bis SWR-13, SWR-23, SWR-24.
- Betrieb: Aufräumen der Arbeitsverzeichnisse (SWR-22).

## 6 Deployment

Debian-Paket (`debian/`), gebaut vom Workflow `build-deb.yml` bei einem Tag `v*`; der Workflow trägt die
Version aus dem Tag mit `dch` in `debian/changelog` ein und veröffentlicht die `.deb` als GitHub-Release.
Laufzeit: Python ≥ 3.10, GTK 4, libadwaita ≥ 1.6, GtkSourceView 5, Poppler, TeX Live.

## 7 ADRs

### ADR-1 — Brieftext als einfache Auszeichnung statt LaTeX (2026-12-05, SWR-2, SWR-3, SWR-16)

**Auslöser:** Design-Kritik 2026-12-05: Zeichen wie `&`, `%`, `#` im Text oder Betreff brechen das
Setzen ab; die Knöpfe B/I/U schreiben LaTeX-Befehle in den Text, die Nutzer nicht erwarten.
**Entscheidung:** Alle Felder werden maskiert. Der Brieftext ist Klartext mit einer kleinen Auszeichnung
(`**`, `*`, `__`, `- `, `1. `), die beim Setzen in LaTeX übersetzt wird. Alte Sitzungstexte mit LaTeX
werden beim Laden einmalig überführt (`format = 2` in `session.json`).
**Begründung:** Erwartungskonformität und Fehlertoleranz (ISO 9241-110); die Auszeichnung bleibt im
Klartext lesbar; kein neues Paket nötig.
**Verworfen:** (a) LaTeX behalten und nur die Felder maskieren — der Brieftext bliebe fehleranfällig.
(b) WYSIWYG mit `GtkTextTag` und Serialisierung — viel Code, Kopieren/Einfügen und KI-Ausgabe schwer
abzubilden. (c) Vollständiges Markdown mit Bibliothek — fremde Abhängigkeit, `__` wäre fett statt
unterstrichen.
**Geprüft:** lokal mit Tests (`tests/test_auszeichnung.py`, `tests/test_latex.py` gegen echtes latexmk).
**Grenzen:** Wer gezielt LaTeX schreiben will, kann das nicht mehr; verschachtelte Listen gibt es nicht.
Die Überführung kennt nur die Befehle, die gbrief selbst eingefügt hat.

### ADR-2 — Eine Versionsquelle, `debian/changelog` aus dem Tag (2026-12-05, SWR-20, SWR-25)

**Auslöser:** Anschluss an das Prozess-Repo; die Version stand bisher nur in `debian/changelog` und
Commit-Betreffs, die App kannte ihre Version nicht.
**Entscheidung:** `VERSION` in `version.py` ist die Quelle (`tools/prozess version`). `debian/changelog`
wird nicht von Hand angehoben; der Release-Workflow trägt die Version aus dem Tag ein.
**Verworfen:** `debian/changelog` als zweite Quelle — `tools/prozess version` würde den obersten
Eintrag umbenennen statt einen neuen anzulegen.
**Geprüft:** `tools/prozess check` lokal; Workflow beim Release 1.1.0.
**Grenzen:** Ein lokales `dpkg-buildpackage` ohne `dch` baut die Version aus `debian/changelog`.

### ADR-3 — `prozess check` nur lokal, nicht in der CI (2026-12-05, Abweichung von PROZESS.md „Immer“ Nr. 4)

**Auslöser:** Der Workflow `prozess.yml` scheiterte am 2026-12-05 mit „Unable to resolve action
`x-ingo/prozess`, not found“: gbrief ist öffentlich, das Prozess-Repo privat, und ein öffentliches Repo darf
keine Action aus einem privaten Repo verwenden. Auch `tools/prozess` kann das private Repo in der CI nicht
klonen.
**Entscheidung (des Nutzers):** Der Workflow wird entfernt. `tools/prozess check` läuft vor jedem Push im
pre-push-Hook (`tools/prozess einrichten`) und vor jedem Commit von Hand. Analyse (ruff) und Tests laufen
weiter in der CI.
**Verworfen:** Prozess-Repo öffentlich machen — Entscheidung des Nutzers dagegen. Ein Zugriffstoken für das
private Repo in der CI — ein Geheimnis mehr in einem öffentlichen Repo für eine Prüfung, die lokal schon läuft.
**Geprüft:** pre-push-Hook lief bei jedem Push am 2026-12-05 (0 Brüche).
**Grenzen:** Ein Push aus einem Klon ohne eingerichtete Hooks oder mit `--no-verify` wird nicht geprüft;
Pull Requests von außen ebenfalls nicht.

## 8 Offene Punkte

- Test mit Bildschirmleser (Orca) steht aus (E-10).
- Feinere DIN-5008-Prüfung (Maße des Anschriftfelds) steht aus (SWR-1).
