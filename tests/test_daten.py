# SPDX-License-Identifier: GPL-3.0-or-later
"""Datenhaltung, Sitzung, KI-Anfrage und Version (SWR-14, SWR-16, SWR-18 bis SWR-21, SWR-25)."""
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from unittest import mock

import ai_generator
import database as db
import session

WURZEL = Path(__file__).resolve().parent.parent


# ── SWR-14 ────────────────────────────────────────────────────────────────────

# SWR-14
def test_swr14_empfaenger_aendern_behaelt_id(datenverzeichnis):
    eid = db.empfaenger_speichern_oder_aktualisieren("Alt GmbH", "Weg 1", "11111", "A")
    db.empfaenger_aktualisieren(eid, "Neu GmbH", "Weg 2", "22222", "B")
    alle = [dict(r) for r in db.alle_empfaenger()]
    assert len(alle) == 1
    assert alle[0]["id"] == eid and alle[0]["name"] == "Neu GmbH" and alle[0]["ort"] == "B"


# SWR-14
def test_swr14_gleicher_empfaenger_wird_keine_dublette(datenverzeichnis):
    a = db.empfaenger_speichern_oder_aktualisieren("X", "Y", "1", "Z")
    b = db.empfaenger_speichern_oder_aktualisieren("X", "Y", "1", "Z")
    assert a == b and len(db.alle_empfaenger()) == 1


# SWR-14
def test_swr14_absender_aendern_und_loeschen(datenverzeichnis):
    aid = db.absender_speichern("A", "", "", "", "", "", "")
    db.absender_aktualisieren(aid, "B", "S", "1", "O", "T", "E", "/l.png")
    assert [dict(r)["name"] for r in db.alle_absender()] == ["B"]
    db.absender_loeschen(aid)
    assert db.alle_absender() == []


# ── SWR-16 ────────────────────────────────────────────────────────────────────

# SWR-16
def test_swr16_sitzung_speichern_und_laden(datenverzeichnis):
    zustand = {
        "absender_id": 3, "empfaenger_id": 7, "brieftext": "**Text**", "subject": "S",
        "opening": "Hallo,", "closing": "Gruß", "fenster_breite": 1000, "fenster_hoehe": 700,
        "paned_position": 420,
    }
    session.speichern(zustand)
    geladen = session.laden()
    for k, v in zustand.items():
        assert geladen[k] == v
    assert geladen["format"] == session.FORMAT


# SWR-16
def test_swr16_alte_sitzung_wird_ueberfuehrt(datenverzeichnis):
    session.SESSION_PATH.write_text(json.dumps({"brieftext": "\\textbf{alt}\\\\\nweiter"}), encoding="utf-8")
    assert session.laden()["brieftext"] == "**alt**\nweiter"


# SWR-16
def test_swr16_neue_sitzung_wird_nicht_nochmals_ueberfuehrt(datenverzeichnis):
    session.speichern({"brieftext": "Pfeil -- bleibt"})
    assert session.laden()["brieftext"] == "Pfeil -- bleibt"


# SWR-16
def test_swr16_kaputte_sitzung_beginnt_leer(datenverzeichnis):
    session.SESSION_PATH.write_text("{kaputt", encoding="utf-8")
    assert session.laden()["brieftext"] == ""


# ── SWR-18 ────────────────────────────────────────────────────────────────────

# SWR-18
def test_swr18_schluessel_nur_im_kopf_nur_stichpunkte_und_ton():
    anfrage = ai_generator.baue_anfrage("GEHEIM123", "Kündigung, Bestätigung", "formell")
    assert "GEHEIM123" not in anfrage.full_url
    assert anfrage.get_header("X-goog-api-key") == "GEHEIM123"
    rumpf = json.loads(anfrage.data)
    prompt = rumpf["contents"][0]["parts"][0]["text"]
    assert prompt.endswith("Stichpunkte:\nKündigung, Bestätigung\n\nGewünschter Stil: formell")
    assert set(rumpf) == {"contents"}


# SWR-18
def test_swr18_vorschlag_wird_ausgewertet():
    antwort = json.dumps({"candidates": [{"content": {"parts": [{"text": " Hallo \\textbf{Welt} "}]}}]})
    with mock.patch("urllib.request.urlopen") as urlopen:
        urlopen.return_value.__enter__.return_value.read.return_value = antwort.encode()
        text, fehler = ai_generator.frage_vorschlag("k", "x", "formell")
    assert fehler is None and text == "Hallo **Welt**"


# SWR-18
def test_swr18_ohne_verbindung_verstaendlicher_fehler():
    import urllib.error

    with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("kein Netz")):
        text, fehler = ai_generator.frage_vorschlag("k", "x", "formell")
    assert text is None and "Keine Verbindung" in fehler


# ── SWR-19 ────────────────────────────────────────────────────────────────────

# SWR-19
def test_swr19_schluessel_nur_fuer_benutzer_lesbar(datenverzeichnis):
    ai_generator.CONFIG_PATH.write_text("{}", encoding="utf-8")
    os.chmod(ai_generator.CONFIG_PATH, 0o644)
    ai_generator.speichere_api_key("  abc  ")
    assert stat.S_IMODE(os.stat(ai_generator.CONFIG_PATH).st_mode) == 0o600
    assert ai_generator.lade_api_key() == "abc"


# ── SWR-21 ────────────────────────────────────────────────────────────────────

# SWR-21
def test_swr21_daten_unter_xdg_data_home(tmp_path):
    befehl = "import database, session, ai_generator; print(database.DB_PATH, session.SESSION_PATH, ai_generator.CONFIG_PATH)"
    aus = subprocess.run(
        [sys.executable, "-c", befehl], cwd=WURZEL, capture_output=True, text=True, check=True,
        env={**os.environ, "XDG_DATA_HOME": str(tmp_path)},
    ).stdout.split()
    assert aus == [str(tmp_path / "gbrief" / n) for n in ("gbrief.db", "session.json", "config.json")]


# SWR-21
def test_swr21_netz_nur_im_ki_modul():
    for datei in WURZEL.glob("*.py"):
        if datei.name == "ai_generator.py":
            continue
        inhalt = datei.read_text(encoding="utf-8")
        assert not re.search(r"\b(urllib|http\.client|socket|requests)\b", inhalt), datei.name


# ── SWR-25 ────────────────────────────────────────────────────────────────────

# SWR-25
def test_swr25_version_steht_nur_in_version_py():
    from version import VERSION

    assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION)
    for datei in WURZEL.glob("*.py"):
        if datei.name != "version.py":
            assert not re.search(r'VERSION\s*=\s*"', datei.read_text(encoding="utf-8")), datei.name


# SWR-25
def test_swr25_release_workflow_baut_aus_dem_tag():
    wf = (WURZEL / ".github/workflows/build-deb.yml").read_text(encoding="utf-8")
    assert '- "v*"' in wf and "dch --newversion" in wf and "dpkg-buildpackage" in wf
