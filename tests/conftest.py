# SPDX-License-Identifier: GPL-3.0-or-later
"""Gemeinsame Vorbereitung: Projektwurzel im Suchpfad, Nutzerdaten nur in temporären Verzeichnissen."""
import os
import sys
import tempfile
from pathlib import Path

# Vor jedem Import der Module: Datenpfade zeigen nie auf die echten Nutzerdaten.
os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp(prefix="gbrief_test_")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest


@pytest.fixture
def datenverzeichnis(tmp_path, monkeypatch):
    """Eigene Datenbank, Sitzung und Konfiguration je Test."""
    import ai_generator
    import database
    import session

    monkeypatch.setattr(database, "DB_PATH", tmp_path / "gbrief.db")
    monkeypatch.setattr(session, "SESSION_PATH", tmp_path / "session.json")
    monkeypatch.setattr(ai_generator, "CONFIG_PATH", tmp_path / "config.json")
    database.init_db()
    return tmp_path
