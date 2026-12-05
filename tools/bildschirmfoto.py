#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Startet gbrief mit Beispieldaten in einem temporären Datenverzeichnis und speichert ein Bild des
Fensters, sobald die Vorschau steht. Für README und Sichtprüfung.

    python3 tools/bildschirmfoto.py ZIEL.png [--hell|--dunkel] [--breite 1400] [--hoehe 860]
"""
import argparse
import os
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

parser = argparse.ArgumentParser()
parser.add_argument("ziel")
parser.add_argument("--dunkel", action="store_true")
parser.add_argument("--breite", type=int, default=1400)
parser.add_argument("--hoehe", type=int, default=860)
parser.add_argument("--dialog", choices=["absender", "ki", "kuerzel", "info"], default=None)
args = parser.parse_args()

os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp(prefix="gbrief_foto_")

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk

import database as db
import session

db.init_db()
db.absender_speichern("Maria Musterhaus", "Musterstr. 4", "67890", "Haus", "0621 123456", "maria@example.org", "")
db.empfaenger_speichern_oder_aktualisieren("Stadtwerke Musterstadt GmbH", "Postfach 12 34", "12345", "Musterstadt")
session.speichern({
    "absender_id": 1,
    "empfaenger_id": 1,
    "subject": "Kündigung Stromvertrag Nr. 4711 & Zähler 08/15",
    "opening": "Sehr geehrte Damen und Herren,",
    "closing": "Mit freundlichen Grüßen",
    "brieftext": (
        "hiermit kündige ich meinen Stromliefervertrag **fristgerecht** zum nächstmöglichen Termin.\n\n"
        "Bitte bestätigen Sie mir schriftlich:\n"
        "- das Datum, zu dem die Kündigung wirksam wird,\n"
        "- den Zählerstand bei Vertragsende (100 % Ökostrom-Tarif).\n\n"
        "Eine *Rückrufbitte* ist nicht nötig."
    ),
    "fenster_breite": args.breite,
    "fenster_hoehe": args.hoehe,
    "paned_position": int(args.breite * 0.42),
})

from main import GBriefApp


def foto(fenster, ziel):
    breite, hoehe = fenster.get_width(), fenster.get_height()
    paintable = Gtk.WidgetPaintable.new(fenster)
    snap = Gtk.Snapshot()
    paintable.snapshot(snap, breite, hoehe)
    knoten = snap.to_node()
    textur = fenster.get_renderer().render_texture(knoten, None)
    textur.save_to_png(ziel)


app = GBriefApp()


def warten(fenster, versuche=[0]):  # noqa: B006
    versuche[0] += 1
    if fenster._vorschau.hat_dokument or versuche[0] > 60:
        if args.dialog == "absender":
            fenster._absender_dialog(fenster._aktiver_absender)
        elif args.dialog == "ki":
            from unittest import mock

            with mock.patch("ai_generator.lade_api_key", return_value="x"):
                fenster._ki_dialog()
        elif args.dialog == "kuerzel":
            fenster._tastenkuerzel_dialog()
        elif args.dialog == "info":
            fenster._info_dialog()
        def ausloesen():
            foto(fenster, args.ziel)
            app.quit()
            return False

        GLib.timeout_add(800, ausloesen)
        return False
    return True


def aktiviert(_app):
    Adw.StyleManager.get_default().set_color_scheme(
        Adw.ColorScheme.FORCE_DARK if args.dunkel else Adw.ColorScheme.FORCE_LIGHT
    )
    fenster = app.get_active_window()
    GLib.timeout_add(250, warten, fenster)


app.connect_after("activate", aktiviert)
sys.exit(app.run([sys.argv[0]]))
