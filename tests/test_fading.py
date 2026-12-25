"""Planes, transparency, soft edges, blur and the rules that fade a theme."""

import os
import shutil
import subprocess
import tempfile
import time
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import elements
import language
import metrics
import performance
import portable
import rules
import scene_store as store
import templates
from desktop import DesktopCase
from editor import SceneEditor
from fading import WHENS
from PyQt6.QtCore import QMimeData, QPointF, Qt
from PyQt6.QtGui import QColor, QDropEvent, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QAbstractItemView, QWidget
from reactor import composited, see_through
from scene_actions import Document
from scene_canvas import Canvas
from visual_editor import Studio

BACK, MIDDLE, FRONT = store.PLANES


def card(color="#ff0000", **values):
    """A square of 100 units, or as wide as asked."""
    wide, high = store.extent("Card")
    side = values.pop("side", 100)
    return store.item("Card", color=color, style="Square", z=0, sx=side / wide, sy=side / high, **values)


class RuleTests(unittest.TestCase):
    def entry(self, source="cpu.load", **values):
        return {**rules.rule(source, "x"), "wait": 0, **values}

    def test_conditions(self):
        for when, level, until, reading, wanted in (
            ("below", 60, 0, 59, True), ("below", 60, 0, 60, False), ("above", 60, 0, 60, False), ("above", 60, 0, 61, True),
            ("between", 10, 20, 10, True), ("between", 10, 20, 20, False), ("between", 20, 10, 25, False),
            ("missing", 0, 0, None, True), ("missing", 0, 0, 3, False), ("below", 60, 0, None, False),
        ):
            with self.subTest(when=when, reading=reading):
                self.assertIs(rules.met(self.entry(when=when, level=level, until=until), reading), wanted)

    def test_the_night_goes_through_midnight(self):
        night = self.entry("time.clock", when="between", level=22, until=7)
        self.assertEqual([hour for hour in range(24) if rules.met(night, hour)], [0, 1, 2, 3, 4, 5, 6, 22, 23])

    def test_no_player_means_no_music(self):
        quiet = rules.ready("Nothing is playing", "x")
        self.assertEqual([rules.met(quiet, reading) for reading in (None, 0, 1)], [True, True, False])

    def test_it_fades_after_the_wait_and_comes_back_at_once(self):
        entry, dimmer = self.entry(level=60, opacity=20, wait=3), rules.Dimmer()
        self.assertEqual(dimmer.step([entry], 1, {}), {"x": 1})
        found = [dimmer.step([entry], 1, {entry["id"]: reading})["x"] for reading in (90, 10, 10, 10, 10, 90, 90)]
        self.assertEqual(found, [1, 1, 1, 0.2, 0.2, 1, 1])
        self.assertFalse(dimmer.moving)

    def test_the_change_is_gradual(self):
        entry, dimmer = self.entry(level=60, opacity=0), rules.Dimmer()
        dimmer.step([entry], 0.1, {entry["id"]: 90})
        found = [round(dimmer.step([entry], 0.2, {entry["id"]: 10})["x"], 2) for _ in range(5)]
        self.assertEqual(found, [0.75, 0.5, 0.25, 0, 0])
        dimmer.step([entry], 0.2, {entry["id"]: 90})
        self.assertTrue(dimmer.moving)
        self.assertEqual(dimmer.step([entry], 0.01, {entry["id"]: 90}, still=True), {"x": 1})

    def test_a_theme_starts_already_faded(self):
        entry = self.entry(level=60, opacity=20, wait=30)
        self.assertEqual(rules.Dimmer().step([entry], 0, {entry["id"]: 10}), {"x": 0.2})

    def test_the_wait_goes_on_while_nothing_is_drawn(self):
        dimmer, entry = rules.Dimmer(), self.entry(wait=5, opacity=0)
        dimmer.step([entry], 0, {entry["id"]: 90})
        dimmer.step([entry], 0.03, {entry["id"]: 10}, waited=4)
        self.assertEqual(dimmer.step([entry], 0.03, {entry["id"]: 10})["x"], 1)
        self.assertLess(dimmer.step([entry], 0.03, {entry["id"]: 10}, waited=1)["x"], 1)

    def test_the_strongest_rule_wins(self):
        entries = [self.entry(opacity=50), self.entry(opacity=20), self.entry(when="above", opacity=0)]
        self.assertEqual(rules.Dimmer().step(entries, 0, {entry["id"]: 5 for entry in entries}), {"x": 0.2})

    def test_every_proposed_rule_is_valid_and_named(self):
        self.addCleanup(language.select, language.current)
        entries = [rules.ready(name, "x") for name in rules.READY]
        rules.validate(entries, {"x"})
        language.select("fr")
        for name in (*rules.READY, *WHENS.values(), *store.PLANE_LABELS.values(), *store.EDGES[1:]):
            self.assertNotEqual(language.tr(name), name)

    def test_a_wrong_rule_is_refused(self):
        for values in ({"source": "media.title"}, {"source": "run:xterm"}, {"when": "always"}, {"opacity": 101}, {"wait": -1},
                       {"level": "60"}, {"level": True}, {"target": "y"}, {"extra": 1}, {"until": float("nan")}):
            with self.subTest(values), self.assertRaises(ValueError):
                rules.validate([{**self.entry(), **values}], {"x"})

    def test_the_hour_of_the_day(self):
        clock = metrics.Sampler(now=lambda: time.struct_time((2026, 1, 1, 22, 30, 0, 3, 1, 0)))
        self.assertEqual(clock.sample(["time.clock"]), {"time.clock": 22.5})


class PlaneTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.assets = store.Assets(folder.name)
        self.doc = Document(store.empty(), self.assets)
        for name in "ABCDE":
            self.doc.add(card(name=name))

    def names(self, plane=None):
        return "".join(obj["name"] for obj in self.doc.items if plane in (None, obj["plane"]))

    def group(self, *rows):
        self.doc.selected = list(rows)
        self.doc.action("group")
        return self.doc.items[self.doc.current]["group"]

    def test_objects_stay_sorted_by_plane(self):
        self.doc.move_to([3], BACK)
        self.doc.move_to([1], FRONT)
        self.assertEqual((self.names(BACK), self.names(MIDDLE), self.names(FRONT)), ("D", "BCE", "A"))
        self.assertEqual(self.names(), "DBCEA")
        self.assertEqual(self.doc.items[self.doc.current]["name"], "E")
        self.doc.history()
        self.doc.history()
        self.assertEqual(self.names(), "ABCDE")

    def test_a_drop_goes_next_to_the_line(self):
        self.doc.move_to([0], MIDDLE, 2, True)
        self.assertEqual(self.names(), "BCADE")
        self.doc.move_to([4], MIDDLE, 1, False)
        self.assertEqual(self.names(), "BECAD")

    def test_a_group_moves_as_one(self):
        self.group(1, 3)
        self.doc.move_to([1], FRONT)
        self.assertEqual(sorted(self.names(FRONT)), ["B", "D"])
        self.doc.move_to([0], FRONT, len(self.doc.items) - 1, False)  # behind the whole group
        self.assertEqual(self.names(FRONT)[0], "A")
        self.doc.move_to([4], FRONT, 3, False)  # a new order inside the group
        self.assertEqual((self.names(FRONT)[0], len({obj["group"] for obj in self.doc.items[3:]})), ("A", 1))

    def test_a_new_group_joins_the_plane_of_the_last_one_chosen(self):
        self.doc.move_to([0], FRONT)
        self.group(0, 4)
        self.assertEqual(len(self.names(FRONT)), 2)

    def test_bring_to_front_stays_in_the_plane(self):
        self.doc.move_to([4], FRONT)
        self.doc.selected = [0]
        self.doc.action("front")
        self.assertEqual(self.names(), "BCDAE")
        self.doc.action("forward")
        self.assertEqual(self.names(), "BCDAE")
        self.doc.action("back")
        self.assertEqual(self.names(), "ABCDE")

    def test_a_hidden_or_locked_plane_keeps_the_state_of_its_objects(self):
        self.doc.move_to([0], BACK)
        for key in ("visible", "locked"):
            self.doc.set_plane(BACK, key, key == "locked")
        first = self.doc.items[0]
        self.assertTrue(first["visible"] and not first["locked"])
        self.assertTrue(store.held(self.doc.data, first) and not store.seen(self.doc.data, first))
        self.doc.set_plane(BACK, "visible", True)
        self.doc.set_plane(BACK, "locked", False)
        self.assertEqual(self.doc.data["planes"], {})

    def test_fading_is_forgotten_with_its_target(self):
        group = self.group(0, 1)
        self.doc.veil(group, "opacity", 40)
        before = self.doc.snapshot()
        self.doc.data["rules"].append(rules.ready("The processor is quiet", group))
        self.doc.commit(before)
        self.doc.action("duplicate")
        copies = {obj["group"] for obj in self.doc.items} - {"", group}
        self.assertEqual(self.doc.data["veils"].keys(), {group, *copies})
        self.assertEqual({entry["target"] for entry in self.doc.data["rules"]}, {group, *copies})
        self.doc.action("delete")
        self.assertEqual(self.doc.data["veils"].keys(), {group})
        self.doc.selected = [i for i, obj in enumerate(self.doc.items) if obj["group"]]
        self.doc.action("ungroup")
        self.assertEqual((self.doc.data["veils"], self.doc.data["rules"]), ({}, []))

    def test_an_element_keeps_its_fading(self):
        group = self.group(0, 1)
        self.doc.veil(group, "blur", 25)
        self.doc.data["rules"].append(rules.ready("Nothing is playing", group))
        part = elements.cut(self.doc.data, [i for i, obj in enumerate(self.doc.items) if obj["group"]], "Part")
        project = portable.Project.create(dict(name="Part", author="A", version="1.0.0", category="2D", description=""),
                                          store.DEFAULT_CAMERA.copy(), "CC0", QImage(64, 48, QImage.Format.Format_RGB32))
        folder = self.folder / "part"
        folder.mkdir()
        elements.write(folder / "part.atelier", part, self.assets, project)
        part, assets = elements.read(folder / "part.atelier")
        target = Document(store.empty(), self.assets)
        objects, bindings, animations, groups, fading = elements.clone(part, assets, self.assets)
        target.insert(objects, bindings, None, animations, groups, fading)
        new = target.items[0]["group"]
        self.assertEqual(target.data["veils"][new]["blur"], 25)
        self.assertEqual([entry["target"] for entry in target.data["rules"]], [new])

    def test_the_file_keeps_everything_and_asks_for_this_version(self):
        project = portable.Project.create(dict(name="Fade", author="A", version="1.0.0", category="2D", description=""),
                                          store.DEFAULT_CAMERA.copy(), "CC0", QImage(64, 48, QImage.Format.Format_RGB32))
        plain = deepcopy(self.doc.data)
        self.assertEqual(store.minimum(plain), "1.9.0")
        self.assertFalse(store.pack(plain).keys() & {"backdrop", "planes", "veils", "rules"})
        self.doc.move_to([0], BACK)
        self.doc.veil(BACK, "feather", 30)
        self.doc.veil(store.SCENE, "sides", "Left")
        self.doc.set_plane(FRONT, "locked", True)
        self.doc.data.update(backdrop=35, rules=[rules.ready("The processor is quiet", store.SCENE)])
        path = self.folder / "fade.atelier"
        store.write(path, self.doc.data, self.assets, project)
        self.assertEqual(store.load(path, self.assets)[0], self.doc.data)
        for change in ({"backdrop": 40}, {"planes": {BACK: {"visible": False, "locked": False}}}, {"rules": self.doc.data["rules"]},
                       {"veils": {MIDDLE: {**store.VEIL, "opacity": 50}}}):
            self.assertEqual(store.minimum({**plain, **change}), "1.11.0")

    def test_wrong_planes_and_veils_are_refused(self):
        good = self.doc.data
        store.validate(good)
        veil = {**store.VEIL, "opacity": 50}
        for change in ({"backdrop": 101}, {"planes": {"Far": store.OPEN}}, {"planes": {BACK: {"visible": 1, "locked": False}}},
                       {"veils": {"nobody": veil}}, {"veils": {BACK: {**veil, "sides": "Corner"}}}, {"veils": {BACK: {"opacity": 5}}},
                       {"rules": {}}, {"rules": [rules.ready("Nothing is playing", "nobody")]}):
            with self.subTest(change), self.assertRaises(ValueError):
                store.validate({**good, **change})
        for values in ({"plane": "Far"}, {"plane": FRONT}, {"blur": -1}, {"sides": ""}):  # the first object cannot be in front
            scene = deepcopy(good)
            scene["objects"][0].update(values)
            with self.subTest(values), self.assertRaises(ValueError):
                store.validate(scene)
        solid = deepcopy(good)
        solid["objects"].append(store.item("Cube", blur=10))
        with self.assertRaises(ValueError):
            store.validate(solid)

    def test_the_models_are_sorted(self):
        for name in ("XP style", "Windows 7 style", "95 style", "Windows 11 style"):
            scene = templates.build(name, self.assets)
            store.validate(scene)
            homes = {scene["groups"].get(obj["group"]): obj["plane"] for obj in scene["objects"]}
            self.assertEqual((homes[language.tr("Start menu")], homes[language.tr("Taskbar")]), (FRONT, FRONT), name)
        self.assertEqual(templates.build("XP style", self.assets)["objects"][0]["plane"], BACK)

    def test_the_parts_of_the_floating_model_stand_side_by_side(self):
        scene = templates.build("Floating", self.assets)
        self.assertEqual((scene["backdrop"], store.minimum(scene)), (0, "1.11.0"))
        spans = {}
        for obj in scene["objects"]:
            if obj["group"]:
                half = store.extent(obj["kind"])[0] * obj["sx"] / 2
                left, right = spans.get(obj["group"], (obj["x"], obj["x"]))
                spans[obj["group"]] = min(left, obj["x"] - half), max(right, obj["x"] + half)
        spans = sorted(spans.values())
        self.assertGreaterEqual(len(spans), 5)
        for (_, right), (left, _) in zip(spans, spans[1:]):
            self.assertLessEqual(right, left + 0.01)
        self.assertLessEqual(max(-spans[0][0], spans[-1][1]) * store.PIXELS * 2, scene["size"][0])


class DrawingTests(DesktopCase):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.assets = store.Assets(folder.name)
        self.canvas = Canvas()
        self.addCleanup(self.canvas.hide)
        self.addCleanup(self.canvas.shutdown)
        self.canvas.measured = lambda *_: None  # the readings come from the tests
        self.canvas.panel.setProperty("clean", True)
        self.canvas.resize(480, 480)
        self.canvas.show()

    def draw(self, *objects, **scene):
        """The scene in a window where one unit is one pixel, on a black background."""
        data = {**store.empty(), "background": "#000000", "size": [916, 916], "objects": list(objects), **scene}
        store.validate(data)
        document = Document(data, self.assets)
        document.selected = []
        self.canvas.render_scene(document)
        return self.grab()

    def grab(self):
        for _ in range(3):
            QTest.qWait(30)
            image = self.canvas.grabFramebuffer()
        return image

    def test_a_group_fades_as_one_picture(self):
        """The red card hides the green one, even at half opacity."""
        group = "a" * 32
        objects = [card("#00ff00", group=group), card("#ff0000", group=group, side=50)]
        image = self.draw(*objects, groups={group: "G"}, veils={group: {**store.VEIL, "opacity": 50}})
        middle, side = image.pixelColor(240, 240), image.pixelColor(200, 240)
        self.assertAlmostEqual(middle.red(), 128, delta=4)
        self.assertLess(middle.green(), 5)
        self.assertAlmostEqual(side.green(), 128, delta=4)

    def test_planes_are_drawn_from_the_back_to_the_front(self):
        objects = [card("#0000ff", plane=BACK), card("#00ff00", side=60), card("#ff0000", plane=FRONT, side=30)]
        image = self.draw(*objects)
        self.assertEqual([image.pixelColor(x, 240).name() for x in (240, 215, 195)], ["#ff0000", "#00ff00", "#0000ff"])
        image = self.draw(*objects, planes={FRONT: {"visible": False, "locked": False}}, veils={BACK: {**store.VEIL, "opacity": 0}})
        self.assertEqual([image.pixelColor(x, 240).name() for x in (240, 215, 195)], ["#00ff00", "#00ff00", "#000000"])

    def test_nothing_remains_of_the_former_scene(self):
        """The picture kept with a theme is taken as soon as the scene has changed."""
        group = "a" * 32
        self.draw(card(side=60, x=-60), card(side=60, x=60, group=group), groups={group: "G"}, veils={group: {**store.VEIL, "opacity": 90}})
        document = Document({**store.empty(), "background": "#000000", "size": [916, 916], "objects": [card("#00ff00", side=20)]}, self.assets)
        document.selected = []
        self.canvas.render_scene(document)
        picture = self.canvas.picture()
        self.assertEqual({picture.pixelColor(x, 240).name() for x in (180, 300)}, {"#000000"})
        self.assertEqual(picture.pixelColor(240, 240).name(), "#00ff00")

    def test_soft_edges(self):
        for sides, soft, sharp in (("All", "nesw", ""), ("Left", "w", "e"), ("Top", "n", "s"), ("Left and right", "ew", "ns")):
            image = self.draw(card(side=200, feather=60, sides=sides))
            ends = {"w": (144, 240), "e": (336, 240), "n": (240, 144), "s": (240, 336)}
            with self.subTest(sides):
                self.assertGreater(image.pixelColor(240, 240).red(), 225)
                for side in soft:
                    self.assertLess(image.pixelColor(*ends[side]).red(), 40)
                for side in sharp:
                    self.assertGreater(image.pixelColor(*ends[side]).red(), 225)

    def test_blur_softens_a_plane_and_keeps_the_others_sharp(self):
        objects = [card(side=60, x=-60, plane=BACK), card(side=60, x=60)]

        def border(image, x):
            """How many pixels the edge takes."""
            return sum(20 < image.pixelColor(i, 240).red() < 235 for i in range(x - 40, x + 40))

        sharp = self.draw(*objects)
        self.assertLessEqual(max(border(sharp, 210), border(sharp, 270)), 2)
        image = self.draw(*objects, veils={BACK: {**store.VEIL, "blur": 100}})
        self.assertGreater(border(image, 210), 12)
        self.assertLessEqual(border(image, 270), 2)

    def test_effects_can_be_nested(self):
        """The picture of the outer effect must contain the inner one."""
        image = self.draw(card(side=300, plane=BACK), veils={BACK: {**store.VEIL, "blur": 40}, store.SCENE: {**store.VEIL, "feather": 10}})
        self.assertGreater(image.pixelColor(240, 240).red(), 240)
        picture = self.canvas.picture()
        self.assertGreater(picture.pixelColor(picture.rect().center()).red(), 240)

    def test_a_rule_fades_a_group_an_object_and_a_solid_shape(self):
        solid = store.item("Cube", sx=0.4, sy=0.4, sz=0.4)
        objects = [solid, card(side=40, x=80)]
        entries = [{**rules.rule("cpu.load", obj["id"], opacity=0), "wait": 0} for obj in objects]
        self.draw(*objects, rules=entries)
        full = self.grab()
        self.assertGreater(full.pixelColor(320, 240).red(), 200)
        self.canvas.readings = {entry["id"]: 5 for entry in entries}
        self.canvas.mode = "playing"
        self.canvas.advance(0)
        faded = self.grab()
        self.assertEqual({faded.pixelColor(x, 240).name() for x in (240, 320)}, {"#000000"})
        self.canvas.play("stopped")
        self.assertEqual(self.grab().pixelColor(320, 240).name(), full.pixelColor(320, 240).name())

    def test_what_has_faded_away_is_not_clicked(self):
        obj = card(side=60, action="media:play")
        entry = {**rules.rule("cpu.load", MIDDLE, opacity=0), "wait": 0}
        self.draw(obj, rules=[entry])
        self.assertGreater(self.canvas.panel.zone(0, *store.box(obj)).width(), 50)
        self.canvas.readings, self.canvas.mode = {entry["id"]: 5}, "playing"
        self.canvas.advance(0)
        self.assertEqual(self.canvas.panel.zone(0, *store.box(obj)).width(), 0)

    def test_a_transparent_theme_shows_a_picture_or_its_own_background(self):
        self.draw(card(side=20), backdrop=0)
        self.assertNotEqual(self.grab().pixelColor(60, 60).name(), "#000000")
        self.canvas.panel.setProperty("behind", "paper")
        self.assertEqual(self.grab().pixelColor(60, 60).name(), "#000000")
        self.canvas.panel.setProperty("behind", "desktop")
        self.canvas.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.canvas.setClearColor(QColor(0, 0, 0, 0))
        self.assertEqual(self.grab().pixelColor(60, 60).alpha(), 0)

    def test_a_still_theme_fades_after_the_seconds_asked(self):
        """Nothing moves in this theme: it is only drawn when a reading arrives."""
        playing, target = {"media.playing": 1.0}, card()
        with patch("metrics.Sampler.sample", lambda _, names: {name: playing.get(name) for name in names}):
            self.draw(target, rules=[{**rules.rule("media.playing", target["id"]), "level": 1, "opacity": 0, "wait": 1}])
            self.canvas.play("playing")
            QTest.qWait(1300)
            self.assertEqual(self.canvas.dims, {target["id"]: 1})
            playing["media.playing"] = 0.0
            start = time.monotonic()
            while self.canvas.dims != {target["id"]: 0} and time.monotonic() - start < 8:
                QTest.qWait(50)
            self.assertLess(time.monotonic() - start, 5)

    def test_a_theme_without_fading_makes_no_layer(self):
        self.draw(card())
        found = [item for item in self.canvas.panel.childItems() if item.property("drawn") is not None]
        self.assertTrue(found)
        self.assertFalse(any(item.property("drawn") for item in found))


class StudioTests(DesktopCase):
    def setUp(self):
        super().setUp()
        self.editor = v = Studio(demo=False, flat=True)
        self.addCleanup(v.canvas.shutdown)
        self.addCleanup(v.deleteLater)
        self.addCleanup(v.hide)
        v.confirm = lambda: True
        v.show()
        for name in ("One", "Two", "Three"):
            v.add("Card", name=name)

    def drop(self, line, target, spot):
        layers = self.editor.layers
        layers.clearSelection()
        line.setSelected(True)
        place = layers.visualItemRect(target)
        event = QDropEvent(QPointF(place.center()), Qt.DropAction.MoveAction, QMimeData(), Qt.MouseButton.LeftButton,
                           Qt.KeyboardModifier.NoModifier)
        with patch.object(layers, "dropIndicatorPosition", return_value=spot):
            layers.dropEvent(event)
        QTest.qWait(20)

    def test_the_list_shows_three_planes_and_takes_drops(self):
        v, spots = self.editor, QAbstractItemView.DropIndicatorPosition
        self.assertEqual([v.layers.topLevelItem(i) for i in range(3)], [v.layers.homes[name] for name in reversed(store.PLANES)])
        self.drop(v.layers.rows[0], v.layers.homes[FRONT], spots.OnItem)
        self.assertEqual([(o["name"], o["plane"]) for o in v.doc.items], [("Two", MIDDLE), ("Three", MIDDLE), ("One", FRONT)])
        self.drop(v.layers.rows[1], v.layers.rows[0], spots.BelowItem)
        self.assertEqual([o["name"] for o in v.doc.items], ["Three", "Two", "One"])
        self.drop(v.layers.rows[0], v.layers.homes[BACK], spots.OnItem)
        self.assertEqual(v.doc.items[0]["plane"], BACK)
        for _ in range(3):
            v.history(False)
        self.assertEqual([o["name"] for o in v.doc.items], ["One", "Two", "Three"])

    def test_a_plane_is_chosen_hidden_and_faded(self):
        v = self.editor
        v.layers.clearSelection()
        v.layers.homes[MIDDLE].setSelected(True)
        self.assertEqual((v.plane, v.doc.selected), (MIDDLE, []))
        self.assertTrue(v.plane_panel.isVisible())
        v.plane_fading.doses["opacity"].number.setValue(40)
        v.plane_fading.doses["feather"].slider.setValue(20)
        self.assertEqual(v.doc.data["veils"], {MIDDLE: {**store.VEIL, "opacity": 40, "feather": 20}})
        self.assertTrue(v.plane_fading.sides.isVisible())
        v.plane_visible.setChecked(False)
        QTest.qWait(20)
        self.assertFalse(v.doc.data["planes"][MIDDLE]["visible"])
        self.assertEqual(v.layers.homes[MIDDLE].checkState(0), Qt.CheckState.Unchecked)
        v.plane_all.click()
        self.assertEqual(len(v.doc.selected), 3)
        self.assertFalse(v.plane_panel.isVisible())

    def test_a_drag_of_the_slider_is_one_step(self):
        v = self.editor
        v.doc.selected = [0, 1]
        v.action("group")
        steps, dose = len(v.doc.undo_stack), v.fading.doses["opacity"]
        dose.slider.setSliderDown(True)
        for value in (80, 60, 40):
            dose.slider.setValue(value)
        self.assertEqual(len(v.doc.undo_stack), steps)
        dose.slider.setSliderDown(False)
        self.assertEqual(len(v.doc.undo_stack), steps + 1)
        self.assertEqual(v.doc.data["veils"][v.target()]["opacity"], 40)
        v.history(False)
        self.assertEqual(v.doc.data["veils"], {})

    def test_the_settings_follow_the_target(self):
        v = self.editor
        v.doc.selected = [0]
        v.refresh()
        self.assertEqual(v.target(), v.doc.items[0]["id"])
        self.assertFalse(v.fading.doses["opacity"].isVisible())
        self.assertTrue(v.spins["opacity"].isVisibleTo(v.object_panel))
        self.assertTrue(v.fading.fold.isVisibleTo(v.object_panel))
        v.fading.doses["blur"].number.setValue(30)
        self.assertEqual(v.doc.items[0]["blur"], 30)
        v.doc.selected = [0, 1]
        v.action("group")
        self.assertEqual(v.target(), v.doc.items[0]["group"])
        self.assertFalse(v.spins["opacity"].isVisibleTo(v.object_panel))
        v.add("Cube")  # it has its own opacity, and takes neither blur nor soft edges
        self.assertFalse(v.fading.fold.isVisibleTo(v.object_panel))

    def test_a_rule_is_added_and_changed(self):
        v = self.editor
        v.on_scene.setChecked(True)
        panel = v.theme_fading.rules
        action = next(a for a in panel.menu.actions() if a.text() == language.tr("At night, from 22:00 to 7:00"))
        action.trigger()
        entry = v.doc.data["rules"][0]
        self.assertEqual((entry["target"], entry["source"]), (store.SCENE, "time.clock"))
        panel.fields["until"].setValue(6)
        panel.fields["when"].setCurrentIndex(panel.fields["when"].findData("above"))
        panel.fields["when"].activated.emit(1)
        self.assertEqual((v.doc.data["rules"][0]["until"], v.doc.data["rules"][0]["when"]), (6, "above"))
        self.assertFalse(panel.fields["until"].isVisible())
        panel.remove.click()
        self.assertEqual(v.doc.data["rules"], [])


class ThemeTests(DesktopCase):
    def test_the_opacity_of_a_theme_is_kept_with_its_other_choices(self):
        window = SceneEditor({"name": "Test", "scene": "a.atelier", "style": {"quality": "Economy", "clicks": False}}, None)
        self.addCleanup(window.deleteLater)
        window.opacity.setValue(55)
        self.assertEqual(window.theme["style"], {"quality": "Economy", "clicks": False, "opacity": 55})
        for value, wanted in ((55, 55), (5, 100), (True, 100), ("50", 100), (None, 100)):
            self.assertEqual(performance.opacity({"style": {"opacity": value}}), wanted)

    @unittest.skipUnless(shutil.which("picom"), "picom is not installed")
    def test_the_wallpaper_shows_through_a_transparent_window(self):
        self.assertFalse(composited())
        mixer = subprocess.Popen(["picom", "--backend", "xrender", "--config", "/dev/null"],
                                 env=os.environ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(mixer.wait)
        self.addCleanup(mixer.terminate)
        for _ in range(100):
            if composited():
                break
            QTest.qWait(30)
        self.assertTrue(composited())
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.X11BypassWindowManagerHint
        below = QWidget(None, flags)
        below.setStyleSheet("background:#ff8000")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        view = Canvas()
        self.addCleanup(view.hide)
        self.addCleanup(view.shutdown)
        see_through(view)
        view.setWindowFlags(flags)
        view.panel.setProperty("clean", True)
        data = {**store.empty(), "size": [916, 916], "backdrop": 0, "background": "#000000", "objects": [card("#0000ff", side=50)],
                "veils": {store.SCENE: {**store.VEIL, "opacity": 50}}}
        document = Document(data, store.Assets(folder.name))
        document.selected = []
        view.render_scene(document)
        for window in (below, view):
            self.addCleanup(window.close)
            window.setGeometry(100, 100, 480, 480)
            window.show()
            QTest.qWait(150)
        for _ in range(40):
            picture = self.qt.primaryScreen().grabWindow(0).toImage()
            if picture.pixelColor(150, 150).name() == "#ff8000" and picture.pixelColor(340, 340).blue() > 100:
                break
            QTest.qWait(50)
        self.assertEqual(picture.pixelColor(150, 150).name(), "#ff8000")
        mixed = picture.pixelColor(340, 340)
        for found, wanted in zip((mixed.red(), mixed.green(), mixed.blue()), (128, 64, 128)):
            self.assertAlmostEqual(found, wanted, delta=5)
