"""Blocks, palettes, front view and the window that builds a dashboard."""

import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import blocks
import metrics
import motion
import portable
import scene_store as store
import weather
from assistant import Assistant
from metric_picker import MIME
from PyQt6.QtCore import QMimeData, QPoint, QPointF, Qt, QTimer
from PyQt6.QtGui import QDropEvent, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from scene_actions import Document
from visual_editor import Studio

EVERY = list(blocks.BLOCKS)


def light(color):
    parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(a, b):
    low, high = sorted((light(a), light(b)))
    return (high + 0.05) / (low + 0.05)


class SceneTests(unittest.TestCase):
    def test_palettes_are_readable_and_use_distinct_colors(self):
        backgrounds = {p.background for p in blocks.PALETTES.values()}
        self.assertEqual(len(backgrounds), len(blocks.PALETTES))
        for name, palette in blocks.PALETTES.items():
            with self.subTest(name):
                self.assertEqual(len(set(blocks.roles(palette))), 8)
                for color in (palette.ink, palette.muted, *palette.accents):
                    for behind in (palette.background, palette.surface):
                        self.assertGreaterEqual(contrast(color, behind), 4.5, color)

    def test_a_palette_can_be_changed_and_restored(self):
        scene = blocks.dashboard("Tiles", "Night", "Sans", EVERY)
        before = deepcopy(scene)
        blocks.paint(scene, "Paper")
        self.assertEqual(blocks.current(scene), "Paper")
        self.assertLessEqual({o["color"] for o in scene["objects"]}, set(blocks.roles(blocks.PALETTES["Paper"])))
        blocks.paint(scene, "Night")
        self.assertEqual(scene, before)

    def test_a_palette_suits_any_scene_and_keeps_pictures(self):
        scene = store.starter()
        scene["background"] = "#123456"
        picture = store.item("Plane", color="#ffffff", texture="assets/x.png")
        model = store.item("Model", color="#010203")
        scene["objects"] += [picture, model]
        blocks.paint(scene, "Ocean")
        palette = blocks.PALETTES["Ocean"]
        self.assertEqual((picture["color"], model["color"]), ("#ffffff", "#010203"))
        core, ring, halo = (o["color"] for o in scene["objects"][:3])
        self.assertEqual(len({core, ring, halo}), 3)  # different colors stay different
        # The main letters stay ahead of the others.
        self.assertEqual({o["kind"]: o["color"] for o in scene["objects"] if o["kind"] in ("Clock", "Text")},
                         {"Clock": palette.ink, "Text": palette.muted})

    def test_blocks_stay_in_their_card(self):
        for style in blocks.STYLES:
            for name in blocks.BLOCKS:
                with self.subTest(style=style, name=name):
                    objects, bindings, (wide, high) = blocks.block(name, style)
                    self.assertEqual(len({o["group"] for o in objects}), 1)
                    self.assertEqual({b["source"] for b in bindings} - set(blocks.BLOCKS[name]), set())
                    for obj in objects:
                        left, bottom, right, top = store.box(obj)
                        self.assertGreaterEqual(min(left, bottom + (wide - high) / 2), -wide / 2 - 0.1, obj["name"])
                        self.assertLessEqual(right, wide / 2 + 0.1, obj["name"])
                        self.assertLessEqual(top, high / 2 + 0.1, obj["name"])

    def test_layouts_fit_their_window_without_overlap(self):
        for layout in blocks.LAYOUTS:
            for names in (EVERY, EVERY[1:], ["Clock"], ["Memory", "Battery", "Disk"]):
                with self.subTest(layout=layout, names=names):
                    scene = blocks.dashboard(layout, "Forest", "Serif", names)
                    store.validate(scene)
                    self.assertTrue(blocks.is_flat(scene))
                    wide, high = store.view(scene)
                    boxes = store.boxes(scene["objects"])
                    for i, (a, b, c, d) in enumerate(boxes):
                        self.assertTrue(-wide / 2 < a < c < wide / 2 and -high / 2 < b < d < high / 2)
                        for e, f, g, h in boxes[:i]:
                            self.assertTrue(c <= e or g <= a or d <= f or h <= b)

    def test_every_measurement_has_a_widget(self):
        for source in (*metrics.METRICS, *metrics.TEXTS, "disk.used:/home", "cpu.load:3"):
            objects, bindings, _ = blocks.widget(source)
            scene = store.empty()
            scene.update(objects=objects, bindings=bindings)
            store.validate(scene)
            self.assertEqual({b["source"] for b in bindings}, {source})

    def test_window_follows_the_screen(self):
        self.assertEqual(store.window(store.SIZE, 3840, 2100), store.SIZE)
        self.assertEqual(store.window((400, 800), 1920, 1040), (400, 800))
        self.assertEqual(store.window((400, 800), 3840, 2080), (800, 1600))
        for screen in ((1366, 728), (1024, 600), (800, 560), (2560, 1400)):
            for size in store.SIZES.values():
                wide, high = store.window(size, *screen)
                self.assertTrue(0 < wide <= screen[0] and 0 < high <= screen[1])
                if tuple(size) != store.SIZE:
                    self.assertAlmostEqual(wide / high, size[0] / size[1], delta=0.06 * size[0] / size[1])

    def test_free_spot_avoids_the_other_blocks(self):
        scene = store.empty()
        for name in ("Processor", "Memory", "Disk", "Battery"):
            objects, _, size = blocks.block(name)
            place = blocks.free_spot(scene, size)
            self.assertIsNotNone(place)
            blocks.shift(objects, *place)
            scene["objects"] += objects
        self.assertIsNone(blocks.free_spot(scene, size))
        boxes = store.boxes(scene["objects"])
        self.assertTrue(all(c <= e or g <= a or d <= f or h <= b
                            for i, (a, b, c, d) in enumerate(boxes) for e, f, g, h in boxes[:i]))


    def test_figures_are_drawn_once_for_each_reading(self):
        scene = blocks.dashboard("Tiles", "Night", "Sans", EVERY)
        self.assertFalse(any(b["smooth"] for b in scene["bindings"]))


class FormatTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def travel(self, scene):
        image = QImage(64, 64, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = {"name": "A", "author": "B", "version": "1.0.0", "category": "2D", "description": ""}
        path = self.work / "a.atelier"
        project = portable.Project.create(meta, scene["camera"], "CC0", image)
        store.write(path, scene, store.Assets(self.work), project, overwrite=True)
        with portable.open_archive(path, max_entries=40) as z:
            written, info = portable.decode(z.read("scene.json")), portable.decode(z.read("theme.json"))
        self.assertEqual(store.load(path, store.Assets(self.work))[0], scene)
        return written, info["minAtelier"]

    def test_usual_scenes_are_written_as_before(self):
        written, version = self.travel(store.starter())
        self.assertEqual(version, "1.2.9")
        self.assertFalse(written.keys() & store.EXTRAS.keys())
        self.assertFalse(any("align" in obj for obj in written["objects"]))

    def test_new_settings_ask_for_this_version(self):
        for change in (lambda s: s.update(font="Serif"), lambda s: s.update(size=[320, 900]),
                       lambda s: s["objects"][4].update(align="left"),
                       lambda s: s["objects"].append(store.item("Card"))):
            scene = store.starter()
            change(scene)
            self.assertEqual(self.travel(scene)[1], "1.3.2")

    def test_invalid_settings_are_refused(self):
        for key, value in (("font", "Comic"), ("font", None), ("size", [460]), ("size", [460, 524.0]),
                           ("size", [10, 500]), ("size", [460, True]), ("size", "460")):
            scene = {**store.starter(), key: value}
            with self.subTest(key=key, value=value), self.assertRaises((ValueError, TypeError)):
                store.validate(scene)
        scene = store.starter()
        scene["objects"][0]["align"] = "top"
        with self.assertRaises(ValueError):
            store.validate(scene)

    def test_defaults_are_never_shared_between_scenes(self):
        store.empty()["size"][0] = 1
        self.assertEqual(store.empty()["size"], list(store.SIZE))


class FlatTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        scene = store.empty()
        scene["objects"] = [store.item("Card", x=-50, y=20, z=0), store.item("Card", x=60, y=-33, z=0)]
        self.doc = Document(scene, store.Assets(folder.name))
        self.doc.flat = True

    def drag(self, dx, dy, mode="move", axis=""):
        """One pixel is one scene unit."""
        self.doc.begin(1, mode, axis, False)
        self.doc.motion(dx, dy, 241)
        guides = self.doc.guides
        self.doc.end()
        return guides

    def test_objects_align_with_the_others(self):
        self.assertEqual(self.drag(0, -50), [["y", -4.0]])
        self.assertEqual(self.doc.items[1]["y"], 20)
        self.assertEqual(self.doc.guides, [])
        self.assertEqual(len(self.doc.undo_stack), 1)

    def test_objects_far_from_the_others_move_freely(self):
        self.assertEqual(self.drag(17, 30), [])
        self.assertEqual((self.doc.items[1]["x"], self.doc.items[1]["y"], self.doc.items[1]["z"]), (77, -63, 0))

    def test_snap_uses_the_grid_away_from_the_lines(self):
        self.doc.snapping = True
        self.drag(18, 31)
        self.assertEqual((self.doc.items[1]["x"], self.doc.items[1]["y"]), (80, -65))

    def test_groups_align_as_one_object(self):
        for obj in self.doc.items:
            obj["group"] = "0" * 32
        self.doc.data["objects"].append(store.item("Card", x=200, y=100, z=0))
        self.doc.select([0])
        self.drag(0, -104)
        a, b = (obj["y"] for obj in self.doc.items[:2])
        self.assertAlmostEqual(a - b, 53)  # the group keeps its shape

    def test_a_click_changes_nothing(self):
        before = deepcopy(self.doc.data)
        self.drag(0, 0)
        self.assertEqual((self.doc.data, self.doc.undo_stack), (before, []))


class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.values = {"cpu.load": 40, "memory.used": 50, "disk.used": 60, "net.down": 70000, "net.up": 3,
                       "process.cpu:1": "blender · 40 %", "cpu.temp": 20, "memory.free": 8.5}
        patcher = patch("metrics.Sampler.sample", lambda _, names: {n: self.values.get(n) for n in names})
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

    def guided(self, act):
        """Open the assistant, act on it, and return the scene of the Studio."""
        failures = []

        def drive():
            window = QApplication.activeModalWidget()
            try:
                self.assertIsInstance(window, Assistant)
                act(window)
            except Exception as exc:
                failures.append(exc)
                window.reject()

        QTimer.singleShot(150, drive)
        self.editor.assistant()
        if failures:
            raise failures[0]
        return self.editor.doc.data

    def test_assistant_builds_the_chosen_dashboard(self):
        def act(window):
            self.assertFalse(window.checks["Battery"].isChecked())  # this computer has none
            self.assertTrue(window.checks["Processor"].isChecked())
            window.layouts.buttons()[1].click()
            window.palettes.buttons()[4].click()
            window.font_box.setCurrentIndex(2)
            window.checks["Programs"].click()
            window.edit.click()

        scene = self.guided(act)
        self.assertEqual((blocks.current(scene), scene["font"]), ("Sunset", "Serif"))
        sources = {b["source"] for b in scene["bindings"]}
        self.assertEqual(sources, {"cpu.load", "memory.used", "disk.used", "net.down", "net.up"})
        self.assertTrue(self.editor.flat.isChecked())
        self.assertIn("*", self.editor.title.text())  # closing the Studio offers to save it

    def test_assistant_offers_the_styles_of_each_layout(self):
        def act(window):
            self.assertLessEqual(window.minimumSizeHint().height(), 680)  # fits a screen 768 pixels high
            self.assertEqual(window.look_box.count(), len(store.STYLES["Gauge"]))
            window.look_box.setCurrentIndex(window.look_box.findData("Dots"))
            self.assertEqual({o["style"] for o in window.scene["objects"] if o["kind"] == "Gauge"}, {"Dots"})
            window.layouts.buttons()[1].click()
            self.assertEqual(window.look_box.count(), len(store.STYLES["Bar"]))
            window.look_box.setCurrentIndex(window.look_box.findData("Gel"))
            window.edit.click()

        scene = self.guided(act)
        self.assertEqual({o["style"] for o in scene["objects"] if o["kind"] == "Bar"}, {"Gel"})

    def test_assistant_asks_for_the_city_of_the_weather(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(weather, "PLACE", Path(folder) / "weather.json"), \
                patch.object(weather, "fetch", side_effect=OSError), patch("assistant.CityDialog") as dialog:
            def act(window):
                box = window.checks["Weather"]
                self.assertFalse(box.isChecked())
                box.click()
                self.assertFalse(box.isChecked())  # no city was chosen
                dialog.return_value.exec.side_effect = lambda: weather.choose("Paris", 48.85, 2.35)
                box.click()
                self.assertTrue(box.isChecked())
                window.edit.click()

            sources = {b["source"] for b in self.guided(act)["bindings"]}
            self.assertIn("weather.temp", sources)
            self.assertEqual(dialog.call_count, 2)

    def test_assistant_activates_in_a_few_clicks(self):
        with patch("visual_editor.QProcess.startDetached", return_value=(True, 1)) as start:
            self.guided(lambda window: window.start.click())
        self.addCleanup(Path(start.call_args[0][1][2]).unlink, True)
        scene, project, _ = store.load(Path(start.call_args[0][1][2]), store.Assets(self.editor.temp.name))
        self.assertEqual(scene, self.editor.doc.data)
        wide, high = project.resolution
        self.assertAlmostEqual(wide / high, scene["size"][0] / scene["size"][1], delta=0.02)

    def test_the_studio_appears_only_to_edit(self):
        """From the library, an activation leads back to it, without a question about saving."""
        v = self.editor
        v.hide()
        v.confirm = lambda: v.doc.data == v.saved or self.fail("a question about saving")
        for button, seen in (("edit", True), ("start", False), ("cancel", False)):
            with self.subTest(button):
                v.saved = v.doc.data
                shown = []

                def act(window, button=button, shown=shown):
                    shown.append(v.testAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen))
                    getattr(window, button).click()

                with patch("visual_editor.QProcess.startDetached", return_value=(True, 1)) as start, \
                        patch.object(v, "close", v.hide):
                    v.guide(lambda act=act: self.guided(act))
                self.assertEqual((shown, v.isVisible(), start.call_count), ([True], seen, button == "start"))
                if start.call_count:
                    self.addCleanup(Path(start.call_args[0][1][2]).unlink, True)

    def test_programs_are_not_offered_where_they_cannot_be_read(self):
        def act(window):
            self.assertFalse(window.checks["Programs"].isChecked())
            self.assertIn("not on this computer", window.checks["Programs"].text())
            window.cancel.click()

        with patch("metrics.Sampler.pids", return_value=[]):
            self.guided(act)

    def test_assistant_can_be_left_without_a_change(self):
        self.editor.add("Cube")
        before = deepcopy(self.editor.doc.data)
        with patch.object(self.editor, "confirm", return_value=True):
            self.assertEqual(self.guided(lambda window: window.cancel.click()), before)
        with patch.object(self.editor, "confirm", return_value=False), patch("visual_editor.Assistant") as window:
            self.editor.assistant()
        window.assert_not_called()

    def test_assistant_needs_a_measurement(self):
        def act(window):
            for box in window.checks.values():
                box.setChecked(False)
            self.assertFalse(window.start.isEnabled() or window.edit.isEnabled())
            window.checks["Clock"].click()
            self.assertTrue(window.start.isEnabled())
            window.cancel.click()

        self.guided(act)

    def test_a_block_is_one_undoable_step_with_the_scene_colors(self):
        v = self.editor
        v.palettes["Forest"].click()
        v.insert_block("Processor")
        self.assertEqual(v.canvas.mode, "playing")
        palette = blocks.PALETTES["Forest"]
        self.assertEqual(v.doc.items[0]["color"], palette.surface)
        self.assertEqual(len(v.doc.selected), len(v.doc.items))
        v.undo.click()
        self.assertEqual((v.doc.items, v.doc.data["bindings"]), ([], []))
        self.assertEqual(v.doc.data["background"], palette.background)

    def test_the_window_grows_with_the_blocks(self):
        v = self.editor
        v.flat.setChecked(True)
        for name in EVERY:
            v.insert_block(name)
        wide, high = store.view(v.doc.data)
        boxes = store.boxes(v.doc.items)
        self.assertEqual(len(boxes), len(EVERY))
        for i, (a, b, c, d) in enumerate(boxes):
            self.assertTrue(-wide / 2 < a < c < wide / 2 and -high / 2 < b < d < high / 2)
            self.assertTrue(all(c <= e or g <= a or d <= f or h <= b for e, f, g, h in boxes[:i]))

    def test_counters_show_readings_above_the_usual_range(self):
        v = self.editor
        v.insert_block("Network")
        rows = {o["name"]: i for i, o in enumerate(v.doc.items) if o["kind"] == "Counter"}
        deadline = 60
        while deadline and not v.canvas.frames[max(rows.values())].get("value"):
            QTest.qWait(50)
            deadline -= 1
        self.assertEqual(v.canvas.frames[rows["Network download"]]["value"], 70000)

    def test_a_dashboard_rests_between_two_readings(self):
        v = self.editor
        v.insert_block("Processor")
        self.assertFalse(v.canvas.animation.isActive())
        self.assertTrue(v.canvas.sampling.isActive())
        self.values["cpu.load"] = 71
        for _ in range(60):
            QTest.qWait(50)
            if any(frame.get("value") == 71 for frame in v.canvas.frames):
                break
        self.assertIn(71, [frame.get("value") for frame in v.canvas.frames])
        v.add("Particles")
        self.assertTrue(v.canvas.animation.isActive())

    def test_a_smooth_scene_rests_once_it_has_reached_its_readings(self):
        v = self.editor
        v.canvas.request = lambda: None
        v.insert_block("Processor")
        v.edit_motion(lambda data: data["bindings"][0].update(smooth=0.1))
        v.canvas.measured({"cpu.load": 90, "cpu.temp": 40}, False)
        self.assertTrue(v.canvas.animation.isActive())
        QTest.qWait(900)
        self.assertFalse(v.canvas.animation.isActive())
        self.assertIn(90, [frame.get("value") for frame in v.canvas.frames])
        v.canvas.measured({"cpu.load": 20, "cpu.temp": 40}, False)
        self.assertTrue(v.canvas.animation.isActive())

    def test_a_paused_scene_does_not_move_when_readings_arrive(self):
        v = self.editor
        v.insert_block("Processor")
        v.edit_motion(lambda data: data["animations"].append(motion.animation("Spin", data["objects"][0]["id"])))
        v.canvas.play("playing")
        QTest.qWait(200)
        v.canvas.play("paused")
        before = deepcopy(v.canvas.frames)
        v.canvas.measured({"cpu.load": 12, "cpu.temp": 40}, False)
        self.assertEqual(v.canvas.frames, before)

    def drop(self, source, x, y):
        v = self.editor
        data = QMimeData()
        data.setData(MIME, source)
        place = v.canvas.mapTo(v, QPoint(x, y))
        event = QDropEvent(QPointF(place), Qt.DropAction.CopyAction, data, Qt.MouseButton.LeftButton,
                           Qt.KeyboardModifier.NoModifier)
        v.dropEvent(event)

    def test_a_dropped_measurement_lands_under_the_pointer(self):
        v = self.editor
        for camera in ({}, {"yaw": 25, "pitch": -20, "zoom": 1.4, "panX": 12}):
            v.doc.data["camera"].update(camera)
            v.refresh()
            QTest.qWait(60)
            x, y = v.canvas.width() // 2 + 90, v.canvas.height() // 2 - 60
            self.drop(b"cpu.load", x, y)
            QTest.qWait(60)
            a, b, c, d = store.boxes([v.doc.items[i] for i in v.doc.selected])[0]
            point = v.canvas.panel.project({"x": (a + c) / 2, "y": (b + d) / 2, "z": 0}, 0, 0, 0)
            beside = v.canvas.panel.project({"x": (a + c) / 2 + 1, "y": (b + d) / 2, "z": 0}, 0, 0, 0)
            unit = beside.x() - point.x()  # pixels in one unit of the scene: they depend on the size of the view
            self.assertAlmostEqual(point.x(), x, delta=1.2 * unit)
            self.assertAlmostEqual(point.y(), y, delta=1.2 * unit)

    def test_the_view_lets_the_window_receive_what_is_dropped(self):
        self.assertFalse(self.editor.canvas.acceptDrops())
        self.assertTrue(self.editor.acceptDrops())

    def test_unknown_or_misplaced_measurements_are_ignored(self):
        v = self.editor
        for source, x in ((b"rm -rf", 100), (b"\xff\xfe", 100), (b"cpu.load", -120)):
            self.drop(source, x, 100)
        self.assertEqual(v.doc.items, [])

    def test_the_list_adds_a_measurement_and_stays_open(self):
        v = self.editor
        v.show_measures()
        v.measures.tree.setCurrentItem(v.measures.rows["memory.used"])
        mime = v.measures.tree.mimeData([v.measures.rows["memory.used"]])
        self.assertEqual(bytes(mime.data(MIME)), b"memory.used")
        v.measures.ok.click()
        v.measures.ok.click()
        self.assertEqual([b["source"] for b in v.doc.data["bindings"]], ["memory.used"] * 2)
        self.assertTrue(v.measures.isVisible())
        v.measures.reject()
        self.assertIsNone(v.measures)

    def test_front_view_hides_the_depth(self):
        v = self.editor
        v.add("Cube")
        v.spins["yaw"].setValue(30)
        v.flat.setChecked(True)
        self.assertEqual(v.doc.data["camera"]["yaw"], 0)
        depth = v.space_tools, v.space_place, v.deep_tools, v.lighting
        self.assertTrue(all(part.isHidden() for part in depth))
        v.add("Text")
        self.assertEqual(v.doc.items[-1]["z"], 0)
        v.flat.setChecked(False)
        self.assertFalse(any(part.isHidden() for part in depth))

    def test_widgets_keep_their_size_away_from_the_center(self):
        v = self.editor
        v.flat.setChecked(True)
        for x, y in ((0, 0), (60, 90), (-60, -90)):
            v.add("Card", x=x, y=y)
        QTest.qWait(60)
        widths = [v.canvas.panel.movable(row).property("width") for row in range(3)]
        self.assertAlmostEqual(min(widths), max(widths), places=3)

    def test_the_picture_shows_only_the_desktop_window(self):
        v = self.editor
        v.add("Card", x=0, y=0, z=0)
        v.size.setCurrentIndex(v.size.findText("Column", Qt.MatchFlag.MatchStartsWith))
        v.size.activated.emit(v.size.currentIndex())
        self.assertEqual(v.doc.data["size"], [320, 900])
        picture = v.canvas.picture()
        self.assertAlmostEqual(picture.width() / picture.height(), 320 / 900, delta=0.01)
        v.size.setCurrentIndex(v.size.findData("fit"))
        v.size.activated.emit(v.size.currentIndex())
        self.assertAlmostEqual(v.doc.data["size"][0], (86 + 16) * store.PIXELS, delta=1)

    def test_font_and_alignment_reach_the_picture(self):
        v = self.editor
        v.add("Text", text="iiii WWWW")
        QTest.qWait(60)
        pictures = [v.canvas.picture()]
        v.fonts.menu().actions()[3].trigger()
        pictures.append(v.canvas.picture())
        self.assertEqual(v.doc.data["font"], "Monospace")
        v.align.setCurrentIndex(0)
        v.align.activated.emit(0)
        pictures.append(v.canvas.picture())
        self.assertNotEqual(pictures[0], pictures[1])
        self.assertNotEqual(pictures[1], pictures[2])


if __name__ == "__main__":
    unittest.main()
