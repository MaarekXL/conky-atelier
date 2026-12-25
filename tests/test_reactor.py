"""Reactor tests use the packaged renderer in a separate X11 process."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QRect
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication

from editor import Editor
import library as lib
import sandbox
import studio


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.theme = dict(design=studio.REACTOR, name=studio.REACTOR, configs=["Reactor.qml"],
                          style=studio.defaults(studio.REACTOR), placements={})

    def test_existing_library_gains_one_theme_without_changing_desktop(self):
        state = dict(version=2, themes={"mine": dict(name="Mine", placements={})},
                     active=["mine"], fixed=["mine"], profiles={"Work": {"mine": {"placements": {}}}},
                     language="fr", mode="last", profile="Work")
        old = deepcopy(state)
        studio.migrate(state, Path("."))
        studio.migrate(state, Path("."))
        self.assertEqual(len(state["themes"]), 2)
        self.assertEqual(state["version"], 3)
        for key in old.keys()-{"version", "themes"}:
            self.assertEqual(state[key], old[key])
        self.assertEqual(state["themes"]["mine"], old["themes"]["mine"])

    def test_reactor_service_is_not_a_conky_config(self):
        self.theme["placements"]["Reactor.qml"] = ["bottom_left", 30, 20]
        with patch.object(sandbox, "ACTIVE", False), patch.object(lib, "run") as call:
            lib.start_part("test", self.theme, 0)
        cmd = call.call_args.args
        self.assertIn("--property=Type=notify", cmd)
        self.assertEqual(cmd[-2:], ("/usr/bin/python3", str(studio.RENDERER)))
        self.assertIn('--setenv=CONKY_ATELIER_PLACEMENT=["bottom_left", 30, 20]', cmd)

    def test_editor_options_survive_profile_switch(self):
        self.app = QApplication.instance() or QApplication([])
        editor = Editor(self.theme, None)
        editor.rates.setCurrentIndex(editor.rates.findData(0))
        editor.particles.setChecked(False)
        editor.spins["scale"].setValue(80)
        state = dict(themes={"r": editor.theme}, active=["r"])
        state["profiles"] = {"Still": studio.snapshot(state)}
        editor.reject()
        state["themes"]["r"] = self.theme
        restored = studio.with_profile(state, "Still")
        env = studio.environment(restored["themes"]["r"])
        opts = json.loads(env["CONKY_ATELIER_REACTOR"])
        self.assertEqual(env["CONKY_ATELIER_SCALE"], "80")
        self.assertEqual(opts["fps"], 0)
        self.assertFalse(opts["particles"])
        self.assertEqual(self.theme["style"]["fps"], 24)

    @unittest.skipUnless(os.getenv("DISPLAY"), "Run under Xvfb to check OpenGL")
    def test_real_render_with_shaders(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "preview.png"
            env = {**os.environ, **studio.environment(self.theme), "CONKY_ATELIER_PREVIEW": str(out),
                   "QT_QPA_PLATFORM": "xcb", "QT_SCALE_FACTOR": "1"}
            proc = subprocess.run(["/usr/bin/python3", str(studio.RENDERER)], env=env,
                                  capture_output=True, text=True, timeout=15)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn("Failed to compile", proc.stderr)
            img = QImage(str(out))
            self.assertEqual((img.width(), img.height()), (382, 566))
            # The plasma core is surrounded by bright turquoise metal rails.
            self.assertGreater(img.pixelColor(191, 226).red(), 190)
            rail = [img.pixelColor(x, y) for x in range(50, 332, 2) for y in range(92, 361, 2)]
            self.assertGreater(sum(c.green() > 185 and c.red() < 130 for c in rail), 90)


@unittest.skipUnless(os.getenv("DISPLAY"), "Run under Xvfb to check Qt Quick 3D")
class SceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from reactor import Reactor
        cls.qt = QApplication.instance() or QApplication([])
        cls.renderer = Reactor

    def test_anchor_calculation(self):
        from reactor import position
        area = QRect(50, 30, 1000, 800)
        self.assertEqual(position(area, 382, 566, "bottom_right", 12, 14), (656, 250))
        self.assertEqual(position(area, 382, 566, "middle_middle", 0, 0), (359, 147))

    def test_cpu_uses_deltas_and_ignores_stale_readings(self):
        from reactor import cpu_percent
        self.assertEqual(cpu_percent((10, 4), (110, 64)), 40)
        self.assertEqual(cpu_percent((10, 4), (10, 4)), 0)

    def test_animation_reacts_to_load_and_limits_battery_rate(self):
        import reactor
        settings = json.loads(studio.environment(dict(design=studio.REACTOR))["CONKY_ATELIER_REACTOR"])
        view = self.renderer(settings, demo=True)
        self.addCleanup(view.deleteLater)
        view.history = []
        view.previous = (1000, 300)
        with patch.object(reactor, "cpu_sample", return_value=(1100, 330)), \
                patch.object(studio, "power_source", return_value="battery"):
            view.update_stats()
        self.assertEqual(view.panel.property("cpu"), 70)
        self.assertEqual(view.tick.interval(), 100)
        self.assertEqual(view.sample.interval(), 3000)
        view.tick.stop()
        view.sample.stop()
        with patch.object(reactor.time, "monotonic", return_value=1.1):
            view.last = 1
            view.animate()
            fast = view.angle
            view.panel.setProperty("cpu", 0)
            view.last = 1
            view.animate()
            self.assertLess(view.angle-fast, fast)
