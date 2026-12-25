"""Rendering quality, frame cost and fullscreen pause on the virtual desktop."""

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import model_import
import motion
import performance
import scene_store as store
from PyQt6.QtCore import QBuffer, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QWidget
from reactor import Reactor, desktop_window, place
from scene_canvas import Canvas
from visual_editor import Studio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from model_fixtures import fixtures


def picture(width, height, kind="PNG"):
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(0x44AA66)
    out = QBuffer()
    out.open(QBuffer.OpenModeFlag.WriteOnly)
    image.save(out, kind)
    return bytes(out.data())


class Document:
    current = -1

    def __init__(self, folder, *objects):
        self.assets = store.Assets(folder)
        self.data = store.empty()
        self.data["objects"].extend(objects)


class PerformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def canvas(self, document):
        view = Canvas()
        self.addCleanup(view.deleteLater)
        self.addCleanup(view.shutdown)
        view.resize(230, 262)
        view.panel.setProperty("clean", True)
        view.render_scene(document)
        view.show()
        view.grabFramebuffer()
        return view

    @staticmethod
    def frames(view, milliseconds):
        count = []
        window = view.quickWindow()
        window.afterRendering.connect(lambda: count.append(1))
        QTest.qWait(milliseconds)
        window.afterRendering.disconnect()
        return len(count)

    def wait(self, condition, seconds=5):
        end = time.monotonic() + seconds
        while not condition() and time.monotonic() < end:
            QTest.qWait(20)
        self.assertTrue(condition())

    def test_quality_follows_the_measured_cost(self):
        for cost, wanted, expected in ((2, "Ultra", "Ultra"), (20, "Ultra", "Smooth"), (30, "Smooth", "Balanced"),
                                       (40, "Balanced", "Economy"), (90, "Ultra", "Still"), (90, "Still", "Still"),
                                       (2, "Economy", "Economy")):
            self.assertEqual(performance.fitting(cost, wanted), expected)
        self.assertEqual([performance.frame_rate(fps, True) for fps in (0, 5, 60)], [0, 5, 10])
        self.assertEqual(performance.frame_rate(60, False), 60)
        self.assertEqual(performance.selected({}), "Balanced")
        self.assertEqual(performance.selected({"style": {"quality": "unknown"}}), "Balanced")

    def test_textures_are_reduced_without_changing_the_model(self):
        for kind in ("PNG", "JPG"):
            reduced = performance.smaller(picture(64, 32, kind), 16)
            image = QImage.fromData(reduced, kind)
            self.assertEqual((image.width(), image.height()), (16, 8))
            self.assertIsNone(performance.smaller(picture(16, 8, kind), 16))
        fixtures(self.work)
        source = next(path for path in sorted(self.work.rglob("*.gltf")) if "images" in path.read_text())
        glb = self.work / "copy.glb"
        before = model_import.prepare(source, glb)
        doc, payload = model_import.decode(glb.read_bytes(), True)
        view = doc["bufferViews"][doc["images"][0]["bufferView"]]
        # Enlarge the fixture picture so that there is something to reduce.
        parts = [bytes(payload[v.get("byteOffset", 0):][:v["byteLength"]]) for v in doc["bufferViews"]]
        parts[doc["bufferViews"].index(view)] = picture(600, 300)
        blob = bytearray()
        for item, part in zip(doc["bufferViews"], parts):
            item.update(byteOffset=model_import.append(blob, part), byteLength=len(part))
        doc["images"][0]["mimeType"] = "image/png"
        doc["buffers"] = [{"byteLength": len(blob)}]
        glb.write_bytes(model_import.pack(doc, blob))
        performance.shrink(glb, 512)
        after = model_import.prepare(glb, self.work / "checked.glb", standalone=True)
        self.assertEqual((after.triangles, after.animations), (before.triangles, before.animations))
        doc, payload = model_import.decode(glb.read_bytes(), True)
        view = doc["bufferViews"][doc["images"][0]["bufferView"]]
        image = QImage.fromData(bytes(payload[view["byteOffset"]:][:view["byteLength"]]))
        self.assertEqual((image.width(), image.height()), (512, 256))
        unchanged = glb.read_bytes()
        performance.shrink(glb, 512)
        self.assertEqual(glb.read_bytes(), unchanged)

    def test_quality_sets_frame_rate_and_detail(self):
        document = Document(self.work, store.item("Cube"), store.item("Particles"))
        document.data["animations"].append(motion.animation("Spin", document.data["objects"][0]["id"]))
        with patch("studio.power_source", return_value="ac"):
            view = self.canvas(document)
            view.set_quality("Economy")
            self.assertEqual([view.panel.property(k) for k in ("samples", "shadowsAllowed", "particleCount")],
                             [1, False, 16])
            view.play("playing")
            QTest.qWait(300)
            self.assertIn(self.frames(view, 1500), range(9, 18))
            view.set_quality("Smooth")
            self.assertEqual(view.animation.interval(), 33)
            view.measured({}, True)
            self.assertEqual(view.animation.interval(), 100)

    def test_still_quality_updates_values_without_movement(self):
        gauge, cube = store.item("Gauge"), store.item("Cube")
        document = Document(self.work, gauge, cube)
        document.data["animations"].append(motion.animation("Spin", cube["id"]))
        document.data["bindings"] += [motion.binding("memory.used", gauge["id"], "value"),
                                      motion.binding("cpu.load", cube["id"], "spin z")]
        with patch("metrics.Sampler.sample", return_value={"memory.used": 40, "cpu.load": 100}):
            view = self.canvas(document)
            view.set_quality("Still")
            view.play("playing")
            self.wait(lambda: view.frames and view.frames[0].get("value") == 40)
            view.measure.wait()
            QApplication.processEvents()
        self.assertFalse(view.animation.isActive())
        self.assertEqual(view.frames[1], {})
        view.measured({"memory.used": 75, "cpu.load": 100}, False)
        self.assertEqual(view.frames[0]["value"], 75)  # no transition
        self.assertEqual(view.frames[1], {})

    def test_the_window_suits_the_desktop(self):
        """Without this, the theme goes under the icons of MATE, or is black and disappears on KDE."""
        kinds = Qt.WidgetAttribute
        for desktop, kind in (("X-Cinnamon", "Desktop"), ("ubuntu:GNOME", "Desktop"), ("XFCE", "Desktop"),
                              ("MATE", "Dock"), ("KDE", "Normal"), ("", "Desktop")):
            with self.subTest(desktop), patch.dict(os.environ, XDG_CURRENT_DESKTOP=desktop):
                self.assertEqual(performance.desktop_kind(), kind)
                view = QWidget()
                self.addCleanup(view.close)
                desktop_window(view)
                self.assertEqual(view.testAttribute(kinds.WA_X11NetWmWindowTypeDesktop), kind == "Desktop")
                self.assertEqual(view.testAttribute(kinds.WA_X11NetWmWindowTypeDock), kind == "Dock")
                self.assertEqual(bool(view.companion), kind == "Normal")
                if view.companion:  # on Wayland it showed as a white square, with an entry in the taskbar
                    with patch("reactor.QGuiApplication.platformName", return_value="wayland"):
                        desktop_window(other := QWidget())
                    self.addCleanup(other.close)
                    self.assertIsNone(other.companion)
                if view.companion:
                    self.addCleanup(view.companion.close)
                    place(view, self.qt, lambda area: (40, 30))
                    view.show()
                    self.qt.processEvents()
                    screen = performance.Screen()
                    self.addCleanup(screen.close)
                    states = screen.values(int(view.winId()), "_NET_WM_STATE")
                    for name in ("SKIP_TASKBAR", "SKIP_PAGER", "BELOW"):
                        self.assertIn(screen.atom("_NET_WM_STATE_" + name), states)

    def test_a_theme_waits_for_the_x11_server_of_wayland(self):
        began = time.monotonic()
        performance.wake_x11()
        self.assertLess(time.monotonic() - began, 0.1)  # an X11 session is ready
        with patch.dict(os.environ, XDG_SESSION_TYPE="wayland"):
            began = time.monotonic()
            performance.wake_x11(0.3)
            self.assertGreaterEqual(time.monotonic() - began, 0.3)  # no window manager: it gives up
            self.addCleanup(subprocess.run, ["xprop", "-root", "-remove", "_NET_SUPPORTING_WM_CHECK"])
            window = QWidget()
            window.setWindowTitle("Manager")
            self.addCleanup(window.deleteLater)
            late = subprocess.Popen(["sh", "-c", "sleep 0.4; xprop -root -f _NET_SUPPORTING_WM_CHECK 32x "
                                     f"-set _NET_SUPPORTING_WM_CHECK {int(window.winId())}"])
            began = time.monotonic()
            performance.wake_x11(20)
            self.assertLess(time.monotonic() - began, 15)
            self.assertEqual(late.wait(), 0)
            with patch.dict(os.environ, DISPLAY=":987"):
                performance.wake_x11()  # no server at all

    def test_fullscreen_window_is_detected(self):
        screen = performance.Screen()
        self.addCleanup(screen.close)
        view = QWidget()
        view.setGeometry(40, 50, 200, 100)
        view.show()
        other = QWidget()
        other.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        other.setGeometry(0, 0, 640, 480)
        other.show()
        QTest.qWait(80)
        own, cover = int(view.winId()), int(other.winId())
        self.assertEqual(screen.rect(own), (40, 50, 200, 100))

        def set_property(window, name, kind, value):
            target = ["-root"] if window is None else ["-id", str(window)]
            form = "32a" if kind == "ATOM" else "32c"
            subprocess.run(["xprop", *target, "-f", name, form, "-set", name, value], check=True)

        subprocess.run(["xprop", "-root", "-f", "_NET_CLIENT_LIST", "32x", "-set", "_NET_CLIENT_LIST",
                        f"{own:#x},{cover:#x}"], check=True)
        self.addCleanup(subprocess.run, ["xprop", "-root", "-remove", "_NET_CLIENT_LIST"])
        self.addCleanup(subprocess.run, ["xprop", "-root", "-remove", "_NET_CURRENT_DESKTOP"])
        self.assertFalse(screen.covered(own))
        set_property(cover, "_NET_WM_STATE", "ATOM", "_NET_WM_STATE_FULLSCREEN")
        self.assertTrue(screen.covered(own))
        set_property(None, "_NET_CURRENT_DESKTOP", "CARDINAL", "0")
        set_property(cover, "_NET_WM_DESKTOP", "CARDINAL", "1")
        self.assertFalse(screen.covered(own))  # on another workspace
        set_property(cover, "_NET_WM_DESKTOP", "CARDINAL", "4294967295")
        self.assertTrue(screen.covered(own))
        view.move(600, 50)
        QTest.qWait(60)
        self.assertFalse(screen.covered(own))  # partly visible
        view.move(40, 50)
        watch = performance.FullscreenWatch(view)
        seen = []
        watch.changed.connect(seen.append)
        QTest.qWait(60)
        watch.check()
        watch.check()
        both = [screen.atom("_NET_WM_STATE_" + name) for name in ("FULLSCREEN", "HIDDEN")]
        subprocess.run(["xprop", "-id", str(cover), "-f", "_NET_WM_STATE", "32x", "-set", "_NET_WM_STATE",
                        "{:#x},{:#x}".format(*both)], check=True)
        self.assertEqual(screen.values(cover, "_NET_WM_STATE"), both)  # minimized
        watch.check()
        self.assertEqual(seen, [True, False])
        watch.screen.close()
        watch.timer.stop()
        # A window that disappears between two requests is ignored.
        subprocess.run(["xprop", "-root", "-f", "_NET_CLIENT_LIST", "32x", "-set", "_NET_CLIENT_LIST",
                        "0x7fffff0"], check=True)
        self.assertFalse(screen.covered(own))
        self.assertIsNone(screen.rect(0x7FFFFF0))

    def test_hidden_scene_and_reactor_stop_drawing(self):
        document = Document(self.work, store.item("Cube"))
        cube = document.data["objects"][0]["id"]
        document.data["animations"].append(motion.animation("Spin", cube))
        document.data["bindings"].append(motion.binding("cpu.load", cube, "scale"))
        reactor = Reactor({"fps": 24, "acInterval": 1, "batteryInterval": 1})
        self.addCleanup(reactor.deleteLater)
        reactor.show()
        view = self.canvas(document)
        view.play("playing")
        self.wait(view.animation.isActive)
        for item, timers in ((view, (view.animation, view.sampling)), (reactor, (reactor.tick, reactor.sample))):
            item.suspend(True)
            view.measure.wait()
            if item is reactor:
                item.update_stats()  # the second sample of a Reactor hidden at startup
            else:
                item.measured({}, True)  # a reading that was already on its way
            self.assertFalse(any(timer.isActive() for timer in timers))
            # The first frames of a process are slow and may still be queued. Then nothing is drawn.
            self.assertTrue(any(self.frames(item, 400) == 0 for _ in range(5)))
            self.assertLessEqual(self.frames(item, 600), 1)  # at most the clock of a new minute
            item.suspend(False)
            self.assertTrue(all(timer.isActive() for timer in timers))
            self.assertGreater(self.frames(item, 500), 2)
        reactor.suspend(True)

    def test_studio_reports_models_too_heavy_for_the_quality(self):
        editor = Studio(demo=False)
        self.addCleanup(editor.deleteLater)
        editor.show()
        editor.import_model(fixtures(self.work) / "Turbine.glb")
        key = editor.doc.items[0]["model"]
        self.assertIn("first frame", editor.advice.text())
        self.assertNotIn("triangles", editor.advice.text())
        editor.doc.assets.stats[key] = model_import.Model(10, 400_000, (), (), ("KHR_materials_clearcoat",))
        editor.refresh()
        self.assertIn("KHR_materials_clearcoat", editor.advice.text())
        self.assertNotIn("triangles", editor.advice.text())
        editor.quality.setCurrentIndex(editor.quality.findData("Ultra"))
        self.assertIn("400,000 triangles", editor.advice.text())
        editor.doc.items[0]["visible"] = False
        editor.refresh()
        self.assertFalse(editor.advice.isVisible())
        editor.doc.items[0]["visible"] = True
        editor.test_desktop()
        self.assertEqual(editor.preview.findChild(Canvas).quality, performance.QUALITIES["Ultra"])
        editor.preview.close()
        editor.saved = editor.doc.data
        editor.close()


if __name__ == "__main__":
    unittest.main()
