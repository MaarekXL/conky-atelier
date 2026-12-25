"""Google Fonts in a scene. Nothing leaves the computer: the service is simulated with the font of Atelier."""

import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import google_fonts
import online
import performance
import portable
import scene_store as store
from desktop import DesktopCase
from font_dialog import FontDialog
from PyQt6.QtCore import QByteArray
from PyQt6.QtGui import QFontDatabase, QImage, QRawFont
from PyQt6.QtTest import QTest

PIXEL = Path(store.__file__).with_name("Pixel.ttf").read_bytes()
BOLD = PIXEL + b"\0" * 4  # still readable, with another digest
LIST = {"familyMetadataList": [
    dict(family="Orbitron", category="Sans Serif", popularity=9, subsets=["menu", "latin"], fonts={"400": {}, "700": {}, "700i": {}}),
    dict(family="Pacifico", category="Handwriting", popularity=2, subsets=["latin"], fonts={"400": {}}),
    dict(family="Italic Only", category="Display", popularity=1, subsets=["latin"], fonts={"400i": {}}),
    dict(family="Far Away", category="Serif", popularity=3, subsets=["thai"], fonts={"400": {}})]}


class FontCase(DesktopCase):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.asked, self.online = Path(folder.name), [], True
        self.license, self.files = "ofl", {400: PIXEL, 700: BOLD}
        for patcher in (patch.object(google_fonts, "CACHE", self.folder / "cache"), patch.object(online, "download", self.download)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def download(self, address, limit, **query):
        self.asked.append(address)
        if not self.online:
            raise OSError("offline")
        if address == google_fonts.CATALOG:
            return b")]}'\n" + json.dumps(LIST).encode()
        if address.startswith(google_fonts.CATALOG + "/"):
            return b")]}'\n" + json.dumps(dict(license=self.license, designers=[{"name": "Ada"}, {"name": "Lin"}])).encode()
        if address == google_fonts.SHEET:
            weights = map(int, re.findall(r"\d+", query["family"]))
            return "".join(f"@font-face {{\n font-weight: {w};\n src: url({google_fonts.FILES}s/x/{w}.ttf) format('truetype');\n}}\n"
                           for w in weights).encode()
        return self.files[int(re.search(r"(\d+)\.ttf$", address)[1])]

    def wait(self, ready):
        for _ in range(200):
            if ready():
                return
            QTest.qWait(10)
        self.fail("no answer")


class ServiceTests(FontCase):
    def test_list_is_sorted_kept_and_still_there_offline(self):
        self.assertEqual((google_fonts.known(), google_fonts.recent()), ([], False))
        names = [("Pacifico", (400,)), ("Orbitron", (400, 700))]
        self.assertEqual([(f.name, f.weights) for f in google_fonts.catalog()], names)
        self.online = False
        self.assertEqual([(f.name, f.weights) for f in google_fonts.catalog()], names)
        self.assertTrue(google_fonts.recent())
        (google_fonts.CACHE / "list.json").unlink()
        self.assertRaises(OSError, google_fonts.catalog)

    def test_weights(self):
        for weights, chosen in (((400,), (400,)), ((100, 300, 400, 500, 600, 900), (400, 600)), ((700,), (700,)),
                                ((300, 500), (300,)), ((400, 800), (400, 800))):
            self.assertEqual(google_fonts.pair(weights), chosen)

    def test_a_font_is_downloaded_once_with_its_license(self):
        font = google_fonts.obtain("Orbitron", (400, 700))
        self.assertEqual(font, google_fonts.Font("Orbitron", "ofl", "Ada, Lin", (PIXEL, BOLD)))
        self.assertEqual(len(self.asked), 4)
        self.online = False
        self.assertEqual(google_fonts.obtain("Orbitron", (400, 700)), font)
        self.assertIsNone(google_fonts.stored("Pacifico"))

    def test_an_unknown_license_or_address_is_refused(self):
        self.license = "secret"
        self.assertRaises(ValueError, google_fonts.obtain, "Orbitron", (400,))
        self.license = "ofl"
        with patch.object(google_fonts, "FILES", "https://example.org/"):
            sheet = self.download(google_fonts.SHEET, 0, family="x:wght@400")
        with patch.object(online, "download", lambda address, *_, **query: sheet if query else self.download(address, 0)):
            self.assertRaises(KeyError, google_fonts.obtain, "Orbitron", (400,))
        self.assertIsNone(google_fonts.stored("Orbitron"))


class DialogTests(FontCase):
    def test_nothing_is_downloaded_before_the_button(self):
        dialog = FontDialog()
        QTest.qWait(400)
        self.assertEqual(self.asked, [])
        self.assertFalse(dialog.list.isEnabled() or dialog.ok.isEnabled())
        dialog.button.click()
        self.wait(lambda: dialog.list.count() == 2)
        self.assertEqual(self.asked, [google_fonts.CATALOG])
        dialog.search.setText("orbi")
        self.assertEqual(dialog.list.count(), 1)
        dialog.list.setCurrentRow(0)
        dialog.accept()
        self.assertIsNone(dialog.font)
        self.wait(dialog.ok.isEnabled)
        self.assertIn("Ada, Lin · SIL", dialog.state.text())
        dialog.search.clear()
        self.assertEqual(dialog.list.currentItem().text(), "Orbitron")
        dialog.category.setCurrentIndex(dialog.category.findData("Handwriting"))
        self.assertEqual((dialog.list.count(), dialog.ok.isEnabled()), (1, False))
        dialog.reject()

    def test_errors_are_explained(self):
        self.online = False
        dialog = FontDialog()
        dialog.button.click()
        self.wait(lambda: "did not answer" in dialog.state.text())
        self.online, self.files = True, {400: b"\0\1\0\0 not a font", 700: BOLD}
        dialog.button.click()
        self.wait(lambda: dialog.list.count() == 2)
        dialog.list.setCurrentRow(1)
        self.wait(lambda: "could not be downloaded" in dialog.state.text())
        self.assertFalse(dialog.ok.isEnabled())
        dialog.reject()


class SceneTests(FontCase):
    def scene(self, assets, files=(PIXEL, BOLD)):
        scene = store.empty()
        scene["objects"] = [store.item("Text", text="ATELIER 0123")]
        scene["typeface"] = assets.add_font(google_fonts.Font("Orbitron", "ofl", "Ada", files))
        return scene

    def test_the_font_travels_with_the_project(self):
        assets = store.Assets(self.folder)
        scene = self.scene(assets)
        path = self.folder / "Font.atelier"
        image = QImage(64, 64, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = {"name": "A", "author": "B", "version": "1.0.0", "category": "2D", "description": ""}
        store.write(path, scene, assets, portable.Project.create(meta, scene["camera"], "CC0", image))
        with zipfile.ZipFile(path) as z:
            self.assertEqual(json.loads(z.read("theme.json"))["minAtelier"], "1.12.1")
            self.assertEqual({name for name in z.namelist() if name.endswith(".ttf")}, set(scene["typeface"]["files"]))
        (self.folder / "copy").mkdir()
        copy = store.Assets(self.folder / "copy")
        self.assertEqual(store.load(path, copy)[0]["typeface"], scene["typeface"])
        for file in copy.paths.values():
            before = file.read_bytes()
            performance.shrink(file, 16)
            self.assertEqual(file.read_bytes(), before)

    def test_an_invalid_font_is_refused(self):
        assets = store.Assets(self.folder)
        good = self.scene(assets)["typeface"]
        for change in (dict(license="mine"), dict(family=" "), dict(family="a\nb"), dict(files=[]), dict(files=["Pixel.ttf"]),
                       dict(files=good["files"][:1] * 2), dict(files=["assets/" + "0" * 64 + ".png"]), dict(more=1), dict(author=None)):
            scene = store.empty()
            scene["typeface"] = {**good, **change}
            self.assertRaises(ValueError, store.validate, scene)
        for data in (b"", b"MZ" + PIXEL, PIXEL[:200], PIXEL + b"\0" * google_fonts.MAX_FONT):
            self.assertRaises(ValueError, assets.add, data, ".ttf")

    def test_studio_uses_the_font_and_can_leave_it(self):
        window = self.studio()
        window.set_font("Serif", {})
        google_fonts.catalog()

        def choose(dialog):
            dialog.search.setText("orbi")
            dialog.list.setCurrentRow(0)
            self.wait(dialog.ok.isEnabled)
            dialog.accept()
            return True

        with patch.object(FontDialog, "exec", choose):
            window.google.trigger()
        face = window.doc.data["typeface"]
        self.assertEqual((face["family"], len(face["files"])), ("Orbitron", 2))
        number = QFontDatabase.addApplicationFontFromData(QByteArray(PIXEL))
        self.addCleanup(QFontDatabase.removeApplicationFont, number)
        used = window.canvas.panel.property("typeface").toVariant()
        self.assertEqual(used[0], QFontDatabase.applicationFontFamilies(number)[0])
        self.assertTrue(window.google.isChecked() and "Orbitron" in window.google.text())
        with patch.object(FontDialog, "exec", lambda dialog: False):
            window.google.trigger()
        self.assertTrue(window.google.isChecked())
        window.fonts.menu().actions()[3].trigger()
        self.assertEqual((window.doc.data["typeface"], window.doc.data["font"]), ({}, "Monospace"))
        self.assertEqual(window.canvas.panel.property("typeface").toVariant()[0], "monospace")
        window.undo.click()
        self.assertEqual(window.doc.data["typeface"], face)

    def test_the_font_of_atelier_is_readable(self):
        self.assertTrue(QRawFont(QByteArray(BOLD), 20).isValid())


if __name__ == "__main__":
    unittest.main()
