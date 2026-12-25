"""Pictures computed by a shader, their pixel art mode and the pixel font."""

import sys
import tempfile
import unittest
from pathlib import Path

import motion
import scene_store as store
import templates
from PyQt6.QtCore import qInstallMessageHandler
from PyQt6.QtGui import QRawFont
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from scene_actions import Document
from scene_canvas import Canvas
from visual_editor import Studio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pixel_font

FONT = Path(store.__file__).with_name("Pixel.ttf")


def scene_of(*objects):
    return {**store.empty(), "objects": list(objects)}


class DrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.logs = []
        previous = qInstallMessageHandler(lambda _, context, text: self.logs.append(f"{context.file}: {text}"))
        self.addCleanup(qInstallMessageHandler, previous)
        self.canvas = Canvas()
        self.canvas.clock.stop()
        self.addCleanup(self.close)
        self.canvas.panel.setProperty("clean", True)
        self.canvas.resize(320, 320)
        self.canvas.show()

    def close(self):
        self.canvas.shutdown()
        self.canvas.close()
        self.assertEqual([line for line in self.logs if "hader" in line or "Studio.qml" in line], [])

    def draw(self, elapsed=3.0, **values):
        """A shader that fills the picture."""
        scene = scene_of(store.item("Shader", x=0, y=0, z=0, sx=2.2, sy=3.8, **values))
        store.validate(scene)
        document = Document(scene, store.Assets("."))
        document.selected = []
        self.canvas.render_scene(document)
        self.canvas.panel.setProperty("elapsed", elapsed)
        QTest.qWait(60)
        self.canvas.grabFramebuffer()
        return self.canvas.grabFramebuffer().copy()

    def test_every_shader_has_its_own_picture_and_moves(self):
        for pixels in (0, 60):
            pictures = []
            for style in store.STYLES["Shader"]:
                with self.subTest(style=style, pixels=pixels):
                    first, later = (self.draw(elapsed, style=style, pixels=pixels, value=70) for elapsed in (3.0, 4.5))
                    colors = {first.pixel(x, y) for x in range(0, 320, 4) for y in range(0, 320, 4)}
                    self.assertGreater(len(colors), 3)
                    self.assertNotEqual(first, later)
                    pictures.append(first)
            self.assertFalse(any(a == b for i, a in enumerate(pictures) for b in pictures[:i]))

    def test_the_value_changes_the_picture(self):
        for style in store.STYLES["Shader"]:
            with self.subTest(style):
                self.assertNotEqual(self.draw(style=style, value=10), self.draw(style=style, value=95))

    def test_pixel_art_shows_large_squares(self):
        smooth, square = (self.draw(style="Plasma", pixels=pixels) for pixels in (0, 20))

        def edges(image):
            """Changes of color from one pixel to the next on some lines."""
            return sum(image.pixel(x, y) != image.pixel(x + 1, y) for y in range(20, 300, 20) for x in range(20, 300))

        self.assertLess(edges(square), edges(smooth) / 3)

    def test_pixel_art_moves_twelve_times_a_second(self):
        first, same, later = (self.draw(elapsed, style="Plasma", pixels=40) for elapsed in (3.01, 3.05, 3.4))
        self.assertEqual(first, same)
        self.assertNotEqual(first, later)

    def test_pixel_font_is_loaded_only_when_a_scene_uses_it(self):
        obj = store.item("Text", text="Été 10:09", size=20, x=0, y=0, z=0)
        pictures = []
        for font in ("Sans", "Pixel"):
            document = Document({**scene_of(obj), "font": font}, store.Assets("."))
            document.selected = []
            self.canvas.render_scene(document)
            QTest.qWait(80)
            pictures.append(self.canvas.grabFramebuffer().copy())
        self.assertNotEqual(*pictures)


class FormatTests(unittest.TestCase):
    def test_new_content_asks_for_this_version(self):
        for obj, font in ((store.item("Shader"), "Sans"), (store.item("Bar", style="Hearts"), "Sans"),
                          (store.item("Dial", style="Pixel"), "Sans"), (store.item("Text"), "Pixel")):
            scene = {**scene_of(obj), "font": font}
            store.validate(scene)
            self.assertEqual(store.minimum(scene), "1.8.0")
            self.assertEqual(store.unpack(store.pack(scene))["objects"], [obj])
        self.assertFalse(any("pixels" in obj for obj in store.pack(store.starter())["objects"]))

    def test_wrong_values_are_refused(self):
        for values in (dict(kind="Shader", style="Lava"), dict(kind="Shader", pixels=401), dict(kind="Shader", pixels=-1),
                       dict(kind="Shader", pixels=20.5), dict(kind="Shader", pixels=True), dict(kind="Cube", pixels=20)):
            with self.subTest(values), self.assertRaises((ValueError, TypeError)):
                store.validate(scene_of(store.item(**values)))

    def test_a_scene_has_at_most_four_shaders(self):
        store.validate(scene_of(*(store.item("Shader") for _ in range(store.MAX_SHADERS))))
        with self.assertRaises(ValueError):
            store.validate(scene_of(*(store.item("Shader") for _ in range(store.MAX_SHADERS + 1))))

    def test_a_reading_drives_a_shader(self):
        obj = store.item("Shader")
        scene = scene_of(obj)
        scene["bindings"] = [motion.binding("cpu.load", obj["id"], "value")]
        store.validate(scene)


class FontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_the_font_is_the_one_its_tool_writes(self):
        self.assertEqual(FONT.read_bytes(), pixel_font.font())

    def test_the_font_covers_both_languages(self):
        font = QRawFont(str(FONT), 20)
        self.assertTrue(font.isValid())
        letters = "ABCXYZabcxyz0123456789 .,:;!?%°'’()-+/·…éèêëàâùûüôöîïçœÉÈÀÇ↓↑"
        self.assertEqual([c for c in letters if not font.supportsCharacter(c)], [])


class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_a_shader_is_set_in_the_studio(self):
        editor = Studio(demo=False)
        editor.message = self.fail
        self.addCleanup(editor.deleteLater)
        editor.show()
        editor.add("Shader")
        self.assertFalse(editor.look.isHidden() or editor.spins["pixels"].isHidden())
        row = editor.look.findData("Fire")
        editor.look.setCurrentIndex(row)
        editor.look.activated.emit(row)
        editor.spins["pixels"].setValue(80)
        self.assertEqual((editor.doc.items[0]["style"], editor.doc.items[0]["pixels"]), ("Fire", 80))
        self.assertIs(type(editor.doc.items[0]["pixels"]), int)
        editor.add("Cube")
        self.assertTrue(editor.spins["pixels"].isHidden())
        editor.saved = editor.doc.data
        editor.close()

    def test_models_with_a_shader_follow_a_reading(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("Campfire", "Aurora", "Hyperspace"):
                scene = templates.build(name, store.Assets(folder))
                shaders = {obj["id"] for obj in scene["objects"] if obj["kind"] == "Shader"}
                self.assertTrue(shaders & {link["target"] for link in scene["bindings"]}, name)


if __name__ == "__main__":
    unittest.main()
