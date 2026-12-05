# SPDX-License-Identifier: GPL-3.0-or-later
"""Setzen mit latexmk (SWR-1 bis SWR-9, SWR-22). Läuft nur mit TeX Live und poppler-utils."""
import datetime
import os
import shutil
import struct
import subprocess
import zlib
from unittest import mock

import pytest

import latex_builder as lb

braucht_latex = pytest.mark.skipif(
    not (shutil.which("latexmk") and shutil.which("pdftotext") and shutil.which("pdfinfo")),
    reason="latexmk/pdftotext nicht installiert",
)

GRUNDDATEN = {
    "from_name": "Maria Musterhaus",
    "from_street": "Musterstr. 4",
    "from_zip": "67890",
    "from_city": "Haus",
    "to_name": "Stadtwerke Musterstadt",
    "to_street": "Postfach 1",
    "to_zip": "12345",
    "to_city": "Musterstadt",
    "subject": "Betreff",
    "opening": "Sehr geehrte Damen und Herren,",
    "closing": "Mit freundlichen Grüßen",
    "body": "Text.",
}


def setze(**aenderungen):
    pdf, fehler = lb.setze_brief({**GRUNDDATEN, **aenderungen})
    assert fehler is None, fehler
    return pdf


def text(pdf):
    return subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True, check=True).stdout


def kompakt(s):
    return " ".join(s.split())


def png(pfad, breite=4, hoehe=2):
    """Kleines, gültiges PNG ohne Bildbibliothek."""
    def chunk(art, daten):
        return struct.pack(">I", len(daten)) + art + daten + struct.pack(">I", zlib.crc32(art + daten))
    zeilen = b"".join(b"\x00" + b"\x00\x00\xff" * breite for _ in range(hoehe))
    pfad.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", breite, hoehe, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(zeilen))
        + chunk(b"IEND", b"")
    )
    return pfad


@pytest.fixture(autouse=True)
def aufraeumen():
    yield
    lb.alle_aufraeumen()


# SWR-1
@braucht_latex
# SWR-1
def test_swr1_a4_mit_allen_bestandteilen_und_anschrift_oben():
    pdf = setze(body="Der eigentliche Brieftext.")
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout
    assert "595.276 x 841.89 pts (A4)" in info
    inhalt = kompakt(text(pdf))
    for teil in ["Maria Musterhaus", "Stadtwerke Musterstadt", "Postfach 1", "12345 Musterstadt", "Betreff",
                 "Sehr geehrte Damen und Herren,", "Der eigentliche Brieftext.", "Mit freundlichen Grüßen"]:
        assert teil in inhalt
    # Lage des Anschriftfelds: oberes Drittel der Seite (y < 842/3 pt)
    bbox = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True, text=True, check=True).stdout
    zeile = next(z for z in bbox.splitlines() if ">Postfach<" in z)
    y = float(zeile.split('yMin="')[1].split('"')[0])
    assert y < 842 / 3


# SWR-2
@braucht_latex
# SWR-2
def test_swr2_alle_sonderzeichen_kommen_zeichengetreu_an():
    zeichen = "& % $ # _ { } ~ ^ \\ € „Zitat“ – … äöüß -- ,,x"
    pdf = setze(
        from_name=f"Absender {zeichen}",
        to_name=f"Empfänger {zeichen}",
        subject=f"Betreff {zeichen}",
        opening=f"Anrede {zeichen}",
        closing=f"Gruß {zeichen}",
        body=f"Text {zeichen}",
    )
    inhalt = text(pdf).replace("…", "...").replace(". . .", "...")
    erwartet = zeichen.replace("…", "...")
    for feld in ["Absender", "Empfänger", "Betreff", "Anrede", "Gruß", "Text"]:
        assert f"{feld} {erwartet}" in kompakt(inhalt), feld


# SWR-3
@braucht_latex
# SWR-3
def test_swr3_auszeichnung_wird_gesetzt():
    pdf = setze(body="**fett** *kursiv* __unter__\n\n- eins\n- zwei\n\n1. a\n2. b\nZeile [x]")
    inhalt = kompakt(text(pdf))
    assert "fett kursiv unter" in inhalt
    assert "**" not in inhalt and "__" not in inhalt
    assert "• eins • zwei" in inhalt
    assert "1. a 2. b" in inhalt


# SWR-4
@braucht_latex
# SWR-4
def test_swr4_empfaenger_nur_mit_name():
    pdf = setze(to_street="", to_zip="", to_city="")
    assert "Stadtwerke Musterstadt" in text(pdf)


# SWR-4
def test_swr4_vorlage_ohne_leere_anschriftzeilen():
    tex = lb._render_template({**GRUNDDATEN, "to_street": "", "to_zip": "", "to_city": ""})
    assert "\\begin{letter}{Stadtwerke Musterstadt}" in tex


# SWR-5
@braucht_latex
# SWR-5
def test_swr5_telefon_und_email_nur_wenn_angegeben():
    mit = kompakt(text(setze(from_phone="0621 123", from_email="a_b@example.org")))
    assert "0621 123" in mit and "a_b@example.org" in mit
    ohne = kompakt(text(setze()))
    assert "Telefon" not in ohne and "E-Mail" not in ohne


# SWR-6
@braucht_latex
# SWR-6
def test_swr6_logo_mit_sonderzeichen_im_pfad(tmp_path):
    ordner = tmp_path / "Mein Ordner #1 & Co"
    ordner.mkdir()
    logo = png(ordner / "logo mit leer.png")
    pdf = setze(from_logo=str(logo))
    if shutil.which("pdfimages"):
        liste = subprocess.run(["pdfimages", "-list", pdf], capture_output=True, text=True, check=True).stdout
        assert "image" in liste


# SWR-6
def test_swr6_fehlendes_logo_wird_benannt():
    pdf, fehler = lb.setze_brief({**GRUNDDATEN, "from_logo": "/gibt/es/nicht/firmenlogo.png"})
    assert pdf is None
    assert "firmenlogo.png" in fehler.meldung


# SWR-8
def test_swr8_fehler_mit_satz_und_details(tmp_path, monkeypatch):
    kaputt = tmp_path / "brief.tex"
    kaputt.write_text("\\documentclass{article}\\begin{document}\\undefiniert\\end{document}")
    monkeypatch.setattr(lb, "TEMPLATE_PATH", kaputt)
    if not shutil.which("latexmk"):
        pytest.skip("latexmk nicht installiert")
    pdf, fehler = lb.setze_brief(GRUNDDATEN)
    assert pdf is None
    assert fehler.meldung == "Der Brief konnte nicht erstellt werden."
    assert "Undefined control sequence" in fehler.details


# SWR-8
def test_swr8_zeitueberschreitung():
    with mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired("latexmk", 30)):
        pdf, fehler = lb.setze_brief(GRUNDDATEN)
    assert pdf is None and "30 Sekunden" in fehler.meldung


# SWR-8
def test_swr8_unbekanntes_zeichen_wird_erklaert():
    satz = lb.verstaendliche_meldung("! LaTeX Error: Unicode character ✓ (U+2713)")
    assert "„✓“" in satz


# SWR-9
def test_swr9_dateiname_vorschlag():
    assert lb.dateiname_vorschlag("Stadtwerke Müller & Co. KG", datetime.date(2026, 12, 5)) == (
        "2026-12-05-Stadtwerke_Müller___Co__KG-gbrief.pdf"
    )
    assert lb.dateiname_vorschlag("", datetime.date(2026, 1, 2)) == "2026-01-02-unbekannt-gbrief.pdf"


# SWR-9
def test_swr9_schreibfehler_kommt_als_oserror(tmp_path):
    quelle = tmp_path / "a.pdf"
    quelle.write_bytes(b"%PDF")
    with pytest.raises(OSError):
        lb.pdf_kopieren(str(quelle), str(tmp_path / "fehlt" / "b.pdf"))


# SWR-22
@braucht_latex
# SWR-22
def test_swr22_arbeitsverzeichnisse_werden_aufgeraeumt():
    pdfs = [setze(body=f"Lauf {i}") for i in range(3)]
    assert len(lb.offene_verzeichnisse()) == 3
    lb.aufraeumen(pdfs[0])
    assert not os.path.exists(os.path.dirname(pdfs[0]))
    lb.alle_aufraeumen()
    assert lb.offene_verzeichnisse() == []
    assert not any(os.path.exists(os.path.dirname(p)) for p in pdfs)


# SWR-22
def test_swr22_fehlgeschlagener_lauf_hinterlaesst_nichts():
    with mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired("latexmk", 30)):
        lb.setze_brief(GRUNDDATEN)
    assert lb.offene_verzeichnisse() == []
