# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ingo
"""Sitzungszustand zwischen zwei Starts (SWR-16)."""
import json
import logging

from auszeichnung import latex_zu_auszeichnung
from database import DB_PATH

log = logging.getLogger(__name__)

SESSION_PATH = DB_PATH.parent / "session.json"

# 2 = Brieftext in Auszeichnung nach SWR-3; fehlt das Feld, stammt der Text aus gbrief 1.0.x (LaTeX).
FORMAT = 2

_STANDARD = {
    "absender_id": None,
    "empfaenger_id": None,
    "brieftext": "",
    "subject": "",
    "opening": "Sehr geehrte Damen und Herren,",
    "closing": "Mit freundlichen Grüßen",
}


def laden() -> dict:
    zustand = dict(_STANDARD)
    if SESSION_PATH.exists():
        try:
            zustand.update(json.loads(SESSION_PATH.read_text(encoding="utf-8")))
        except (OSError, ValueError) as e:
            log.warning("Sitzung nicht lesbar, beginne leer: %s", e)
            return dict(_STANDARD)
        if zustand.get("format") != FORMAT and zustand.get("brieftext"):
            zustand["brieftext"] = latex_zu_auszeichnung(zustand["brieftext"])
    zustand["format"] = FORMAT
    return zustand


def speichern(zustand: dict):
    SESSION_PATH.parent.mkdir(parents=True, exist_ok=True)
    daten = {**zustand, "format": FORMAT}
    SESSION_PATH.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")
