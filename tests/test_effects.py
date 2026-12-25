import re
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "atelier"))

import language
import scene_store as store
from PyQt6.QtCore import QObject, qInstallMessageHandler
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from scene_actions import Document
from scene_canvas import Canvas
from visual_editor import Studio


def solid(kind, finish, **values):
    obj = store.item(kind)
    store.finish(obj, finish)
    obj.update(values)
    return obj


def difference(first, second):
    """Mean difference of two pictures, from 0 to 255."""
    total = count = 0
    for x in range(0, first.width(), 6):
        for y in range(0, first.height(), 6):
            a, b = first.pixelColor(x, y), second.pixelColor(x, y)
            total += abs(a.red() - b.red()) + abs(a.green() - b.green()) + abs(a.blue() - b.blue())
            count += 3
    return total / count


class EffectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.assets = store.Assets(folder.name)
        self.messages = []
        previous = qInstallMessageHandler(lambda _, __, text: self.messages.append(text))
        self.addCleanup(qInstallMessageHandler, previous)
        self.canvas = Canvas()
        self.addCleanup(self.close)
        self.canvas.panel.setProperty("clean", True)
        self.canvas.resize(240, 240)
        self.canvas.show()
        self.scene = store.empty()

    def close(self):
        self.canvas.shutdown()
        self.canvas.close()
        self.assertFalse([text for text in self.messages if "shader" in text.lower() or "Error" in text])

    def draw(self, *objects, elapsed=0.0, fade=None):
        self.scene["objects"] = list(objects)
        store.validate(self.scene)
        self.canvas.render_scene(Document(self.scene, self.assets))
        self.canvas.panel.setProperty("elapsed", elapsed)
        QTest.qWait(40)
        if fade is not None:
            self.canvas.panel.movable(0).setProperty("fade", fade)
        self.canvas.grabFramebuffer()
        return self.canvas.grabFramebuffer().copy()

    def special(self):
        """Number of shader materials alive."""
        QTest.qWait(20)
        return sum("CustomMaterial" in child.metaObject().className() for child in self.canvas.panel.findChildren(QObject))

    def test_every_effect_has_its_own_look_on_dark_and_light_backgrounds(self):
        for background in ("#0f1b24", "#e8edf0"):
            self.scene["background"] = background
            pictures = {name: self.draw(solid("Sphere", name)) for name in ("Plastic", *store.EFFECTS)}
            empty = self.draw()
            for name, picture in pictures.items():
                with self.subTest(name=name, background=background):
                    self.assertGreater(difference(picture, empty), 1)
                    for other in pictures.keys() - {name}:
                        self.assertGreater(difference(picture, pictures[other]), 1)

    def test_only_the_flowing_effects_move_on_their_own(self):
        for name in store.EFFECTS:
            with self.subTest(name=name):
                obj = solid("Cube", name, rx=20, ry=30)
                change = difference(self.draw(obj), self.draw(obj, elapsed=2.3))
                if name in store.FLOWING:
                    self.assertGreater(change, 0.3)
                else:
                    self.assertLess(change, 0.01)
                self.assertEqual(self.canvas.animated(), name in store.FLOWING)

    def test_glass_shows_what_stands_behind_it(self):
        glass = solid("Sphere", "Glass")
        behind = solid("Plane", "Plastic", z=-90, sx=3, sy=3, color="#ff2020")
        for name in ("Glass", "Crystal"):
            glass["finish"] = name
            clear = self.draw(glass).pixelColor(120, 120)
            red = self.draw(glass, behind).pixelColor(120, 120)
            self.assertGreater(red.red() - red.blue(), clear.red() - clear.blue() + 40)

    def test_opacity_and_fade_agree(self):
        for name in store.EFFECTS:
            with self.subTest(name=name):
                half = self.draw(solid("Cube", name, opacity=50), fade=1.0)
                faded = self.draw(solid("Cube", name), fade=0.5)
                self.assertLess(difference(half, faded), 0.5)
                self.assertLess(difference(self.draw(solid("Cube", name), fade=0.0), self.draw()), 0.1)

    def test_rings_and_models_wear_them_too(self):
        model = self.assets.import_model(store.EXAMPLES / "Ventilateur.glb", standalone=True)
        for kind, values in (("Ring", {}), ("Model", {"model": model})):
            obj = solid(kind, "Plastic", **values)
            self.draw(obj)
            QTest.qWait(300)
            plain = self.draw(obj)
            obj["finish"] = "Lava"
            hot = self.draw(obj)
            self.assertGreater(difference(plain, hot), 1)
            obj["finish"] = "Plastic"
            self.assertLess(difference(plain, self.draw(obj)), 0.5)
        obj.update(finish="Lava", original=True)
        self.draw(obj)
        self.assertEqual(self.special(), 0)
        self.assertFalse(self.canvas.animated())

    def test_materials_exist_only_for_the_objects_that_use_them(self):
        self.draw(solid("Cube", "Plastic"), solid("Cube", "Neon"))
        self.assertEqual(self.special(), 0)
        cube = solid("Cube", "Plastic")
        for name in ("Glass", "Lava", "Energy", "Crystal"):
            self.draw(cube, solid("Cube", name))
            self.assertEqual(self.special(), 1)
        self.draw(cube)
        self.assertEqual(self.special(), 0)


class FormatTests(unittest.TestCase):
    def test_effects_need_this_version_and_a_solid_object(self):
        scene = store.empty()
        scene["objects"] = [solid("Cube", "Neon")]
        self.assertEqual(store.minimum(scene), "1.2.8")
        for name in store.EFFECTS:
            scene["objects"] = [solid("Cube", name)]
            store.validate(scene)
            self.assertEqual(store.minimum(scene), "1.7.0")
        for kind in ("Text", "Light", "Particles"):
            scene["objects"] = [solid(kind, "Lava")]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                store.validate(scene)

    def test_the_package_ships_every_shader(self):
        root = Path(store.__file__).parent
        used = set(re.findall(r'"(\w+\.(?:vert|frag))"', (root / "Studio.qml").read_text()))
        self.assertEqual(len(used), 5)
        for name in used:
            self.assertTrue((root / name).is_file(), name)


class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        with patch.object(language, "current", "en"):
            self.studio = Studio()
        self.addCleanup(self.close)
        self.studio.new()

    def close(self):
        self.studio.saved = deepcopy(self.studio.doc.data)
        with patch.object(Studio, "confirm", return_value=True):
            self.studio.close()

    def choose(self, name):
        self.studio.finish.setCurrentIndex(self.studio.finish.findText(name))
        self.studio.finish.activated.emit(self.studio.finish.currentIndex())

    def rows(self):
        return {key for key in ("metal", "rough", "reflection", "emission")
                if self.studio.settings.isRowVisible(self.studio.spins[key])}

    def test_the_panel_shows_the_settings_that_act(self):
        self.studio.add("Sphere")
        for name, used in store.EFFECTS.items():
            self.choose(name)
            self.assertEqual(self.studio.doc.items[0]["finish"], name)
            self.assertEqual(self.rows(), set(used))
            self.assertTrue(self.studio.texture.isHidden())
        self.choose("Chrome")
        self.assertEqual(len(self.rows()), 4)
        self.assertFalse(self.studio.texture.isHidden())

    def test_a_moving_effect_starts_the_playback_and_undo_removes_it(self):
        self.studio.add("Cube")
        self.choose("Glass")
        self.assertEqual(self.studio.canvas.mode, "stopped")
        self.choose("Energy")
        self.assertEqual(self.studio.canvas.mode, "playing")
        self.studio.undo.click()
        self.assertEqual(self.studio.doc.items[0]["finish"], "Glass")


if __name__ == "__main__":
    unittest.main()
