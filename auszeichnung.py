# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ingo
"""Text für LaTeX aufbereiten (ADR-1).

- ``maskiere``: beliebigen Text zeichengetreu als LaTeX ausgeben (SWR-2).
- ``auszeichnung_zu_latex``: Brieftext mit einfacher Auszeichnung in LaTeX übersetzen (SWR-3).
- ``latex_zu_auszeichnung``: Brieftexte aus gbrief 1.0.x einmalig überführen (SWR-16).
- ``als_liste``, ``vorschlag_einfuegen``: reine Texthilfen für die Oberfläche (SWR-17, SWR-24).

Das Modul hängt nicht von GTK ab und ist vollständig testbar.
"""
from __future__ import annotations

import re

# Zeichen mit Sonderbedeutung in LaTeX bzw. in babel-ngerman (") und ihr Ersatz.
_ERSATZ = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    '"': r"\textquotedbl{}",
}

# Zeichenpaare, die die T1-Schrift sonst zu einer Ligatur verschmilzt (-- → –, ,, → „, << → « …).
_LIGATUR_PAARE = {"--", ",,", "''", "``", "<<", ">>", "!`", "?`"}


def maskiere(text: str) -> str:
    """Gibt ``text`` so zurück, dass LaTeX ihn Zeichen für Zeichen unverändert setzt."""
    teile: list[str] = []
    for i, zeichen in enumerate(text):
        teile.append(_ERSATZ.get(zeichen, zeichen))
        if text[i : i + 2] in _LIGATUR_PAARE:
            teile.append("{}")
    return "".join(teile)


def maskiere_zeilen(zeilen: list[str]) -> str:
    """Maskiert die nicht leeren Zeilen und verbindet sie mit ``\\\\`` (Anschriften, SWR-4)."""
    return r"\\".join(maskiere(z.strip()) for z in zeilen if z and z.strip())


# ── Auszeichnung → LaTeX ──────────────────────────────────────────────────────

# Reihenfolge zählt: ** vor *. Der Inhalt darf nicht mit Leerraum beginnen oder enden,
# damit „2 * 3 * 4“ nicht kursiv wird.
_INLINE = [
    # Fett darf Kursives enthalten: „**fett *kursiv***“.
    (re.compile(r"\*\*(?!\s)((?:[^*]|\*(?!\s)[^*]+?(?<!\s)\*)+?)(?<!\s)\*\*"), r"\textbf"),
    (re.compile(r"__(?![\s_])(.+?)(?<![\s_])__"), r"\underline"),
    (re.compile(r"\*(?![\s*])(.+?)(?<![\s*])\*"), r"\textit"),
]

_AUFZAEHLUNG = re.compile(r"^\s*[-•]\s+(.*)$")
_NUMMERIERUNG = re.compile(r"^\s*(\d+)[.)]\s+(.*)$")


def _inline(text: str) -> str:
    """Wandelt Hervorhebungen in einer Zeile um; alles andere wird maskiert."""
    treffer = None
    for muster, befehl in _INLINE:
        m = muster.search(text)
        if m and (treffer is None or m.start() < treffer[0].start()):
            treffer = (m, befehl)
    if treffer is None:
        return maskiere(text)
    m, befehl = treffer
    return (
        maskiere(text[: m.start()])
        + f"{befehl}{{{_inline(m.group(1))}}}"
        + _inline(text[m.end() :])
    )


def _zeilen_verbinden(zeilen: list[str]) -> str:
    # \newline statt \\: ein folgendes „[“ würde sonst als optionales Argument gelesen.
    return " \\newline\n".join(_inline(z) for z in zeilen)


def _block_zu_latex(zeilen: list[str]) -> str:
    """Ein Absatz: Folgen von Text- und Listenzeilen."""
    ausgabe: list[str] = []
    text: list[str] = []
    liste: list[list[str]] = []
    art: str | None = None
    start = 1

    def text_abschliessen():
        if text:
            ausgabe.append(_zeilen_verbinden(text))
            text.clear()

    def liste_abschliessen():
        nonlocal art
        if not liste:
            return
        umgebung = "itemize" if art == "aufzaehlung" else "enumerate"
        kopf = f"\\begin{{{umgebung}}}"
        if umgebung == "enumerate" and start != 1:
            kopf += f"\\setcounter{{enumi}}{{{start - 1}}}"
        punkte = "\n".join(r"\item{} " + _zeilen_verbinden(p) for p in liste)
        ausgabe.append(f"{kopf}\n{punkte}\n\\end{{{umgebung}}}")
        liste.clear()
        art = None

    for zeile in zeilen:
        m_auf = _AUFZAEHLUNG.match(zeile)
        m_num = _NUMMERIERUNG.match(zeile)
        if m_auf or m_num:
            neue_art = "aufzaehlung" if m_auf else "nummerierung"
            text_abschliessen()
            if art != neue_art:
                liste_abschliessen()
                art = neue_art
                if m_num:
                    start = int(m_num.group(1))
            liste.append([m_auf.group(1) if m_auf else m_num.group(2)])
        elif liste:
            liste[-1].append(zeile.strip())  # Fortsetzung des Listenpunkts
        else:
            text.append(zeile)
    text_abschliessen()
    liste_abschliessen()
    return "\n".join(ausgabe)


def auszeichnung_zu_latex(text: str) -> str:
    """Übersetzt den Brieftext nach SWR-3 in LaTeX.

    Leerzeile → Absatz, einfacher Zeilenwechsel → Zeilenumbruch, ``- `` Aufzählung, ``1. ``
    Nummerierung, ``**fett**``, ``*kursiv*``, ``__unterstrichen__``. Alles andere wird maskiert.
    """
    bloecke: list[list[str]] = [[]]
    for zeile in text.replace("\r\n", "\n").split("\n"):
        if zeile.strip():
            bloecke[-1].append(zeile.rstrip())
        elif bloecke[-1]:
            bloecke.append([])
    return "\n\n".join(_block_zu_latex(b) for b in bloecke if b)


# ── LaTeX aus gbrief 1.0.x → Auszeichnung ─────────────────────────────────────

_ALT_BEFEHL = re.compile(r"\\[a-zA-Z]+|\\\\|--")


def sieht_nach_latex_aus(text: str) -> bool:
    return bool(_ALT_BEFEHL.search(text))


def latex_zu_auszeichnung(text: str) -> str:
    """Überführt die LaTeX-Befehle, die gbrief 1.0.x eingefügt hat, in Auszeichnung (SWR-16).

    Unbekannte Befehle bleiben stehen und erscheinen danach als Zeichen im Brief.
    """
    if not sieht_nach_latex_aus(text):
        return text

    # Hervorhebungen, von innen nach außen (keine verschachtelten Klammern im Inhalt).
    paare = [
        (r"\\textbf\{([^{}]*)\}", r"**\1**"),
        (r"\\textit\{([^{}]*)\}", r"*\1*"),
        (r"\\emph\{([^{}]*)\}", r"*\1*"),
        (r"\\underline\{([^{}]*)\}", r"__\1__"),
    ]
    vorher = None
    while vorher != text:
        vorher = text
        for muster, ersatz in paare:
            text = re.sub(muster, ersatz, text)

    def liste(m: re.Match, nummeriert: bool) -> str:
        punkte = [p.strip() for p in re.split(r"\\item\b(?:\{\})?", m.group(1)) if p.strip()]
        if nummeriert:
            return "\n".join(f"{i}. {p}" for i, p in enumerate(punkte, 1))
        return "\n".join(f"- {p}" for p in punkte)

    text = re.sub(r"\\begin\{itemize\}(.*?)\\end\{itemize\}", lambda m: liste(m, False), text, flags=re.DOTALL)
    text = re.sub(r"\\begin\{enumerate\}(.*?)\\end\{enumerate\}", lambda m: liste(m, True), text, flags=re.DOTALL)

    ersetzungen = [
        (r"\\\\[ \t]*\n", "\n"),
        (r"\\\\", "\n"),
        (r"\\glqq\{\}\s?|\\glqq\s?", "„"),
        (r"\\grqq\{\}|\\grqq\b", "“"),
        (r"\\ldots\{\}|\\ldots\b|\\dots\b", "…"),
        (r"---", "—"),
        (r"--", "–"),
        (r"\\([&%$#_{}])", r"\1"),
    ]
    for muster, ersatz in ersetzungen:
        text = re.sub(muster, ersatz, text)
    return text


# ── Texthilfen für die Oberfläche ─────────────────────────────────────────────


def als_liste(text: str, nummeriert: bool) -> str:
    """Macht jede nicht leere Zeile zu einem Listenpunkt; vorhandene Marken werden ersetzt."""
    ergebnis: list[str] = []
    nummer = 0
    for zeile in text.split("\n"):
        if not zeile.strip():
            ergebnis.append(zeile)
            continue
        inhalt = zeile.strip()
        m = _AUFZAEHLUNG.match(inhalt) or _NUMMERIERUNG.match(inhalt)
        if m:
            inhalt = m.group(m.lastindex)
        nummer += 1
        ergebnis.append(f"{nummer}. {inhalt}" if nummeriert else f"- {inhalt}")
    return "\n".join(ergebnis)


def vorschlag_einfuegen(text: str, cursor: int, vorschlag: str, modus: str) -> str:
    """Übernimmt einen Textvorschlag (SWR-17).

    ``modus`` ist ``"ersetzen"`` oder ``"einfuegen"`` (an der Cursorposition, durch Leerzeilen
    vom vorhandenen Text getrennt).
    """
    if modus == "ersetzen" or not text.strip():
        return vorschlag
    if modus != "einfuegen":
        raise ValueError(f"unbekannter Modus: {modus}")
    cursor = max(0, min(cursor, len(text)))
    vor, nach = text[:cursor].rstrip("\n"), text[cursor:].lstrip("\n")
    teile = [t for t in (vor, vorschlag.strip("\n"), nach) if t]
    return "\n\n".join(teile)
