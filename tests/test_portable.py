"""Portable project contract, transactional storage and actual cross-library previews."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import shutil
import stat
import struct
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import warnings
import zipfile

from PyQt6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog

import model_import
from model_viewer import Models
import portable
from project_dialog import ProjectDialog

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from model_fixtures import fixtures

META = dict(name="Test énergie", author="Atelier", version="1.0.0", category="3D", description="")
CAMERA = dict(yaw=17, pitch=-8, zoom=1.25, panX=3.0, panY=-5.0)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.inputs = fixtures(self.work)
        self.glb = self.inputs / "logo.glb"
        self.path = self.work / "test.atelier"
        self.preview = self.work / "new.glb"
        image = QImage(800, 600, QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.darkGreen)
        self.project = portable.Project.create(META, CAMERA, "Test", image)
        self.files = self.project.members(self.glb)

    def archive(self, files=None, duplicate=False):
        with zipfile.ZipFile(self.path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in (files or self.files).items():
                z.writestr(name, data)
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    z.writestr("scene.json", b"{}")

    def change(self, name, data):
        files = self.files.copy()
        manifest = json.loads(files["theme.json"])
        files[name] = data
        manifest["sha256"][name] = hashlib.sha256(data).hexdigest()
        files["theme.json"] = portable.encode(manifest)
        self.archive(files)

    def refuses(self):
        with self.assertRaises(ValueError):
            portable.load(self.path, self.preview)
        self.assertFalse(self.preview.exists())

    def test_roundtrip_preserves_camera_title_license_and_object_id(self):
        self.project.write(self.path, self.glb)
        with zipfile.ZipFile(self.path) as z:
            self.assertEqual(set(z.namelist()), set(portable.LIMITS))
            self.assertIsNone(z.testzip())
            self.assertEqual(QImage.fromData(z.read("preview.png")).width(), 640)
        shutil.rmtree(self.inputs)
        loaded, model = portable.load(self.path, self.preview)
        self.assertEqual(self.project, loaded)
        self.assertEqual(model.triangles, 2)
        renamed = portable.Project.create(dict(META, name="Renamed"), CAMERA, "Test",
                                           QImage.fromData(loaded.preview), loaded)
        self.assertEqual(renamed.uid, loaded.uid)
        self.assertEqual(renamed.object_id, loaded.object_id)

    def test_duplicate_copy_and_atomic_update(self):
        _, old = self.project.install(self.work, self.glb)
        original = old.read_bytes()
        new = replace(self.project, meta=dict(META, version="1.1.0"))
        with self.assertRaises(FileExistsError):
            new.install(self.work, self.glb)
        copy, other = new.install(self.work, self.glb, "copy")
        self.assertNotEqual(copy.uid, new.uid)
        self.assertNotEqual(copy.meta["name"], new.meta["name"])
        self.assertTrue(other.is_file())
        with patch("portable.os.replace", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                new.install(self.work, self.glb, "update")
        self.assertEqual(old.read_bytes(), original)
        new.install(self.work, self.glb, "update")
        self.assertEqual(portable.load(old, self.preview)[0], new)

    def test_wrong_version_or_unexpected_fields(self):
        for field in (dict(formatVersion=2), dict(formatVersion=True), dict(minAtelier="99.0.0"),
                      dict(id="../bad"), dict(script="run"), dict(parameters={"command": "run"})):
            with self.subTest(field=field):
                meta = dict(json.loads(self.files["theme.json"]), **field)
                self.archive(dict(self.files, **{"theme.json": portable.encode(meta)}))
                self.refuses()

    def test_corruption_missing_duplicate_and_oversize(self):
        self.path.write_bytes(b"bad")
        self.refuses()
        self.archive({k: v for k, v in self.files.items() if k != "LICENSE"})
        self.refuses()
        self.archive(duplicate=True)
        self.refuses()
        self.archive(dict(self.files, LICENSE=b"changed"))
        self.refuses()
        self.change("LICENSE", b"a" * 65537)
        self.refuses()
        self.change("preview.png", b"not a preview")
        self.refuses()

    def test_no_extra_files_path_traversal_or_links(self):
        for name in ("../outside", "/absolute", "scripts/run.py", "shader.frag", "scene.qml"):
            with self.subTest(name=name):
                self.archive({**self.files, name: b"ignored"})
                self.refuses()
        info = zipfile.ZipInfo("LICENSE")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.archive({info if k == "LICENSE" else k: v for k, v in self.files.items()})
        self.refuses()

    def test_declarative_only_and_finite_camera(self):
        for key in ("bindings.json", "animations.json"):
            self.change(key, b'[{"command":"run"}]')
            self.refuses()
        for bad in (dict(zoom=-1), dict(panX=float("nan")), dict(yaw=True), dict(script="run")):
            scene = json.loads(self.files["scene.json"])
            scene["camera"].update(bad)
            self.change("scene.json", json.dumps(scene).encode())
            self.refuses()
        scene = json.loads(self.files["scene.json"])
        scene["objects"][0]["model"] = "https://example.com/object.glb"
        self.change("scene.json", portable.encode(scene))
        self.refuses()

    def test_glb_cannot_fetch_neighbor_or_remote_asset(self):
        for uri in ("local.png", "../outside.png", "https://example.com/image.png"):
            doc, binary = model_import.decode(self.glb.read_bytes(), True)
            doc["images"] = [{"uri": uri}]
            data = portable.encode(doc)
            data += b" " * (-len(data) % 4)
            head = struct.pack("<4sIII4s", b"glTF", 2, 28+len(data)+len(binary), len(data), b"JSON")
            self.change(portable.MODEL, head + data + struct.pack("<I4s", len(binary), b"BIN\0") + bytes(binary))
            self.refuses()


class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def wait(self, viewer, condition):
        until = time.monotonic() + 10
        while not condition() and time.monotonic() < until:
            QTest.qWait(20)
        self.assertTrue(condition(), viewer.placeholder.text())

    def viewer(self, folder):
        v = Models(folder)
        v.show()
        self.addCleanup(v.reject)
        return v

    def test_export_dialog_drop_copy_update_and_reopen(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        source = fixtures(root)
        file = root / "Portable sample.atelier"
        first = self.viewer(root / "first")
        first.open_model(source / "external/logo.gltf")
        self.wait(first, first.save.isVisible)
        for key, value in CAMERA.items():
            first.scene.setProperty(key, value)
        dialog = ProjectDialog(first)
        self.assertFalse(dialog.submit.isEnabled())
        for key, value in META.items():
            dialog.fields[key].setText(value)
        dialog.license.setPlainText("Tests locaux")
        dialog.rights.setChecked(True)
        with patch("project_dialog.QFileDialog.getSaveFileName", return_value=(str(file), "")):
            dialog.submit.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        first.reject()
        shutil.rmtree(source)
        shutil.rmtree(root / "first")
        second = self.viewer(root / "second")
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(file))])
        args = (Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(second, QDragEnterEvent(QPoint(2, 2), *args))
        QApplication.sendEvent(second, QDropEvent(QPointF(2, 2), *args))
        self.wait(second, second.save.isVisible)
        self.assertEqual(second.project.meta, META)
        self.assertEqual(second.project.license, "Tests locaux")
        self.assertTrue(second.details.isVisible())
        self.assertEqual({k: second.scene.property(k) for k in CAMERA}, CAMERA)
        second.store()
        saved = second.source
        original = saved.read_bytes()
        for action in (None, "copy", "update"):
            second.open_model(file)
            self.wait(second, second.save.isVisible)
            with patch.object(second, "duplicate_action", return_value=action):
                second.store()
            if action is None:
                self.assertFalse(second.saved)
                self.assertEqual(saved.read_bytes(), original)
            elif action == "copy":
                self.assertNotEqual(saved, second.source)
            else:
                self.assertEqual(saved, second.source)
        self.assertEqual(second.files.count(), 2)
        file.write_bytes(b"broken")
        second.open_model(file)
        self.wait(second, lambda: second.worker is None)
        self.assertFalse(second.save.isVisible())
        self.assertEqual(portable.load(saved, root / "validated.glb")[0].meta, META)
        file.unlink()
        second.reject()
        third = self.viewer(root / "second")
        third.open_model(saved, True)
        self.wait(third, third.controls.isVisible)
        self.assertFalse(third.save.isVisible())
        self.assertEqual(third.project.camera, CAMERA)
        self.assertEqual(third.project.uid, saved.stem)
