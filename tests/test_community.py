"""Models received from other people: what is accepted, what is refused, and the gallery that shows them."""

import io
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import blocks
import community
import portable
import scene_store as store
import templates
from gallery import SHARED, Gallery
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMessageBox
from test_gallery import Modest
from scene_canvas import Canvas
from visual_editor import STYLE

TERMS = "CC BY 4.0\nhttps://creativecommons.org/licenses/by/4.0/"


class CommunityCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        patcher = patch("community.FOLDER", self.work / "gallery")
        patcher.start()
        self.addCleanup(patcher.stop)

    def model(self, name="Aurora", terms=TERMS, template="Glass", previous=None, **meta):
        assets = store.Assets(tempfile.mkdtemp(dir=self.work))
        scene = templates.build(template, assets, Modest())
        image = QImage(64, 48, QImage.Format.Format_RGB32)
        image.fill(0x3060A0)
        meta = {**dict(name=name, author="Ada", version="1.0.0", category="Desk", description="Soft lights"), **meta}
        project = portable.Project.create(meta, scene["camera"], terms, image, previous)
        path = self.work / f"model-{len(list(self.work.iterdir()))}.atelier"
        store.write(path, scene, assets, project)
        return path, project, scene

    def altered(self, path, change):
        """The same archive with some members replaced."""
        copy = path.with_name("altered-" + path.name)
        with zipfile.ZipFile(path) as source, zipfile.ZipFile(copy, "w") as target:
            for name in source.namelist():
                target.writestr(name, change(name, source.read(name)))
        return copy


class FileTests(CommunityCase):
    def test_a_licensed_scene_is_added_and_removed(self):
        path, *_ = self.model()
        entry = community.add(path)
        self.assertEqual((entry.name, entry.kind, entry.author, entry.license), ("Aurora", "2D", "Ada", TERMS))
        self.assertEqual(community.entries(), [entry])
        self.assertEqual(community.file(entry.uid).read_bytes(), path.read_bytes())
        self.assertEqual([p.name for p in community.FOLDER.iterdir()], [entry.uid + ".atelier"])
        community.remove(entry.uid)
        self.assertEqual(community.entries(), [])
        self.assertTrue(path.exists())

    def test_a_license_is_required(self):
        for terms in (community.PRIVATE, community.FRENCH[community.PRIVATE], f"  {community.PRIVATE}\n"):
            with self.subTest(terms), self.assertRaisesRegex(ValueError, "license|licence"):
                community.add(self.model(terms=terms)[0])
        self.assertEqual(list(community.FOLDER.iterdir()), [])

    def test_an_update_needs_an_agreement(self):
        path, project, _ = self.model()
        community.add(path)
        newer = self.model("Aurora 2", previous=project)[0]
        with self.assertRaises(FileExistsError):
            community.add(newer)
        self.assertEqual([e.name for e in community.entries()], ["Aurora"])
        community.add(newer, replace=True)
        self.assertEqual([e.name for e in community.entries()], ["Aurora 2"])

    def test_altered_and_foreign_files_are_refused(self):
        path = self.model(template="Clockwork")[0]
        broken = [
            self.altered(path, lambda name, data: data + b" " if name == "LICENSE" else data),
            self.altered(path, lambda name, data: data[:-1] + b"x" if name.startswith("assets/") else data),
            self.altered(path, lambda name, data: b"{}" if name == "scene.json" else data),
        ]
        text = self.work / "text.atelier"
        text.write_text("not an archive")
        for file in (*broken, text, self.work / "absent.atelier"):
            with self.subTest(file.name), self.assertRaises((OSError, ValueError)):
                community.add(file)
        self.assertEqual(list(community.FOLDER.iterdir()), [])

    def test_a_damaged_file_does_not_hide_the_others(self):
        entry = community.add(self.model()[0])
        (community.FOLDER / "0.atelier").write_text("damaged")
        community.file("0" * 32).write_bytes(community.file(entry.uid).read_bytes())  # not its own name
        self.assertEqual(community.entries(), [entry])

    def test_file_names_cannot_leave_the_folder(self):
        for uid in ("../library", "", "a" * 31, "A" * 32):
            with self.subTest(uid), self.assertRaises(ValueError):
                community.file(uid)

    def test_command_reports_each_file(self):
        good, bad = self.model()[0], self.model(terms=community.PRIVATE)[0]
        with redirect_stdout(io.StringIO()) as out:
            self.assertFalse(community.main([good]))
            self.assertTrue(community.main([good, bad]))
        self.assertIn("Aurora 1.0.0 · 2D · Ada", out.getvalue())
        self.assertIn("CC BY 4.0", out.getvalue())


class WindowTests(CommunityCase):
    def setUp(self):
        super().setUp()
        patcher = patch("metrics.Sampler.sample", lambda _, names: dict.fromkeys(names, 40))
        patcher.start()
        self.addCleanup(patcher.stop)

    def window(self):
        gallery = Gallery(None, Canvas(), Modest())
        gallery.setStyleSheet(STYLE)
        gallery.show()
        self.addCleanup(gallery.deleteLater)
        self.addCleanup(lambda: gallery.isVisible() and gallery.reject())
        return gallery

    def test_a_received_model_is_shown_with_its_author_and_license(self):
        path, project, scene = self.model("<b>Aurora</b>", description="<img src=x>")
        gallery = self.window()
        gallery.receive(path)
        self.assertEqual((gallery.name, gallery.scene), (SHARED + project.uid, scene))
        self.assertEqual(gallery.heading.text(), "<b>Aurora</b>")
        self.assertEqual(gallery.heading.textFormat().name, "PlainText")
        self.assertIn("&lt;img", gallery.list.currentItem().toolTip())
        self.assertIn("Ada", gallery.terms.toPlainText())
        self.assertIn("CC BY 4.0", gallery.terms.toPlainText())
        self.assertTrue(gallery.start.isEnabled() and gallery.remove.isVisible())
        page = gallery.terms.viewport().grab().toImage()
        self.assertLess(page.pixelColor(page.width() - 4, page.height() - 4).lightness(), 60)  # light text needs a dark page
        gallery.search.setText("ada")
        self.assertFalse(gallery.list.currentItem().isHidden())
        gallery.search.clear()
        gallery.kinds.buttons()[3].click()
        shown = [i for i in range(gallery.list.count()) if not gallery.list.item(i).isHidden()]
        self.assertEqual(len(shown), 1)
        gallery.list.setCurrentRow(0)
        self.assertFalse(gallery.terms.isVisible() or gallery.remove.isVisible())
        self.assertIsNone(gallery.project)
        gallery.edit.click()

    def test_a_model_is_replaced_then_removed_after_a_question(self):
        path, project, _ = self.model()
        gallery = self.window()
        gallery.receive(path)
        newer = self.model("Second", previous=project, template="Minimal")[0]
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No) as question:
            gallery.receive(newer)
            gallery.remove.click()
        self.assertEqual(question.call_count, 2)
        self.assertEqual(gallery.heading.text(), "Aurora")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            gallery.receive(newer)
            self.assertEqual((gallery.heading.text(), gallery.list.count()), ("Second", len(templates.TEMPLATES) + 1))
            gallery.kinds.buttons()[3].click()
            gallery.remove.click()
        self.assertEqual((community.entries(), gallery.list.count()), ([], len(templates.TEMPLATES)))
        self.assertFalse(gallery.start.isEnabled() or gallery.edit.isEnabled())
        self.assertFalse(gallery.empty.isHidden())
        gallery.kinds.buttons()[0].click()
        self.assertTrue(gallery.start.isEnabled())

    def test_a_file_damaged_after_it_was_added_cannot_be_activated(self):
        path, *_ = self.model(template="Clockwork")
        entry = community.add(path)
        gallery = self.window()
        damaged = self.altered(path, lambda name, data: data[:-1] + b"x" if name.startswith("assets/") else data)
        community.file(entry.uid).write_bytes(damaged.read_bytes())
        gallery.list.setCurrentItem(gallery.find(SHARED + entry.uid))
        self.assertIsNone(gallery.scene)
        self.assertFalse(gallery.start.isEnabled() or gallery.edit.isEnabled())
        self.assertTrue(gallery.about.text())

    def test_the_studio_keeps_the_author_and_the_license(self):
        from visual_editor import Studio

        path, project, _ = self.model()
        community.add(path)
        studio = Studio(demo=False)
        studio.show()
        gallery = self.window()
        gallery.list.setCurrentItem(gallery.find(SHARED + project.uid))
        gallery.accept()
        studio.receive(gallery, gallery.temp, gallery.assets, gallery.heading.text(), None, gallery.project)
        QTest.qWait(150)
        made = studio.make_project("Mine")
        self.assertEqual((made.license, made.meta["author"], made.uid), (TERMS, "Ada", project.uid))
        self.assertTrue(blocks.is_flat(studio.doc.data))
        studio.saved = deepcopy(studio.doc.data)
        studio.close()
        studio.deleteLater()


if __name__ == "__main__":
    unittest.main()
