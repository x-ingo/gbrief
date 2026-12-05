# Changelog

Alle nennenswerten Änderungen an gbrief. Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
Versionen nach [SemVer](https://semver.org/lang/de/).

## [Unveröffentlicht]

## [1.1.0] – 2026-12-05

### Hinzugefügt
- Einfache Auszeichnung im Brieftext: `**fett**`, `*kursiv*`, `__unterstrichen__`, Aufzählung mit `- `,
  Nummerierung mit `1. `, Leerzeile für Absätze. Texte aus 1.0.x werden einmalig überführt.
- „PDF speichern“ als hervorgehobene Hauptaktion in der Kopfleiste; Hinweis nach dem Speichern mit „Öffnen“.
- Tastenkürzel: Strg+S, Strg+P, Strg+R, Strg+B/I/U, Strg+Plus/Minus/0, Strg+Q; Übersicht unter
  *Menü → Tastenkürzel* (Strg+?).
- Absender lassen sich löschen; Logo per Dateiauswahl mit Vorschau statt Pfadeingabe.
- Empfängerliste durch Tippen durchsuchbar.
- Textvorschlag: mehrzeilige Stichpunkte, Rückfrage „Ersetzen / Am Cursor einfügen“, „Rückgängig“.
- Einstellungen-Dialog für den Gemini-Schlüssel; Info-Dialog mit Version und Lizenz.
- Platzhalter im leeren Textfeld, der die Schreibweise erklärt.

### Geändert
- Formatleiste: fünf Knöpfe für Auszeichnung, seltene Zeichen im Menü „Einfügen“, Textvorschlag abgesetzt.
- Auswahlzeilen „Absender“ und „Empfänger“ statt „Profil“ und „Adressbuch“.
- Fehler beim Setzen erscheinen als verständlicher Satz mit kopierbarer Fachmeldung.
- Speichern und Drucken verwenden immer den aktuellen Stand der Eingaben.
- Textfeld folgt dem dunklen Stil.

### Behoben
- Zeichen wie `&`, `%`, `#`, `$`, `_` in Betreff, Anschrift oder Text brachen das Erstellen des Briefes ab.
- Telefon, E-Mail und Logo des Absenders erschienen nicht im Briefkopf.
- Logo-Pfade mit Leer- oder Sonderzeichen funktionierten nicht.
- Leere Anschriftteile erzeugten Leerzeilen im Anschriftfeld.
- Ein geänderter Empfänger wurde gelöscht und neu angelegt; die Auswahl ging verloren.
- „Speichern“ in den Dialogen tat bei leerem Namen nichts, ohne Rückmeldung; Fehler beim Speichern des PDFs
  wurden verschluckt.
- Der Textvorschlag überschrieb vorhandenen Text ohne Rückfrage.
- Temporäre Verzeichnisse unter `/tmp` wurden nie entfernt.

### Sicherheit
- Der Gemini-Schlüssel wird im Kopf der Anfrage statt in der URL übertragen und nur für den Benutzer
  lesbar gespeichert (Rechte 600).

## [1.0.5] – 2026-04-16

### Geändert
- KI-Fehlermeldung ist markier- und kopierbar.
- Gemini-Modell auf `gemini-2.5-flash-lite` umgestellt; Vorschläge ohne Grußformel und kürzer.

## [1.0.4] – 2026-04-16

### Hinzugefügt
- Feld „Betreff“.

## [1.0.3] – 2026-04-16

### Hinzugefügt
- Textvorschlag aus Stichpunkten mit Google Gemini (eigener API-Schlüssel).

## [1.0.2] – 2026-04-16

### Hinzugefügt
- Hauptmenü mit Info-Dialog; Speichern und Drucken in der Vorschau-Leiste.

## [1.0.1] – 2026-04-15

### Geändert
- Fenster startet in der zuletzt gespeicherten Größe; die Aufteilung wird gespeichert.

## [1.0.0] – 2026-04-15

### Hinzugefügt
- Erste Fassung: Briefe nach DIN 5008 mit LaTeX (scrlttr2), Live-Vorschau, Absender und Empfänger in
  lokaler Datenbank.
