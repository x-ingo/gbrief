# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ingo
"""Brief setzen: Vorlage füllen, latexmk im Hintergrund ausführen, Arbeitsverzeichnisse verwalten."""
from __future__ import annotations

import datetime
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path

from auszeichnung import auszeichnung_zu_latex, maskiere, maskiere_zeilen

log = logging.getLogger(__name__)

TEMPLATE_PATH = Path(__file__).parent / "templates" / "brief.tex"
ZEITLIMIT_S = 30
LOGO_ENDUNGEN = (".png", ".jpg", ".jpeg", ".pdf")


@dataclass
class Satzfehler:
    """Fehler beim Setzen: ein verständlicher Satz und die Fachmeldung (SWR-8)."""

    meldung: str
    details: str = ""


# ── Arbeitsverzeichnisse (SWR-22) ─────────────────────────────────────────────

_verzeichnisse: set[str] = set()
_sperre = threading.Lock()


def _neues_verzeichnis() -> str:
    pfad = tempfile.mkdtemp(prefix="gbrief_")
    with _sperre:
        _verzeichnisse.add(pfad)
    return pfad


def aufraeumen(pfad: str | None) -> None:
    """Entfernt das Arbeitsverzeichnis zu ``pfad`` (Verzeichnis oder Datei darin)."""
    if not pfad:
        return
    verzeichnis = pfad if os.path.isdir(pfad) else os.path.dirname(pfad)
    with _sperre:
        if verzeichnis not in _verzeichnisse:
            return
        _verzeichnisse.discard(verzeichnis)
    shutil.rmtree(verzeichnis, ignore_errors=True)


def alle_aufraeumen() -> None:
    """Entfernt alle Arbeitsverzeichnisse dieses Prozesses (beim Beenden)."""
    with _sperre:
        alle = list(_verzeichnisse)
    for v in alle:
        aufraeumen(v)


def offene_verzeichnisse() -> list[str]:
    with _sperre:
        return sorted(_verzeichnisse)


# ── Vorlage ───────────────────────────────────────────────────────────────────


def _logo_endung(pfad: str) -> str:
    endung = Path(pfad).suffix.lower()
    return endung if endung in LOGO_ENDUNGEN else ".png"


def _render_template(daten: dict, logo_name: str | None = None) -> str:
    """Füllt die Vorlage. Alle Nutzereingaben werden maskiert (SWR-2).

    ``logo_name`` ist der Dateiname des ins Arbeitsverzeichnis kopierten Logos oder None.
    """
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    g = daten.get

    optionen = []
    if (g("from_phone") or "").strip():
        optionen.append("fromphone=true")
    if (g("from_email") or "").strip():
        optionen.append("fromemail=true")
    if logo_name:
        optionen.append("fromlogo=true")

    werte = {
        "KOMAOPTIONEN": f"\\KOMAoptions{{{','.join(optionen)}}}" if optionen else "",
        "FROM_NAME": maskiere((g("from_name") or "").strip()),
        "FROM_ADDRESS": maskiere_zeilen(
            [g("from_street") or "", f"{g('from_zip') or ''} {g('from_city') or ''}"]
        ),
        "FROM_PHONE": maskiere((g("from_phone") or "").strip()),
        "FROM_EMAIL": maskiere((g("from_email") or "").strip()),
        "SUBJECT": maskiere((g("subject") or "").strip()),
        "LOGO_COMMAND": (
            f"\\setkomavar{{fromlogo}}{{\\includegraphics[height=2cm]{{{logo_name}}}}}"
            if logo_name
            else ""
        ),
        "TO_ADDRESS": maskiere_zeilen(
            [
                g("to_name") or "",
                g("to_street") or "",
                f"{g('to_zip') or ''} {g('to_city') or ''}",
            ]
        ),
        "OPENING": maskiere(g("opening", "Sehr geehrte Damen und Herren,") or ""),
        "BODY": auszeichnung_zu_latex(g("body") or ""),
        "CLOSING": maskiere(g("closing", "Mit freundlichen Grüßen") or ""),
    }
    # Ein Durchgang: eingesetzte Werte werden nicht noch einmal durchsucht.
    return re.sub(r"%%([A-Z_]+)%%", lambda m: werte.get(m.group(1), m.group(0)), template)


# ── Fehlermeldungen ───────────────────────────────────────────────────────────


def verstaendliche_meldung(details: str) -> str:
    """Ein Satz für die Nutzerin zur Fachmeldung von LaTeX (SWR-8)."""
    m = re.search(r"Unicode character (\S+)", details)
    if m:
        return f"Das Zeichen „{m.group(1)}“ kann nicht gesetzt werden. Bitte ersetzen oder entfernen."
    if "not found" in details and ".sty" in details:
        return "Ein LaTeX-Paket fehlt. Bitte TeX Live vollständig installieren (siehe README)."
    return "Der Brief konnte nicht erstellt werden."


def _fehler_aus_log(workdir: str, stderr: str) -> str:
    log_pfad = os.path.join(workdir, "brief.log")
    if os.path.exists(log_pfad):
        with open(log_pfad, encoding="utf-8", errors="replace") as lf:
            zeilen = lf.readlines()
        treffer = [z for z in zeilen if z.startswith("!") or "Error" in z]
        if treffer:
            return "".join(treffer[:10]).strip()
    return (stderr or "Unbekannter Fehler").strip()


# ── Setzen ────────────────────────────────────────────────────────────────────


def setze_brief(daten: dict) -> tuple[str | None, Satzfehler | None]:
    """Setzt den Brief synchron. Gibt (PDF-Pfad, None) oder (None, Satzfehler) zurück.

    Bei Erfolg bleibt das Arbeitsverzeichnis bestehen, bis ``aufraeumen`` es entfernt.
    """
    logo = (daten.get("from_logo") or "").strip()
    if logo and not os.path.isfile(logo):
        return None, Satzfehler(f"Die Logo-Datei „{os.path.basename(logo)}“ wurde nicht gefunden.", logo)

    workdir = _neues_verzeichnis()
    try:
        logo_name = None
        if logo:
            # Kopieren statt Pfad einsetzen: Leer- und Sonderzeichen im Pfad stören LaTeX nicht (SWR-6).
            logo_name = "logo" + _logo_endung(logo)
            shutil.copyfile(logo, os.path.join(workdir, logo_name))

        with open(os.path.join(workdir, "brief.tex"), "w", encoding="utf-8") as f:
            f.write(_render_template(daten, logo_name))

        ergebnis = subprocess.run(
            ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "brief.tex"],
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=ZEITLIMIT_S,
            check=False,
        )
        pdf_pfad = os.path.join(workdir, "brief.pdf")
        if ergebnis.returncode == 0 and os.path.exists(pdf_pfad):
            return pdf_pfad, None
        details = _fehler_aus_log(workdir, ergebnis.stderr)
        fehler = Satzfehler(verstaendliche_meldung(details), details)
    except subprocess.TimeoutExpired:
        fehler = Satzfehler(f"Das Erstellen hat länger als {ZEITLIMIT_S} Sekunden gedauert und wurde abgebrochen.")
    except FileNotFoundError as e:
        fehler = Satzfehler("latexmk wurde nicht gefunden. Bitte TeX Live installieren (siehe README).", str(e))
    except OSError as e:
        fehler = Satzfehler("Der Brief konnte nicht erstellt werden.", str(e))
    aufraeumen(workdir)
    log.info("Setzen fehlgeschlagen: %s", fehler.details or fehler.meldung)
    return None, fehler


def kompiliere_brief(daten: dict, callback) -> threading.Thread:
    """Setzt den Brief im Hintergrund.

    ``callback(pdf_pfad, fehler)`` wird aus dem Hintergrund-Thread aufgerufen; der Aufrufer muss
    selbst in den GTK-Hauptthread wechseln (``GLib.idle_add``).
    """

    def _run():
        pdf, fehler = setze_brief(daten)
        callback(pdf, fehler)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return thread


# ── Ausgabe ───────────────────────────────────────────────────────────────────


def dateiname_vorschlag(empfaenger: str, datum: datetime.date | None = None) -> str:
    """``JJJJ-MM-TT-<Empfänger>-gbrief.pdf`` (SWR-9)."""
    datum = datum or datetime.date.today()
    name = re.sub(r"[^\w\-]", "_", (empfaenger or "").strip() or "unbekannt")
    return f"{datum:%Y-%m-%d}-{name}-gbrief.pdf"


def pdf_kopieren(quelle: str, ziel: str) -> None:
    """Kopiert das PDF nach ``ziel``; Schreibfehler kommen als OSError zum Aufrufer (SWR-9)."""
    shutil.copyfile(quelle, ziel)
