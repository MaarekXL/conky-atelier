"""Activate Studio scenes with real renderers on the virtual desktop. No real session service."""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import app
import library as lib
import motion
import performance
import portable
import scene_store as store
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox, QPushButton
from visual_editor import Studio

ROOT = Path(__file__).resolve().parents[1]


class DesktopSceneTests(unittest.TestCase):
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

    def test_scene_replaces_classic_theme_then_updates_without_overlap(self):
        window = self.manager()
        classic = self.state["active"][0]
        self.assertEqual(self.titles(), ["Tableau de bord Conky"])
        editor = self.studio()
        editor.add("Gauge", sx=2, sy=2)
        gauge = editor.doc.items[0]["id"]
        editor.edit_motion(lambda data: data["bindings"].append(motion.binding("memory.used", gauge, "value")))
        path = self.send(editor)
        before = deepcopy(editor.doc.data)
        window.activate_scene(path)
        self.assertEqual(self.errors, [])
        uid = self.state["active"][0]
        self.assertNotEqual(uid, classic)
        self.assertEqual(lib.active_units(), {lib.unit(uid, 0)})
        self.assertEqual(self.titles(), ["Conky Atelier · " + editor.source.stem])
        self.assertFalse(Path(path).exists())
        self.assertEqual(editor.doc.data, before)
        # Same scene, edited. The library keeps one entry, one version and its position.
        self.state["themes"][uid]["placements"][lib.SCENE] = ["bottom_left", 10, 20]
        editor.add("Cube", x=-40)
        first = self.state["themes"][uid]["scene"]
        window.activate_scene(self.send(editor))
        self.assertEqual(self.errors, [])
        theme = self.state["themes"][uid]
        self.assertEqual(self.state["active"], [uid])
        self.assertNotEqual(theme["scene"], first)
        self.assertEqual(theme["placements"][lib.SCENE], ["bottom_left", 10, 20])
        self.assertEqual({p.name for p in (lib.SKINS / uid).iterdir()}, {theme["scene"], theme["preview"]})
        self.assertEqual(len(self.titles()), 1)
        x, y, width, height = lib.window_rect(uid, 0)
        area = QApplication.primaryScreen().availableGeometry()
        self.assertEqual((x, y + height), (10, area.height() - 20))
        # Back to a classic theme, then restored as at the next sign-in.
        window.activate(classic)
        self.assertEqual(self.titles(), ["Tableau de bord Conky"])
        window.activate(uid)
        self.stop_all()
        window.restore(session=True)
        self.assertEqual(lib.active_units(), {lib.unit(uid, 0)})
        self.assertEqual(json.loads(lib.STATE.read_text())["active"], [uid])

    def test_scene_is_drawn_and_its_temporary_files_are_removed(self):
        window = self.manager()
        uid, path = self.project("Rouge")
        window.activate_scene(path)
        self.assertEqual(self.errors, [])
        x, y, width, height = lib.window_rect(uid, 0)
        QTest.qWait(150)
        shot = QApplication.primaryScreen().grabWindow(0, x, y, width, height).toImage()
        center = shot.pixelColor(width // 2, height // 2)
        self.assertGreater(center.red(), center.blue() + 60)
        temp = Path(tempfile.gettempdir())
        self.assertTrue(list(temp.glob("atelier-scene-*")))
        window.deactivate_uid(uid)
        self.assertEqual(self.titles(), [])
        self.assertEqual(list(temp.glob("atelier-scene-*")), [])

    def test_failed_scene_restores_the_previous_desktop(self):
        window = self.manager()
        classic = self.state["active"][0]
        saved = lib.STATE.read_text()
        with patch.object(lib, "PLAYER", self.work / "missing.py"):
            uid, path = self.project("Panne")
            window.activate_scene(path)
        self.assertEqual(len(self.errors), 1)
        self.assertEqual(self.titles(), ["Tableau de bord Conky"])
        self.assertEqual(lib.active_units(), {lib.unit(classic, 0)})
        self.assertNotIn(uid, self.state["themes"])
        self.assertFalse((lib.SKINS / uid).exists())
        self.assertEqual(lib.STATE.read_text(), saved)
        # A failed update keeps the running version and its files.
        uid, path = self.project("Panne")
        window.activate_scene(path)
        kept = deepcopy(self.state["themes"][uid])
        with patch.object(lib, "save", side_effect=OSError("disk full")):
            window.activate_scene(self.project("Panne", uid, x=20)[1])
        self.assertIn("disk full", self.errors[-1])
        self.assertEqual(self.state["themes"][uid], kept)
        self.assertEqual({p.name for p in (lib.SKINS / uid).iterdir()}, {kept["scene"], kept["preview"]})
        self.assertEqual(self.titles(), ["Conky Atelier · Panne"])

    def test_engine_without_3d_restores_the_previous_desktop(self):
        window = self.manager()
        classic = self.state["active"][0]
        uid, path = self.project("Sans 3D")
        reactor = next(key for key, theme in self.state["themes"].items() if theme.get("design") == "Reactor 3D")
        with patch.dict(os.environ, QT_QUICK_BACKEND="software"):
            window.activate_scene(path)
            window.activate(reactor)
        self.assertEqual(len(self.errors), 2)
        self.assertEqual(self.state["active"], [classic])
        self.assertEqual(lib.active_units(), {lib.unit(classic, 0)})
        self.assertEqual(self.titles(), ["Tableau de bord Conky"])
        self.assertNotIn(uid, self.state["themes"])

    def test_quality_reaches_the_renderer_and_survives_updates(self):
        window = self.manager()
        editor = self.studio()
        editor.add("Cube")
        path = self.send(editor)
        self.assertIsNone(self.quality)  # nothing chosen, the library decides
        editor.quality.setCurrentIndex(editor.quality.findData("Economy"))
        editor.quality.activated.emit(editor.quality.currentIndex())
        path = self.send(editor)
        window.activate_scene(path, self.quality)
        uid = self.state["active"][0]
        self.assertEqual(performance.selected(self.state["themes"][uid]), "Economy")
        pid = (self.work / "units" / lib.unit(uid, 0)).with_suffix(".pid").read_text()
        self.assertIn(b"CONKY_ATELIER_QUALITY=Economy\0", Path(f"/proc/{pid}/environ").read_bytes())
        self.assertGreater(lib.frame_cost(uid), 0)
        self.assertIsNone(lib.frame_cost("0" * 32))
        editor.chosen = None
        window.activate_scene(self.send(editor))
        self.assertEqual(performance.selected(self.state["themes"][uid]), "Economy")
        self.assertIn("Economy", window.meta.text())
        self.assertFalse(window.customize_button.isHidden())
        self.assertEqual(self.errors, [])

        class Choose(app.SceneEditor):
            def exec(self):
                self.qualities.setCurrentIndex(self.qualities.findData("Still"))
                return True

        with patch.object(app, "SceneEditor", Choose):
            window.customize()
        self.assertEqual(performance.selected(json.loads(lib.STATE.read_text())["themes"][uid]), "Still")
        self.assertEqual(len(self.titles()), 1)

    def test_heavy_scene_offers_reduced_quality_or_a_classic_theme(self):
        window = self.manager()
        del window.check_speed  # use the real one
        uid, path = self.project("Lourde")
        with patch.object(lib, "ensure_theme"), patch.object(lib, "stop_theme"), \
                patch.object(lib, "frame_cost", return_value=60.0) as cost:
            window.activate_scene(path)
            box = window.findChild(QMessageBox)
            self.assertIn("60.0 ms", box.text())
            self.assertEqual([b.text() for b in box.buttons()][0].split(" ·")[0], "Economy")
            box.defaultButton().click()
            QApplication.processEvents()
            self.assertEqual(performance.selected(self.state["themes"][uid]), "Economy")
            window.activate(uid)  # fast enough at this quality
            QTest.qWait(20)
            self.assertIsNone(window.findChild(QMessageBox))
            cost.return_value = 200.0
            window.activate(uid)
            box = window.findChild(QMessageBox)
            next(b for b in box.buttons() if b.text() == "Classic theme").click()
        active = self.state["themes"][self.state["active"][0]]
        self.assertEqual(active["name"], "Canopée")
        self.assertEqual(self.errors, [])

    def test_unreadable_scene_never_touches_the_desktop(self):
        window = self.manager()
        path = self.work / "bad.atelier"
        path.write_bytes(b"not an archive")
        with patch.object(window, "change_desktop") as change:
            window.activate_scene(path)
        change.assert_not_called()
        self.assertEqual(len(self.errors), 1)
        self.assertTrue(path.exists())  # only files handed over by the Studio are removed

    def test_studio_button_from_preview_and_library_name(self):
        window = self.manager()
        editor = self.studio()
        editor.activate()
        self.assertEqual(len(self.errors), 1)  # empty scene
        self.errors.clear()
        editor.add("Sphere")
        editor.test_desktop()
        button = next(b for b in editor.preview.findChildren(QPushButton) if b.text() == "Activate on desktop")
        path = self.send(editor, button.click)
        self.assertIsNone(editor.preview)
        self.assertTrue(editor.isVisible())
        with patch.object(lib, "ensure_theme"), patch.object(lib, "stop_theme"):
            window.activate_scene(path)
            uid = self.state["active"][0]
            self.state["themes"][uid]["name"] = "Mon bureau"
            editor.save_to(self.work / "saved.atelier")
            self.assertEqual(editor.project.uid, uid)
            window.activate_scene(self.send(editor))
        self.assertEqual(self.errors, [])
        self.assertEqual(self.state["active"], [uid])
        self.assertEqual(self.state["themes"][uid]["name"], "Mon bureau")
        editor.save_to(self.work / "copy.atelier", copy=True)
        self.assertNotEqual(editor.project.uid, uid)

    def test_command_reaches_the_running_manager(self):
        uid, path = self.project("Commande")
        command = [sys.executable, str(Path(app.__file__).resolve())]
        manager = subprocess.Popen(command + ["--session"], stdout=subprocess.DEVNULL)

        def wait(condition):
            deadline = time.monotonic() + 12
            while not condition() and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertTrue(condition())

        def active():
            return json.loads(lib.STATE.read_text())["active"] if lib.STATE.exists() else []

        try:
            wait(lambda: lib.active_units() and active())
            result = subprocess.run(command + ["--activate", str(path), "Economy"], timeout=10)
            self.assertEqual(result.returncode, 0)
            wait(lambda: active() == [uid])
            self.assertEqual(lib.active_units(), {lib.unit(uid, 0)})
            self.assertEqual(json.loads(lib.STATE.read_text())["themes"][uid]["style"], {"quality": "Economy"})
            self.assertIsNone(manager.poll())
        finally:
            manager.terminate()
            manager.wait(5)
