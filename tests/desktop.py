"""A private library and real theme windows on the virtual desktop. No real session service."""

import os
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import app
import library as lib
import portable
import scene_store as store
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication
from visual_editor import Studio

ROOT = Path(__file__).resolve().parents[1]


class DesktopCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        base = self.work / "data/conky-atelier"
        shims, units = self.work / "bin", self.work / "units"
        shims.mkdir()
        units.mkdir()
        environment = dict(ATELIER_FAKE_UNITS=str(units), PATH=f"{shims}:{os.environ['PATH']}",
                           XDG_DATA_HOME=str(self.work / "data"), XDG_CONFIG_HOME=str(self.work / "config"))
        for patcher in (patch.dict(os.environ, environment), patch.object(lib, "BASE", base),
                        patch.object(lib, "SKINS", base / "themes"), patch.object(lib, "PENDING", base / "pending"),
                        patch.object(lib, "STATE", self.work / "config/conky-atelier/library.json")):
            patcher.start()
            self.addCleanup(patcher.stop)
        sys.path.insert(0, str(ROOT / "tools"))
        self.addCleanup(sys.path.remove, str(ROOT / "tools"))
        import fake_session
        fake_session.install(shims)
        self.addCleanup(self.stop_all)
        self.errors = []

    @staticmethod
    def stop_all():
        for name in lib.active_units():
            lib.stop_unit(name)

    def manager(self):
        self.state = lib.load()
        window = app.Window(self.state)
        window.error = lambda err: self.errors.append(str(err))
        # Software rendering is slow. The warning has its own test.
        window.check_speed = lambda uid: None
        self.addCleanup(window.tray.hide)
        self.addCleanup(window.preview.stop)
        window.restore(session=False)
        return window

    def studio(self):
        editor = Studio(demo=False)
        editor.message = lambda err: self.errors.append(str(err))
        editor.show()

        def close():
            editor.saved = deepcopy(editor.doc.data)
            editor.close()
            editor.deleteLater()
            QApplication.processEvents()

        self.addCleanup(close)
        return editor

    def send(self, editor, trigger=None):
        """Press the Studio button and return the path given to the manager."""
        with patch("visual_editor.QProcess.startDetached", return_value=(True, 1)) as launch:
            (trigger or editor.activate)()
        program, args = launch.call_args.args
        self.assertEqual((program, Path(args[0]).name, args[1]), ("/usr/bin/python3", "app.py", "--activate"))
        self.quality = args[3] if len(args) > 3 else None
        return args[2]

    def titles(self):
        """Titles of the theme windows visible on the X server."""
        tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)
        found = []
        for line in tree.splitlines():
            if '"' in line and ("Tableau de bord Conky" in line or "Conky Atelier · " in line):
                info = subprocess.check_output(["xwininfo", "-id", line.split()[0]], text=True)
                if "IsViewable" in info:
                    found.append(line.split('"')[1])
        return found

    def project(self, name, uid=None, **values):
        frame = QImage(8, 8, QImage.Format.Format_RGB32)
        frame.fill(0x336699)
        meta = dict(name=name, author="Atelier", version="1.0.0", category="3D", description="")
        project = portable.Project.create(meta, store.DEFAULT_CAMERA, "test", frame)
        scene = store.empty()
        scene["objects"].append(store.item("Cube", color="#ff3311", sx=1.4, **values))
        lib.PENDING.mkdir(parents=True, exist_ok=True)
        path = lib.PENDING / "test.atelier"
        if uid:
            from dataclasses import replace
            project = replace(project, uid=uid)
        store.write(path, scene, store.Assets(self.work), project, overwrite=True)
        return project.uid, path
