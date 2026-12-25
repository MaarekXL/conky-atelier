import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "atelier"))

import language
import motion
import portable
import scene_store as store
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication
from visual_editor import Studio


def scene(*kinds):
    data = store.empty()
    data["objects"] = [store.item(kind) for kind in kinds or ("Cube",)]
    return data, [obj["id"] for obj in data["objects"]]


def at(data, seconds):
    engine = motion.Motion()
    engine.step(data, 0, {})
    return engine.step(data, seconds, {})


class TimingTests(unittest.TestCase):
    def animate(self, kind, seconds, **values):
        data, (uid,) = scene()
        data["animations"] = [{**motion.animation(kind, uid), **values}]
        store.validate(data)
        return at(data, seconds)[0]

    def test_paces_start_and_end_at_the_same_place(self):
        for name, ease in motion.EASES.items():
            with self.subTest(name=name):
                self.assertAlmostEqual(ease(0), 0)
                self.assertAlmostEqual(ease(1), 1)
                steps = [ease(i / 200) for i in range(201)]
                self.assertLess(max(abs(b - a) for a, b in zip(steps, steps[1:])), 0.05)
        self.assertLess(motion.EASES["Accelerate"](0.5), 0.5)
        self.assertGreater(motion.EASES["Slow down"](0.5), 0.5)
        self.assertGreater(max(motion.EASES["Overshoot"](i / 50) for i in range(51)), 1)

    def test_direction(self):
        fade = dict(duration=2, repeat=0)
        self.assertAlmostEqual(self.animate("Fade in", 0.5, **fade)["fade"], 0.25)
        self.assertAlmostEqual(self.animate("Fade in", 0.5, direction="Backward", **fade)["fade"], 0.75)
        self.assertAlmostEqual(self.animate("Fade in", 2.5, direction="Alternate", **fade)["fade"], 0.75)
        self.assertAlmostEqual(self.animate("Spin", 1, speed=15, direction="Backward")["rz"], 270)

    def test_the_last_repetition_keeps_its_end(self):
        for direction, repeat, end in (("Forward", 1, 1), ("Backward", 1, 0), ("Alternate", 2, 0), ("Alternate", 3, 1)):
            with self.subTest(direction=direction, repeat=repeat):
                self.assertEqual(self.animate("Fade in", 90, direction=direction, repeat=repeat)["fade"], end)

    def test_an_object_waits_in_its_starting_pose(self):
        self.assertEqual(self.animate("Fade in", 1, delay=3)["fade"], 0)
        self.assertAlmostEqual(self.animate("Fade in", 4, delay=3, duration=2)["fade"], 0.5)

    def test_a_pace_never_leaves_the_range_of_a_property(self):
        for step in range(40):
            seconds = step / 10
            self.assertLessEqual(self.animate("Fade in", seconds, ease="Overshoot", repeat=0)["fade"], 1)
            self.assertLessEqual(self.animate("Glow", seconds, ease="Overshoot", high=100)["emission"], 100)
            self.assertRegex(self.animate("Color change", seconds, ease="Overshoot")["color"], "^#[0-9a-f]{6}$")


class KeyframeTests(unittest.TestCase):
    def setUp(self):
        self.data, (self.uid,) = scene()
        self.entry = {**motion.animation("Keyframes", self.uid), "ease": "Linear", "duration": 10, "keys": [
            {"at": 10, "move x": 10}, {"at": 50, "move x": 50, "turn z": 90, "scale": 200},
            {"at": 90, "emission": 80, "opacity": 0}]}
        self.data["animations"] = [self.entry]
        self.data["objects"][0]["emission"] = 20

    def test_values_between_keyframes(self):
        store.validate(self.data)
        self.assertEqual(at(self.data, 0.5)[0]["x"], 10)
        frame = at(self.data, 3)[0]
        self.assertAlmostEqual(frame["x"], 30)
        self.assertAlmostEqual(frame["rz"], 45)
        self.assertAlmostEqual(frame["k"], 1.5)
        self.assertAlmostEqual(frame["emission"], 20)
        frame = at(self.data, 7)[0]
        self.assertAlmostEqual(frame["x"], 25)
        self.assertAlmostEqual(frame["emission"], 50)
        self.assertAlmostEqual(frame["fade"], 0.5)
        self.assertEqual(at(self.data, 9.5)[0]["fade"], 0)

    def test_a_moment_leads_to_its_keyframe(self):
        self.entry["delay"] = 2
        for direction in motion.DIRECTIONS:
            self.entry["direction"] = direction
            engine = motion.Motion()
            engine.elapsed[motion.clock(self.entry)] = motion.moment(self.entry, 50)
            self.assertAlmostEqual(engine.step(self.data, 0, {})[0]["x"], 50)

    def test_strict_keyframes(self):
        good = self.entry["keys"]
        for keys in ([], good[:1], good * 5, [good[1], good[0]], [good[0], good[0]], "ab", [1, 2],
                     [{"at": 0}, {"move x": 1}], [{"at": 0}, {"at": 101}], [{"at": 0}, {"at": True}],
                     [{"at": 0}, {"at": 9, "spin z": 1}], [{"at": 0}, {"at": 9, "text": 1}],
                     [{"at": 0}, {"at": 9, "scale": 0}], [{"at": 0}, {"at": 9, "color": "#ffffff"}]):
            with self.subTest(keys=keys), self.assertRaises((ValueError, TypeError)):
                self.entry["keys"] = keys
                store.validate(self.data)
        self.entry["keys"] = good
        for changes in ({"kind": "Spin"}, {"ease": "Script"}, {"ease": []}, {"direction": ""}, {"delay": -1},
                        {"delay": 601}, {"sync": "groupe"}, {"sync": None}):
            bad = deepcopy(self.data)
            bad["animations"][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises((ValueError, TypeError)):
                store.validate(bad)

    def test_every_object_accepts_its_keyframe_properties(self):
        for kind in ("Cube", "Light", "Particles", "Text", "Gauge", "Card"):
            data, (uid,) = scene(kind)
            pose = {name: motion.PROPERTIES[name][1][1] for name in motion.keyed(kind)}
            data["animations"] = [{**motion.animation("Keyframes", uid), "keys": [{"at": 0}, {"at": 100, **pose}]}]
            store.validate(data)
            self.assertTrue(at(data, 2)[0])


class SharedClockTests(unittest.TestCase):
    def test_a_late_animation_joins_the_clock_of_the_others(self):
        data, (first, second) = scene("Cube", "Cube")
        spin = {**motion.animation("Spin", first), "speed": 6, "sync": "a" * 32}
        data["animations"] = [spin]
        engine = motion.Motion()
        engine.step(data, 0, {})
        engine.step(data, 3, {})
        data["animations"].append({**spin, "id": "b" * 32, "target": second})
        store.validate(data)
        frames = engine.step(data, 1, {})
        self.assertEqual(frames[0], frames[1])
        data["animations"][1]["delay"] = 1
        frames = engine.step(data, 1, {})
        self.assertAlmostEqual(frames[0]["rz"] - frames[1]["rz"], 36)


class FileTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.assets = store.Assets(folder.name)
        self.path = Path(folder.name) / "projet.atelier"
        image = QImage(8, 8, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = dict(name="Essai", author="Atelier", version="1.0.0", category="3D", description="")
        self.project = portable.Project.create(meta, store.DEFAULT_CAMERA, "CC0", image)

    def test_usual_animations_stay_readable_by_earlier_versions(self):
        data, (uid,) = scene()
        data["animations"] = [motion.animation("Spin", uid)]
        self.assertEqual(store.minimum(data), "1.2.9")
        self.assertFalse(motion.pack(data["animations"][0]).keys() & motion.EXTRAS.keys())
        for changes in ({"ease": "Bounce"}, {"direction": "Alternate"}, {"delay": 1}, {"sync": "a" * 32}):
            data["animations"] = [{**motion.animation("Spin", uid), **changes}]
            self.assertEqual(store.minimum(data), "1.7.0")

    def test_round_trip(self):
        data, (uid, other) = scene("Cube", "Text")
        data["animations"] = [motion.animation("Keyframes", uid), motion.animation("Spin", other),
                              {**motion.animation("Fade in", uid), "delay": 1.5, "sync": "c" * 32}]
        store.write(self.path, data, self.assets, self.project)
        self.assertEqual(store.minimum(data), "1.7.0")
        self.assertEqual(store.load(self.path, self.assets)[0], data)

    def test_too_many_keyframes_are_explained(self):
        data, (uid,) = scene()
        full = {name: 33.3 for name in motion.keyed("Cube")}
        keys = [{"at": i, **full} for i in range(motion.MAX_KEYS)]
        data["animations"] = [{**motion.animation("Keyframes", uid), "keys": keys} for _ in range(motion.MAX_ENTRIES)]
        with self.assertRaisesRegex(ValueError, "keyframes"):
            self.assets.verify(data)


class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        with patch.object(language, "current", "en"):
            self.studio = Studio()
        self.addCleanup(self.close)
        self.studio.new()
        self.panel = self.studio.animations

    def close(self):
        self.studio.saved = deepcopy(self.studio.doc.data)
        with patch.object(Studio, "confirm", return_value=True):
            self.studio.close()

    def pick(self, name):
        next(a for a in self.panel.menu.actions() if a.text() == name).trigger()

    @property
    def entries(self):
        return self.studio.doc.data["animations"]

    def test_edit_keyframes_one_by_one(self):
        self.studio.add("Cube")
        self.pick("Keyframes")
        self.panel.visit(1)
        self.assertEqual(self.studio.canvas.mode, "paused")
        self.assertAlmostEqual(self.studio.canvas.frames[0]["y"], 20)
        self.panel.marks["move x"].setValue(30)
        self.assertAlmostEqual(self.studio.canvas.frames[0]["x"], 30)
        self.panel.marks["move y"].setValue(0)
        self.assertEqual(self.entries[0]["keys"][1], {"at": 50, "move x": 30})
        self.panel.key_add.click()
        self.assertEqual((self.panel.place, self.entries[0]["keys"][2]), (2, {"at": 75, "move x": 15}))
        self.panel.marks["at"].setValue(99.95)
        self.assertLess(self.entries[0]["keys"][2]["at"], 100)
        self.panel.key_remove.click()
        self.panel.key_remove.click()
        self.assertEqual(len(self.entries[0]["keys"]), 2)
        self.assertFalse(self.panel.key_remove.isEnabled())
        for _ in range(20):
            self.panel.key_add.click()
        self.assertEqual(len(self.entries[0]["keys"]), motion.MAX_KEYS)
        self.studio.undo.click()
        self.assertEqual(len(self.entries[0]["keys"]), motion.MAX_KEYS - 1)

    def test_synchronized_objects_share_settings_and_keep_their_delay(self):
        for kind in ("Cube", "Text", "Light"):
            self.studio.add(kind)
        self.studio.doc.select([0])
        self.studio.refresh(False)
        self.pick("Spin")
        self.studio.doc.select([1, 2, 0])
        self.studio.refresh(False)
        self.panel.offset.setValue(0.5)
        self.panel.share.click()
        self.assertEqual([e["delay"] for e in self.entries], [0, 0.5])  # a light does not spin
        self.assertEqual(len({e["sync"] for e in self.entries}), 1)
        self.panel.share.click()
        self.assertEqual(len(self.entries), 2)
        self.panel.fields["speed"].setValue(77)
        self.panel.set("ease", "Bounce")
        self.assertEqual({(e["speed"], e["ease"]) for e in self.entries}, {(77, "Bounce")})
        self.panel.fields["delay"].setValue(4)
        self.assertEqual([e["delay"] for e in self.entries], [4, 0.5])
        self.panel.leave.click()
        self.panel.fields["speed"].setValue(5)
        self.assertEqual([e["speed"] for e in self.entries], [5, 77])

    def test_synchronized_keyframes_drop_what_an_object_cannot_do(self):
        self.studio.add("Text")
        self.studio.add("Cube")
        self.pick("Keyframes")
        self.studio.doc.select([0, 1])
        self.studio.refresh(False)
        self.panel.share.click()
        self.panel.visit(1)
        self.panel.marks["turn x"].setValue(45)
        keys = {e["target"]: e["keys"][1] for e in self.entries}
        text, cube = (keys[obj["id"]] for obj in self.studio.doc.items)
        self.assertEqual((text, cube), ({"at": 50, "move y": 20}, {"at": 50, "move y": 20, "turn x": 45}))

    def test_an_object_keeps_a_single_animation_of_a_kind(self):
        for _ in range(2):
            self.studio.add("Cube")
            self.pick("Spin")
        self.studio.doc.select([0, 1])
        self.studio.refresh(False)
        self.panel.fields["speed"].setValue(50)
        self.panel.share.click()
        self.assertEqual([e["speed"] for e in self.entries], [50, 50])
        self.studio.undo.click()
        self.assertEqual({e["sync"] for e in self.entries}, {""})


if __name__ == "__main__":
    unittest.main()
