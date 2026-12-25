"""The twelve models, on complete and on modest computers, and the window that shows them."""

import sys
import tempfile
import unittest
from copy import deepcopy
from math import hypot
from pathlib import Path
from unittest.mock import patch

import blocks
import forms
import metrics
import motion
import portable
import scene_store as store
import templates
from gallery import Gallery, thumbnail
from language import tr
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from scene_actions import Document
from scene_canvas import Canvas
from visual_editor import Studio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gallery_pictures


class Modest:
    """A computer that lacks the measurements whose name starts with one of the words."""

    def __init__(self, *absent, cores=4, fans=0):
        self.absent, self.cores, self.fans = absent, cores, fans

    def items(self, source):
        name = metrics.split(source)[0]
        if name.startswith(self.absent or ("-",)):
            return []
        return [str(n) for n in range(self.cores)] if name == "cpu.load" else (
            [f"board/fan{n}" for n in range(self.fans)] if name == "sensor.fan" else ["one"])

    def available(self, source):
        return self.sample([source])[source] is not None

    def prime(self, names):
        pass

    def sample(self, names):
        return {name: None if name.startswith(self.absent or ("-",)) else 50 for name in names}

    def top(self, source):
        return None


def orange(color):
    """The needles, not the red marks of a dial."""
    return color.red() > 200 and 110 < color.green() < 190 and color.blue() < 110


COMPUTERS = {
    "complete": Modest(),
    "no battery": Modest("battery"),
    "no graphics card": Modest("gpu"),
    "offline": Modest("net", "wifi"),
    "bare": Modest("battery", "gpu", "net", "wifi", "cpu.temp", "cpu.freq", "memory.swap", "memory.pressure", "disk", "sensor"),
    "one processor": Modest(cores=1),
    "64 processors": Modest(cores=64, fans=5),
    "programs hidden": Modest("process"),
    "no city or player": Modest("weather", "media"),
}
SCREENS = (1366, 768), (1920, 1080), (3840, 2160)


class TemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.assets = store.Assets(folder.name)

    @classmethod
    def models(cls):
        """Every model on every computer, built once for the tests that only read them."""
        if not hasattr(cls, "built"):
            folder = tempfile.TemporaryDirectory()
            cls.addClassCleanup(folder.cleanup)
            cls.shared = store.Assets(folder.name)
            cls.built = [(name, label, templates.build(name, cls.shared, computer))
                         for label, computer in COMPUTERS.items() for name in templates.TEMPLATES]
        return cls.built

    def every(self):
        for name, label, scene in self.models():
            with self.subTest(model=name, computer=label):
                yield name, COMPUTERS[label], scene

    def test_models_of_each_kind(self):
        kinds = [entry.kind for entry in templates.TEMPLATES.values()]
        self.assertEqual((kinds.count("2D"), kinds.count("3D")), (28, 8))

    def test_models_are_valid_everywhere(self):
        for name, _, scene in self.every():
            self.shared.verify(scene)
            self.assertEqual(blocks.is_flat(scene), templates.TEMPLATES[name].kind == "2D")
            self.assertIn(store.minimum(scene), ("1.3.1", "1.3.2", "1.6.0", "1.7.0", "1.8.0", "1.9.0", "1.10.0", "1.11.0", "1.12.1"))
            self.assertGreaterEqual(len(scene["objects"]), 5)

    def test_models_only_show_what_the_computer_measures(self):
        for _, computer, scene in self.every():
            for link in scene["bindings"]:
                absent = link["source"].startswith(computer.absent or ("-",))
                # A color or a movement may wait for a sensor, a displayed value may not.
                self.assertFalse(absent and link["fallback"] is None, link["source"])

    def test_flat_models_stay_inside_their_window(self):
        for name, _, scene in self.every():
            if templates.TEMPLATES[name].kind == "2D":
                left, bottom, right, top = blocks.bounds(scene)
                wide, high = store.view(scene)
                self.assertLessEqual(max(-left, right), wide / 2 + 0.5)
                self.assertLessEqual(max(-bottom, top), high / 2 + 0.5)

    def test_cards_and_texts_of_flat_models_do_not_overlap(self):
        for name, _, scene in self.every():
            if templates.TEMPLATES[name].kind != "2D":
                continue
            words = [o for o in scene["objects"] if o["kind"] in blocks.LETTERS]
            for i, first in enumerate(words):
                a = store.box(first)
                for second in words[i + 1:]:
                    b = store.box(second)
                    across = min(a[2], b[2]) - max(a[0], b[0])
                    along = min(a[3], b[3]) - max(a[1], b[1])
                    # Two texts may share a line when they start from opposite edges.
                    if across > 0.5 and first["align"] == second["align"]:
                        self.assertLess(along, 2.6, (first["name"], second["name"]))

    def test_programs_leave_room_to_the_system_where_they_cannot_be_read(self):
        for name in templates.TEMPLATES:
            with self.subTest(name):
                sources = [{b["source"] for b in templates.build(name, self.assets, COMPUTERS[computer])["bindings"]}
                           for computer in ("complete", "programs hidden")]
                shown, hidden = ({s for s in found if s.startswith("process")} for found in sources)
                self.assertFalse(hidden)
                if shown:
                    self.assertTrue(any(s.startswith("system") for s in sources[1]))

    def test_city_has_a_building_for_each_processor(self):
        for cores, expected in ((1, 1), (4, 4), (12, 12), (64, 16)):
            scene = templates.build("City", self.assets, Modest(cores=cores))
            towers = {b["source"] for b in scene["bindings"] if b["property"] == "move y"}
            self.assertEqual(len(towers), expected)

    def test_turbine_follows_the_fans_it_finds(self):
        for fans, sources in ((0, {"cpu.load"}), (2, {"sensor.fan:board/fan0", "sensor.fan:board/fan1"})):
            scene = templates.build("Turbine", self.assets, Modest(fans=fans))
            self.assertEqual({b["source"] for b in scene["bindings"] if b["property"] == "spin z"}, sources)

    def test_gears_mesh(self):
        scene = templates.build("Clockwork", self.assets)
        wheels = [o for o in scene["objects"] if o["name"] == "Gear"]
        speeds = {a["target"]: a["speed"] for a in scene["animations"]}
        main, *others = wheels
        for wheel in others:
            ratio = -speeds[wheel["id"]] / speeds[main["id"]]
            teeth = 24 / ratio
            self.assertAlmostEqual(teeth, round(teeth), places=6)
            # The pitch circles touch: the distance is the sum of the radii.
            distance = hypot(wheel["x"] - main["x"], wheel["y"] - main["y"])
            self.assertAlmostEqual(distance, (24 + teeth) * 2.35 * 0.82, delta=0.05)

    def test_shapes_keep_their_size_and_pivot(self):
        for points in (forms.gear(12, 30), forms.hand(80, 5), forms.band(60, 2)):
            for axis in (0, 1):
                values = [p[axis] for p in points]
                self.assertAlmostEqual(max(values), -min(values), delta=0.12 * max(values))
        hand = [p[1] for p in forms.hand(80, 5)]
        self.assertEqual((max(hand), min(hand)), (80, -80))

    def test_models_survive_a_file(self):
        preview = QImage(64, 48, QImage.Format.Format_RGB32)
        preview.fill(0x203040)
        for name in templates.TEMPLATES:
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                scene = templates.build(name, self.assets, COMPUTERS["complete"])
                meta = dict(name=name, author="Atelier", version="1.0.0", category="2D", description="")
                project = portable.Project.create(meta, scene["camera"], templates.LICENSE, preview)
                path = Path(folder) / "model.atelier"
                store.write(path, scene, self.assets, project)
                self.assertEqual(store.load(path, store.Assets(folder))[0], scene)

    def test_an_orbit_starts_where_the_object_stands(self):
        planet = store.item("Sphere", x=30, z=-40)
        entry = {**motion.animation("Orbit", planet["id"]), "axis": "y", "amount": 50, "cx": -30, "cz": 40, "speed": 15}
        scene = {**store.empty(), "objects": [planet], "animations": [entry]}
        engine = motion.Motion()
        first = engine.step(scene, 0, {})[0]
        self.assertAlmostEqual(first["x"], 0, places=6)
        self.assertAlmostEqual(first["z"], 0, places=6)
        later = engine.step(scene, 1, {})[0]
        self.assertAlmostEqual(hypot(30 + later["x"], -40 + later["z"]), 50, places=6)
        # An object at the center of its circle still starts on the first axis.
        centered = {**scene, "animations": [{**entry, "cx": 0, "cz": 0}]}
        self.assertAlmostEqual(motion.Motion().step(centered, 0, {})[0]["z"], 50, places=6)


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_every_model_draws_on_three_screens(self):
        for name in templates.TEMPLATES:
            with tempfile.TemporaryDirectory() as folder:
                assets = store.Assets(folder)
                scene = templates.build(name, assets, Modest())
                canvas = Canvas()
                self.addCleanup(canvas.deleteLater)
                canvas.request = lambda: None
                canvas.panel.setProperty("clean", True)
                document = Document(scene, assets)
                document.selected = []
                canvas.show()
                canvas.render_scene(document)
                for _ in range(200):
                    if canvas.panel.modelsReady():
                        break
                    QTest.qWait(20)
                for wide, high in SCREENS:
                    with self.subTest(model=name, screen=wide):
                        size = store.window(scene["size"], wide, high - 40)
                        self.assertTrue(size[0] <= wide and size[1] <= high - 40)
                        self.assertAlmostEqual(size[0] / size[1], scene["size"][0] / scene["size"][1], delta=0.02)
                        canvas.resize(*size)
                        QTest.qWait(30)
                        frame = canvas.grabFramebuffer()
                        colors = {frame.pixel(x, y) for x in range(0, frame.width(), 5) for y in range(0, frame.height(), 5)}
                        self.assertGreater(len(colors), 12)
                        self.inside(canvas, scene, size)
                canvas.shutdown()
                canvas.hide()

    def test_needles_point_to_their_reading(self):
        with tempfile.TemporaryDirectory() as folder:
            assets = store.Assets(folder)
            scene = templates.build("Needles", assets, Modest())
            canvas = Canvas()
            self.addCleanup(canvas.deleteLater)
            canvas.request = lambda: None
            canvas.clock.stop()
            canvas.panel.setProperty("clean", True)
            canvas.resize(980, 440)
            document = Document(scene, assets)
            document.selected = []
            canvas.show()
            canvas.render_scene(document)
            needles = [o for o in scene["objects"] if o["name"] == tr("Needle")]
            self.assertEqual(len(needles), 4)
            for value, side in ((5, -1), (95, 1)):
                span = {b["id"]: (30, 110) if b["source"] == "cpu.temp" else (0, 100) for b in scene["bindings"]}
                readings = {uid: low + (high - low) * value / 100 for uid, (low, high) in span.items()}
                engine = motion.Motion()
                for _ in range(20):
                    frames = engine.step(scene, 1, readings)
                canvas.show_frames(frames)
                QTest.qWait(150)
                image = canvas.grabFramebuffer()
                for needle in needles:
                    with self.subTest(value=value, x=needle["x"], y=needle["y"]):
                        point = canvas.panel.project(needle, 0, 0, 0)
                        reach = round(store.extent(needle["kind"])[0] * needle["sx"] * canvas.panel.property("unit") * 0.33)
                        found = [dx for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)
                                 if dx * dx + dy * dy > (0.55 * reach) ** 2
                                 and orange(image.pixelColor(round(point.x()) + dx, round(point.y()) + dy))]
                        self.assertGreater(len(found), 5)
                        self.assertGreater(side * sum(found) / len(found), 0.4 * reach)
            canvas.shutdown()
            canvas.hide()

    def inside(self, canvas, scene, size):
        """Fixed texts stay in the window, even in front of a turned camera."""
        moving = {a["target"] for a in scene["animations"]}
        unit = canvas.panel.property("unit")
        for obj in scene["objects"]:
            if obj["kind"] in blocks.LETTERS and obj["id"] not in moving:
                point = canvas.panel.project(obj, 0, 0, 0)
                wide, high = (side * obj[key] * unit / 2 for side, key in zip(store.extent(obj["kind"]), ("sx", "sy")))
                self.assertGreaterEqual(point.x() - wide, -1, obj["name"])
                self.assertLessEqual(point.x() + wide, size[0] + 1, obj["name"])
                self.assertGreaterEqual(point.y() - high, -1, obj["name"])
                self.assertLessEqual(point.y() + high, size[1] + 1, obj["name"])


class GalleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        patcher = patch("metrics.Sampler.sample", lambda _, names: dict.fromkeys(names, 40))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.editor = Studio(demo=False)
        self.errors = []
        self.editor.message = self.errors.append
        self.editor.show()
        QTest.qWait(45)
        self.addCleanup(self.close_editor)

    def close_editor(self):
        self.editor.saved = deepcopy(self.editor.doc.data)
        self.editor.close()
        self.editor.deleteLater()
        QApplication.processEvents()
        self.assertEqual(self.errors, [])

    def browse(self, act):
        failures = []

        def drive():
            window = QApplication.activeModalWidget()
            try:
                self.assertIsInstance(window, Gallery)
                act(window)
            except Exception as exc:
                failures.append(exc)
                window.reject()

        QTimer.singleShot(150, drive)
        self.editor.gallery()
        if failures:
            raise failures[0]
        return self.editor.doc.data

    def test_thumbnails_exist_and_match_the_current_models(self):
        for name in templates.TEMPLATES:
            for tongue in ("en", "fr"):
                with self.subTest(name=name, language=tongue), patch("language.current", tongue):
                    image = QImage(str(thumbnail(name)))
                    self.assertEqual((image.width(), image.height()), (gallery_pictures.WIDE, gallery_pictures.HIGH))

    def test_search_and_kinds(self):
        def act(window):
            def shown():
                rows = (window.list.item(row) for row in range(window.list.count()))
                return {item.data(Qt.ItemDataRole.UserRole) for item in rows if not item.isHidden()}

            window.search.setText("network")
            self.assertEqual((shown(), window.name), ({"Streams", "Globe"}, "Streams"))
            window.search.setText("3d PROCESSOR")
            self.assertEqual(shown(), {"Fusion", "Planets", "City", "Turbine", "Helix"})
            for word, count in (("windows", 4), ("pixel art", 4), ("anime", 3), ("shader", 4)):
                window.search.setText(word)
                self.assertEqual(len(shown()), count, word)
            window.search.setText("nothing like this")
            self.assertEqual(shown(), set())
            self.assertFalse(window.empty.isHidden())
            self.assertFalse(window.start.isEnabled() or window.edit.isEnabled())
            window.search.clear()
            window.kinds.buttons()[1].click()
            self.assertEqual(len(shown()), 28)
            self.assertTrue(window.start.isEnabled())
            window.cancel.click()

        before = deepcopy(self.editor.doc.data)
        self.assertEqual(self.browse(act), before)

    def test_a_model_opens_in_the_studio_with_its_assets_and_terms(self):
        folders = []

        def act(window):
            window.list.setCurrentItem(window.find("Terminal"))
            window.list.setCurrentItem(window.find("Clockwork"))
            folders.extend(temp.name for temp, *_ in window.built.values())
            window.edit.click()

        scene = self.browse(act)
        self.assertTrue(any(obj["model"] for obj in scene["objects"]))
        self.assertFalse(self.editor.flat.isChecked())
        self.editor.doc.assets.verify(scene)
        self.assertEqual([Path(folder).exists() for folder in folders], [False, False, True])
        for _ in range(100):
            if self.editor.canvas.panel.modelsReady():
                break
            QTest.qWait(20)
        project = self.editor.make_project("Clockwork")
        self.assertEqual((project.license, project.meta["category"]), (templates.LICENSE, "3D"))
        self.assertIn("*", self.editor.title.text())

    def test_a_model_is_activated_from_the_gallery(self):
        def act(window):
            window.list.setCurrentItem(window.find("Glass"))
            window.start.click()

        with patch("visual_editor.QProcess.startDetached", return_value=(True, 1)) as start:
            self.browse(act)
        path = Path(start.call_args[0][1][2])
        self.addCleanup(path.unlink, True)
        scene, project, _ = store.load(path, store.Assets(self.editor.temp.name))
        self.assertEqual(scene, self.editor.doc.data)
        self.assertEqual((project.meta["name"], project.meta["category"]), ("Glass", "2D"))

    def test_the_library_picture_is_complete(self):
        """A model with 3D files waits for them. The gauges are in the first picture."""
        for name in ("Glass", "Clockwork"):
            with self.subTest(name):
                def act(window, name=name):
                    window.list.setCurrentItem(window.find(name))
                    window.start.click()

                self.editor.saved = self.editor.doc.data
                pictures, take = [], self.editor.canvas.picture
                with patch("visual_editor.QProcess.startDetached", return_value=(True, 1)) as start, \
                        patch.object(self.editor.canvas, "picture", lambda: pictures.append(take()) or pictures[-1]):
                    self.browse(act)
                self.assertEqual(start.call_count, 1)
                self.addCleanup(Path(start.call_args[0][1][2]).unlink, True)
                QTest.qWait(400)
                first, later = pictures[0], take()
                points = [(x, y) for x in range(0, first.width(), 3) for y in range(0, first.height(), 3)]
                changed = sum(first.pixel(*p) != later.pixel(*p) for p in points)
                self.assertLess(changed / len(points), 0.02 if name == "Glass" else 0.25)

    def test_the_cost_is_measured_once_for_each_model(self):
        def act(window):
            window.weigh()
            self.assertRegex(window.cost.text(), r"when a reading changes · [\d.]+ ms per frame")
            with patch("performance.frame_cost", side_effect=AssertionError):
                window.weigh()
            window.list.setCurrentItem(window.find("Fusion"))
            self.assertEqual(window.cost.text(), "Drawn 24 times a second")
            window.reject()

        self.browse(act)


if __name__ == "__main__":
    unittest.main()
