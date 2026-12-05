# gbrief – GNOME Briefschreiber

Professionelle Briefe im DIN-5008-Stil direkt am Desktop schreiben und als PDF exportieren. gbrief nutzt LaTeX (KOMA-Script `scrlttr2`) im Hintergrund und bietet eine moderne GTK4/Adwaita-Oberfläche.

gbrief greift die Idee von [tk-brief](https://github.com/ralfm/tk-brief) von Ralf Müller auf und setzt sie für den GNOME-Desktop neu um.

![Screenshot](Screenshot.png)

## Bedienung

Die Oberfläche ist zweigeteilt: links die Eingabe, rechts die Live-Vorschau des fertigen Briefes.

**Absender und Empfänger** – Oben links wählt man einen gespeicherten Absender und einen Empfänger.
Mit **+** legt man neue an, mit dem Stift ändert oder löscht man sie. Die Empfängerliste lässt sich durch
Tippen durchsuchen. Zum Absender gehören auf Wunsch Telefon, E-Mail und ein Logo (PNG, JPEG oder PDF).

**Brief** – Betreff, Anrede und Grußformel. Anrede und Grußformel sind vorausgefüllt.

**Brieftext** – Ganz normaler Text: Alle Zeichen wie `&`, `%`, `#` oder `€` erscheinen so, wie man sie
tippt. Hervorheben und gliedern geht mit wenigen Zeichen, die auch die Knöpfe über dem Textfeld einfügen:

| Schreibweise | Ergebnis |
|---|---|
| `**fett**` | **fett** (Strg+B) |
| `*kursiv*` | *kursiv* (Strg+I) |
| `__unterstrichen__` | unterstrichen (Strg+U) |
| Zeile beginnt mit `- ` | Aufzählung |
| Zeile beginnt mit `1. ` | Nummerierung |
| Leerzeile | neuer Absatz |

Gedankenstrich, Anführungszeichen und Auslassungspunkte stehen im Menü **Einfügen**.

**Textvorschlag** – Der Knopf *Textvorschlag …* formuliert aus Stichpunkten einen Brieftext mit Google
Gemini. Dafür braucht man einen eigenen, kostenlosen API-Schlüssel von
[aistudio.google.com](https://aistudio.google.com) (einzutragen unter *Menü → Einstellungen*). An Google gehen
nur die Stichpunkte und der gewählte Ton – keine Anschriften und kein Brieftext. Ist schon Text da, fragt
gbrief, ob ersetzt oder eingefügt werden soll; *Rückgängig* im Hinweis stellt den alten Text wieder her.

**Vorschau, Speichern, Drucken** – Die Vorschau erneuert sich kurz nach jeder Eingabe. *PDF speichern*
(Strg+S) und Drucken (Strg+P) sitzen oben rechts; der Dateiname wird vorgeschlagen. Alle Tastenkürzel zeigt
*Menü → Tastenkürzel* (Strg+?).

## Features

- Briefsatz nach DIN 5008 mit KOMA-Script `scrlttr2`, Live-Vorschau
- Absender mit Telefon, E-Mail und Logo; durchsuchbares Empfänger-Adressbuch
- Einfache Auszeichnung statt LaTeX – Sonderzeichen machen nichts kaputt
- Textvorschläge via Google Gemini (optional, eigener Schlüssel)
- Tastenkürzel für alle wichtigen Aktionen, heller und dunkler Stil
- Sitzungsspeicherung (letzter Zustand wird wiederhergestellt)
- Lokale Datenhaltung in `~/.local/share/gbrief/`

**Hinweis zum Umstieg von 1.0.x:** Brieftexte mit LaTeX-Befehlen (`\textbf{…}`, `itemize` …) aus der letzten
Sitzung werden beim ersten Start einmalig in die neue Schreibweise überführt.

## Installation

### Debian/Ubuntu – fertiges Paket

Das `.deb`-Paket von der [Releases-Seite](https://github.com/x-ingo/gbrief/releases) herunterladen und installieren:

```bash
sudo dpkg -i gbrief_*.deb
sudo apt-get install -f   # fehlende Abhängigkeiten nachinstallieren
```

Danach ist gbrief im Anwendungsmenü unter **Büro** zu finden und per Terminal mit `gbrief` startbar.

### Aus dem Quellcode starten

**Voraussetzungen:** GTK 4 und libadwaita ab 1.6 (z. B. Debian 13, Ubuntu 25.04 oder neuer).

```bash
sudo apt-get install \
  python3 python3-gi \
  gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-gtksource-5 gir1.2-poppler-0.18 \
  latexmk texlive-latex-recommended texlive-lang-german
```

**Starten:**

```bash
git clone https://github.com/x-ingo/gbrief.git
cd gbrief
python3 main.py
```

Beim ersten Start werden Icon und Desktop-Eintrag automatisch im Benutzerverzeichnis eingerichtet.

## Datenspeicherung

Alle Nutzerdaten liegen ausschließlich lokal:

| Datei | Inhalt |
|---|---|
| `~/.local/share/gbrief/gbrief.db` | Absender und Empfänger (SQLite) |
| `~/.local/share/gbrief/session.json` | Letzter Sitzungszustand |
| `~/.local/share/gbrief/config.json` | Optionaler Gemini API-Key (nur für den Benutzer lesbar) |

## Technologie

- [GTK4](https://gtk.org/) + [Adwaita](https://gnome.pages.gitlab.gnome.org/libadwaita/) – UI-Framework
- [GtkSourceView 5](https://wiki.gnome.org/Projects/GtkSourceView) – Texteditor
- [Poppler](https://poppler.freedesktop.org/) – PDF-Vorschau
- [KOMA-Script scrlttr2](https://www.ctan.org/pkg/koma-script) – Briefsatz mit LaTeX
- [latexmk](https://ctan.org/pkg/latexmk) – LaTeX-Kompilierung

## Entwicklung

```bash
python3 -m pytest -q tests        # Tests (Oberflächentests nur mit grafischer Sitzung)
uvx ruff@0.17.6 check .           # Lint
tools/prozess check               # Regeln des gemeinsamen Vorgehens
python3 tools/bildschirmfoto.py Screenshot.png   # Screenshot mit Beispieldaten
```

Anforderungen, Gestaltung und Architektur stehen unter [`docs/`](docs/), der Stand in [`STATUS.md`](STATUS.md),
Änderungen im [`CHANGELOG.md`](CHANGELOG.md).

## Lizenz

[GPL v3](LICENSE) — Weiterentwicklungen müssen ebenfalls als Open Source veröffentlicht werden.
