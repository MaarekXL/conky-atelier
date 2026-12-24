"""Model import and real Qt Quick 3D integration, run under the harness X server."""
import base64
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from PyQt6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PyQt6.QtGui import QDragEnterEvent, QDropEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox

import app
import model_import as models
from model_viewer import Models

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from model_fixtures import fixtures


class ModelTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.inputs = fixtures(self.work)
        self.source = self.inputs / "external/logo.gltf"
        self.dest = self.work / "preview.glb"
        self.doc = json.loads(self.source.read_text())

    def test_external_resources_become_standalone(self):
        info = models.prepare(self.source, self.dest)
        self.assertEqual(info.triangles, 2)
        self.assertEqual(info.animations, ())
        self.inputs.rename(self.work / "moved")
        copy = self.work / "copy.glb"
        models.prepare(self.dest, copy, standalone=True)
        self.assertEqual(self.dest.read_bytes(), copy.read_bytes())
        doc, blob = models.decode(copy.read_bytes(), True)
        self.assertNotIn("uri", doc["buffers"][0])
        self.assertNotIn("uri", doc["images"][0])
        self.assertIn(b"PNG", bytes(blob))

    def test_uri_escaping_and_embedded_buffers(self):
        self.doc["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(
            self.source.with_name("mesh.bin").read_bytes()).decode()
        texture = self.source.parent / "textures/logo.png"
        texture.rename(texture.with_name("image test.png"))
        self.doc["images"][0]["uri"] = "textures/image%20test.png"
        self.source.write_text(json.dumps(self.doc))
        self.assertEqual(models.prepare(self.source, self.dest).triangles, 2)

    def test_missing_texture_then_relink(self):
        path = self.inputs / "missing-texture/logo.gltf"
        with self.assertRaisesRegex(models.MissingFile, "textures/logo.png"):
            models.prepare(path, self.dest)
        self.assertFalse(self.dest.exists())
        models.prepare(path, self.dest, {"textures/logo.png": self.source.parent / "textures/logo.png"})
        self.assertTrue(self.dest.is_file())
        self.assertFalse((path.parent / "textures/logo.png").exists())

    def test_no_remote_or_escaping_resource(self):
        (self.source.parent / "link").symlink_to(self.work)
        for uri in ("../mesh.bin", "%2e%2e/mesh.bin", "https://example.com/image.png", "/tmp/file",
                    "file:///tmp/file", "link/outside.bin", "C:%5Ctmp%5Cfile", "//example.com/file"):
            with self.subTest(uri=uri), self.assertRaises(ValueError):
                self.doc["buffers"][0]["uri"] = uri
                self.source.write_text(json.dumps(self.doc))
                models.prepare(self.source, self.dest)
        self.assertFalse(self.dest.exists())

    def test_invalid_images_and_truncated_buffers(self):
        for component in ("textures/logo.png", "mesh.bin"):
            path = self.source.parent / component
            original = path.read_bytes()
            path.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                models.prepare(self.source, self.dest)
            path.write_bytes(original)

    def test_invalid_headers_and_versions(self):
        binary = self.inputs / "logo.glb"
        original = binary.read_bytes()
        for raw in (b"", b"not-glb", original[:-1], original[:4]+b"\1"+original[5:]):
            binary.write_bytes(raw)
            with self.assertRaises(ValueError):
                models.prepare(binary, self.dest)
        for doc in ({}, {"asset": {"version": "1.0"}}, dict(self.doc, extensionsRequired=["unknown"])):
            self.source.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                models.prepare(self.source, self.dest)

    def test_cycles_and_out_of_bounds_views_are_refused(self):
        for doc in (dict(self.doc, nodes=[{"children": [0]}]),
                    dict(self.doc, nodes=[{"mesh": 100}]),
                    dict(self.doc, bufferViews=[{"buffer": 0, "byteLength": 8000}]),
                    dict(self.doc, animations=[{"channels": [], "samplers": []}])):
            self.source.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                models.prepare(self.source, self.dest)
            self.assertFalse(self.dest.exists())

    def test_resource_budgets_and_non_destructive_save(self):
        with patch.object(models, "MAX_TRIANGLES", 1), self.assertRaises(ValueError):
            models.prepare(self.source, self.dest)
        with patch.object(models, "MAX_BYTES", 12), self.assertRaises(ValueError):
            models.prepare(self.source, self.dest)
        with patch.object(models, "MAX_PIXELS", 8), self.assertRaises(ValueError):
            models.prepare(self.source, self.dest)
        models.prepare(self.source, self.dest)
        a = models.save(self.dest, self.work, "logo.gltf")
        b = models.save(self.dest, self.work, "logo.glb")
        self.assertNotEqual(a, b)
        self.assertEqual(a.read_bytes(), b.read_bytes())


class ModelViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.inputs = fixtures(self.work)
        self.library = self.work / "library"
        self.viewer = Models(self.library)
        self.viewer.show()
        self.addCleanup(self.viewer.reject)

    def wait(self, condition):
        until = time.monotonic() + 8
        while not condition() and time.monotonic() < until:
            QTest.qWait(20)
        self.assertTrue(condition(), self.viewer.placeholder.text())

    def drop(self, target, file):
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(file))])
        args = (Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        enter = QDragEnterEvent(QPoint(2, 2), *args)
        QApplication.sendEvent(target, enter)
        self.assertTrue(enter.isAccepted())
        event = QDropEvent(QPointF(2, 2), *args)
        QApplication.sendEvent(target, event)
        self.assertTrue(event.isAccepted())

    def verify_texture(self):
        canvas = self.viewer.canvas
        image = canvas.grabFramebuffer()
        self.assertFalse(image.isNull())
        colors = [image.pixelColor(x, y) for x in range(0, image.width(), 4)
                  for y in range(0, image.height(), 4)]
        self.assertGreater(sum(c.green() > 200 and c.blue() < 190 for c in colors), 25)

    def test_both_formats_render_and_reopen_after_moving_sources(self):
        v = self.viewer
        self.drop(v, self.inputs / "logo.glb")
        self.wait(v.save.isVisible)
        self.verify_texture()
        v.cancel.click()
        self.assertFalse(list(self.library.glob("*.glb")))
        with patch("model_viewer.QFileDialog.getOpenFileName",
                   return_value=(str(self.inputs / "external/logo.gltf"), "")):
            v.add.click()
        self.wait(v.save.isVisible)
        self.verify_texture()
        v.save.click()
        saved = v.source
        self.assertEqual(saved, self.library / "logo.glb")
        v.reset()
        shutil.rmtree(self.inputs)
        v.open_model(saved, True)
        self.wait(v.controls.isVisible)
        self.verify_texture()
        self.assertFalse(v.save.isVisible())
        with patch("model_viewer.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes):
            v.remove.click()
        self.assertFalse(saved.exists())

    def test_missing_file_cancel_and_recover(self):
        v = self.viewer
        source = self.inputs / "missing-texture/logo.gltf"
        with patch("model_viewer.QFileDialog.getOpenFileName", return_value=("", "")):
            v.open_model(source)
            self.wait(v.cancel.isVisible)
        self.assertIn("textures/logo.png", v.placeholder.text())
        self.assertFalse(v.save.isVisible())
        self.assertFalse(list(self.library.glob("*.glb")))
        with patch("model_viewer.QFileDialog.getOpenFileName",
                   return_value=(str(self.inputs / "external/textures/logo.png"), "")):
            v.open_model(source)
            self.wait(v.save.isVisible)
        self.verify_texture()

    def test_switch_to_animated_model_refreshes_mesh_and_clip_list(self):
        v = self.viewer
        v.open_model(self.inputs / "logo.glb")
        self.wait(v.save.isVisible)
        first = v.preview
        v.open_model(self.inputs / "Turbine.glb")
        self.wait(v.save.isVisible)
        self.assertNotEqual(first, v.preview)
        self.assertFalse(first.exists())
        self.assertEqual(v.model.animations, ("Rotation",))
        self.assertEqual(v.model.triangles, 7164)
        image = v.canvas.grabFramebuffer()
        pixels = [image.pixelColor(x, y) for x in range(0, image.width(), 4)
                  for y in range(0, image.height(), 4)]
        self.assertGreater(sum(c.red() > max(130, c.blue() + 60) for c in pixels), 20)  # Qt 6.10 draws lighter
        self.assertGreater(sum(c.green() > 120 and c.red() < 40 for c in pixels), 60)

    def test_camera_and_reset(self):
        v = self.viewer
        v.open_model(self.inputs / "logo.glb")
        self.wait(v.save.isVisible)
        scene = v.scene
        self.assertAlmostEqual(scene.property("radius"), 2 ** 0.5, places=4)
        for button, prop in ((Qt.MouseButton.LeftButton, "yaw"), (Qt.MouseButton.RightButton, "panX")):
            QTest.mousePress(v.canvas, button, pos=QPoint(100, 100))
            QTest.mouseMove(v.canvas, QPoint(154, 131), 20)
            QTest.mouseRelease(v.canvas, button, pos=QPoint(154, 131))
            self.assertNotEqual(scene.property(prop), 0)
        scene.magnify(1.25)
        self.assertEqual(scene.property("zoom"), 1.25)
        scene.resetView()
        self.assertEqual([scene.property(p) for p in ("yaw", "pitch", "panX", "panY", "zoom")], [0,0,0,0,1])

    def test_manager_drop_passes_path_without_activating_a_theme(self):
        state = dict(themes={}, active=["keep"], fixed=[], mode="last")
        window = app.Window(state)
        self.addCleanup(window.tray.hide)
        path = self.inputs / "logo.glb"
        with patch("app.QProcess.startDetached", return_value=(True, 123)) as start:
            self.drop(window, path)
        self.assertEqual(start.call_args.args[1][-1], str(path))
        self.assertEqual(state["active"], ["keep"])
