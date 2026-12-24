"""Personalise the desktop of an earlier Atelier, with the code of that version.

Usage: PYTHONPATH=<earlier version> earlier_desktop.py <Conky folder> <ConkyForge ZIP>
The themes keep running after this program, as they do during a package upgrade."""
from copy import deepcopy
import sys
from unittest.mock import patch

from PyQt6.QtWidgets import QApplication

import app
import language
import library as lib


def fail(error):
    raise RuntimeError(error)


def main(folder, archive):
    qt = QApplication([])
    state = lib.load()
    state["language"] = language.select("fr")
    window = app.Window(state)
    window.error = fail
    window.restore(session=False)
    for kind, source in (("folder", folder), ("forge", archive)):
        window.imported(*lib.import_theme(kind, source))
    ids = {theme["name"]: uid for uid, theme in state["themes"].items()}
    blue, reactor, conky, forge = ids["Boréal"], ids["Reactor 3D"], ids["Import"], ids["Forge"]
    updated = deepcopy(state)
    updated["themes"][blue]["name"] = "Mon Boréal"
    updated["themes"][blue]["placements"] = {"conky.conf": ["top_left", 40, 50]}
    updated["themes"][blue]["style"].update(accent="FF8844", scale=80, blocks=["Clock", "Network"])
    updated["themes"][reactor]["style"].update(fps=10, particles=False)
    updated["themes"][conky]["placements"] = {"conky.conf": ["bottom_left", 15, 25]}
    updated["active"] = [blue, conky, forge]
    window.change_desktop(updated)
    with patch.object(window, "profile_name", return_value="Travail"):
        window.save_profile()
    state.update(mode="fixed", fixed=[blue, forge], power_profiles={"battery": "Travail", "ac": None})
    lib.save(state)
    window.preview.stop()
    window.tray.hide()
    qt.processEvents()


if __name__ == "__main__":
    main(*sys.argv[1:])
