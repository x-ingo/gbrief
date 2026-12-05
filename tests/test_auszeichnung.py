# SPDX-License-Identifier: GPL-3.0-or-later
"""Maskierung und Auszeichnung ohne LaTeX-Lauf (SWR-2, SWR-3, SWR-16, SWR-17, SWR-24)."""
import pytest

from auszeichnung import (
    als_liste,
    auszeichnung_zu_latex,
    latex_zu_auszeichnung,
    maskiere,
    maskiere_zeilen,
    vorschlag_einfuegen,
)

# ── SWR-2: Maskierung ─────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    ("eingabe", "erwartet"),
    [
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{}", r"\{\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
        ("\\", r"\textbackslash{}"),
        ('"', r"\textquotedbl{}"),
        ("äöüß €„“–…", "äöüß €„“–…"),
    ],
)
# SWR-2
def test_swr2_sonderzeichen_werden_maskiert(eingabe, erwartet):
    assert maskiere(eingabe) == erwartet


# SWR-2
@pytest.mark.parametrize("paar", ["--", ",,", "''", "``", "<<", ">>"])
# SWR-2
def test_swr2_ligaturen_werden_unterbrochen(paar):
    # „--“ soll als zwei Bindestriche erscheinen, nicht als Gedankenstrich.
    assert maskiere(paar) == paar[0] + "{}" + paar[1]


# SWR-2
def test_swr2_platzhalter_in_eingaben_bleiben_wirkungslos():
    assert "%%" not in maskiere("%%BODY%%")


# SWR-4
def test_swr4_leere_anschriftzeilen_entfallen():
    assert maskiere_zeilen(["Firma & Co", "", "   ", " 12345 Ort "]) == r"Firma \& Co\\12345 Ort"


# ── SWR-3: Auszeichnung ───────────────────────────────────────────────────────

@pytest.mark.parametrize(
    ("eingabe", "erwartet"),
    [
        ("**fett**", r"\textbf{fett}"),
        ("*kursiv*", r"\textit{kursiv}"),
        ("__unter__", r"\underline{unter}"),
        ("**fett *kursiv***", r"\textbf{fett \textit{kursiv}}"),
        ("a **b** c *d*", r"a \textbf{b} c \textit{d}"),
        ("**50 % & mehr**", r"\textbf{50 \% \& mehr}"),
    ],
)
# SWR-3
def test_swr3_hervorhebungen(eingabe, erwartet):
    assert auszeichnung_zu_latex(eingabe) == erwartet


# SWR-3
@pytest.mark.parametrize("eingabe", ["2 * 3 * 4", "a**b", "** nichts **", "*", "__", "snake_case_name"])
# SWR-3
def test_swr3_unpaarige_markierungen_bleiben_zeichen(eingabe):
    ergebnis = auszeichnung_zu_latex(eingabe)
    assert r"\textbf" not in ergebnis and r"\textit" not in ergebnis and r"\underline" not in ergebnis


# SWR-3
def test_swr3_leerzeile_trennt_absaetze_zeilenwechsel_bricht_um():
    assert auszeichnung_zu_latex("eins\nzwei\n\n\ndrei") == "eins \\newline\nzwei\n\ndrei"


# SWR-3
def test_swr3_zeilenumbruch_vor_eckiger_klammer_ist_sicher():
    # „\\[“ würde LaTeX als optionales Argument lesen; \newline nicht.
    assert auszeichnung_zu_latex("Text\n[Anlage]") == "Text \\newline\n[Anlage]"


# SWR-3
def test_swr3_aufzaehlung():
    assert auszeichnung_zu_latex("Bitte:\n- eins\n- zwei") == (
        "Bitte:\n\\begin{itemize}\n\\item{} eins\n\\item{} zwei\n\\end{itemize}"
    )


# SWR-3
def test_swr3_nummerierung_mit_startwert():
    ergebnis = auszeichnung_zu_latex("3. drei\n4. vier")
    assert ergebnis.startswith("\\begin{enumerate}\\setcounter{enumi}{2}")
    assert ergebnis.count("\\item{}") == 2


# SWR-3
def test_swr3_fortsetzungszeile_gehoert_zum_listenpunkt():
    ergebnis = auszeichnung_zu_latex("- eins\n  weiter")
    assert "\\item{} eins \\newline\nweiter" in ergebnis


# SWR-3
def test_swr3_wechsel_von_aufzaehlung_zu_nummerierung():
    ergebnis = auszeichnung_zu_latex("- a\n1. b")
    assert "\\end{itemize}\n\\begin{enumerate}" in ergebnis


# ── SWR-16: Überführung alter Texte ───────────────────────────────────────────

# SWR-16
def test_swr16_latex_aus_1_0_wird_ueberfuehrt():
    alt = (
        "Ich \\textbf{kündige} \\textit{hiermit} \\underline{fristgerecht}.\\\\\n"
        "\\glqq Zitat\\grqq{} -- Ende\\ldots{}\n\n"
        "\\begin{itemize}\n  \\item eins\n  \\item zwei\n\\end{itemize}\n"
        "\\begin{enumerate}\n  \\item a\n  \\item b\n\\end{enumerate}\n"
        "50 \\% \\& mehr"
    )
    neu = latex_zu_auszeichnung(alt)
    assert neu == (
        "Ich **kündige** *hiermit* __fristgerecht__.\n"
        "„Zitat“ – Ende…\n\n"
        "- eins\n- zwei\n"
        "1. a\n2. b\n"
        "50 % & mehr"
    )


# SWR-16
def test_swr16_text_ohne_latex_bleibt_unveraendert():
    text = "Einfacher Text mit **fett** und 100 %."
    assert latex_zu_auszeichnung(text) == text


# SWR-16
def test_swr16_verschachtelte_hervorhebung():
    assert latex_zu_auszeichnung("\\textbf{a \\textit{b}}") == "**a *b***"


# ── SWR-24: Listen ────────────────────────────────────────────────────────────

# SWR-24
def test_swr24_zeilen_werden_aufzaehlung():
    assert als_liste("eins\n\nzwei", nummeriert=False) == "- eins\n\n- zwei"


# SWR-24
def test_swr24_vorhandene_marken_werden_ersetzt():
    assert als_liste("- eins\n- zwei", nummeriert=True) == "1. eins\n2. zwei"
    assert als_liste("1. eins\n2. zwei", nummeriert=False) == "- eins\n- zwei"


# ── SWR-17: Vorschlag übernehmen ──────────────────────────────────────────────

# SWR-17
def test_swr17_ersetzen():
    assert vorschlag_einfuegen("alt", 1, "neu", "ersetzen") == "neu"


# SWR-17
def test_swr17_am_cursor_einfuegen():
    assert vorschlag_einfuegen("Anfang\n\nEnde", 6, "Neu", "einfuegen") == "Anfang\n\nNeu\n\nEnde"


# SWR-17
def test_swr17_einfuegen_am_ende_und_in_leeren_text():
    assert vorschlag_einfuegen("Text", 99, "Neu", "einfuegen") == "Text\n\nNeu"
    assert vorschlag_einfuegen("  ", 0, "Neu", "einfuegen") == "Neu"


# SWR-17
def test_swr17_unbekannter_modus():
    with pytest.raises(ValueError):
        vorschlag_einfuegen("Text", 0, "Neu", "irgendwas")
