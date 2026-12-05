# Anforderungen gbrief

Kette nach `planung.md` des Prozess-Repos: Nutzungskontext → Erfordernis (`E-n`) → Nutzungsanforderung
(`NA-n`) → Systemanforderung (`SWR-n`). IDs sind dauerhaft; Änderungen werden an Ort und Stelle mit Datum
und Grund revidiert, Ungültiges bleibt durchgestrichen stehen. Nachweise: Tests in `tests/`, die die ID
nennen, sonst `docs/nachweise.md`.

Erstfassung 2026-12-05: aus dem Bestand (v1.0.5, README) nachgezogen und um die Befunde der
Design-Kritik vom 2026-12-05 erweitert.

## 1 Nutzungskontext

**Nutzer.** Privatpersonen und Selbstständige, die gelegentlich (einige Male im Monat) einen förmlichen
Brief schreiben: Kündigung, Widerspruch, Anfrage an Behörde oder Versicherung, Rechnung, Bewerbung.
Sie kennen ein Textprogramm, aber weder LaTeX noch die DIN 5008 im Einzelnen. Einige nutzen Tastatur
und Bildschirmleser statt Maus (Annahme).

**Ziele.** Ein Brief, der formal korrekt aussieht (Anschriftfeld passt ins Fensterkuvert, Absender,
Datum, Betreff an der richtigen Stelle), schnell erstellt, als PDF abgelegt oder ausgedruckt.

**Aufgaben.** (1) Absender wählen — meist immer derselbe. (2) Empfänger wählen oder neu anlegen.
(3) Betreff, Anrede, Text, Grußformel schreiben, ggf. aus Stichpunkten vorformulieren lassen.
(4) Ergebnis prüfen. (5) Als PDF speichern und/oder drucken. Unterbrechungen sind häufig; der Brief wird
oft erst am nächsten Tag fertig.

**Mittel und Umgebung.** Linux-Desktop mit GNOME (GTK 4 / libadwaita), Bildschirm ab etwa 1280 px Breite,
hell oder dunkel. Installation als Debian-Paket oder aus dem Quellverzeichnis. LaTeX (KOMA-Script) ist
lokal installiert. Internet nur für die optionale KI-Formulierungshilfe (Google Gemini, eigener
Schlüssel der Nutzerin).

**Weitere Stakeholder.** Empfänger und Absender als Betroffene ihrer Adressdaten (Datenschutz);
Betreuer des Projekts (Wartung, Paketbau).

## 2 Erfordernisse

| ID | Erfordernis | Quelle |
|---|---|---|
| E-1 | Die Schreibende muss einen Brief erstellen können, der der DIN 5008 entspricht, ohne die Norm zu kennen, um förmlich korrekt zu korrespondieren. | README, Annahme |
| E-2 | Die Schreibende muss vor dem Versand sehen können, wie der Brief aussehen wird, um Fehler zu erkennen. | README |
| E-3 | Die Schreibende muss wiederkehrende Absender- und Empfängerangaben nicht jedes Mal neu eingeben müssen, um Zeit zu sparen und Tippfehler zu vermeiden. | README |
| E-4 | Die Schreibende muss beliebigen Text mit allen üblichen Zeichen (z. B. &, %, #, €, Anführungszeichen) schreiben können, ohne technische Satzsprachen zu kennen. | Design-Kritik 2026-12-05 |
| E-5 | Die Schreibende muss Textstellen hervorheben und Inhalte gliedern können (fett, kursiv, unterstrichen, Aufzählungen), um den Brief lesbar zu machen. | Bestand v1.0.0, Design-Kritik |
| E-6 | Die Schreibende muss den fertigen Brief als Datei ablegen und ausdrucken können und wissen, ob das gelungen ist. | README, Design-Kritik |
| E-7 | Die Schreibende muss nach einer Unterbrechung dort weiterarbeiten können, wo sie aufgehört hat. | Bestand v1.0.1 |
| E-8 | Die Schreibende muss sich beim Formulieren aus Stichpunkten helfen lassen können, ohne bereits Geschriebenes unbeabsichtigt zu verlieren. | Bestand v1.0.3, Design-Kritik |
| E-9 | Die Schreibende muss erkennen, warum eine Eingabe nicht übernommen wird oder etwas fehlschlägt, um es beheben zu können. | ISO 9241-110 (Fehlertoleranz), Design-Kritik |
| E-10 | Die Schreibende muss die Anwendung auch nur mit der Tastatur und mit einem Bildschirmleser bedienen können. | WCAG 2.2, Annahme |
| E-11 | Absender und Empfänger (Betroffene) müssen sich darauf verlassen können, dass ihre Adressdaten auf dem Rechner bleiben und nicht an Dritte gehen. | Datenschutz (DSGVO Art. 5), Annahme |
| E-12 | Die Schreibende muss ihren Zugang zu einem fremden Dienst (KI-Schlüssel) vor Missbrauch geschützt wissen. | OWASP Top 10 (A02, A09), Annahme |
| E-13 | Die Schreibende muss erkennen können, welche Version sie nutzt, wie sie schneller arbeitet und wo sie Hilfe findet. | GNOME HIG, Design-Kritik |
| E-14 | Die Schreibende muss den Briefkopf mit Logo und Kontaktdaten versehen können, um als Person oder Firma erkennbar zu sein. | Bestand v1.0.0 |
| E-15 | Wer die Anwendung betreut, muss sie aus einer einzigen Versionsangabe als Debian-Paket bauen und veröffentlichen können. | Betreuer, Bestand |

## 3 Nutzungsanforderungen

| ID | Nutzungsanforderung | ← |
|---|---|---|
| NA-1 | Die Nutzerin muss am System einen gespeicherten Absender auswählen sowie Absender anlegen, ändern und löschen können. | E-3, E-14 |
| NA-2 | Die Nutzerin muss am System einen gespeicherten Empfänger auswählen — auch durch Suchen nach dem Namen — sowie Empfänger anlegen, ändern und löschen können. | E-3 |
| NA-3 | Die Nutzerin muss am System Betreff, Anrede und Grußformel eingeben können. | E-1 |
| NA-4 | Die Nutzerin muss am System den Brieftext als gewöhnlichen Text mit beliebigen Zeichen eingeben können. | E-4 |
| NA-5 | Die Nutzerin muss am System Hervorhebungen und Listen auswählen oder mit einfachen, sichtbaren Zeichen eingeben können. | E-5 |
| NA-6 | Die Nutzerin muss am System den fertig gesetzten Brief während des Schreibens erkennen und vergrößern bzw. verkleinern können. | E-1, E-2 |
| NA-7 | Die Nutzerin muss am System den Brief als PDF speichern und drucken und das Ergebnis erkennen können. | E-6 |
| NA-8 | Die Nutzerin muss am System erkennen können, welche Angabe fehlt oder warum der Brief nicht erstellt wurde. | E-9 |
| NA-9 | Die Nutzerin muss am System Stichpunkte und Ton für einen Textvorschlag eingeben, entscheiden können, ob vorhandener Text ersetzt oder ergänzt wird, und die Übernahme zurücknehmen können. | E-8 |
| NA-10 | Die Nutzerin muss am System jede Funktion per Tastatur auslösen und jedes Bedienelement an seinem Namen erkennen können. | E-10, E-13 |
| NA-11 | Die Nutzerin muss am System beim nächsten Start den zuletzt bearbeiteten Brief und die gewohnte Fensteraufteilung vorfinden. | E-7 |
| NA-12 | Die Nutzerin muss am System ihren KI-Schlüssel eingeben und ändern können, ohne dass er sichtbar angezeigt wird, und erkennen können, welche Daten dabei das Gerät verlassen. | E-11, E-12 |
| NA-13 | Die Nutzerin muss am System Version, Lizenz, Projektseite und die verfügbaren Tastenkürzel erkennen können. | E-13 |
| NA-14 | Die Nutzerin muss am System für den Absender ein Logo auswählen sowie Telefon und E-Mail angeben können, die im Briefkopf erscheinen. | E-14 |
| NA-15 | Der Betreuer muss am System eine Version an einer Stelle setzen und daraus ein veröffentlichtes Paket erhalten können. | E-15 |

## 4 Systemanforderungen

Jede Zeile: beobachtbares Verhalten; **Abnahme:** woran es geprüft wird.

| ID | Systemanforderung | ← |
|---|---|---|
| SWR-1 | Das System muss den Brief als PDF im Format A4 nach DIN 5008 setzen (KOMA-Script-Briefvorlage „DIN“): Absender, Anschriftfeld, Datum, Betreff, Anrede, Text, Grußformel, Name. **Abnahme:** Seite 595 × 842 pt; alle eingegebenen Bestandteile im Text der Seite; Anschrift im oberen Drittel. | NA-3, NA-6 |
| SWR-2 | Das System muss alle Angaben in Absender, Empfänger, Betreff, Anrede, Grußformel und Brieftext zeichengetreu ausgeben, auch `& % $ # _ { } ~ ^ \ € „ “ – …` und Umlaute. **Abnahme:** Eingabe mit allen genannten Zeichen ergibt ein PDF ohne Fehler, dessen Text die Zeichen unverändert enthält. | NA-3, NA-4 |
| SWR-3 | Das System muss im Brieftext folgende Auszeichnung umsetzen: `**x**` fett, `*x*` kursiv, `__x__` unterstrichen; Zeilen, die mit `- ` beginnen, als Aufzählung, mit `1. ` (beliebige Zahl) als Nummerierung; Leerzeile als Absatz, einzelner Zeilenwechsel als Zeilenumbruch. Unpaarige Markierungen erscheinen als Zeichen. **Abnahme:** Tests je Regel und für unpaarige Markierungen. | NA-5 |
| SWR-4 | Das System muss leere Teile einer Anschrift (Straße, PLZ/Ort) auslassen, ohne Leerzeilen im Anschriftfeld oder Absender. **Abnahme:** Empfänger nur mit Name ergibt eine Anschriftzeile. | NA-2, NA-6 |
| SWR-5 | Das System muss Telefon und E-Mail des Absenders im Briefkopf ausgeben, wenn sie angegeben sind, und sonst weglassen. **Abnahme:** PDF-Text enthält Telefon und E-Mail genau dann, wenn angegeben. | NA-14 |
| SWR-6 | Das System muss ein ausgewähltes Logo (PNG, JPEG, PDF) 2 cm hoch im Briefkopf setzen, auch wenn sein Pfad Leer- oder Sonderzeichen enthält. Fehlt die Datei, muss die Vorschau melden, welche Datei fehlt. **Abnahme:** Logo-Pfad mit Leerzeichen und `#` erzeugt PDF mit Bild; fehlender Pfad ergibt Meldung mit Dateiname. | NA-14, NA-8 |
| SWR-7 | Das System muss die Vorschau spätestens 1,2 s nach der letzten Änderung neu erzeugen; solange es noch keine Vorschau gibt, „Brief wird erstellt …“ zeigen, danach die bisherige stehen lassen, bis die neue fertig ist; solange kein Empfänger gewählt ist, darauf hinweisen. Strg+R erzeugt sofort neu. Speichern und Drucken verwenden immer den aktuellen Stand der Eingaben. **Abnahme:** Durchsicht und Bedienung. *Revidiert 2026-12-05: Vorschau flackert sonst bei jeder Eingabe; Speichern direkt nach dem Tippen hätte den alten Stand abgelegt.* | NA-6, NA-8 |
| SWR-8 | Das System muss bei einem Fehler beim Setzen in der Vorschau einen verständlichen Satz und darunter die Fachmeldung (markier- und kopierbar) zeigen; nach 30 s bricht es mit eigener Meldung ab. **Abnahme:** fehlerhafte Vorlage ergibt Meldung; Zeitüberschreitung ergibt Meldung. | NA-8 |
| SWR-9 | Das System muss beim Speichern als PDF den Namen `JJJJ-MM-TT-<Empfänger>-gbrief.pdf` vorschlagen (andere Zeichen als Buchstaben, Ziffern, `-`, `_` werden `_`), nach Erfolg einen Hinweis mit der Aktion „Öffnen“ zeigen, bei einem Schreibfehler einen Dialog mit dem Grund und beim Abbrechen nichts. **Abnahme:** Test des Namens und des Schreibfehlers; Bedienung. | NA-7, NA-8 |
| SWR-10 | Das System muss den Brief über den Druckdialog des Systems drucken, jede Seite auf das Papier eingepasst. **Abnahme:** Bedienung mit PDF-Drucker. | NA-7 |
| SWR-11 | Das System muss „PDF speichern“ als hervorgehobene Hauptaktion in der Kopfleiste zeigen und Tastenkürzel bieten: Strg+S speichern, Strg+P drucken, Strg+R Vorschau neu, Strg+B/I/U Auszeichnung, Strg+Plus/Minus/0 Zoom, Strg+? Tastenkürzel, Strg+Q beenden. **Abnahme:** Test, dass jede Aktion ihr Kürzel hat. | NA-7, NA-10 |
| SWR-12 | Das System muss jedem Bedienelement ohne Textbeschriftung einen Tooltip und einen zugänglichen Namen geben. **Abnahme:** Test über alle Knöpfe des Fensters. | NA-10 |
| SWR-13 | Das System muss in den Dialogen für Absender, Empfänger, KI-Schlüssel und Textvorschlag die bestätigende Aktion nur zulassen, wenn das Pflichtfeld (Name, Schlüssel, Stichpunkte) nicht leer ist, und ein geleertes Pflichtfeld als Fehler markieren. **Abnahme:** Test der Knopf-Empfindlichkeit. | NA-1, NA-2, NA-8 |
| SWR-14 | Das System muss geänderte Absender und Empfänger unter ihrer bisherigen Identität speichern (Auswahl bleibt bestehen, keine Dublette) und beide erst nach Bestätigung löschen. **Abnahme:** Test der Datenhaltung; Bedienung. | NA-1, NA-2 |
| SWR-15 | Das System muss die Empfängerauswahl durch Tippen nach dem Namen filtern lassen. **Abnahme:** Test, dass die Suche eingeschaltet ist. | NA-2 |
| SWR-16 | Das System muss beim Schließen Absender, Empfänger, Betreff, Anrede, Grußformel, Brieftext, Fenstergröße und Teilung speichern und beim Start wiederherstellen. Brieftexte aus Version 1.0.x mit LaTeX-Befehlen (`\textbf`, `\textit`, `\underline`, `itemize`, `enumerate`, `\\`, `\glqq`/`\grqq`, `\ldots`, `--`) muss es einmalig in die Auszeichnung nach SWR-3 überführen. **Abnahme:** Test von Speichern/Laden und Überführung. | NA-11 |
| SWR-17 | Das System muss für einen Textvorschlag mehrzeilige Stichpunkte und einen Ton annehmen. Ist schon Text vorhanden, muss es vor der Übernahme „Ersetzen“, „Am Cursor einfügen“ oder „Abbrechen“ anbieten; nach der Übernahme einen Hinweis mit „Rückgängig“, das den vorigen Text wiederherstellt. Vorschläge kommen in der Auszeichnung nach SWR-3. **Abnahme:** Test von Ersetzen, Einfügen, Rückgängig. | NA-9 |
| SWR-18 | Das System darf an den KI-Dienst nur Stichpunkte und Ton senden — keine Adress- oder Briefdaten — und den Schlüssel nur im Kopf der Anfrage, nie in der Adresse. Der Dialog muss sagen, dass die Stichpunkte an Google gehen. **Abnahme:** Test des gesendeten Requests. | NA-12 |
| SWR-19 | Das System muss den KI-Schlüssel verborgen eingeben lassen, in den Einstellungen änderbar machen und nur für den Benutzer lesbar speichern (Dateirechte 600). **Abnahme:** Test der Dateirechte. | NA-12 |
| SWR-20 | Das System muss einen Info-Dialog mit Name, Version (gleich der Paketversion), Lizenz GPL-3.0 und Projektseite sowie eine Übersicht der Tastenkürzel zeigen. **Abnahme:** Test der Version; Bedienung. | NA-13 |
| SWR-21 | Das System muss alle Nutzerdaten unter `$XDG_DATA_HOME/gbrief` (sonst `~/.local/share/gbrief`) halten und außer der KI-Anfrage auf ausdrücklichen Wunsch keine Netzverbindung aufbauen. **Abnahme:** Test des Datenpfads; Durchsicht auf Netzaufrufe. | NA-12 |
| SWR-22 | Das System muss temporäre Arbeitsverzeichnisse aufräumen: während des Laufs höchstens das der aktuellen Vorschau behalten, beim Beenden alle eigenen entfernen. **Abnahme:** Test nach mehreren Erzeugungen. | NA-6 |
| SWR-23 | Das System muss bei leerem Brieftext im Eingabefeld einen Platzhalter zeigen, der erklärt, was hineingehört und wie man auszeichnet; er verschwindet bei Eingabe. **Abnahme:** Test der Sichtbarkeit. | NA-4, NA-5 |
| SWR-24 | Das System muss Fett, Kursiv, Unterstrichen, Aufzählung und Nummerierung als Knöpfe anbieten und Gedankenstrich, Anführungszeichen und Auslassungspunkte in einem Menü „Einfügen“. Mit Auswahl wird sie umschlossen, sonst die Markierung am Cursor eingesetzt und der Cursor dazwischen gestellt. **Abnahme:** Test des Einfügens mit und ohne Auswahl. | NA-5 |
| SWR-25 | Das System muss seine Version an genau einer Stelle führen; ein Tag `vX.Y.Z` muss ein Debian-Paket dieser Version bauen und als Release veröffentlichen. **Abnahme:** Release-Workflow nach Tag. | NA-15 |
