"""The Studio 2D tab, the layers, the ready-made elements and what the models are made of."""

import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import blocks
import desk
import elements
import fold
import language
import metrics
import motion
import portable
import scene_store as store
import templates
from PyQt6.QtCore import QEvent, QMimeData, QPoint, QPointF, Qt
from PyQt6.QtGui import QDropEvent, QFont, QMouseEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from scene_actions import Document
from test_gallery import COMPUTERS
from visual_editor import Studio

LEFT, RIGHT, NONE = Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton, Qt.MouseButton.NoButton
WINDOWS = "XP style", "Windows 7 style", "95 style", "Windows 11 style"


def boxes(doc):
    return [tuple(round(v, 2) for v in store.box(obj)) for obj in doc.items]


class DocumentTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.assets = store.Assets(folder.name)
        self.doc = Document(store.empty(), self.assets)
        self.doc.flat = True

    def cards(self, *places):
        for x, y in places:
            self.doc.add(store.item("Card", x=x, y=y, z=0, sx=0.25, sy=0.25))
        self.side = store.extent("Card")[0] * 0.25

    def test_objects_line_up_with_the_last_one_chosen_or_with_the_window(self):
        self.cards((-30, 10), (5, -20), (40, 33))
        for mode, axis, at in (("left", 0, 40), ("right", 0, 40), ("center", 0, 40), ("top", 1, 33), ("bottom", 1, 33), ("middle", 1, 33)):
            with self.subTest(mode):
                before = deepcopy(self.doc.data)
                self.doc.selected = [0, 1, 2]
                self.doc.action(mode)
                self.assertEqual({round(obj["xy"[axis]], 2) for obj in self.doc.items}, {at})
                self.doc.history(False)
                self.assertEqual(self.doc.data, before)
        self.doc.selected = [1]
        self.doc.action("left")
        self.assertAlmostEqual(boxes(self.doc)[1][0], -store.view(self.doc.data)[0] / 2, delta=0.02)

    def test_same_space_between_objects(self):
        self.cards((-60, 0), (-50, 0), (60, 0))
        self.doc.selected = [2, 0, 1]
        self.doc.action("spread x")
        self.assertEqual([round(obj["x"], 2) for obj in self.doc.items], [-60, 0, 60])

    def test_a_frame_moves_and_resizes_a_whole_group(self):
        self.cards((-20, 0), (20, 0))
        self.doc.selected = [0, 1]
        self.doc.action("group")
        before = deepcopy(self.doc.items)
        a, b, c, d = self.doc.frame()
        self.doc.stretch(before, "se", c - a, -(d - b))
        self.assertEqual([round(v, 2) for v in self.doc.frame()], [round(v, 2) for v in (a, 2 * b - d, 2 * c - a, d)])
        self.assertAlmostEqual(self.doc.items[0]["sx"], 0.5, places=4)

    def test_a_group_turns_around_its_centre(self):
        self.cards((-20, 0), (20, 0))
        self.doc.selected = [0, 1]
        a, b, c, d = self.doc.frame()
        self.doc.turn(deepcopy(self.doc.items), (d - b) / 2 + 5, -(d - b) / 2 - 5, 5)
        self.assertEqual([[round(obj[key], 2) for key in ("x", "y", "rz")] for obj in self.doc.items], [[0, 20, -90], [0, -20, -90]])

    def test_the_drawing_order_jumps_over_a_group(self):
        self.cards((0, 0), (1, 0), (2, 0), (3, 0))
        self.doc.selected = [1, 2]
        self.doc.action("group")
        self.doc.selected = [0]
        self.doc.action("forward")
        self.assertEqual([obj["x"] for obj in self.doc.items], [1, 2, 0, 3])
        self.doc.action("front")
        self.assertEqual([obj["x"] for obj in self.doc.items], [1, 2, 3, 0])
        self.doc.action("back")
        self.assertEqual([obj["x"] for obj in self.doc.items], [0, 1, 2, 3])
        self.assertEqual(self.doc.selected, [0])

    def test_names_of_groups_locks_and_new_styles_need_this_version(self):
        self.cards((0, 0), (5, 0))
        self.assertLess(portable.version(store.minimum(self.doc.data)), (1, 9, 0))
        changes = (lambda d: d["objects"][0].update(locked=True), lambda d: d["objects"][0].update(style="Raised"),
                   lambda d: (d["objects"][0].update(group="a" * 32), d["groups"].update({"a" * 32: "Menu"})),
                   lambda d: d["objects"].extend(store.item("Card") for _ in range(70)))
        for change in changes:
            scene = deepcopy(self.doc.data)
            change(scene)
            store.validate(scene)
            self.assertEqual(store.minimum(scene), "1.9.0")
        for groups in ({"b" * 32: "Menu"}, {"a" * 32: ""}, {"a" * 32: 3}, []):
            scene = deepcopy(self.doc.data)
            scene["objects"][0]["group"] = "a" * 32
            scene["groups"] = groups
            with self.assertRaises(ValueError):
                store.validate(scene)

    def test_the_name_of_a_group_leaves_with_its_last_object(self):
        self.cards((0, 0), (5, 0))
        self.doc.selected = [0, 1]
        self.doc.action("group")
        before = self.doc.snapshot()
        self.doc.data["groups"][self.doc.items[0]["group"]] = "Menu"
        self.doc.commit(before)
        self.doc.action("duplicate")
        self.assertEqual(sorted(self.doc.data["groups"].values()), ["Menu", "Menu 2"])
        self.doc.action("ungroup")
        self.assertEqual(list(self.doc.data["groups"].values()), ["Menu"])


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.assets = store.Assets(folder.name)
        cls.scenes = {name: templates.build(name, cls.assets, COMPUTERS["complete"]) for name in templates.TEMPLATES}

    def test_no_value_is_shown_without_its_name(self):
        """A name stands on the line of the number, on its left, or just above or below it."""
        for name, scene in self.scenes.items():
            letters = [store.box(obj) for obj in scene["objects"] if obj["kind"] == "Text"]
            links = {link["target"]: link["source"] for link in scene["bindings"] if link["property"] == "value"}
            for obj in scene["objects"]:
                source = links.get(obj["id"], "")
                # An arrow says what a speed is, and a temperature stands beside the picture of the sky.
                if obj["kind"] != "Counter" or not source or set(obj["text"]) & set("↓↑") or source.startswith("weather.temp"):
                    continue
                a, b, c, d = store.box(obj)
                with self.subTest(model=name, source=source):
                    self.assertTrue(any(
                        (l < c and min(d, t) - max(b, low) > 0.3 * min(d - b, t - low))
                        or (min(c, r) > max(a, l) and max(low - d, b - t) < 1.5 * (d - b)) for l, low, r, t in letters))

    def test_every_reading_of_the_windows_themes_has_its_icon_in_the_same_part(self):
        for name in WINDOWS:
            scene = self.scenes[name]
            inside = {}
            for obj in scene["objects"]:
                if obj["kind"] == "Image":
                    inside.setdefault(obj["group"], set()).add(obj["name"])
            groups = {obj["id"]: obj["group"] for obj in scene["objects"]}
            for link in scene["bindings"]:
                mark = desk.MARKS.get(metrics.split(link["source"])[0])
                if mark and link["source"] != "system.host":  # beside the picture of the account
                    with self.subTest(model=name, source=link["source"]):
                        self.assertIn(desk.NAMES[mark], inside.get(groups[link["target"]], ()))

    def test_windows_themes_are_made_of_named_parts(self):
        for name in WINDOWS:
            scene = self.scenes[name]
            with self.subTest(name):
                self.assertGreater(len(scene["objects"]), 90)
                self.assertGreaterEqual(len(scene["groups"]), 7)
                self.assertLessEqual({"Start menu", "Taskbar"}, set(scene["groups"].values()))
                words = [obj for obj in scene["objects"] if obj["kind"] in blocks.LETTERS]
                self.assertGreater(len(words), 35)  # the texts can be edited, they are not part of a picture
                free = [obj for obj in scene["objects"] if not obj["group"]]
                self.assertLessEqual(len(free), 2)  # the wallpaper, and the flag of Windows 7

    def test_every_model_has_room_left_for_changes(self):
        for name, scene in self.scenes.items():
            with self.subTest(name):
                self.assertLess(len(scene["objects"]), store.MAX_ITEMS * 0.8)
                self.assertLess(len({obj["texture"] for obj in scene["objects"]}), store.MAX_ASSETS * 0.7)

    def test_the_parts_of_every_model_can_be_added_to_another_scene(self):
        for name, scene in self.scenes.items():
            deep = templates.TEMPLATES[name].kind == "3D"
            found = elements.parts(scene, deep)
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                self.assertGreaterEqual(len(found), 3)
                target = store.Assets(folder)
                doc = Document(store.empty(), target)
                for part in found[:6]:
                    self.assertTrue(part.name)
                    objects, bindings, animations, groups, fading = elements.clone(part, self.assets, target)
                    doc.insert(objects, bindings, animations=animations, groups=groups, fading=fading)
                    self.assertEqual(len(doc.selected), len(part.objects))
                store.validate(doc.data)
                ids = [obj["id"] for obj in doc.items]
                self.assertEqual(len(set(ids)), len(ids))

    def test_a_part_keeps_a_value_with_its_name(self):
        for name, wanted in (("Minimal", "Processor"), ("Needles", "Memory"), ("Neon", "Disk"), ("Campfire", "Battery")):
            found = {part.name: part for part in elements.parts(self.scenes[name], False)}
            self.assertIn(wanted, found)
            kinds = [obj["kind"] for obj in found[wanted].objects]
            self.assertIn("Text", kinds)
            self.assertTrue(found[wanted].bindings)

    def test_every_icon_is_drawn_and_named(self):
        self.assertEqual({name for name in desk.NAMES if not name.startswith("#")} - desk.ICONS.keys(), set())
        self.assertEqual(set(desk.MARKS.values()) - desk.ICONS.keys(), set())


class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        values = {"cpu.load": 40, "memory.used": 50, "disk.used": 60, "net.down": 70000, "net.up": 3, "system.host": "atelier"}
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for patcher in (patch("metrics.Sampler.sample", lambda _, names: {n: values.get(n) for n in names}),
                        patch("community.FOLDER", Path(folder.name))):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.editor = Studio(demo=False, flat=True)
        self.errors = []
        self.editor.message = self.errors.append
        self.editor.show()
        QTest.qWait(60)
        self.addCleanup(self.close_editor)

    def close_editor(self):
        self.editor.saved = deepcopy(self.editor.doc.data)
        self.editor.close()
        self.editor.deleteLater()
        QApplication.processEvents()
        self.assertEqual(self.errors, [])

    def mouse(self, kind, place, button, held, keys=Qt.KeyboardModifier.NoModifier):
        canvas = self.editor.canvas
        QApplication.sendEvent(canvas, QMouseEvent(kind, QPointF(place), QPointF(canvas.mapToGlobal(place)), button, held, keys))

    def drag(self, start, end, button=LEFT, keys=Qt.KeyboardModifier.NoModifier):
        self.mouse(QEvent.Type.MouseButtonPress, start, button, button, keys)
        for i in range(1, 7):
            self.mouse(QEvent.Type.MouseMove, start + (end - start) * i / 6, NONE, button, keys)
        self.mouse(QEvent.Type.MouseButtonRelease, end, button, NONE, keys)
        QTest.qWait(20)

    def handle(self, x, y, up=0):
        """A point of the selection frame, from 0 to 1 on each side."""
        def find(item):
            return item if item.objectName() == "outline" else next(filter(None, map(find, item.childItems())), None)

        QTest.qWait(20)
        frame = find(self.editor.canvas.panel)
        self.assertTrue(frame.isVisible())
        return frame.mapToScene(QPointF(x * frame.width(), y * frame.height() - up)).toPoint()

    def test_tabs_show_the_tools_of_each_studio(self):
        v = self.editor
        flat, deep = (v.flat_tools, v.sheet_tools), (v.deep_tools, v.space_tools, v.lighting)
        self.assertTrue(v.flat.isChecked() and not v.deep.isChecked())
        for chosen, shown, hidden in ((v.deep, deep, flat), (v.flat, flat, deep)):
            QTest.mouseClick(chosen, LEFT)
            QTest.mouseClick(chosen, LEFT)  # a second click changes nothing
            self.assertTrue(chosen.isChecked())
            self.assertNotEqual(v.flat.isChecked(), v.deep.isChecked())
            self.assertFalse(any(part.isHidden() for part in shown))
            self.assertTrue(all(part.isHidden() for part in hidden))

    def test_an_empty_scene_offers_three_ways_to_start(self):
        v = self.editor
        self.assertFalse(v.start_panel.isHidden())
        v.add("Text")
        self.assertTrue(v.start_panel.isHidden())

    def test_the_frame_moves_resizes_and_turns_with_the_mouse(self):
        v = self.editor
        v.add("Card")
        left, bottom, right, top = v.doc.frame()
        middle = self.handle(0.5, 0.5)
        self.drag(middle, middle + QPoint(70, 44))
        moved = v.doc.frame()
        self.assertGreater(moved[0], left + 10)
        self.assertLess(moved[1], bottom - 5)
        self.assertAlmostEqual(moved[2] - moved[0], right - left, places=2)
        corner = self.handle(1, 1)
        self.drag(corner, corner + QPoint(60, 60))
        larger = v.doc.frame()
        self.assertGreater(larger[2] - larger[0], right - left + 10)
        self.assertAlmostEqual((larger[2] - larger[0]) / (larger[3] - larger[1]), (right - left) / (top - bottom), places=2)
        self.assertAlmostEqual(larger[0], moved[0], delta=0.02)
        side = self.handle(1, 0.5)
        self.drag(side, side + QPoint(-40, 0))
        self.assertAlmostEqual(v.doc.frame()[3] - v.doc.frame()[1], larger[3] - larger[1], places=2)
        turn, middle = self.handle(0.5, 0, 20), self.handle(0.5, 0.5)
        self.drag(turn, middle + QPoint(middle.y() - turn.y(), 0))  # a quarter turn to the right
        self.assertAlmostEqual(v.doc.items[0]["rz"], -90, delta=1.5)
        for _ in range(4):
            v.history(False)
        self.assertEqual([round(n, 2) for n in v.doc.frame()], [round(n, 2) for n in (left, bottom, right, top)])

    def test_a_frame_around_several_objects_chooses_them(self):
        v = self.editor
        for x in (-40, 40):
            v.add("Text", x=x)
        v.doc.selected = []
        size = v.canvas.size()
        self.drag(QPoint(6, 6), QPoint(size.width() - 6, size.height() - 6))
        self.assertEqual(sorted(v.doc.selected), [0, 1])
        self.drag(QPoint(6, 6), QPoint(6, 6))
        self.assertEqual(v.doc.selected, [])

    def test_the_panel_opens_only_what_is_used(self):
        v = self.editor
        self.addCleanup(fold.Fold.chosen.clear)
        fold.Fold.chosen.clear()
        v.add("Gauge")
        self.assertTrue(v.place.body.isHidden() and v.fading.fold.body.isHidden())
        self.assertRegex(v.place.about.whole, r"^\d+, \d+ · \d+ × \d+$")
        for part in (v.bindings, v.animations, v.fading.rules):  # empty: a title and a button
            self.assertTrue(part.body.isHidden() and part.add.isVisibleTo(v.object_panel) and not part.fold.head.isEnabled())
        v.bindings.create(v.bindings.fresh("cpu.load", "value"), False)
        self.assertTrue(v.bindings.fields["source"].isVisibleTo(v.object_panel))
        self.assertFalse(v.bindings.fields["in_low"].isVisibleTo(v.object_panel))
        v.fading.doses["blur"].number.setValue(30)
        self.assertFalse(v.fading.fold.body.isHidden())  # it opens by itself once used
        v.fading.fold.head.click()
        v.place.head.click()
        v.add("Bar")
        v.fading.doses["blur"].number.setValue(20)
        self.assertTrue(v.fading.fold.body.isHidden())  # the choice made by hand is kept for the next object
        self.assertIn("20 %", v.fading.fold.about.whole)
        self.assertFalse(v.place.body.isHidden())

    def test_the_panel_is_never_wider_than_its_place(self):
        """A panel that is too wide slides sideways and hides the first letters."""
        self.addCleanup(QApplication.setFont, QApplication.font())
        self.addCleanup(setattr, language, "current", language.current)
        QApplication.setFont(QFont("DejaVu Sans", 10))  # wider than most
        for language.current in ("fr", "en"):
            v = Studio(demo=False, flat=True)
            v.show()
            for kind in ("Gauge", "Text", "Clock", "Cube", "Light", "Particles"):
                v.add(kind)
                v.bindings.create(v.bindings.fresh("memory.used", motion.choices(kind, "memory.used")[0]), False)
                for part in v.object_panel.findChildren(fold.Fold):
                    if part.head.isEnabled() and part.body.isHidden():
                        part.show_state(True)
                QTest.qWait(20)
                with self.subTest(language=language.current, kind=kind):
                    room = v.scroll.width() - v.scroll.verticalScrollBar().sizeHint().width()
                    self.assertLessEqual(v.scroll.widget().minimumSizeHint().width(), room)
            v.saved = deepcopy(v.doc.data)
            v.close()
            v.deleteLater()

    def test_a_locked_object_lets_the_click_through(self):
        v = self.editor
        v.add("Card")
        v.layers.locked.emit([0], True)
        QTest.qWait(20)
        self.assertTrue(v.doc.items[0]["locked"])
        self.assertFalse(v.layers.rows[0].icon(1).isNull())
        middle = self.handle(0.5, 0.5)
        v.doc.selected = []
        v.refresh()
        self.drag(middle, middle + QPoint(50, 50))
        self.assertEqual((v.doc.selected, v.doc.items[0]["x"]), ([], 0))
        v.layers.locked.emit([0], False)
        QTest.qWait(20)
        self.drag(middle, middle)
        self.assertEqual(v.doc.selected, [0])

    def test_places_are_given_in_pixels_from_the_top_left(self):
        v = self.editor
        v.add("Card")
        for key, value in (("left", 40), ("top", 24), ("width", 200), ("height", 90)):
            v.frame[key].setValue(value)
        wide, high = store.view(v.doc.data)
        left, bottom, right, top = v.doc.frame()
        found = (left + wide / 2, high / 2 - top, right - left, top - bottom)
        for value, wanted in zip(found, (40, 24, 200, 90)):
            self.assertAlmostEqual(value * store.PIXELS, wanted, delta=0.6)

    def test_a_group_is_one_line_that_can_be_opened_hidden_and_renamed(self):
        v = self.editor
        for x in (-30, 0, 30):
            v.add("Text", x=x)
        v.doc.selected = [0, 1]
        v.action("group")
        group, line = next(iter(v.layers.groups.items()))
        self.assertEqual((v.layers.topLevelItemCount(), v.layers.homes["Middle"].childCount(), line.childCount()), (3, 2, 2))
        line.setText(0, "Menu")
        self.assertEqual(v.doc.data["groups"], {group: "Menu"})
        v.layers.groups[group].setCheckState(0, Qt.CheckState.Unchecked)
        self.assertEqual([obj["visible"] for obj in v.doc.items], [False, False, True])
        v.history(False)
        middle = self.handle(0.5, 0.5)
        v.enter(1)
        self.assertEqual(v.doc.selected, [1])
        self.assertTrue(v.doc.inside())
        self.assertIsNotNone(middle)

    def test_copy_and_paste_between_scenes(self):
        v = self.editor
        v.insert(*blocks.block("Processor", "Tiles", blocks.DEFAULT))
        objects, links = len(v.doc.items), len(v.doc.data["bindings"])
        v.copy_objects()
        v.paste_objects()
        self.assertEqual((len(v.doc.items), len(v.doc.data["bindings"])), (2 * objects, 2 * links))
        v.saved = deepcopy(v.doc.data)
        v.new(False)
        v.paste_objects()
        self.assertEqual((len(v.doc.items), len(v.doc.data["bindings"])), (objects, links))

    def test_elements_are_drawn_then_added_with_their_links(self):
        v = self.editor
        v.show_elements()
        window = v.library
        headings = {window.headings.item(i).data(elements.PLACE): i for i in range(window.headings.count())}
        window.headings.setCurrentRow(headings["model", "XP style"])
        for _ in range(400):
            if len(window.current.pictures) == len(window.current.parts):
                break
            QTest.qWait(10)
        self.assertEqual(len(window.current.pictures), len(window.current.parts))
        for picture in window.current.pictures.values():
            image = picture.pixmap(elements.PICTURE).toImage()
            colors = {image.pixel(x, y) for x in range(0, image.width(), 3) for y in range(0, image.height(), 2)}
            self.assertGreater(len(colors), 3)
        window.search.setText("start")
        shown = [window.list.item(i).text() for i in range(window.list.count()) if not window.list.item(i).isHidden()]
        self.assertEqual(shown, ["Start menu"])
        window.pick()
        self.assertEqual(list(v.doc.data["groups"].values()), ["Start menu"])
        self.assertGreater(len(v.doc.items), 30)
        self.assertTrue(any(link["source"].startswith("process.cpu") for link in v.doc.data["bindings"]))
        store.validate(v.doc.data)
        # The same element, dropped at a place of the scene.
        data = QMimeData()
        data.setData(elements.MIME, b"1")
        window.search.setText("")
        window.list.setCurrentRow(next(i for i, part in enumerate(window.current.parts) if part.name == "Network"))
        before = len(v.doc.items)
        v.dropEvent(QDropEvent(QPointF(v.canvas.mapTo(v, QPoint(80, 90))), Qt.DropAction.CopyAction, data, LEFT, Qt.KeyboardModifier.NoModifier))
        self.assertGreater(len(v.doc.items), before)
        self.assertEqual(sorted(v.doc.data["groups"].values()), ["Network", "Start menu"])

    def test_the_menu_of_an_object_gives_its_actions(self):
        v = self.editor
        v.add("Text")
        v.context(QPoint(0, 0))
        menu = QApplication.activePopupWidget()
        labels = [action.text().split("\t")[0] for action in menu.actions() if action.text()]
        self.assertLessEqual({"Copy", "Paste", "Duplicate", "Delete", "Bring to front", "Send to back", "Lock"}, set(labels))
        next(action for action in menu.actions() if action.text().startswith("Lock")).trigger()
        menu.close()
        self.assertTrue(v.doc.items[0]["locked"])

    def test_sheet_and_letter_styles_have_their_own_drawing(self):
        v = self.editor
        for kind in ("Card", "Text"):
            found = {}
            for style in store.STYLES[kind]:
                v.new(False) if not v.doc.items else None
                v.doc.data["objects"][:] = [store.item(kind, z=0, sx=1, sy=1, style=style, color="#4fa0e0", text="Atelier")]
                v.doc.selected = []
                v.canvas.render_scene(v.doc)
                QTest.qWait(40)
                picture = v.canvas.picture()
                found[style] = bytes(picture.constBits().asarray(picture.sizeInBytes()))
            if kind == "Text":  # DejaVu only has two weights: thin is regular, and semi-bold is bold
                self.assertNotEqual(found.pop("Thin"), found[""])
                self.assertNotEqual(found.pop("Bold"), found["Regular"])
            self.assertEqual(len(set(found.values())), len(found), kind)
        v.doc.data["objects"].clear()
        v.refresh()


if __name__ == "__main__":
    unittest.main()
