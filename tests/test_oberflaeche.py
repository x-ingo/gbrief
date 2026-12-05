# SPDX-License-Identifier: GPL-3.0-or-later
"""Oberfläche (SWR-7, SWR-11 bis SWR-13, SWR-15, SWR-17, SWR-20, SWR-23, SWR-24).

Braucht eine grafische Sitzung; ohne Anzeige werden die Tests übersprungen.
"""
import time

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
except ValueError:
    pytest.skip("GTK 4 / libadwaita nicht installiert", allow_module_level=True)
from gi.repository import Adw, Gdk, GLib, Gtk

if not Gtk.init_check() or Gdk.Display.get_default() is None:
    pytest.skip("keine grafische Sitzung", allow_module_level=True)

Adw.init()

import database as db
import window
from version import VERSION


def drehen(sekunden=0.05, bis=None):
    """Hauptschleife laufen lassen, bis ``bis()`` wahr ist oder die Zeit um ist."""
    ende = time.monotonic() + sekunden
    kontext = GLib.MainContext.default()
    while time.monotonic() < ende:
        while kontext.pending():
            kontext.iteration(False)
        if bis and bis():
            return True
        time.sleep(0.01)
    return bool(bis and bis())


def alle_widgets(wurzel):
    kind = wurzel.get_first_child()
    while kind:
        yield kind
        yield from alle_widgets(kind)
        kind = kind.get_next_sibling()


@pytest.fixture
def fenster(datenverzeichnis):
    db.absender_speichern("Maria Musterhaus", "Musterstr. 4", "67890", "Haus", "", "", "")
    f = window.BriefFenster()
    f.present()
    drehen(0.2)
    yield f
    f._beim_schliessen()
    f.destroy()
    drehen(0.05)


def text_von(f):
    return f._brieftext()


# ── SWR-11 ────────────────────────────────────────────────────────────────────

# SWR-11
def test_swr11_jede_aktion_hat_ihr_kuerzel(fenster):
    from main import kuerzel_registrieren

    app = Adw.Application(application_id="de.xhomie.gbrief.test")
    kuerzel_registrieren(app)
    verlangt = {
        "win.speichern": "<Control>s", "win.drucken": "<Control>p", "win.aktualisieren": "<Control>r",
        "win.fett": "<Control>b", "win.kursiv": "<Control>i", "win.unterstrichen": "<Control>u",
        "win.zoom-rein": "<Control>plus", "win.zoom-raus": "<Control>minus", "win.zoom-anpassen": "<Control>0",
        "win.tastenkuerzel": "<Control>question", "app.quit": "<Control>q",
    }
    for aktion, accel in verlangt.items():
        assert accel in app.get_accels_for_action(aktion), aktion
        if aktion.startswith("win."):
            assert fenster.lookup_action(aktion[4:]) is not None, aktion


# SWR-11
def test_swr11_speichern_ist_hauptaktion_in_der_kopfleiste(fenster):
    knoepfe = [w for w in alle_widgets(fenster) if isinstance(w, Gtk.Button)
               and w.get_action_name() == "win.speichern"]
    assert len(knoepfe) == 1 and knoepfe[0].has_css_class("suggested-action")
    assert knoepfe[0].get_ancestor(Adw.HeaderBar) is not None


# ── SWR-12 ────────────────────────────────────────────────────────────────────

def _hat_text(knopf):
    if knopf.get_label():
        return True
    kind = knopf.get_child()
    return isinstance(kind, Adw.ButtonContent) and bool(kind.get_label())


# SWR-12
def test_swr12_knoepfe_ohne_text_haben_tooltip_und_namen(fenster):
    geprueft = 0
    for w in alle_widgets(fenster):
        if isinstance(w, (Gtk.Button, Gtk.MenuButton)) and not isinstance(w.get_parent(), Gtk.MenuButton):
            if w.get_ancestor(Adw.HeaderBar) and w.get_parent().get_css_name() == "windowcontrols":
                continue  # Fensterknöpfe von GTK
            if _hat_text(w) or not w.get_mapped():
                continue  # beschriftet oder nicht sichtbar (z. B. interner Anwenden-Knopf von Adw.EntryRow)
            geprueft += 1
            assert w.get_tooltip_text(), w
            assert Gtk.test_accessible_has_property(w, Gtk.AccessibleProperty.LABEL), w.get_tooltip_text()
    assert geprueft >= 10


# ── SWR-13 ────────────────────────────────────────────────────────────────────

def _speichern_knopf(dialog):
    return next(w for w in alle_widgets(dialog) if isinstance(w, Gtk.Button) and w.get_label() == "Speichern")


def _zeile(dialog, titel_anfang):
    return next(w for w in alle_widgets(dialog) if isinstance(w, Adw.EntryRow) and w.get_title().startswith(titel_anfang))


# SWR-13
@pytest.mark.parametrize("art", ["absender", "empfaenger"])
# SWR-13
def test_swr13_speichern_nur_mit_name(fenster, art):
    dialog = getattr(fenster, f"_{art}_dialog")(None)
    drehen(0.1)
    knopf = _speichern_knopf(dialog)
    name = _zeile(dialog, "Name")
    assert not knopf.get_sensitive()
    name.set_text("Neu")
    assert knopf.get_sensitive()
    name.set_text("   ")
    assert not knopf.get_sensitive() and name.has_css_class("error")
    dialog.force_close()


# SWR-13
def test_swr13_vorschlagen_nur_mit_stichpunkten(fenster, monkeypatch):
    monkeypatch.setattr("ai_generator.lade_api_key", lambda: "k")
    dialog = fenster._ki_dialog()
    drehen(0.1)
    knopf = next(w for w in alle_widgets(dialog) if isinstance(w, Gtk.Button) and w.get_label() == "Vorschlagen")
    eingabe = next(w for w in alle_widgets(dialog) if isinstance(w, Gtk.TextView))
    assert not knopf.get_sensitive()
    eingabe.get_buffer().set_text("Kündigung")
    assert knopf.get_sensitive()
    dialog.force_close()


# ── SWR-14 (Oberfläche: Ändern behält Auswahl) ────────────────────────────────

# SWR-14
def test_swr14_geaenderter_empfaenger_bleibt_ausgewaehlt(fenster):
    db.empfaenger_speichern_oder_aktualisieren("A", "", "", "")
    eid = db.empfaenger_speichern_oder_aktualisieren("B", "", "", "")
    fenster._lade_empfaenger_liste(auswahl_id=eid)
    dialog = fenster._empfaenger_dialog(fenster._aktiver_empfaenger)
    _zeile(dialog, "Name").set_text("B geändert")
    _speichern_knopf(dialog).emit("clicked")
    drehen(0.1)
    assert fenster._aktiver_empfaenger["id"] == eid
    assert fenster._aktiver_empfaenger["name"] == "B geändert"
    assert len(db.alle_empfaenger()) == 2


# ── SWR-15 ────────────────────────────────────────────────────────────────────

# SWR-15
def test_swr15_empfaenger_durchsuchbar(fenster):
    assert fenster._empfaenger_zeile.get_enable_search()
    assert fenster._empfaenger_zeile.get_expression() is not None


# ── SWR-17 ────────────────────────────────────────────────────────────────────

# SWR-17
def test_swr17_ersetzen_und_rueckgaengig(fenster):
    fenster._source_buffer.set_text("Mein alter Text")
    fenster.vorschlag_anwenden("Vorschlag", "ersetzen")
    assert text_von(fenster) == "Vorschlag"
    fenster.vorschlag_rueckgaengig()
    assert text_von(fenster) == "Mein alter Text"


# SWR-17
def test_swr17_am_cursor_einfuegen(fenster):
    buf = fenster._source_buffer
    buf.set_text("Anfang\n\nEnde")
    buf.place_cursor(buf.get_iter_at_offset(6))
    fenster.vorschlag_anwenden("Mitte", "einfuegen")
    assert text_von(fenster) == "Anfang\n\nMitte\n\nEnde"


# ── SWR-20 ────────────────────────────────────────────────────────────────────

# SWR-20
def test_swr20_info_zeigt_version_und_lizenz(fenster):
    dialog = fenster._info_dialog()
    assert dialog.get_version() == VERSION
    assert dialog.get_license_type() == Gtk.License.GPL_3_0
    assert dialog.get_website().startswith("https://github.com/")
    dialog.force_close()


# SWR-20
def test_swr20_tastenkuerzel_dialog_listet_alle(fenster):
    dialog = fenster._tastenkuerzel_dialog()
    labels = [w for w in alle_widgets(dialog) if isinstance(w, Gtk.ShortcutLabel)]
    assert len(labels) == len(window.TASTENKUERZEL)
    dialog.force_close()


# ── SWR-23 ────────────────────────────────────────────────────────────────────

# SWR-23
def test_swr23_platzhalter_nur_bei_leerem_text(fenster):
    fenster._source_buffer.set_text("")
    assert fenster._platzhalter.get_visible()
    assert "**fett**" in fenster._platzhalter.get_label()
    fenster._source_buffer.set_text("x")
    assert not fenster._platzhalter.get_visible()


# ── SWR-24 ────────────────────────────────────────────────────────────────────

# SWR-24
def test_swr24_fett_umschliesst_auswahl(fenster):
    buf = fenster._source_buffer
    buf.set_text("ein Wort hier")
    buf.select_range(buf.get_iter_at_offset(4), buf.get_iter_at_offset(8))
    fenster.activate_action("win.fett", None)
    assert text_von(fenster) == "ein **Wort** hier"


# SWR-24
def test_swr24_ohne_auswahl_cursor_zwischen_markierungen(fenster):
    buf = fenster._source_buffer
    buf.set_text("")
    fenster.activate_action("win.kursiv", None)
    buf.insert_at_cursor("x")
    assert text_von(fenster) == "*x*"


# SWR-24
def test_swr24_liste_und_einfuegen_menue(fenster):
    buf = fenster._source_buffer
    buf.set_text("eins\nzwei")
    buf.select_range(buf.get_start_iter(), buf.get_end_iter())
    fenster.activate_action("win.nummerierung", None)
    assert text_von(fenster) == "1. eins\n2. zwei"
    buf.set_text("")
    fenster.activate_action("win.anfuehrungszeichen", None)
    assert text_von(fenster) == "„“"


# ── SWR-7 ─────────────────────────────────────────────────────────────────────

# SWR-7
def test_swr7_hinweis_ohne_empfaenger(fenster):
    fenster._kompiliere_jetzt()
    assert "Empfänger" in fenster._vorschau._info_label.get_label()
    assert not fenster.lookup_action("speichern").get_enabled()


# SWR-7
@pytest.mark.skipif(not __import__("shutil").which("latexmk"), reason="latexmk nicht installiert")
# SWR-7
def test_swr7_vorschau_entsteht_und_speichern_wird_frei(fenster):
    eid = db.empfaenger_speichern_oder_aktualisieren("Stadtwerke", "Weg 1", "12345", "Ort")
    fenster._lade_empfaenger_liste(auswahl_id=eid)
    fenster.activate_action("win.aktualisieren", None)
    assert drehen(30, bis=lambda: fenster._vorschau.hat_dokument)
    assert fenster.lookup_action("speichern").get_enabled()
    assert not fenster._veraltet
