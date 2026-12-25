"""Themes on two screens. xrandr makes the second one on the virtual display."""

import json
import os
import shutil
import subprocess
import sys
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import blocks
import library as lib
import performance
import placement
import portable
import scene_store as store
import screens
import studio
from desktop import ROOT, DesktopCase
from PyQt6.QtCore import QObject, QSize, QTimer
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication, QWidget


def screen(name, maker="", model="", serial="", size=(1920, 1080), ratio=1.0):
    return SimpleNamespace(name=lambda: name, manufacturer=lambda: maker, model=lambda: model, serialNumber=lambda: serial,
                           size=lambda: QSize(*size), devicePixelRatio=lambda: ratio)


class ChoiceTests(unittest.TestCase):
    def test_a_monitor_is_found_again(self):
        laptop, dell = screen("eDP-1", "BOE"), screen("DP-1", "Dell", "U2720Q", "A1")
        choice = screens.saved(dell)
        self.assertIs(screens.find(choice, [laptop, dell]), dell)
        moved = screen("DP-3", "Dell", "U2720Q", "A1")
        other = screen("DP-1", "LG", "27GL")
        self.assertIs(screens.find(choice, [laptop, moved]), moved)  # another socket of the dock
        self.assertIs(screens.find(choice, [laptop, moved, other]), moved)
        self.assertIs(screens.find(choice, [laptop, other]), other)  # another monitor in the same place
        self.assertIsNone(screens.find(choice, [laptop]))
        self.assertIsNone(screens.find(None, [laptop]))
        # Two identical monitors without a serial number only differ by their socket.
        twins = [screen("DP-1", "Dell", "U2720Q"), screen("DP-2", "Dell", "U2720Q")]
        self.assertIs(screens.find(screens.saved(twins[1]), twins), twins[1])
        silent = [screen("HDMI-1"), screen("HDMI-2")]
        self.assertIsNone(screens.find(["DP-1", ""], silent))

    def test_the_choice_stays_in_the_style_of_the_theme(self):
        theme = dict(style=dict(quality="Smooth"))
        screens.keep(theme, ["DP-1", "Dell"])
        self.assertEqual(theme["style"], dict(quality="Smooth", screen=["DP-1", "Dell"]))
        self.assertEqual(screens.chosen(theme), ["DP-1", "Dell"])
        screens.keep(theme, None)
        self.assertEqual(theme["style"], dict(quality="Smooth"))
        for wrong in ("DP-1", [], ["DP-1"], [1, 2], ["", ""], {}):
            self.assertIsNone(screens.chosen(dict(style=dict(screen=wrong))))
        self.assertIsNone(screens.chosen({}))

    def test_a_change_during_the_loading_is_not_forgotten(self):
        app = QApplication.instance() or QApplication([])
        view = QObject()
        with patch.object(screens, "SETTLE", 20):
            follower = screens.Follower(view, app)
        follower.place = ("elsewhere", (0, 0, 1, 1))
        follower.wait()
        end = time.monotonic() + 0.2
        while time.monotonic() < end:
            app.processEvents()  # the scene loads, and exit does nothing yet
        QTimer.singleShot(3000, app.quit)
        self.assertEqual(app.exec(), screens.AGAIN)
        follower.timer.stop()

    def test_the_real_size_is_named(self):
        self.assertEqual(screens.describe(screen("DP-1", "Dell", "U2720Q", size=(2560, 1440), ratio=1.5)), "DP-1 · U2720Q · 3840 × 2160")
        self.assertEqual(screens.describe(screen("HDMI-1")), "HDMI-1 · 1920 × 1080")

    def test_the_renderer_receives_the_screen(self):
        scene = dict(scene="a.atelier", configs=["scene.atelier"], placements={}, style=dict(screen=["DP-1", "Dell"]))
        reactor = dict(design=studio.REACTOR, configs=["Reactor.qml"], placements={},
                       style={**studio.defaults(studio.REACTOR), "screen": ["DP-1", "Dell"]})
        for theme in (scene, reactor):
            for wanted in (True, False):
                with patch("library.run") as run, patch("library.sandbox.ACTIVE", False):
                    lib.start_part("mine", theme, 0)
                self.assertEqual('--setenv=CONKY_ATELIER_SCREEN=["DP-1", "Dell"]' in run.call_args.args, wanted)
                screens.keep(theme, None)


@unittest.skipUnless(shutil.which("xrandr") and os.getenv("DISPLAY"), "xrandr and a display are needed")
class TwoScreenTests(DesktopCase):
    """The left part of the virtual display is the main screen, the right part the second one."""

    def setUp(self):
        super().setUp()
        size = self.qt.primaryScreen().virtualGeometry()
        self.addCleanup(self.wait, lambda: self.qt.primaryScreen().geometry() == size)
        self.half, self.high = size.width() // 2, size.height()
        output = subprocess.run(["xrandr", "--query"], capture_output=True, text=True, check=True).stdout
        self.output = next(line.split()[0] for line in output.splitlines() if " connected" in line)
        self.plug("LEFT", 0, self.output)
        self.addCleanup(self.unplug, "LEFT")
        self.plug("RIGHT", self.half)
        self.addCleanup(self.unplug, "RIGHT")
        self.wait(lambda: [s.name() for s in self.qt.screens()] and {s.name() for s in self.qt.screens()} == {"LEFT", "RIGHT"})

    def plug(self, name, left, output="none"):
        star = "*" if name == "LEFT" else ""
        subprocess.run(["xrandr", "--setmonitor", star + name, f"{self.half}/200x{self.high}/200+{left}+0", output], check=True,
                       capture_output=True)

    def unplug(self, name):
        subprocess.run(["xrandr", "--delmonitor", name], capture_output=True)

    def wait(self, ready, seconds=8):
        end = time.monotonic() + seconds
        while not ready():
            self.assertLess(time.monotonic(), end, [s.name() for s in self.qt.screens()])
            QApplication.processEvents()
            time.sleep(0.05)

    def scene(self):
        scene = blocks.dashboard("Tiles", "Night", "Sans", ["Clock"])
        image = QImage(8, 8, QImage.Format.Format_RGB32)
        image.fill(0)
        path = self.work / "clock.atelier"
        meta = dict(name="Clock", author="Atelier", version="1.0.0", category="2D", description="")
        store.write(path, scene, store.Assets(self.work), portable.Project.create(meta, scene["camera"], "CC0", image))
        return path

    def start(self, script, *arguments, choice=None, place=("top_right", 30, 40), **variables):
        env = dict(os.environ, CONKY_ATELIER_PLACEMENT=json.dumps(place), LIBGL_ALWAYS_SOFTWARE="1", **variables)
        env[screens.VARIABLE] = json.dumps(choice)
        process = subprocess.Popen([sys.executable, str(ROOT / "atelier" / script), *map(str, arguments)], env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

        def stop():
            process.terminate()
            process.wait(10)
            process.stdout.close()

        self.addCleanup(stop)
        for line in process.stdout:
            if "created window" in line:
                return int(line.split("(")[1].split(")")[0], 16)
        self.fail("The theme did not start")

    def test_a_scene_goes_to_its_screen_and_follows_it(self):
        window = self.start("scene_player.py", self.scene(), choice=["RIGHT", ""])
        link = performance.Screen()
        self.addCleanup(link.close)
        _, _, wide, _ = link.rect(window)
        right, left = 2 * self.half - 30 - wide, self.half - 30 - wide
        self.assertEqual(link.rect(window)[:2], (right, 40))
        self.unplug("RIGHT")
        self.wait(lambda: link.rect(window)[:2] == (left, 40))
        self.plug("RIGHT", self.half)
        self.wait(lambda: link.rect(window)[:2] == (right, 40))

    def test_without_a_choice_the_main_screen_is_used(self):
        link = performance.Screen()
        self.addCleanup(link.close)
        path = self.scene()
        for choice in (None, ["HDMI-9", "Gone"]):
            x, y, wide, _ = link.rect(self.start("scene_player.py", path, choice=choice))
            self.assertEqual((x, y), (self.half - 30 - wide, 40))

    def test_reactor_goes_to_its_screen(self):
        theme = dict(design=studio.REACTOR, style=studio.defaults(studio.REACTOR))
        window = self.start("reactor.py", choice=["RIGHT", ""], place=("bottom_left", 20, 10), **studio.environment(theme))
        link = performance.Screen()
        self.addCleanup(link.close)
        x, y, _, high = link.rect(window)
        self.assertEqual((x, y), (self.half + 20, self.high - 10 - high))

    def test_the_library_offers_and_keeps_the_screen(self):
        window = self.manager()
        window.activate_scene(self.scene())
        uid = window.selected()
        theme = lambda: window.state["themes"][uid]
        shown = lambda: lib.window_rect(uid, 0)
        first = shown()
        self.assertLess(first[0], self.half)

        def answer(act):
            def play(dialog):
                act(dialog)
                return dialog.result()
            with patch.object(placement.Placement, "exec", play):
                window.place()

        def pick(name):
            def act(dialog):
                rows = [dialog.screens.itemText(i) for i in range(dialog.screens.count())]
                self.assertEqual(len(rows), 3, rows)
                dialog.screens.setCurrentIndex(next(i for i, row in enumerate(rows) if row.startswith(name)))
                dialog.apply_grid()
            return act

        answer(pick("RIGHT"))
        self.assertEqual(theme()["style"]["screen"], ["RIGHT", ""])
        self.assertEqual(shown(), (first[0] + self.half, *first[1:]))  # the same corner of the other screen
        self.assertEqual(lib.load()["themes"][uid]["style"]["screen"], ["RIGHT", ""])
        # An unplugged screen stays chosen.
        self.unplug("RIGHT")
        self.wait(lambda: len(self.qt.screens()) == 1)

        def look(dialog):
            self.assertTrue(dialog.screens.currentText().startswith("RIGHT · "))
            self.assertEqual(dialog.screens.currentData(), ["RIGHT", ""])
            dialog.reject()

        answer(look)
        self.plug("RIGHT", self.half)
        self.wait(lambda: len(self.qt.screens()) == 2)
        # A failure brings back the place and the screen.
        before = json.dumps(theme(), sort_keys=True)
        real, calls = lib.ensure_theme, []

        def fail_once(*args):
            calls.append(args)
            if len(calls) == 1:
                raise RuntimeError("no")
            real(*args)

        with patch("library.ensure_theme", fail_once), self.assertRaises(RuntimeError):
            answer(pick("LEFT"))
        self.assertEqual(json.dumps(theme(), sort_keys=True), before)
        self.assertGreaterEqual(shown()[0], self.half)
        answer(lambda dialog: dialog.restore())
        self.assertNotIn("screen", theme()["style"])
        self.assertLess(shown()[0], self.half)
        self.assertEqual(self.errors, [])

    def test_dragging_to_another_screen_chooses_it(self):
        theme = dict(name="Clock", scene="a", configs=["scene.atelier"], placements={}, style={})
        with patch("library.active_units", return_value=[lib.unit("mine", 0)]):
            parent = QWidget()  # the window that hides during the move
            self.addCleanup(parent.close)
            for start, left, wanted in ((None, self.half + 50, ["RIGHT", ""]), (["RIGHT", ""], self.half + 50, ["RIGHT", ""]),
                                        (["RIGHT", ""], 60, None), (["LEFT", ""], 60, ["LEFT", ""])):
                screens.keep(theme, start)
                dialog = placement.Placement("mine", theme, 0, parent)

                def drop(overlay, left=left):
                    overlay.box.moveTo(left, 70)
                    return True

                with patch("library.window_rect", return_value=(5, 5, 100, 80)), patch.object(placement.DragBox, "exec", drop):
                    dialog.drag()
                self.assertEqual(dialog.result_screen, wanted)
                self.assertEqual(dialog.result_place, ["top_left", 50 if left > self.half else 60, 70])

    def test_classic_themes_keep_their_own_setting(self):
        parent = QWidget()
        dialog = placement.Placement("old", dict(configs=["conky.conf"], placements={}), 0, parent)
        self.assertIsNone(dialog.screens)
        dialog.apply_grid()


if __name__ == "__main__":
    unittest.main()
