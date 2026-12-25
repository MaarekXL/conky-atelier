"""Drawing styles of the bars, gauges, charts and dials."""

import tempfile
import unittest
from pathlib import Path

import blocks
import portable
import scene_store as store
from PyQt6.QtCore import qInstallMessageHandler
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from scene_actions import Document
from scene_canvas import Canvas
from visual_editor import Studio

SERIES = "20,35,30,42,60,55,70,64,80,92"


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
        self.addCleanup(self.canvas.deleteLater)
        self.addCleanup(self.canvas.shutdown)
        self.canvas.panel.setProperty("clean", True)
        self.canvas.resize(420, 420)
        self.canvas.show()

    def draw(self, kind, amount, stamp="10:09"):
        """One picture for each style of a kind."""
        styles = store.STYLES[kind]
        scene = store.empty()
        scene["size"] = [520, 520]
        wide, high = {"Bar": (56, 12), "Chart": (56, 40)}.get(kind, (56, 56))
        base = store.extent(kind)
        text = SERIES if amount > 50 else "5,9,3"
        for i, style in enumerate(styles):
            scene["objects"].append(store.item(
                kind, x=(i % 4 - 1.5) * 64, y=(1.5 - i // 4) * 64, z=0, sx=wide / base[0], sy=high / base[1], style=style,
                value=amount, number=False, color="#58e3cf", text=text if kind == "Chart" else ""))
        store.validate(scene)
        document = Document(scene, store.Assets("."))
        document.selected = []
        self.canvas.panel.setProperty("stamp", stamp)
        self.canvas.render_scene(document)
        QTest.qWait(60)
        self.canvas.grabFramebuffer()
        QTest.qWait(60)
        picture = self.canvas.grabFramebuffer().convertToFormat(portable.QImage.Format.Format_RGB32)
        cell = picture.width() * 0.94 * store.PIXELS * 64 / 520
        found = []
        for i in range(len(styles)):
            x = picture.width() / 2 + (i % 4 - 2) * cell
            y = picture.height() / 2 + (i // 4 - 2) * cell
            part = picture.copy(round(x), round(y), round(cell), round(cell))
            found.append(bytes(part.constBits().asarray(part.sizeInBytes())))
        return found

    def test_every_style_has_its_own_drawing_and_follows_the_reading(self):
        for kind, styles in store.STYLES.items():
            if kind == "Shader" or kind in store.SHEETS:
                continue  # test_shaders.py, test_studio_2d.py
            low = self.draw(kind, 20, "03:20")
            high = self.draw(kind, 80)
            with self.subTest(kind):
                self.assertEqual(len(set(high)), len(styles))
                self.assertFalse([style for style, a, b in zip(styles, low, high) if a == b])
        self.assertEqual([line for line in self.logs if "Widgets.js" in line or "Studio.qml" in line], [])

    def test_empty_and_full_readings_are_drawn(self):
        for kind in ("Bar", "Gauge"):
            empty, full = self.draw(kind, 0), self.draw(kind, 100)
            self.assertFalse(any(a == b for a, b in zip(empty, full)))
        self.assertEqual([line for line in self.logs if "Widgets.js" in line], [])

    def test_a_dial_is_drawn_again_only_when_the_minute_changes(self):
        first, same, later = (self.draw("Dial", 0, stamp) for stamp in ("10:09", "10:09", "10:10"))
        self.assertEqual(first, same)
        self.assertFalse(any(a == b for a, b in zip(first, later)))


class FormatTests(unittest.TestCase):
    def test_styles_ask_for_this_version(self):
        for obj in (store.item("Dial"), store.item("Bar", style="Gel"), store.item("Gauge", number=False)):
            scene = {**store.starter(), "objects": [obj], "animations": [], "bindings": []}
            store.validate(scene)
            self.assertEqual(store.minimum(scene), "1.6.0")
            self.assertEqual(store.unpack(store.pack(scene))["objects"], [obj])
        self.assertFalse(any({"style", "number"} & obj.keys() for obj in store.pack(store.starter())["objects"]))

    def test_unknown_styles_are_refused(self):
        for values in (dict(kind="Bar", style="Pie"), dict(kind="Cube", style="Flat"), dict(kind="Gauge", style=None),
                       dict(kind="Gauge", number=1)):
            scene = {**store.empty(), "objects": [store.item(**values)]}
            with self.subTest(values), self.assertRaises((ValueError, TypeError)):
                store.validate(scene)

    def test_a_turned_bar_takes_the_place_it_shows(self):
        left, bottom, right, top = store.box(store.item("Bar", rz=90))
        self.assertAlmostEqual(right - left, 6)
        self.assertAlmostEqual(top - bottom, 86)

    def test_a_dashboard_uses_one_style(self):
        for layout, kind in blocks.MAIN.items():
            scene = blocks.dashboard(layout, "Night", "Sans", ["Processor", "Memory"], looks={kind: "Segments"})
            store.validate(scene)
            self.assertEqual({obj["style"] for obj in scene["objects"] if obj["kind"] == kind}, {"Segments"})


class ChoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_a_style_is_chosen_in_one_undoable_step(self):
        editor = Studio(demo=False)
        editor.message = self.fail
        editor.show()
        self.addCleanup(editor.deleteLater)
        editor.add("Gauge")
        self.assertEqual(editor.look.count(), len(store.STYLES["Gauge"]))
        row = editor.look.findData("Liquid")
        editor.look.setCurrentIndex(row)
        editor.look.activated.emit(row)
        editor.number.click()
        self.assertEqual((editor.doc.items[0]["style"], editor.doc.items[0]["number"]), ("Liquid", False))
        editor.undo.click()
        editor.undo.click()
        self.assertEqual((editor.doc.items[0]["style"], editor.doc.items[0]["number"]), ("", True))
        editor.add("Cube")
        self.assertTrue(editor.look.isHidden() and editor.number.isHidden())
        editor.saved = editor.doc.data
        editor.close()

    def test_the_picture_of_a_project_shows_its_style(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "style.atelier"
            editor = Studio(demo=False)
            editor.message = self.fail
            editor.show()
            self.addCleanup(editor.deleteLater)
            editor.add("Dial")
            editor.save_to(path)
            scene, _, _ = store.load(path, store.Assets(folder))
            self.assertEqual(scene, editor.doc.data)
            editor.close()


if __name__ == "__main__":
    unittest.main()
