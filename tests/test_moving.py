"""Animated pictures and texts that scroll."""

import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import blocks
import pictures
import portable
import scene_store as store
from PyQt6.QtCore import QBuffer, QIODevice, qInstallMessageHandler
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QFileDialog
from scene_actions import Document
from scene_canvas import Canvas
from visual_editor import Studio

COLORS = ("#ff0000", "#00ff00", "#0000ff", "#ffff00", "#ff00ff")
LONG = "Un titre de chanson beaucoup trop long pour tenir dans son cadre, même en plissant les yeux"


def png(wide, high, color):
    image = QImage(wide, high, QImage.Format.Format_ARGB32)
    image.fill(QColor(color))
    out = QBuffer()
    out.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(out, "PNG")
    return bytes(out.data())


def apng(parts, size=(20, 10), count=None, still=None):
    """parts: width, height, x, y, color, delay in ms, dispose and blend."""
    chunk, data, number = pictures.chunk, b"", 0
    for i, (wide, high, x, y, color, delay, dispose, blend) in enumerate(parts):
        found = list(pictures.chunks(png(wide, high, color)))
        body = b"".join(content for kind, content in found if kind == b"IDAT")
        if not i:
            header = dict(found)[b"IHDR"]
            data = pictures.SIGNATURE + chunk(b"IHDR", struct.pack(">2I", *size) + header[8:])
            data += chunk(b"acTL", struct.pack(">2I", len(parts) if count is None else count, 0))
            if still:
                data += b"".join(chunk(*entry) for entry in pictures.chunks(png(*size, still)) if entry[0] == b"IDAT")
        data += chunk(b"fcTL", struct.pack(">5I2H2B", number, wide, high, x, y, delay, 1000, dispose, blend))
        number += 1
        if i or still:
            data += chunk(b"fdAT", struct.pack(">I", number) + body)
            number += 1
        else:
            data += chunk(b"IDAT", body)
    return data + chunk(b"IEND", b"")


def gif(colors, size=(8, 6), delay=10):
    """A GIF with a color for each frame, written without compression."""
    table = b"".join(bytes(QColor(color).getRgb()[:3]) for color in colors) + bytes(3 * (128 - len(colors)))
    data = b"GIF89a" + struct.pack("<2H3B", *size, 0xF6, 0, 0) + table
    for i in range(len(colors)):
        codes = []
        for _ in range(size[0] * size[1]):
            codes += [128, i]  # a clear code before each pixel keeps codes of 8 bits
        codes.append(129)
        body = bytes(codes)
        data += b"\x21\xf9\x04\x04" + struct.pack("<H", delay) + b"\0\0" + b"\x2c" + struct.pack("<4H", 0, 0, *size) + b"\0\x07"
        data += b"".join(bytes([len(body[j:j + 255])]) + body[j:j + 255] for j in range(0, len(body), 255)) + b"\0"
    return data + b";"


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def file(self, data, name="image.png"):
        path = self.work / name
        path.write_bytes(data)
        return path


class ReadingTests(Case):
    def cells(self, data, name="image.png"):
        sheet, count, rate = pictures.read(self.file(data, name))
        image = QImage.fromData(sheet, "PNG")
        columns, rows = pictures.grid(count)
        self.assertEqual((image.width() % columns, image.height() % rows), (0, 0))
        wide, high = image.width() // columns, image.height() // rows
        return [image.copy(i % columns * wide, i // columns * high, wide, high) for i in range(count)], rate

    def test_a_gif_becomes_a_sheet(self):
        cells, rate = self.cells(gif(COLORS), "image.gif")
        self.assertEqual([cell.pixelColor(4, 4).name() for cell in cells], list(COLORS))
        self.assertEqual((cells[0].width(), cells[0].height(), rate), (10, 8, 10))
        self.assertEqual(cells[0].pixelColor(0, 0).alpha(), 0)  # nothing of the next frame shows on the edge

    def test_an_animated_png_follows_its_rules(self):
        full = (20, 10, 0, 0)
        cells, rate = self.cells(apng([(*full, "#ff0000", 100, 0, 0), (5, 5, 10, 2, "#00ff00", 100, 2, 1),
                                       (5, 5, 0, 0, "#0000ff", 200, 1, 0), (5, 5, 10, 2, "#80ffff00", 100, 0, 1)]))
        at = [[cell.pixelColor(x + 1, y + 1).name(QColor.NameFormat.HexArgb) for x, y in ((12, 4), (2, 2), (18, 8))]
              for cell in cells]
        self.assertEqual(at[0], ["#ffff0000"] * 3)
        self.assertEqual(at[1], ["#ff00ff00", "#ffff0000", "#ffff0000"])
        self.assertEqual(at[2], ["#ffff0000", "#ff0000ff", "#ffff0000"])  # the green part went away
        self.assertEqual(at[3][1:], ["#00000000", "#ffff0000"])  # the blue part left a hole
        mixed = cells[3].pixelColor(13, 5)
        self.assertEqual((mixed.red(), mixed.blue(), mixed.alpha()), (255, 0, 255))
        self.assertAlmostEqual(mixed.green(), 128, delta=2)
        self.assertEqual(rate, 8)

    def test_a_usual_picture_outside_the_animation_is_left_out(self):
        cells, _ = self.cells(apng([(20, 10, 0, 0, color, 100, 0, 0) for color in COLORS[:2]], still="#ffffff"))
        self.assertEqual([cell.pixelColor(4, 4).name() for cell in cells], list(COLORS[:2]))

    def test_a_still_picture_stays_as_it_is(self):
        data = png(12, 9, "#123456")
        self.assertEqual(pictures.read(self.file(data)), (store.png(self.file(data)), 1, 12))

    def test_long_and_large_animations_are_reduced(self):
        with patch.object(store, "MAX_FRAMES", 2):
            cells, rate = self.cells(gif(COLORS[:4]), "image.gif")
        self.assertEqual([cell.pixelColor(4, 4).name() for cell in cells], [COLORS[0], COLORS[2]])
        self.assertEqual(rate, 5)  # half the frames, same duration
        with patch.object(pictures, "MAX_SHEET", 2000):
            cells, _ = self.cells(apng([(100, 50, 0, 0, color, 0, 0, 0) for color in COLORS[:4]], (100, 50)))
        self.assertLessEqual(sum(cell.width() * cell.height() for cell in cells), 2000 * 1.3)
        self.assertEqual([cell.pixelColor(10, 6).name() for cell in cells], list(COLORS[:4]))

    def test_damaged_animations_are_refused(self):
        full = [(20, 10, 0, 0, color, 100, 0, 0) for color in COLORS[:3]]
        good, moving = apng(full), gif(COLORS)
        cases = dict(cut=good[:-40], end=good[:-12], count=apng(full, count=9), none=apng(full, count=0),
                     checksum=good.replace(b"fdAT", b"fdAU", 1), outside=apng([*full, (20, 10, 1, 0, "#ff0000", 9, 0, 0)]),
                     dispose=apng([*full, (20, 10, 0, 0, "#ff0000", 9, 3, 0)]), huge=apng(full, size=(9000, 9000)),
                     gif=moving[:60], header=moving[:20])
        for name, data in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                pictures.read(self.file(data))


class FormatTests(Case):
    def test_movement_asks_for_this_version(self):
        assets = store.Assets(self.work)
        data, frames, rate = pictures.read(self.file(gif(COLORS), "image.gif"))
        picture = store.item("Image", texture=assets.add(data, ".png"), frames=frames, rate=rate)
        for obj in (picture, store.item("Text", scroll=20)):
            scene = {**store.empty(), "objects": [obj]}
            assets.verify(scene)
            self.assertEqual(store.minimum(scene), "1.7.0")
            self.assertEqual(store.unpack(store.pack(scene))["objects"], [obj])
        path = self.work / "scene.atelier"
        project = portable.Project.create(dict(name="A", author="B", version="1.0.0", category="3D", description=""),
                                          store.DEFAULT_CAMERA, "CC0", QImage.fromData(png(64, 48, "#000000")))
        store.write(path, {**store.empty(), "objects": [picture]}, assets, project)
        other = self.work / "other"
        other.mkdir()
        self.assertEqual(store.load(path, store.Assets(other))[0]["objects"], [picture])

    def test_wrong_values_are_refused(self):
        for values in (dict(kind="Text", scroll=-1), dict(kind="Text", scroll=201), dict(kind="Clock", scroll=5),
                       dict(kind="Text", frames=2), dict(kind="Image", frames=0), dict(kind="Image", frames=241),
                       dict(kind="Image", frames=2.0), dict(kind="Image", frames=True), dict(kind="Image", rate=0)):
            obj = store.item(**values, texture="assets/" + "0" * 64 + ".png" if values["kind"] == "Image" else "")
            with self.subTest(values), self.assertRaises((ValueError, TypeError)):
                store.validate({**store.empty(), "objects": [obj]})


class DrawingTests(Case):
    def setUp(self):
        super().setUp()
        self.logs = []
        previous = qInstallMessageHandler(lambda _, context, text: self.logs.append(f"{context.file}: {text}"))
        self.addCleanup(qInstallMessageHandler, previous)
        self.assets = store.Assets(self.work)
        self.canvas = Canvas()
        self.canvas.clock.stop()
        self.addCleanup(self.canvas.deleteLater)
        self.addCleanup(self.canvas.shutdown)
        self.canvas.panel.setProperty("clean", True)
        self.canvas.resize(460, 524)
        self.canvas.show()

    def show(self, *objects):
        document = Document({**store.empty(), "objects": list(objects)}, self.assets)
        document.selected = []
        self.canvas.render_scene(document)
        QTest.qWait(40)

    def at(self, seconds):
        self.canvas.panel.setProperty("elapsed", seconds)
        self.canvas.grabFramebuffer()
        return self.canvas.grabFramebuffer()

    def clean(self):
        self.assertEqual([line for line in self.logs if "Studio.qml" in line], [])

    def test_each_frame_comes_at_its_time(self):
        data, frames, rate = pictures.read(self.file(gif(COLORS), "image.gif"))
        self.show(store.item("Image", texture=self.assets.add(data, ".png"), frames=frames, rate=rate, z=0))
        shown = [self.at(0.05 + i / rate) for i in range(6)]
        self.assertEqual([image.pixelColor(230, 262).name() for image in shown], [*COLORS, COLORS[0]])
        self.assertTrue(self.canvas.animated() and self.canvas.lively())
        self.clean()

    def test_only_a_long_text_moves(self):
        short, long = (store.item("Text", text=text, scroll=20, z=0) for text in ("Court", LONG))
        self.show(short)
        self.assertEqual((self.canvas.panel.property("rolling"), self.canvas.lively()), (0, False))
        self.assertEqual(self.at(0), self.at(4))
        self.show(long)
        self.assertEqual((self.canvas.panel.property("rolling"), self.canvas.lively()), (1, True))
        start, waiting, later = self.at(0), self.at(1), self.at(4)
        self.assertEqual(start, waiting)  # time to read the first words
        self.assertNotEqual(start, later)
        self.show({**long, "visible": False})
        self.assertEqual(self.canvas.panel.property("rolling"), 0)
        self.show(long, {**long, "id": "0" * 32, "y": 40})
        self.assertEqual(self.canvas.panel.property("rolling"), 2)
        self.show()
        self.assertEqual(self.canvas.panel.property("rolling"), 0)
        self.clean()

    def test_a_long_text_stays_inside_its_frame(self):
        self.show(store.item("Text", text=LONG, scroll=20, z=0, sx=0.5))
        for seconds in (0, 3, 11):
            image = self.at(seconds)
            columns = [x for x in range(0, 460, 2)
                       if any(image.pixelColor(x, y).lightness() > 120 for y in range(240, 286, 2))]
            self.assertTrue(columns)
            self.assertGreaterEqual(min(columns), 230 - 43 - 3)
            self.assertLessEqual(max(columns), 230 + 43 + 3)

    def test_still_quality_shows_the_whole_text_and_the_first_frame(self):
        data, frames, rate = pictures.read(self.file(gif(COLORS), "image.gif"))
        self.canvas.set_quality("Still")
        self.show(store.item("Text", text=LONG, scroll=20, z=0, y=60),
                  store.item("Image", texture=self.assets.add(data, ".png"), frames=frames, rate=rate, z=0))
        self.canvas.play("playing")
        QTest.qWait(250)
        self.assertEqual(self.canvas.panel.property("rolling"), 0)
        self.assertFalse(self.canvas.animation.isActive())
        self.assertEqual(self.canvas.grabFramebuffer().pixelColor(230, 262).name(), COLORS[0])

    def test_the_timer_runs_only_while_a_text_is_too_long(self):
        obj = store.item("Text", text="…", scroll=20, z=0)
        self.show(obj)
        self.canvas.play("playing")
        QTest.qWait(30)
        self.assertFalse(self.canvas.animation.isActive())
        item = self.canvas.panel.movable(0)
        item.setProperty("columns", LONG)
        QTest.qWait(150)
        self.assertTrue(self.canvas.animation.isActive())
        self.assertGreater(self.canvas.panel.property("elapsed"), 0)
        item.setProperty("columns", "Court")
        QTest.qWait(150)
        self.assertFalse(self.canvas.animation.isActive())


class ChoiceTests(Case):
    def setUp(self):
        super().setUp()
        self.studio = Studio()
        self.addCleanup(self.studio.deleteLater)
        self.addCleanup(self.studio.canvas.shutdown)
        self.studio.new(True)

    def choose(self, data, name, new=False):
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(self.file(data, name)), "")) as ask:
            self.studio.texture_file(new)
        return ask.call_args[0][3]

    def test_an_animation_is_added_changed_and_undone(self):
        self.assertIn("*.gif", self.choose(gif(COLORS), "chat.gif", True))
        obj = self.studio.doc.items[self.studio.doc.current]
        self.assertEqual((obj["name"], obj["frames"], obj["rate"]), ("chat", 5, 10))
        form = self.studio.settings
        self.assertTrue(form.isRowVisible(self.studio.spins["rate"]))
        self.assertFalse(form.isRowVisible(self.studio.spins["scroll"]))
        self.choose(png(9, 9, "#ffffff"), "fixe.png")
        self.assertEqual(self.studio.doc.items[self.studio.doc.current]["frames"], 1)
        self.assertFalse(form.isRowVisible(self.studio.spins["rate"]))
        self.studio.history(False)
        self.assertEqual(self.studio.doc.items[self.studio.doc.current]["frames"], 5)

    def test_a_shape_only_takes_a_still_picture(self):
        self.studio.add("Cube")
        self.assertNotIn("gif", self.choose(png(9, 9, "#ffffff"), "fixe.png"))

    def test_the_panel_sets_the_speed_of_a_text(self):
        self.studio.add("Text")
        spin = self.studio.spins["scroll"]
        self.assertTrue(self.studio.settings.isRowVisible(spin))
        spin.setValue(25)
        self.assertEqual(self.studio.doc.items[self.studio.doc.current]["scroll"], 25)
        store.validate(self.studio.doc.data)

    def test_the_music_block_scrolls_its_title(self):
        scene = blocks.dashboard("Tiles", "Night", "Sans", ["Music"])
        self.assertEqual([obj["scroll"] for obj in scene["objects"] if obj["scroll"]], [blocks.TITLE_SPEED])
