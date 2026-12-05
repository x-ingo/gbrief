# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ingo
"""Textvorschläge mit Google Gemini (SWR-17 bis SWR-19).

An den Dienst gehen nur Stichpunkte und Ton — keine Adress- oder Briefdaten (SWR-18).
"""
from __future__ import annotations

import json
import logging
import os
import threading
import urllib.error
import urllib.request

from auszeichnung import latex_zu_auszeichnung
from database import DB_PATH

log = logging.getLogger(__name__)

CONFIG_PATH = DB_PATH.parent / "config.json"

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1/models/"
    "gemini-2.5-flash-lite:generateContent"
)

STILE = [
    "formell",
    "freundlich",
    "sachlich",
    "höflich",
    "bestimmt",
]

SYSTEM_PROMPT = (
    "Du bist ein Assistent, der professionelle deutsche Briefe verfasst. "
    "Schreibe ausschließlich den Fließtext des Briefes – ohne Anrede, ohne Grußformel, "
    "ohne Abschiedsformel, ohne Betreffzeile. "
    "Fasse dich kurz und prägnant, ohne ausschweifende Formulierungen. "
    "Verwende korrektes Deutsch und einen dem gewünschten Stil entsprechenden Ton. "
    "Schreibe reinen Text ohne LaTeX und ohne HTML. "
    "Trenne Absätze durch eine Leerzeile. "
    "Hebe bei Bedarf mit **fett** oder *kursiv* hervor. "
    "Aufzählungen schreibst du als Zeilen, die mit „- “ beginnen, "
    "nummerierte Listen als Zeilen mit „1. “, „2. “ usw."
)


# ── Schlüssel (SWR-19) ────────────────────────────────────────────────────────


def _lies_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            log.warning("config.json nicht lesbar: %s", e)
    return {}


def lade_api_key() -> str | None:
    return _lies_config().get("gemini_api_key") or None


def speichere_api_key(key: str):
    """Speichert den Schlüssel nur für den Benutzer lesbar (Rechte 600)."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    daten = _lies_config()
    daten["gemini_api_key"] = key.strip()
    inhalt = json.dumps(daten, ensure_ascii=False, indent=2).encode("utf-8")
    fd = os.open(CONFIG_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.fchmod(fd, 0o600)  # auch eine schon vorhandene Datei einschränken
        os.write(fd, inhalt)
    finally:
        os.close(fd)


# ── Anfrage (SWR-18) ──────────────────────────────────────────────────────────


def baue_anfrage(api_key: str, stichpunkte: str, stil: str) -> urllib.request.Request:
    """Die Anfrage an Gemini. Der Schlüssel steht im Kopf, nie in der URL."""
    prompt = f"{SYSTEM_PROMPT}\n\nStichpunkte:\n{stichpunkte}\n\nGewünschter Stil: {stil}"
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    return urllib.request.Request(
        GEMINI_URL,
        data=payload,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )


def frage_vorschlag(api_key: str, stichpunkte: str, stil: str) -> tuple[str | None, str | None]:
    """Fragt synchron einen Vorschlag an. Gibt (Text, None) oder (None, Fehlermeldung)."""
    try:
        with urllib.request.urlopen(baue_anfrage(api_key, stichpunkte, stil), timeout=60) as resp:
            antwort = json.loads(resp.read().decode("utf-8"))
        text = antwort["candidates"][0]["content"]["parts"][0]["text"].strip()
        # Hält sich das Modell nicht an die Vorgabe, LaTeX trotzdem in Auszeichnung überführen.
        return latex_zu_auszeichnung(text), None
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            msg = json.loads(body)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            msg = body[:300]
        return None, f"Gemini-Fehler: {msg}"
    except urllib.error.URLError as e:
        return None, f"Keine Verbindung zu Gemini: {e.reason}"
    except (KeyError, IndexError, ValueError):
        return None, "Gemini hat keinen Text geliefert. Bitte die Stichpunkte anpassen und erneut versuchen."
    except OSError as e:
        return None, str(e)


def generiere_text(api_key: str, stichpunkte: str, stil: str, callback):
    """Wie ``frage_vorschlag``, im Hintergrund.

    ``callback(text, fehler)`` wird aus dem Thread aufgerufen; der Aufrufer muss mit
    ``GLib.idle_add`` in den GTK-Hauptthread wechseln.
    """
    threading.Thread(
        target=lambda: callback(*frage_vorschlag(api_key, stichpunkte, stil)), daemon=True
    ).start()
