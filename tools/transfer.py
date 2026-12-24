"""Send the fan project between two installations that share only one folder.

Usage: transfer.py create|receive|return <shared folder>
Each step runs in its own process, account folder or computer, on a virtual desktop."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

from PyQt6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PyQt6.QtGui import QDragEnterEvent, QDropEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

import app
from fan_fixture import fan
import library as lib
import motion
import scene_store as store
from visual_editor import Studio

PROJECT = "Mon ventilateur.atelier"


def fail(error):
    raise RuntimeError(error)


def check(value, expected, label):
    if value != expected:
        raise ValueError(f"{label} · {value!r} au lieu de {expected!r}")


def ready(editor):
    for _ in range(300):
        QTest.qWait(30)
        if editor.canvas.panel.modelsReady():
            QTest.qWait(200)
            return editor.canvas.picture()
    raise RuntimeError("Modèle non affiché")


def assets(path):
    """Name and content of every resource stored in a project."""
    with tempfile.TemporaryDirectory() as work:
        folder = store.Assets(work)
        store.load(path, folder)
        return {str(p.relative_to(work)): p.read_bytes().hex() for p in Path(work).rglob("*") if p.is_file()}


def drop(editor, path):
    """Drop a file on the Studio window, as from the file manager."""
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(path))])
    args = (Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    enter = QDragEnterEvent(QPoint(2, 2), *args)
    QApplication.sendEvent(editor, enter)
    check(enter.isAccepted(), True, "Fichier accepté")
    QApplication.sendEvent(editor, QDropEvent(QPointF(2, 2), *args))


def create(editor, shared):
    """Build the fan from a model that never leaves this installation."""
    with tempfile.TemporaryDirectory() as work:
        model = Path(work) / "Pales.glb"
        fan(model)
        drop(editor, model)
        blades = editor.doc.items[0]["id"]
        editor.add("Gauge", sx=.6, sy=.6)
        gauge = editor.doc.items[1]["id"]
        editor.add("Ring", sx=1.45, sy=1.45, sz=.3)
        editor.edit_motion(lambda data: data["bindings"].extend((
            motion.binding("cpu.load", blades, "spin z"), motion.binding("cpu.load", gauge, "value"))))
        picture = ready(editor)
    path = shared / PROJECT
    editor.save_to(path)
    picture.save(str(shared / "origine.png"))
    record(editor, shared, path)


def record(editor, shared, path):
    (shared / "attendu.json").write_text(json.dumps(
        dict(uid=editor.project.uid, scene=editor.doc.data, assets=assets(path)), sort_keys=True))


def open_received(editor, shared):
    expected = json.loads((shared / "attendu.json").read_text())
    path = shared / PROJECT
    drop(editor, path)
    check(editor.project.uid, expected["uid"], "Identifiant")
    check(editor.doc.data, expected["scene"], "Scène")
    check(assets(path), expected["assets"], "Ressources")
    return path, ready(editor)


def activate(window, path):
    """Return the only theme window left on screen."""
    window.activate_scene(path)
    uid = window.state["active"][0]
    check(lib.active_units(), {lib.unit(uid, 0)}, "Services")
    tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)
    titles = [line.split('"')[1] for line in tree.splitlines() if '"Conky Atelier · ' in line]
    check(titles, ["Conky Atelier · " + path.stem], "Fenêtres")
    return uid


def receive(editor, shared):
    path, picture = open_received(editor, shared)
    picture.save(str(shared / "reçu.png"))
    window = manager()
    uid = activate(window, path)
    check(uid, editor.project.uid, "Thème")
    # Edit the copy, save it, then replace the running theme with the new version.
    editor.doc.select([2])
    editor.change("color", "#ff8844")
    changed = deepcopy(editor.doc.data)
    editor.history(False)
    check(editor.doc.data["objects"], json.loads((shared / "attendu.json").read_text())["scene"]["objects"], "Annulation")
    editor.history(True)
    check(editor.doc.data, changed, "Rétablissement")
    editor.save_to(path)
    count = len(window.state["themes"])
    check(activate(window, path), uid, "Thème mis à jour")
    check(len(window.state["themes"]), count, "Nombre de thèmes")
    record(editor, shared, path)


def give_back(editor, shared):
    path, _ = open_received(editor, shared)
    check(editor.doc.items[2]["color"], "#ff8844", "Couleur modifiée")
    activate(manager(), path)


def manager():
    window = app.Window(lib.load())
    window.error = fail
    # Software rendering is slow. The warning has its own test.
    window.check_speed = lambda uid: None
    window.restore(session=False)
    return window


def main(step, shared):
    qt = QApplication([])
    with tempfile.TemporaryDirectory() as work:
        shims, units = Path(work) / "bin", Path(work) / "units"
        shims.mkdir()
        units.mkdir()
        with patch.dict(os.environ, ATELIER_FAKE_UNITS=str(units), PATH=f"{shims}:{os.environ['PATH']}"):
            import fake_session
            fake_session.install(shims)
            editor = Studio(demo=False)
            editor.message = fail
            editor.show()
            try:
                {"create": create, "receive": receive, "return": give_back}[step](editor, shared)
            finally:
                for name in lib.active_units():
                    lib.stop_unit(name)
                editor.saved = deepcopy(editor.doc.data)
                editor.close()
    print(step, "réussi")
    qt.quit()


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
