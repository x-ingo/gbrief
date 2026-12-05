# Gestaltungslösung 1.1 (2026-12-05)

Anlass: Design-Kritik vom 2026-12-05. Bezug: SWR-2, SWR-3, SWR-7 bis SWR-24. Standards: GNOME HIG,
ISO 9241-110, WCAG 2.2.

## Nutzungsszenario (Soll)

Frau K. kündigt ihren Stromvertrag. Sie startet gbrief; ihr Absender und der Text von gestern sind da.
Unter „Empfänger“ tippt sie „Stadtw“, die Liste zeigt „Stadtwerke Musterstadt“. Im Betreff schreibt sie
„Kündigung Vertrag Nr. 4711 & Zählernummer“ — das „&“ erscheint in der Vorschau einfach als „&“. Im
Textfeld steht grau, wie man schreibt und hervorhebt. Sie hat keine Lust zu formulieren, klickt den
Funkel-Knopf, gibt drei Stichpunkte ein. Weil schon Text da ist, fragt gbrief „Ersetzen“ oder „Am Cursor
einfügen“; sie ersetzt. Der Vorschlag gefällt ihr nicht ganz — „Rückgängig“ im Hinweis unten bringt den
alten Text zurück. Sie markiert „fristgerecht“ und drückt Strg+B; im Text steht `**fristgerecht**`,
in der Vorschau fett. Strg+S schlägt `2026-12-05-Stadtwerke_Musterstadt-gbrief.pdf` vor; nach dem
Speichern sagt ein Hinweis „PDF gespeichert“ mit „Öffnen“.

## Skizze Hauptfenster

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                               gbrief           [🖶] [💾 PDF speichern] [☰]    │  Kopfleiste
├──────────────────────────────┬───────────────────────────────────────────────┤
│ ┌──────────────────────────┐ │        [−] 120 % [+] [⤢]              [⟳]     │  Vorschau-Leiste
│ │Absender  Maria M. ▾ [+][✎]│ │ ┌─────────────────────────────────────────┐ │
│ │Empfänger Stadtw…  ▾ [+][✎]│ │ │                       Maria Musterhaus  │ │
│ └──────────────────────────┘ │ │                       Musterstr. 4 …    │ │
│ Brief                        │ │  Stadtwerke Musterstadt                 │ │
│ ┌──────────────────────────┐ │ │  …                                      │ │
│ │Betreff                    │ │ │                                         │ │
│ │Anrede                     │ │ │  Kündigung Vertrag Nr. 4711 & …         │ │
│ │Grußformel                 │ │ │                                         │ │
│ └──────────────────────────┘ │ └─────────────────────────────────────────┘ │
│ [B][I][U] [•][1.] [Einfügen▾]  [✨]│                                          │
│ ┌──────────────────────────┐ │                                               │
│ │ Brieftext schreiben …     │ │                                               │
│ │ **fett**, *kursiv* …      │ │                                               │
│ └──────────────────────────┘ │                                               │
└──────────────────────────────┴───────────────────────────────────────────────┘
                   ( PDF gespeichert            [Öffnen] )                         Toast
```

Hauptmenü ☰: Einstellungen · Tastenkürzel · Über gbrief.

## Entscheidungen

- **Hauptaktion:** „PDF speichern“ ist `suggested-action` in der Kopfleiste (HIG: eine hervorgehobene
  Aktion je Ansicht). „Vorschau neu erzeugen“ ist ein flacher Knopf in der Vorschau-Leiste.
- **Auswahlzeilen:** `Adw.ComboRow` mit Titel „Absender“ bzw. „Empfänger“, Knöpfe als Suffix. Die
  Empfängerliste ist durchsuchbar. Gruppentitel entfallen, „Profil“/„Adressbuch“ entfallen.
- **Formatleiste:** fünf häufige Knöpfe, seltene Zeichen im Menü „Einfügen“, KI als eigener Knopf mit
  Symbol und Beschriftung im Tooltip, abgesetzt rechts.
- **Rückmeldung:** `Adw.ToastOverlay` für Erfolg und Rückgängig; `Adw.AlertDialog` für Fehler und
  Rückfragen; Pflichtfelder: Bestätigen-Knopf gesperrt, geleertes Feld mit Stilklasse `error`.
- **Logo:** Zeile mit Dateiname, Knöpfe „Auswählen …“ (Dateidialog mit Bildfilter) und „Entfernen“.
- **KI-Schlüssel:** in „Einstellungen“ (`Adw.PreferencesDialog`); der KI-Dialog verweist darauf, statt ein
  mehrdeutiges Zahnrad zu zeigen.
- **Info:** `Adw.AboutDialog`; Tastenkürzel in einem eigenen Dialog mit `Gtk.ShortcutLabel`.

## Prüfung der Anforderungen (✅ VAL, 2026-12-05)

Geprüft: jede Nutzungsanforderung verweist auf ein Erfordernis, jede Systemanforderung auf eine
Nutzungsanforderung, jede hat ein Abnahmekriterium. Jedes Erfordernis E-1 … E-15 wird von mindestens
einer Nutzungsanforderung getragen.

| Befund | Schwere | Entscheidung |
|---|---|---|
| SWR-3 weicht von Markdown ab (`__x__` = unterstrichen statt fett). | Minor | Bewusst: Briefe brauchen Unterstreichung; der Platzhalter und die Knöpfe zeigen die Schreibweise. |
| SWR-7, SWR-10 nur durch Bedienung abnehmbar. | Minor | Als `durchsicht`/`offen` in `docs/nachweise.md` geführt. |
| DIN-5008-Konformität (SWR-1) im Detail nur über die KOMA-Vorlage „DIN“ gesichert, nicht gemessen. | Minor | Abnahme auf Seitengröße und Lage der Anschrift beschränkt; feinere Prüfung im Backlog. |
| E-10 (Bildschirmleser) ist eine Annahme ohne Nutzertest. | Info | Zugängliche Namen werden geprüft (SWR-12); Test mit Orca steht aus. |

Kein Blocker, kein Major.
