# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ingo
"""Das Hauptfenster von gbrief. Gestaltung: docs/gestaltung.md."""
from __future__ import annotations

import logging
import os

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
gi.require_version("Poppler", "0.18")

from gi.repository import Adw, Gio, GLib, Gtk, GtkSource, Poppler

import ai_generator
import database as db
import latex_builder
import session
from auszeichnung import als_liste, vorschlag_einfuegen
from preview import PdfVorschau
from version import VERSION

log = logging.getLogger(__name__)

APP_ID = "de.xhomie.gbrief"
PROJEKTSEITE = "https://github.com/x-ingo/gbrief"
DEBOUNCE_MS = 1200
LEERER_EMPFAENGER = {"name": "", "strasse": "", "plz": "", "ort": ""}

PLATZHALTER_TEXT = (
    "Brieftext hier schreiben – Anrede und Grußformel setzt gbrief selbst.\n\n"
    "**fett**, *kursiv*, __unterstrichen__\n"
    "- Aufzählung\n"
    "1. Nummerierung\n\n"
    "Leerzeile = neuer Absatz"
)

# Aktion, Tastenkürzel, Beschreibung (SWR-11). main.py registriert sie, der Dialog
# „Tastenkürzel“ zeigt sie an.
TASTENKUERZEL: list[tuple[str, str, list[str], str]] = [
    ("Brief", "win.speichern", ["<Control>s"], "PDF speichern"),
    ("Brief", "win.drucken", ["<Control>p"], "Drucken"),
    ("Brief", "win.aktualisieren", ["<Control>r"], "Vorschau neu erzeugen"),
    ("Text", "win.fett", ["<Control>b"], "Fett"),
    ("Text", "win.kursiv", ["<Control>i"], "Kursiv"),
    ("Text", "win.unterstrichen", ["<Control>u"], "Unterstrichen"),
    ("Vorschau", "win.zoom-rein", ["<Control>plus", "<Control>equal", "<Control>KP_Add"], "Vergrößern"),
    ("Vorschau", "win.zoom-raus", ["<Control>minus", "<Control>KP_Subtract"], "Verkleinern"),
    ("Vorschau", "win.zoom-anpassen", ["<Control>0"], "An Breite anpassen"),
    ("Allgemein", "win.tastenkuerzel", ["<Control>question"], "Tastenkürzel"),
    ("Allgemein", "app.quit", ["<Control>q"], "Beenden"),
]


def benenne(widget: Gtk.Widget, name: str) -> Gtk.Widget:
    """Tooltip und zugänglicher Name für Bedienelemente ohne Textbeschriftung (SWR-12)."""
    widget.set_tooltip_text(name)
    widget.update_property([Gtk.AccessibleProperty.LABEL], [name])
    return widget


def _symbol_knopf(icon: str, name: str, aktion: str | None = None, ersatz: str | None = None) -> Gtk.Button:
    """Knopf mit Symbol; fehlt das Symbol im Thema, wird ``ersatz`` als Text gezeigt."""
    knopf = Gtk.Button()
    theme = Gtk.IconTheme.get_for_display(knopf.get_display())
    if ersatz and not theme.has_icon(icon):
        knopf.set_label(ersatz)
    else:
        knopf.set_icon_name(icon)
    if aktion:
        knopf.set_action_name(aktion)
    return benenne(knopf, name)


class BriefFenster(Adw.ApplicationWindow):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("gbrief")
        self.set_default_size(1200, 800)

        self._kompilier_timer: int | None = None
        self._kompilier_nummer = 0
        self._aktuelles_pdf: str | None = None
        self._aktiver_absender: dict | None = None
        self._aktiver_empfaenger: dict = dict(LEERER_EMPFAENGER)
        self._absender_daten: list[dict] = []
        self._empfaenger_daten: list[dict] = []
        self._lade_listen = False
        self._rueckgaengig_text: str | None = None
        self._veraltet = True  # Eingaben seit dem letzten PDF geändert
        self._danach = None  # Aktion, die auf das nächste aktuelle PDF wartet

        db.init_db()
        self._aktionen_anlegen()
        self._baue_ui()
        self._sitzung_laden()
        self.connect("close-request", self._beim_schliessen)

    # ------------------------------------------------------------------ #
    # Aktionen
    # ------------------------------------------------------------------ #

    def _aktionen_anlegen(self):
        aktionen = {
            "speichern": lambda: self._speichern_als(),
            "drucken": lambda: self._drucken(),
            "aktualisieren": lambda: self._kompiliere_jetzt(),
            "fett": lambda: self._text_einfuegen("**", "**"),
            "kursiv": lambda: self._text_einfuegen("*", "*"),
            "unterstrichen": lambda: self._text_einfuegen("__", "__"),
            "aufzaehlung": lambda: self._als_liste(nummeriert=False),
            "nummerierung": lambda: self._als_liste(nummeriert=True),
            "gedankenstrich": lambda: self._text_einfuegen(" – "),
            "anfuehrungszeichen": lambda: self._text_einfuegen("„", "“"),
            "auslassung": lambda: self._text_einfuegen("…"),
            "ki": lambda: self._ki_dialog(),
            "zoom-rein": lambda: self._zoom_aendern(0.1),
            "zoom-raus": lambda: self._zoom_aendern(-0.1),
            "zoom-anpassen": lambda: self._vorschau.zoom_an_breite_anpassen(),
            "einstellungen": lambda: self._einstellungen(),
            "tastenkuerzel": lambda: self._tastenkuerzel_dialog(),
            "info": lambda: self._info_dialog(),
        }
        for name, funktion in aktionen.items():
            aktion = Gio.SimpleAction.new(name, None)
            aktion.connect("activate", lambda _a, _p, f=funktion: f())
            self.add_action(aktion)
        # Speichern und Drucken erst, wenn es ein aktuelles PDF gibt.
        self._pdf_aktionen_freigeben(False)

    def _pdf_aktionen_freigeben(self, frei: bool):
        for name in ("speichern", "drucken"):
            self.lookup_action(name).set_enabled(frei)

    # ------------------------------------------------------------------ #
    # UI-Aufbau
    # ------------------------------------------------------------------ #

    def _baue_ui(self):
        header = Adw.HeaderBar()

        menu = Gio.Menu()
        menu.append("Einstellungen", "win.einstellungen")
        menu.append("Tastenkürzel", "win.tastenkuerzel")
        menu.append("Über gbrief", "win.info")
        menu_btn = Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu, primary=True)
        benenne(menu_btn, "Hauptmenü")
        header.pack_end(menu_btn)

        # Hauptaktion (HIG): hervorgehoben, mit Text
        speichern_btn = Gtk.Button(action_name="win.speichern")
        speichern_btn.set_child(Adw.ButtonContent(icon_name="document-save-symbolic", label="PDF speichern"))
        speichern_btn.add_css_class("suggested-action")
        speichern_btn.set_tooltip_text("PDF speichern (Strg+S)")
        header.pack_end(speichern_btn)

        drucken_btn = _symbol_knopf("printer-symbolic", "Drucken (Strg+P)", "win.drucken")
        header.pack_end(drucken_btn)

        self._paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self._paned.set_shrink_start_child(False)
        self._paned.set_shrink_end_child(False)
        self._paned.set_start_child(self._baue_eingabeseite())
        self._paned.set_end_child(self._baue_vorschauseite())

        self._toasts = Adw.ToastOverlay(child=self._paned)

        ansicht = Adw.ToolbarView()
        ansicht.add_top_bar(header)
        ansicht.set_content(self._toasts)
        self.set_content(ansicht)

    def _auswahl_zeile(self, titel: str, neu_name: str, bearbeiten_name: str, neu_cb, bearbeiten_cb, suche: bool):
        zeile = Adw.ComboRow(title=titel)
        liste = Gtk.StringList()
        zeile.set_model(liste)
        if suche:
            zeile.set_enable_search(True)
            zeile.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
        for icon, name, cb in (
            ("list-add-symbolic", neu_name, neu_cb),
            ("document-edit-symbolic", bearbeiten_name, bearbeiten_cb),
        ):
            knopf = _symbol_knopf(icon, name)
            knopf.set_valign(Gtk.Align.CENTER)
            knopf.add_css_class("flat")
            knopf.connect("clicked", lambda _b, f=cb: f())
            zeile.add_suffix(knopf)
        return zeile, liste

    def _baue_eingabeseite(self):
        felder_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        felder_box.set_margin_top(12)
        felder_box.set_margin_bottom(6)
        felder_box.set_margin_start(12)
        felder_box.set_margin_end(12)

        # --- Absender / Empfänger ---
        personen = Adw.PreferencesGroup()
        self._absender_zeile, self._absender_liste = self._auswahl_zeile(
            "Absender", "Neuen Absender anlegen", "Absender bearbeiten",
            lambda: self._absender_dialog(None),
            lambda: self._absender_dialog(self._aktiver_absender),
            suche=False,
        )
        self._absender_zeile.connect("notify::selected", self._absender_geaendert)
        personen.add(self._absender_zeile)

        self._empfaenger_zeile, self._empfaenger_liste = self._auswahl_zeile(
            "Empfänger", "Neuen Empfänger anlegen", "Empfänger bearbeiten",
            lambda: self._empfaenger_dialog(None),
            lambda: self._empfaenger_dialog(self._aktiver_empfaenger if self._aktiver_empfaenger.get("id") else None),
            suche=True,
        )
        self._empfaenger_zeile.connect("notify::selected", self._empfaenger_geaendert)
        personen.add(self._empfaenger_zeile)
        felder_box.append(personen)

        # --- Brief ---
        brief_gruppe = Adw.PreferencesGroup(title="Brief")
        self._subject = Adw.EntryRow(title="Betreff")
        self._opening = Adw.EntryRow(title="Anrede", text="Sehr geehrte Damen und Herren,")
        self._closing = Adw.EntryRow(title="Grußformel", text="Mit freundlichen Grüßen")
        for zeile in (self._subject, self._opening, self._closing):
            zeile.connect("changed", self._eingabe_geaendert)
            brief_gruppe.add(zeile)
        felder_box.append(brief_gruppe)

        felder_scroll = Gtk.ScrolledWindow()
        felder_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        felder_scroll.set_min_content_width(420)
        felder_scroll.set_propagate_natural_height(True)
        felder_scroll.set_child(felder_box)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.append(felder_scroll)
        outer.append(self._baue_formatleiste())

        # --- Brieftext mit Platzhalter (SWR-23) ---
        self._source_view = GtkSource.View()
        self._source_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self._source_view.set_monospace(False)
        self._source_view.set_auto_indent(True)
        self._source_view.set_pixels_below_lines(2)
        for setze in (
            self._source_view.set_left_margin,
            self._source_view.set_right_margin,
            self._source_view.set_top_margin,
            self._source_view.set_bottom_margin,
        ):
            setze(10)
        self._source_view.update_property([Gtk.AccessibleProperty.LABEL], ["Brieftext"])
        self._source_buffer = self._source_view.get_buffer()
        stil = Adw.StyleManager.get_default()
        stil.connect("notify::dark", lambda *_: self._farbschema_setzen())
        self._farbschema_setzen()
        self._source_buffer.connect("changed", self._eingabe_geaendert)
        self._source_buffer.connect("changed", lambda *_: self._platzhalter_aktualisieren())

        # Strg+B/I/U vor den eingebauten Tastenbelegungen der Textansicht abfangen.
        kuerzel = Gtk.ShortcutController()
        kuerzel.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        for _gruppe, aktion, accels, _text in TASTENKUERZEL:
            if aktion in ("win.fett", "win.kursiv", "win.unterstrichen"):
                kuerzel.add_shortcut(
                    Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string(accels[0]), Gtk.NamedAction.new(aktion))
                )
        self._source_view.add_controller(kuerzel)

        text_scroll = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        text_scroll.set_child(self._source_view)

        self._platzhalter = Gtk.Label(label=PLATZHALTER_TEXT, xalign=0, yalign=0)
        self._platzhalter.set_halign(Gtk.Align.START)
        self._platzhalter.set_valign(Gtk.Align.START)
        self._platzhalter.set_margin_start(12)
        self._platzhalter.set_margin_top(10)
        self._platzhalter.set_can_target(False)
        self._platzhalter.add_css_class("dim-label")

        ueberlagerung = Gtk.Overlay(child=text_scroll)
        ueberlagerung.add_overlay(self._platzhalter)

        text_frame = Gtk.Frame(child=ueberlagerung, vexpand=True)
        text_frame.set_margin_start(12)
        text_frame.set_margin_end(12)
        text_frame.set_margin_bottom(12)
        outer.append(text_frame)
        return outer

    def _baue_formatleiste(self):
        """Häufige Auszeichnung als Knöpfe, seltene Zeichen im Menü „Einfügen“ (SWR-24)."""
        leiste = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        leiste.set_margin_top(6)
        leiste.set_margin_bottom(6)
        leiste.set_margin_start(12)
        leiste.set_margin_end(12)

        def gruppe(*knoepfe):
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
            box.add_css_class("linked")
            for k in knoepfe:
                box.append(k)
            leiste.append(box)

        gruppe(
            _symbol_knopf("format-text-bold-symbolic", "Fett (Strg+B)", "win.fett", "B"),
            _symbol_knopf("format-text-italic-symbolic", "Kursiv (Strg+I)", "win.kursiv", "I"),
            _symbol_knopf("format-text-underline-symbolic", "Unterstrichen (Strg+U)", "win.unterstrichen", "U"),
        )
        gruppe(
            _symbol_knopf("view-list-bullet-symbolic", "Aufzählung", "win.aufzaehlung", "•"),
            _symbol_knopf("view-list-ordered-symbolic", "Nummerierung", "win.nummerierung", "1."),
        )

        einfuegen = Gio.Menu()
        einfuegen.append("Gedankenstrich –", "win.gedankenstrich")
        einfuegen.append("Anführungszeichen „…“", "win.anfuehrungszeichen")
        einfuegen.append("Auslassungspunkte …", "win.auslassung")
        einfuegen_btn = Gtk.MenuButton(label="Einfügen", menu_model=einfuegen, always_show_arrow=True)
        einfuegen_btn.set_tooltip_text("Sonderzeichen einfügen")
        leiste.append(einfuegen_btn)

        leiste.append(Gtk.Box(hexpand=True))

        ki_btn = Gtk.Button(action_name="win.ki")
        ki_btn.set_child(Adw.ButtonContent(icon_name="document-edit-symbolic", label="Textvorschlag …"))
        ki_btn.set_tooltip_text("Text aus Stichpunkten vorschlagen lassen (Google Gemini)")
        leiste.append(ki_btn)
        return leiste

    def _baue_vorschauseite(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

        leiste = Gtk.CenterBox()
        leiste.set_margin_top(6)
        leiste.set_margin_bottom(6)
        leiste.set_margin_start(6)
        leiste.set_margin_end(6)

        zoom_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        zoom_box.append(_symbol_knopf("zoom-out-symbolic", "Verkleinern (Strg+−)", "win.zoom-raus"))
        self._zoom_label = Gtk.Label(label="–", width_chars=5)
        zoom_box.append(self._zoom_label)
        zoom_box.append(_symbol_knopf("zoom-in-symbolic", "Vergrößern (Strg++)", "win.zoom-rein"))
        zoom_box.append(_symbol_knopf("zoom-fit-best-symbolic", "An Breite anpassen (Strg+0)", "win.zoom-anpassen"))
        for k in zoom_box:
            if isinstance(k, Gtk.Button):
                k.add_css_class("flat")
        leiste.set_center_widget(zoom_box)

        neu_btn = _symbol_knopf("view-refresh-symbolic", "Vorschau neu erzeugen (Strg+R)", "win.aktualisieren")
        neu_btn.add_css_class("flat")
        leiste.set_end_widget(neu_btn)
        box.append(leiste)
        box.append(Gtk.Separator())

        self._vorschau = PdfVorschau(zoom_geaendert_cb=self._zoom_label_aktualisieren)
        self._vorschau.zeige_info("Warten auf Eingabe …")
        box.append(self._vorschau)
        return box

    def _farbschema_setzen(self):
        """Textfeld folgt hellem/dunklem Stil (sonst bleibt es im dunklen Modus weiß)."""
        dunkel = Adw.StyleManager.get_default().get_dark()
        schemata = GtkSource.StyleSchemeManager.get_default()
        schema = schemata.get_scheme("Adwaita-dark" if dunkel else "Adwaita")
        if schema:
            self._source_buffer.set_style_scheme(schema)

    def _platzhalter_aktualisieren(self):
        self._platzhalter.set_visible(self._source_buffer.get_char_count() == 0)

    # ------------------------------------------------------------------ #
    # Sitzungszustand (SWR-16)
    # ------------------------------------------------------------------ #

    def _sitzung_laden(self):
        zustand = session.laden()
        self.set_default_size(zustand.get("fenster_breite", 1200), zustand.get("fenster_hoehe", 800))
        paned_pos = zustand.get("paned_position")

        def _layout_fertig(*_):
            breite = self.get_width()
            if breite < 100:
                return True  # Fenster noch nicht dargestellt, erneut versuchen
            self._paned.set_position(paned_pos or int(breite * 0.40))
            return False

        GLib.idle_add(_layout_fertig)

        self._lade_absender_liste(auswahl_id=zustand.get("absender_id"))
        self._lade_empfaenger_liste(auswahl_id=zustand.get("empfaenger_id"))
        self._source_buffer.set_text(zustand.get("brieftext") or "")
        self._subject.set_text(zustand.get("subject") or "")
        self._opening.set_text(zustand.get("opening") or "")
        self._closing.set_text(zustand.get("closing") or "")
        self._platzhalter_aktualisieren()
        self._starte_debounce()

    def sitzungszustand(self) -> dict:
        buf = self._source_buffer
        return {
            "absender_id": self._aktiver_absender.get("id") if self._aktiver_absender else None,
            "empfaenger_id": self._aktiver_empfaenger.get("id"),
            "brieftext": buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False),
            "subject": self._subject.get_text(),
            "opening": self._opening.get_text(),
            "closing": self._closing.get_text(),
            "fenster_breite": self.get_width() or 1200,
            "fenster_hoehe": self.get_height() or 800,
            "paned_position": self._paned.get_position(),
        }

    def _beim_schliessen(self, *_):
        try:
            session.speichern(self.sitzungszustand())
        except OSError as e:
            log.error("Sitzung konnte nicht gespeichert werden: %s", e)
        if self._kompilier_timer is not None:
            GLib.source_remove(self._kompilier_timer)
            self._kompilier_timer = None
        latex_builder.alle_aufraeumen()
        return False  # Fenster normal schließen lassen

    # ------------------------------------------------------------------ #
    # Absender und Empfänger
    # ------------------------------------------------------------------ #

    def _liste_fuellen(self, liste: Gtk.StringList, namen: list[str]):
        self._lade_listen = True
        try:
            liste.splice(0, liste.get_n_items(), namen)
        finally:
            self._lade_listen = False

    def _lade_absender_liste(self, auswahl_id=None):
        self._absender_daten = [dict(r) for r in db.alle_absender()]
        self._liste_fuellen(self._absender_liste, [a["name"] for a in self._absender_daten])
        idx = next((i for i, a in enumerate(self._absender_daten) if a["id"] == auswahl_id), 0)
        if self._absender_daten:
            self._lade_listen = True
            self._absender_zeile.set_selected(idx)
            self._lade_listen = False
            self._aktiver_absender = self._absender_daten[idx]
        else:
            self._aktiver_absender = None

    def _lade_empfaenger_liste(self, auswahl_id=None):
        self._empfaenger_daten = [dict(r) for r in db.alle_empfaenger()]
        self._liste_fuellen(self._empfaenger_liste, [e["name"] for e in self._empfaenger_daten])
        idx = next((i for i, e in enumerate(self._empfaenger_daten) if e["id"] == auswahl_id), 0)
        if self._empfaenger_daten:
            self._lade_listen = True
            self._empfaenger_zeile.set_selected(idx)
            self._lade_listen = False
            self._aktiver_empfaenger = self._empfaenger_daten[idx]
        else:
            self._aktiver_empfaenger = dict(LEERER_EMPFAENGER)

    def _absender_geaendert(self, zeile, _param):
        idx = zeile.get_selected()
        if not self._lade_listen and 0 <= idx < len(self._absender_daten):
            self._aktiver_absender = self._absender_daten[idx]
            self._starte_debounce()

    def _empfaenger_geaendert(self, zeile, _param):
        idx = zeile.get_selected()
        if not self._lade_listen and 0 <= idx < len(self._empfaenger_daten):
            self._aktiver_empfaenger = self._empfaenger_daten[idx]
            self._starte_debounce()

    def _formular_dialog(self, titel, felder, daten, speichern, loeschen=None, loeschen_text="", zusatz=None):
        """Dialog für Absender und Empfänger.

        ``felder``: Liste aus (Schlüssel, Titel); das erste Feld ist Pflicht (SWR-13).
        ``speichern(werte)`` und ``loeschen()`` führen die Änderung aus.
        ``zusatz(gruppe)`` fügt weitere Zeilen an und gibt eine Funktion zurück, die deren Werte liefert.
        """
        dialog = Adw.Dialog(title=titel, content_width=440)
        header = Adw.HeaderBar()
        speichern_btn = Gtk.Button(label="Speichern")
        speichern_btn.add_css_class("suggested-action")
        header.pack_end(speichern_btn)

        seite = Adw.PreferencesPage()
        gruppe = Adw.PreferencesGroup()
        zeilen: dict[str, Adw.EntryRow] = {}
        for schluessel, feldtitel in felder:
            zeile = Adw.EntryRow(title=feldtitel)
            if daten and daten.get(schluessel):
                zeile.set_text(daten[schluessel])
            gruppe.add(zeile)
            zeilen[schluessel] = zeile
        zusatz_werte = zusatz(gruppe) if zusatz else (dict)
        seite.add(gruppe)

        pflicht = zeilen[felder[0][0]]
        pflicht.set_title(f"{felder[0][1]} (Pflichtfeld)")
        beruehrt = {"ja": False}

        def pruefen(*_):
            leer = not pflicht.get_text().strip()
            speichern_btn.set_sensitive(not leer)
            if leer and beruehrt["ja"]:
                pflicht.add_css_class("error")
            else:
                pflicht.remove_css_class("error")

        def geaendert(*_):
            beruehrt["ja"] = True
            pruefen()

        pflicht.connect("changed", geaendert)
        pruefen()

        def _speichern(*_):
            if not speichern_btn.get_sensitive():
                return
            werte = {k: z.get_text().strip() for k, z in zeilen.items()}
            werte.update(zusatz_werte())
            speichern(werte)
            dialog.close()

        speichern_btn.connect("clicked", _speichern)
        for z in zeilen.values():
            z.connect("entry-activated", _speichern)

        if loeschen:
            loeschen_gruppe = Adw.PreferencesGroup()
            loeschen_zeile = Adw.ButtonRow(title=loeschen_text)
            loeschen_zeile.add_css_class("destructive-action")

            def _loeschen(_row):
                frage = Adw.AlertDialog(
                    heading=f"{loeschen_text}?",
                    body=f"„{daten.get('name', '')}“ wird endgültig entfernt.",
                )
                frage.add_response("abbrechen", "Abbrechen")
                frage.add_response("loeschen", "Löschen")
                frage.set_response_appearance("loeschen", Adw.ResponseAppearance.DESTRUCTIVE)
                frage.set_default_response("abbrechen")
                frage.set_close_response("abbrechen")

                def _antwort(_d, antwort):
                    if antwort == "loeschen":
                        loeschen()
                        dialog.close()

                frage.connect("response", _antwort)
                frage.present(dialog)

            loeschen_zeile.connect("activated", _loeschen)
            loeschen_gruppe.add(loeschen_zeile)
            seite.add(loeschen_gruppe)  # unter den Feldern

        ansicht = Adw.ToolbarView()
        ansicht.add_top_bar(header)
        ansicht.set_content(seite)
        dialog.set_child(ansicht)
        dialog.present(self)
        return dialog

    def _absender_dialog(self, daten: dict | None):
        def speichern(werte):
            if daten is None:
                neue_id = db.absender_speichern(**werte)
            else:
                db.absender_aktualisieren(daten["id"], **werte)
                neue_id = daten["id"]
            self._lade_absender_liste(auswahl_id=neue_id)
            self._starte_debounce()

        def loeschen():
            db.absender_loeschen(daten["id"])
            self._lade_absender_liste()
            self._starte_debounce()

        return self._formular_dialog(
            "Neuer Absender" if daten is None else "Absender bearbeiten",
            [("name", "Name"), ("strasse", "Straße"), ("plz", "PLZ"), ("ort", "Ort"),
             ("telefon", "Telefon"), ("email", "E-Mail")],
            daten,
            speichern,
            loeschen if daten else None,
            "Absender löschen",
            zusatz=lambda gruppe: self._logo_zeile(gruppe, (daten or {}).get("logo_pfad") or ""),
        )

    def _logo_zeile(self, gruppe: Adw.PreferencesGroup, pfad: str):
        """Zeile „Logo“ mit Dateiauswahl (SWR-6, NA-14). Gibt den Werte-Lieferanten zurück."""
        zustand = {"pfad": pfad}
        zeile = Adw.ActionRow(title="Logo")
        bild = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, can_shrink=True)
        bild.set_size_request(40, 40)
        zeile.add_prefix(bild)

        waehlen = Gtk.Button(label="Auswählen …", valign=Gtk.Align.CENTER)
        entfernen = _symbol_knopf("edit-clear-symbolic", "Logo entfernen")
        entfernen.set_valign(Gtk.Align.CENTER)
        entfernen.add_css_class("flat")
        zeile.add_suffix(waehlen)
        zeile.add_suffix(entfernen)

        def anzeigen():
            p = zustand["pfad"]
            zeile.set_subtitle(os.path.basename(p) if p else "Kein Logo")
            entfernen.set_sensitive(bool(p))
            zeigbar = bool(p) and os.path.isfile(p) and not p.lower().endswith(".pdf")
            bild.set_filename(p if zeigbar else None)
            bild.set_visible(zeigbar)

        def gewaehlt(dlg, ergebnis):
            try:
                datei = dlg.open_finish(ergebnis)
            except GLib.Error:
                return  # abgebrochen
            zustand["pfad"] = datei.get_path() or ""
            anzeigen()

        def oeffnen(_b):
            dlg = Gtk.FileDialog(title="Logo auswählen")
            filter_bild = Gtk.FileFilter(name="Bilder (PNG, JPEG, PDF)")
            for mime in ("image/png", "image/jpeg", "application/pdf"):
                filter_bild.add_mime_type(mime)
            filter_liste = Gio.ListStore.new(Gtk.FileFilter)
            filter_liste.append(filter_bild)
            dlg.set_filters(filter_liste)
            dlg.set_default_filter(filter_bild)
            dlg.open(self, None, gewaehlt)

        def leeren(_b):
            zustand["pfad"] = ""
            anzeigen()

        waehlen.connect("clicked", oeffnen)
        entfernen.connect("clicked", leeren)
        anzeigen()
        gruppe.add(zeile)
        return lambda: {"logo_pfad": zustand["pfad"]}

    def _empfaenger_dialog(self, daten: dict | None):
        def speichern(werte):
            if daten is None:
                neue_id = db.empfaenger_speichern_oder_aktualisieren(
                    werte["name"], werte["strasse"], werte["plz"], werte["ort"]
                )
            else:
                db.empfaenger_aktualisieren(daten["id"], werte["name"], werte["strasse"], werte["plz"], werte["ort"])
                neue_id = daten["id"]
            self._lade_empfaenger_liste(auswahl_id=neue_id)
            self._starte_debounce()

        def loeschen():
            db.empfaenger_loeschen(daten["id"])
            self._lade_empfaenger_liste()
            self._starte_debounce()

        return self._formular_dialog(
            "Neuer Empfänger" if daten is None else "Empfänger bearbeiten",
            [("name", "Name / Firma"), ("strasse", "Straße"), ("plz", "PLZ"), ("ort", "Ort")],
            daten,
            speichern,
            loeschen if daten else None,
            "Empfänger löschen",
        )

    # ------------------------------------------------------------------ #
    # Textauszeichnung (SWR-24)
    # ------------------------------------------------------------------ #

    def _text_einfuegen(self, vor: str, nach: str = ""):
        buf = self._source_buffer
        buf.begin_user_action()
        if buf.get_has_selection():
            start, ende = buf.get_selection_bounds()
            text = buf.get_text(start, ende, False)
            offset = start.get_offset()
            buf.delete(start, ende)
            buf.insert(buf.get_iter_at_offset(offset), vor + text + nach)
        else:
            buf.insert_at_cursor(vor + nach)
            if nach:
                it = buf.get_iter_at_mark(buf.get_insert())
                it.backward_chars(len(nach))
                buf.place_cursor(it)
        buf.end_user_action()
        self._source_view.grab_focus()

    def _als_liste(self, nummeriert: bool):
        """Macht die ausgewählten Zeilen (oder die Zeile am Cursor) zur Liste."""
        buf = self._source_buffer
        if buf.get_has_selection():
            start, ende = buf.get_selection_bounds()
        else:
            start = ende = buf.get_iter_at_mark(buf.get_insert())
        start = start.copy()
        ende = ende.copy()
        start.set_line_offset(0)
        if not ende.ends_line():
            ende.forward_to_line_end()
        text = buf.get_text(start, ende, False)
        neu = als_liste(text, nummeriert) if text.strip() else ("1. " if nummeriert else "- ")
        offset = start.get_offset()
        buf.begin_user_action()
        buf.delete(start, ende)
        buf.insert(buf.get_iter_at_offset(offset), neu)
        buf.end_user_action()
        self._source_view.grab_focus()

    # ------------------------------------------------------------------ #
    # Vorschau (SWR-7, SWR-8, SWR-22)
    # ------------------------------------------------------------------ #

    def _eingabe_geaendert(self, *_args):
        self._starte_debounce()

    def _starte_debounce(self):
        self._veraltet = True
        if self._kompilier_timer is not None:
            GLib.source_remove(self._kompilier_timer)
        self._kompilier_timer = GLib.timeout_add(DEBOUNCE_MS, self._kompiliere_jetzt)

    def _kompiliere_jetzt(self):
        if self._kompilier_timer is not None:
            GLib.source_remove(self._kompilier_timer)
            self._kompilier_timer = None

        if not self._aktiver_empfaenger.get("name"):
            self._pdf_ersetzen(None)
            self._vorschau.zeige_info("Bitte einen Empfänger auswählen oder mit + neu anlegen.")
            return GLib.SOURCE_REMOVE

        self._kompilier_nummer += 1
        nummer = self._kompilier_nummer
        if not self._vorschau.hat_dokument:
            self._vorschau.zeige_info("Brief wird erstellt …")

        def _fertig(pdf_pfad, fehler):
            GLib.idle_add(self._kompilierung_fertig, nummer, pdf_pfad, fehler)

        latex_builder.kompiliere_brief(self._sammle_daten(), _fertig)
        return GLib.SOURCE_REMOVE

    def _kompilierung_fertig(self, nummer, pdf_pfad, fehler):
        if nummer != self._kompilier_nummer:
            latex_builder.aufraeumen(pdf_pfad)  # überholt: ein neuerer Lauf ist unterwegs
            return GLib.SOURCE_REMOVE
        danach, self._danach = self._danach, None
        if pdf_pfad:
            self._veraltet = False
            self._pdf_ersetzen(pdf_pfad)
            self._vorschau.lade_pdf(pdf_pfad)
            if danach:
                danach()
        else:
            self._pdf_ersetzen(None)
            self._vorschau.zeige_fehler(fehler.meldung, fehler.details)
        return GLib.SOURCE_REMOVE

    def _mit_aktuellem_pdf(self, aktion) -> bool:
        """Ist die Vorschau veraltet, erst neu setzen und ``aktion`` danach ausführen."""
        if self._veraltet and self._aktiver_empfaenger.get("name"):
            self._danach = aktion
            self._kompiliere_jetzt()
            return False
        return bool(self._aktuelles_pdf)

    def _pdf_ersetzen(self, pfad: str | None):
        """Merkt sich das aktuelle PDF und räumt das vorherige Arbeitsverzeichnis auf."""
        if self._aktuelles_pdf and self._aktuelles_pdf != pfad:
            latex_builder.aufraeumen(self._aktuelles_pdf)
        self._aktuelles_pdf = pfad
        self._pdf_aktionen_freigeben(pfad is not None)

    def _sammle_daten(self) -> dict:
        buf = self._source_buffer
        e = self._aktiver_empfaenger
        daten = {
            "body": buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False),
            "to_name": e.get("name", ""),
            "to_street": e.get("strasse", ""),
            "to_zip": e.get("plz", ""),
            "to_city": e.get("ort", ""),
            "subject": self._subject.get_text(),
            "opening": self._opening.get_text(),
            "closing": self._closing.get_text(),
        }
        if self._aktiver_absender:
            a = self._aktiver_absender
            daten.update({
                "from_name": a.get("name") or "",
                "from_street": a.get("strasse") or "",
                "from_zip": a.get("plz") or "",
                "from_city": a.get("ort") or "",
                "from_phone": a.get("telefon") or "",
                "from_email": a.get("email") or "",
                "from_logo": a.get("logo_pfad") or "",
            })
        return daten

    # ------------------------------------------------------------------ #
    # Speichern und Drucken (SWR-9, SWR-10)
    # ------------------------------------------------------------------ #

    def _speichern_als(self):
        if not self._mit_aktuellem_pdf(self._speichern_als):
            return
        dialog = Gtk.FileDialog(title="PDF speichern")
        dialog.set_initial_name(latex_builder.dateiname_vorschlag(self._aktiver_empfaenger.get("name", "")))
        dokumente = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOCUMENTS)
        if dokumente and os.path.isdir(dokumente):
            dialog.set_initial_folder(Gio.File.new_for_path(dokumente))
        filter_pdf = Gtk.FileFilter(name="PDF-Dateien")
        filter_pdf.add_mime_type("application/pdf")
        filter_liste = Gio.ListStore.new(Gtk.FileFilter)
        filter_liste.append(filter_pdf)
        dialog.set_filters(filter_liste)
        dialog.set_default_filter(filter_pdf)
        quelle = self._aktuelles_pdf
        dialog.save(self, None, lambda d, r: self._speichern_fertig(d, r, quelle))

    def _speichern_fertig(self, dialog, ergebnis, quelle):
        try:
            datei = dialog.save_finish(ergebnis)
        except GLib.Error as e:
            if e.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED) or e.matches(
                Gtk.dialog_error_quark(), Gtk.DialogError.CANCELLED
            ):
                return  # abgebrochen: keine Meldung
            self._fehler_dialog("PDF nicht gespeichert", e.message)
            return
        self.pdf_speichern_nach(quelle, datei)

    def pdf_speichern_nach(self, quelle: str, datei: Gio.File):
        try:
            latex_builder.pdf_kopieren(quelle, datei.get_path())
        except OSError as e:
            self._fehler_dialog("PDF nicht gespeichert", f"{datei.get_path()}\n\n{e.strerror or e}")
            return
        toast = Adw.Toast(title=f"PDF gespeichert: {datei.get_basename()}", button_label="Öffnen", timeout=6)
        toast.connect("button-clicked", lambda *_: Gtk.FileLauncher(file=datei).launch(self, None, None, None))
        self._toasts.add_toast(toast)

    def _drucken(self):
        if not self._mit_aktuellem_pdf(self._drucken):
            return
        try:
            doc = Poppler.Document.new_from_file(GLib.filename_to_uri(self._aktuelles_pdf, None), None)
        except GLib.Error as e:
            self._fehler_dialog("Drucken nicht möglich", e.message)
            return

        op = Gtk.PrintOperation(job_name="gbrief", n_pages=doc.get_n_pages())

        def _seite_zeichnen(_op, ctx, seiten_nr):
            cr = ctx.get_cairo_context()
            seite = doc.get_page(seiten_nr)
            s_breite, s_hoehe = seite.get_size()
            skalierung = min(ctx.get_width() / s_breite, ctx.get_height() / s_hoehe)
            cr.scale(skalierung, skalierung)
            seite.render_for_printing(cr)

        op.connect("draw-page", _seite_zeichnen)
        try:
            op.run(Gtk.PrintOperationAction.PRINT_DIALOG, self)
        except GLib.Error as e:
            self._fehler_dialog("Drucken nicht möglich", e.message)

    # ------------------------------------------------------------------ #
    # Textvorschlag mit Gemini (SWR-17, SWR-18)
    # ------------------------------------------------------------------ #

    def _ki_dialog(self):
        api_key = ai_generator.lade_api_key()
        if not api_key:
            self._einstellungen(danach=self._ki_dialog)
            return

        dialog = Adw.Dialog(title="Textvorschlag", content_width=480)
        header = Adw.HeaderBar()
        erstellen_btn = Gtk.Button(label="Vorschlagen", sensitive=False)
        erstellen_btn.add_css_class("suggested-action")
        header.pack_end(erstellen_btn)

        seite = Adw.PreferencesPage()
        eingabe = Adw.PreferencesGroup(
            title="Stichpunkte",
            description=(
                "Was soll der Brief sagen? Zum Beispiel: Kündigung zum nächstmöglichen Termin, "
                "Bitte um schriftliche Bestätigung.\n"
                "Die Stichpunkte werden an Google Gemini gesendet. Anschriften und Brieftext "
                "bleiben auf diesem Rechner."
            ),
        )
        stichpunkte = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, accepts_tab=False)
        stichpunkte.set_left_margin(10)
        stichpunkte.set_right_margin(10)
        stichpunkte.set_top_margin(10)
        stichpunkte.set_bottom_margin(10)
        stichpunkte.update_property([Gtk.AccessibleProperty.LABEL], ["Stichpunkte"])
        rahmen = Gtk.ScrolledWindow(child=stichpunkte, min_content_height=120)
        rahmen.add_css_class("card")
        eingabe.add(rahmen)
        seite.add(eingabe)

        optionen = Adw.PreferencesGroup()
        stil_zeile = Adw.ComboRow(title="Ton", model=Gtk.StringList.new(ai_generator.STILE))
        optionen.add(stil_zeile)
        schluessel_zeile = Adw.ButtonRow(title="Gemini-Schlüssel ändern …")
        schluessel_zeile.connect("activated", lambda *_: (dialog.close(), self._einstellungen()))
        optionen.add(schluessel_zeile)
        seite.add(optionen)

        status = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, visible=False)
        spinner = Adw.Spinner()
        status_label = Gtk.Label(wrap=True, selectable=True, xalign=0)
        status.append(spinner)
        status.append(status_label)
        status_gruppe = Adw.PreferencesGroup()
        status_gruppe.add(status)
        seite.add(status_gruppe)

        puffer = stichpunkte.get_buffer()
        puffer.connect("changed", lambda b: erstellen_btn.set_sensitive(bool(b.props.text.strip())))
        offen = {"ja": True}
        dialog.connect("closed", lambda *_: offen.update(ja=False))

        def _erstellen(_btn):
            text = puffer.props.text.strip()
            if not text:
                return
            erstellen_btn.set_sensitive(False)
            spinner.set_visible(True)
            status_label.set_label("Vorschlag wird erstellt …")
            status.set_visible(True)

            def _ergebnis(vorschlag, fehler):
                def _im_hauptthread():
                    if not offen["ja"]:
                        return GLib.SOURCE_REMOVE  # Dialog inzwischen geschlossen
                    erstellen_btn.set_sensitive(True)
                    if vorschlag:
                        dialog.close()
                        self._vorschlag_uebernehmen(vorschlag)
                    else:
                        spinner.set_visible(False)
                        status_label.set_label(fehler or "Unbekannter Fehler")
                    return GLib.SOURCE_REMOVE

                GLib.idle_add(_im_hauptthread)

            stil = ai_generator.STILE[stil_zeile.get_selected()]
            ai_generator.generiere_text(api_key, text, stil, _ergebnis)

        erstellen_btn.connect("clicked", _erstellen)

        ansicht = Adw.ToolbarView()
        ansicht.add_top_bar(header)
        ansicht.set_content(seite)
        dialog.set_child(ansicht)
        dialog.present(self)
        stichpunkte.grab_focus()
        return dialog

    def _brieftext(self) -> str:
        buf = self._source_buffer
        return buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)

    def _vorschlag_uebernehmen(self, vorschlag: str):
        """Fragt bei vorhandenem Text nach Ersetzen oder Einfügen."""
        if not self._brieftext().strip():
            self.vorschlag_anwenden(vorschlag, "ersetzen")
            return
        frage = Adw.AlertDialog(
            heading="Vorhandenen Text ersetzen?",
            body="Der Brief enthält schon Text. Soll der Vorschlag ihn ersetzen oder an der Cursorposition eingefügt werden?",
        )
        frage.add_response("abbrechen", "Abbrechen")
        frage.add_response("einfuegen", "Am Cursor einfügen")
        frage.add_response("ersetzen", "Ersetzen")
        frage.set_response_appearance("ersetzen", Adw.ResponseAppearance.DESTRUCTIVE)
        frage.set_default_response("einfuegen")
        frage.set_close_response("abbrechen")
        frage.connect(
            "response",
            lambda _d, antwort: antwort != "abbrechen" and self.vorschlag_anwenden(vorschlag, antwort),
        )
        frage.present(self)

    def vorschlag_anwenden(self, vorschlag: str, modus: str):
        """Übernimmt den Vorschlag und bietet „Rückgängig“ an (SWR-17)."""
        buf = self._source_buffer
        alt = self._brieftext()
        cursor = buf.get_iter_at_mark(buf.get_insert()).get_offset()
        buf.begin_user_action()
        buf.set_text(vorschlag_einfuegen(alt, cursor, vorschlag, modus))
        buf.end_user_action()
        self._rueckgaengig_text = alt
        toast = Adw.Toast(title="Textvorschlag übernommen", button_label="Rückgängig", timeout=10)
        toast.connect("button-clicked", lambda *_: self.vorschlag_rueckgaengig())
        self._toasts.add_toast(toast)

    def vorschlag_rueckgaengig(self):
        if self._rueckgaengig_text is not None:
            self._source_buffer.set_text(self._rueckgaengig_text)
            self._rueckgaengig_text = None

    # ------------------------------------------------------------------ #
    # Einstellungen, Tastenkürzel, Info (SWR-19, SWR-20)
    # ------------------------------------------------------------------ #

    def _einstellungen(self, danach=None):
        dialog = Adw.PreferencesDialog(title="Einstellungen")
        seite = Adw.PreferencesPage(title="Textvorschlag", icon_name="document-edit-symbolic")
        gruppe = Adw.PreferencesGroup(
            title="Google Gemini",
            description=(
                "Für Textvorschläge wird ein eigener Gemini-API-Schlüssel benötigt. Einen kostenlosen "
                "Schlüssel gibt es unter aistudio.google.com. Er wird nur auf diesem Rechner gespeichert."
            ),
        )
        zeile = Adw.PasswordEntryRow(title="API-Schlüssel", show_apply_button=True)
        zeile.set_text(ai_generator.lade_api_key() or "")

        def _anwenden(z):
            key = z.get_text().strip()
            if not key:
                z.add_css_class("error")
                return
            z.remove_css_class("error")
            ai_generator.speichere_api_key(key)
            dialog.add_toast(Adw.Toast(title="Schlüssel gespeichert"))

        zeile.connect("apply", _anwenden)
        zeile.connect("changed", lambda z: z.get_text().strip() and z.remove_css_class("error"))
        gruppe.add(zeile)
        seite.add(gruppe)
        dialog.add(seite)
        if danach:
            dialog.connect("closed", lambda *_: ai_generator.lade_api_key() and danach())
        dialog.present(self)
        return dialog

    def _tastenkuerzel_dialog(self):
        dialog = Adw.Dialog(title="Tastenkürzel", content_width=420)
        seite = Adw.PreferencesPage()
        gruppen: dict[str, Adw.PreferencesGroup] = {}
        for gruppe_name, _aktion, accels, text in TASTENKUERZEL:
            if gruppe_name not in gruppen:
                gruppen[gruppe_name] = Adw.PreferencesGroup(title=gruppe_name)
                seite.add(gruppen[gruppe_name])
            zeile = Adw.ActionRow(title=text)
            zeile.add_suffix(Gtk.ShortcutLabel(accelerator=accels[0], valign=Gtk.Align.CENTER))
            gruppen[gruppe_name].add(zeile)
        ansicht = Adw.ToolbarView()
        ansicht.add_top_bar(Adw.HeaderBar())
        ansicht.set_content(seite)
        dialog.set_child(ansicht)
        dialog.present(self)
        return dialog

    def _info_dialog(self):
        dialog = Adw.AboutDialog(
            application_name="gbrief",
            application_icon=APP_ID,
            version=VERSION,
            developer_name="Ingo",
            comments=(
                "Briefe nach DIN 5008 schreiben und als PDF speichern. "
                "Gesetzt mit LaTeX (KOMA-Script scrlttr2)."
            ),
            website=PROJEKTSEITE,
            issue_url=f"{PROJEKTSEITE}/issues",
            license_type=Gtk.License.GPL_3_0,
            copyright="© 2026 Ingo",
        )
        dialog.present(self)
        return dialog

    def _fehler_dialog(self, titel: str, meldung: str):
        dialog = Adw.AlertDialog(heading=titel, body=meldung)
        dialog.add_response("ok", "OK")
        dialog.present(self)

    # ------------------------------------------------------------------ #
    # Zoom
    # ------------------------------------------------------------------ #

    def _zoom_label_aktualisieren(self, zoom: float):
        self._zoom_label.set_label(f"{round(zoom * 100)} %")

    def _zoom_aendern(self, delta: float):
        if self._vorschau.hat_dokument:
            self._vorschau.setze_zoom(self._vorschau.zoom + delta, auto=False)
