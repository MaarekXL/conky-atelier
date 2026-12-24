"""Visual Studio regression tests, including the actual Qt Quick 3D viewport."""

import json
import shutil
import sys
import tempfile
import time
import unittest
import warnings
import zipfile
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import portable
import scene_store as store
from project_dialog import ProjectDialog
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QPushButton
from scene_actions import Document
from visual_editor import Canvas, Studio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from model_fixtures import fixtures

META = {"name": "Studio test", "author": "Atelier", "version": "1.0.0", "category": "3D", "description": ""}


class DocumentTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.assets = store.Assets(self.work)
        self.doc = Document(store.empty(), self.assets)
        self.doc.add(store.item("Cube", x=-20))
        self.doc.add(store.item("Sphere", x=10))

    def test_group_alignment_rotation_and_duplication(self):
        doc = self.doc
        doc.select([0, 1])
        doc.action("group")
        doc.select([1])
        self.assertEqual(doc.selected, [0, 1])
        doc.snapping = True
        doc.begin(1, "rotate", "z", False)
        doc.motion(-90, 90, 500)
        doc.end()
        self.assertAlmostEqual(doc.items[0]["x"], 10)
        self.assertAlmostEqual(doc.items[0]["y"], -30)  # (-30, 0) rotated +90° about Z
        doc.action("y")
        self.assertEqual(doc.items[0]["y"], doc.items[1]["y"])
        doc.action("duplicate")
        self.assertEqual(len({o["id"] for o in doc.items}), 4)
        self.assertNotEqual(doc.items[0]["group"], doc.items[2]["group"])
        doc.action("ungroup")
        doc.select([2])
        self.assertEqual(doc.selected, [2])
        doc.action("delete")
        self.assertEqual(len(doc.items), 3)
        doc.history()
        self.assertEqual(len(doc.items), 4)
        doc.history(True)
        self.assertEqual(len(doc.items), 3)

    def test_one_gesture_one_history_step_and_snap(self):
        doc = self.doc
        start = doc.snapshot()
        doc.snapping = True
        doc.begin(1, "move", "x", False)
        for px in range(1, 23):
            doc.motion(px, 0, 241)
        doc.end()
        self.assertEqual(doc.items[1]["x"], 30)
        doc.history()
        self.assertEqual(doc.snapshot(), start)
        doc.action("duplicate")
        self.assertFalse(doc.redo_stack)

    def test_limits_roll_back(self):
        for _ in range(6):
            self.doc.add(store.item("Light"))
        before = self.doc.snapshot()
        with self.assertRaises(ValueError):
            self.doc.add(store.item("Light"))
        self.assertEqual(before, self.doc.snapshot())

    def test_strict_schema(self):
        for changes in (
            {"x": float("nan")},
            {"sy": 0},
            {"color": "red"},
            {"kind": "Python"},
            {"command": "invalid"},
            {"texture": "../../a.png"},
            {"model": "file:///a.glb"},
            {"texture": "https://invalid/texture.png"},
            {"original": 1},
        ):
            data = deepcopy(self.doc.data)
            data["objects"][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                store.validate(data)
        self.doc.items[1]["id"] = self.doc.items[0]["id"]
        with self.assertRaises(ValueError):
            store.validate(self.doc.data)

    def test_version_two_rejects_corruption_and_orphans(self):
        project = portable.Project.create(
            META, store.DEFAULT_CAMERA, "test", QImage(8, 8, QImage.Format.Format_RGB32)
        )
        path = self.work / "ok.atelier"
        store.write(path, self.doc.data, self.assets, project)
        with zipfile.ZipFile(path) as archive:
            members = {k: archive.read(k) for k in archive.namelist()}
        for name, value in (
            ("bad.qml", b"data"),
            ("scene.json", b"{}"),
            ("assets/" + "0" * 64 + ".png", b"image"),
        ):
            dest = self.work / "bad.atelier"
            with zipfile.ZipFile(dest, "w") as archive:
                for key, raw in {**members, name: value}.items():
                    archive.writestr(key, raw)
            with self.assertRaises(ValueError):
                store.load(dest, self.assets)

    def test_version_two_names_missing_newer_repeated_or_heavy_content(self):
        """Archives whose checksums are right, refused for what they contain."""
        image = QImage(8, 8, QImage.Format.Format_RGB32)
        project = portable.Project.create(META, store.DEFAULT_CAMERA, "test", image)
        with tempfile.TemporaryDirectory() as folder:
            texture = Path(folder) / "texture.png"
            image.save(str(texture))
            key = self.assets.add(texture.read_bytes(), ".png")
        self.doc.data["objects"][0]["texture"] = key
        path = self.work / "ok.atelier"
        store.write(path, self.doc.data, self.assets, project)
        store.load(path, self.assets)
        with zipfile.ZipFile(path) as archive:
            members = {k: archive.read(k) for k in archive.namelist()}
        theme = json.loads(members["theme.json"])
        less = {k: v for k, v in theme["sha256"].items() if k != key}
        cases = dict(
            missing=({**members, "theme.json": portable.encode({**theme, "sha256": less}), key: None}, ()),
            license=({**members, "LICENSE": None}, ()),
            format=({**members, "theme.json": portable.encode({**theme, "formatVersion": 3}),
                     "particles.json": b"[]"}, ()),
            newer=({**members, "theme.json": portable.encode({**theme, "minAtelier": "99.0.0"})}, ()),
            repeated=(members, (key,)),
            truncated=({**members, key: members[key][:20]}, ()),
        )
        dest = self.work / "bad.atelier"
        for name, (content, again) in cases.items():
            with self.subTest(name), warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)  # repeated names
                with zipfile.ZipFile(dest, "w") as archive:
                    for entry, raw in content.items():
                        if raw is not None:
                            archive.writestr(entry, raw)
                    for entry in again:
                        archive.writestr(entry, content[entry])
                newer = name in ("format", "newer")
                with self.assertRaisesRegex(ValueError, "version" if newer else "Invalid|verification"):
                    store.load(dest, self.assets)
                # The library reads the manifest only. The player checks the resources.
                if name not in ("missing", "truncated"):
                    with self.assertRaises(ValueError):
                        store.summary(dest)
        with patch.object(store, "MAX_SIZE", len(members[key]) - 1), self.assertRaises(ValueError):
            store.load(path, self.assets)


class VisualEditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.inputs = fixtures(self.work)
        self.editor = Studio(demo=False)
        self.errors = []
        self.editor.message = self.errors.append
        self.editor.show()
        self.addCleanup(self.close_editor)
        QTest.qWait(45)

    def close_editor(self):
        self.editor.saved = deepcopy(self.editor.doc.data)
        self.editor.close()
        self.editor.deleteLater()
        QApplication.processEvents()

    def wait(self, test):
        deadline = time.monotonic() + 7
        while not test() and time.monotonic() < deadline:
            QTest.qWait(20)
        self.assertTrue(test(), self.errors)

    def drag(self, start, delta, button=Qt.MouseButton.LeftButton):
        canvas = self.editor.canvas
        QTest.mousePress(canvas, button, pos=start)
        QTest.mouseMove(canvas, start + delta, 25)
        QTest.mouseRelease(canvas, button, pos=start + delta)
        QTest.qWait(40)

    def test_real_pick_handles_numeric_edit_and_undo(self):
        v = self.editor
        v.add("Cube")
        v.doc.selected = []
        v.refresh()
        QTest.qWait(70)
        mid = QPoint(v.canvas.width() // 2, v.canvas.height() // 2)
        QTest.mouseClick(v.canvas, Qt.MouseButton.LeftButton, pos=mid)
        self.assertEqual(v.doc.selected, [0])
        for tool, field, baseline in (("move", "x", 0), ("rotate", "rx", 0), ("scale", "sx", 1)):
            v.tools[tool].click()
            self.drag(mid + QPoint(60, 0), QPoint(36, 0))
            value = v.doc.items[0][field]
            self.assertGreater(value, baseline, tool)
            self.assertAlmostEqual(v.spins[field].value(), value, delta=0.06)
            v.undo.click()
            self.assertEqual(v.doc.items[0][field], baseline)
        v.spins["x"].setValue(44)
        self.assertEqual(v.doc.items[0]["x"], 44)
        self.drag(mid, QPoint(35, 12), Qt.MouseButton.RightButton)
        self.assertNotEqual(v.doc.data["camera"]["yaw"], 0)
        v.reset_camera()
        self.assertEqual(v.doc.data["camera"], store.DEFAULT_CAMERA)

    def test_palette_widgets_and_layer_visibility(self):
        v = self.editor
        menus = [b.menu() for b in v.findChildren(QPushButton) if b.menu()]
        menu = next(m for m in menus if len(m.actions()) == len(store.WIDGETS))
        for action in menu.actions()[:-1]:
            action.trigger()
        self.assertEqual([o["kind"] for o in v.doc.items], list(store.WIDGETS[:-1]))
        for kind in store.SHAPES + ("Light", "Particles"):
            v.add(kind)
        with patch(
            "visual_editor.QFileDialog.getOpenFileName",
            return_value=(str(self.inputs / "external/textures/logo.png"), ""),
        ):
            v.add("Image")
        self.assertEqual(v.doc.items[-1]["kind"], "Image")
        v.layers.item(1).setCheckState(Qt.CheckState.Unchecked)
        self.assertFalse(v.doc.items[1]["visible"])
        v.history(False)
        self.assertTrue(v.doc.items[1]["visible"])
        QTest.qWait(180)
        self.assertFalse(v.canvas.picture().isNull())
        self.assertFalse(self.errors)

    def test_rings_follow_layer_visibility_and_removal(self):
        v = self.editor

        def drawn(count):
            """Pixels inside the band, away from the handles of the centre."""
            QTest.qWait(150)
            frame = v.canvas.picture()
            found = sum(
                frame.pixelColor(x, y).green() > 120
                for x in range(0, frame.width(), 4)
                for y in range(0, frame.height(), 4)
            )
            self.assertEqual(found > 500, count > 0, found)

        v.add("Ring", sx=2, sy=2)
        drawn(1)
        for state, count in ((Qt.CheckState.Unchecked, 0), (Qt.CheckState.Checked, 1)):
            v.layers.item(0).setCheckState(state)
            drawn(count)
        v.add("Ring", sx=1.5, sy=1.5)
        v.action("delete")
        drawn(1)
        v.action("delete")
        drawn(0)
        v.history(False)
        drawn(1)
        v.saved = deepcopy(v.doc.data)
        v.new(False)
        drawn(0)
        v.add("Ring", sx=2, sy=2)
        drawn(1)
        self.assertFalse(self.errors)

    def test_change_imported_material_and_restore(self):
        v = self.editor
        v.import_model(self.inputs / "Turbine.glb")
        self.wait(v.canvas.panel.modelsReady)

        def orange():
            QTest.qWait(120)
            frame = v.canvas.picture()
            return sum(
                frame.pixelColor(x, y).red() > 150 and frame.pixelColor(x, y).green() < 190
                for x in range(0, frame.width(), 5)
                for y in range(0, frame.height(), 5)
            )

        self.assertGreater(orange(), 35)
        v.change("finish", "Neon")
        self.assertFalse(v.doc.items[0]["original"])
        self.assertLess(orange(), 10)
        v.original.click()
        self.assertGreater(orange(), 35)

    def test_edit_save_reopen_scene_without_sources_and_preview_desktop(self):
        v = self.editor
        v.import_model(self.inputs / "Turbine.glb")
        v.change("sx", 0.7)
        v.add("Light")
        v.add("Counter", value=64, x=60, z=0)
        v.spins["value"].setValue(72)
        v.undo.click()
        self.assertEqual(v.doc.items[-1]["value"], 64)
        v.redo.click()
        self.assertEqual(v.doc.items[-1]["value"], 72)
        v.add("Plane", z=-100)
        with patch(
            "visual_editor.QFileDialog.getOpenFileName",
            return_value=(str(self.inputs / "external/textures/logo.png"), ""),
        ):
            v.texture_file()
        self.wait(v.canvas.panel.modelsReady)
        path = self.work / "scene.atelier"
        v.save_to(path)
        data = deepcopy(v.doc.data)
        with zipfile.ZipFile(path) as z:
            self.assertEqual(json.loads(z.read("theme.json"))["formatVersion"], 2)
            self.assertEqual(sum(name.startswith("assets/") for name in z.namelist()), 2)
        shutil.rmtree(self.inputs)
        v.new(False)
        v.open_path(path)
        self.assertEqual(v.doc.data, data)
        self.wait(v.canvas.panel.modelsReady)
        self.assertEqual(len(v.doc.assets.paths), 2)
        with patch("library.stop_theme") as stop, patch("library.ensure_theme") as start:
            v.test_desktop()
            QTest.qWait(150)
            self.assertTrue(v.preview.isVisible())
            preview = v.preview.findChild(Canvas)
            self.wait(preview.panel.modelsReady)
            preview.picture()
            self.assertTrue(preview.panel.property("clean"))
            self.assertFalse(v.canvas.panel.property("clean"))
            QTest.keyClick(v.preview, Qt.Key.Key_Escape)
            self.wait(v.isVisible)
            stop.assert_not_called()
            start.assert_not_called()
        self.assertEqual(v.doc.data, data)
        self.assertFalse(self.errors)

    def test_legacy_import_export_and_corrupt_open_preserves_work(self):
        v = self.editor
        image = QImage(20, 20, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.red)
        cam = dict(store.DEFAULT_CAMERA, yaw=20, zoom=1.25)
        project = portable.Project.create(META, cam, "Demo", image)
        path = self.work / "old.atelier"
        project.write(path, self.inputs / "logo.glb")
        previous = path.read_bytes()
        v.open_path(path)
        self.wait(v.canvas.panel.modelsReady)
        self.assertIsNone(v.path)
        with self.assertRaises(ValueError):
            v.save_to(path)
        self.assertEqual(v.doc.data["camera"], cam)
        self.assertEqual(v.doc.items[0]["id"], project.object_id)
        dialog = ProjectDialog(v)
        dest = self.work / "share.atelier"
        dialog.rights.setChecked(True)
        with patch("project_dialog.QFileDialog.getSaveFileName", return_value=(str(dest), "")):
            dialog.submit.click()
        self.assertTrue(store.is_scene(dest))
        self.assertEqual(path.read_bytes(), previous)
        before = v.doc.snapshot()
        dest.write_bytes(b"bad")
        v.open_path(dest)
        self.assertTrue(self.errors)
        self.assertEqual(v.doc.snapshot(), before)

    def test_external_gltf_duplicate_reorder_save_copy(self):
        v = self.editor
        v.import_model(self.inputs / "external/logo.gltf")
        self.wait(v.canvas.panel.modelsReady)
        v.action("duplicate")
        v.change("x", 43)
        v.action("up")
        self.assertEqual(v.doc.items[0]["x"], 43)
        self.wait(v.canvas.panel.modelsReady)
        path = self.work / "source.atelier"
        v.save_to(path)
        initial = path.read_bytes()
        uid = v.project.uid
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(sum(name.endswith(".glb") for name in archive.namelist()), 1)
        v.change("x", 51)
        with self.assertRaises(ValueError):
            v.save_to(path, copy=True)
        copy = self.work / "copy.atelier"
        v.save_to(copy, copy=True)
        self.assertNotEqual(v.project.uid, uid)
        self.assertEqual(path.read_bytes(), initial)
        v.open_path(copy)
        self.wait(v.canvas.panel.modelsReady)
        self.assertEqual(v.doc.items[0]["x"], 51)
        self.assertFalse(self.errors)

    def test_open_from_model_viewer(self):
        from model_viewer import Models

        viewer = Models(self.work / "viewer")
        self.addCleanup(viewer.reject)
        viewer.show()
        viewer.open_model(self.inputs / "Turbine.glb")
        self.wait(viewer.edit.isVisible)
        viewer.scene.setProperty("yaw", 34)
        viewer.edit.click()
        editor = next(iter(viewer.editors))
        try:
            self.wait(editor.canvas.panel.modelsReady)
            self.assertEqual(editor.doc.items[0]["name"], "Turbine")
            self.assertEqual(editor.doc.data["camera"]["yaw"], 34)
            self.assertTrue(editor.isVisible())
        finally:
            editor.saved = deepcopy(editor.doc.data)
            editor.close()
