"""Choosing between layer-shell and X11, then the renderers on real Wayland desktops without a screen."""

import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import library
import portable
import sandbox
import scene_store as store
import studio
import templates
import wayland
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication
from test_gallery import Modest

READY = all(map(shutil.which, ("sway", "grim", "weston"))) and wayland.helper()
WIDE, HIGH = 1280, 720
BACK = 0x335577


def announce(name):
    raw = name.encode() + b"\0"
    body = struct.pack("=II", 1, len(raw)) + raw.ljust((len(raw) + 3) // 4 * 4, b"\0") + struct.pack("=I", 1)
    return struct.pack("=IHH", 2, 0, 8 + len(body)) + body


class ChoiceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def desktop(self, *pieces):
        """A desktop that answers with the given bytes. Returns its socket."""
        path = self.folder / "wayland-7"
        server = socket.socket(socket.AF_UNIX)
        self.addCleanup(server.close)
        server.bind(str(path))
        server.listen()

        def answer():
            link, _ = server.accept()
            with link:
                self.request = link.recv(24, socket.MSG_WAITALL)
                for piece in pieces:
                    link.sendall(piece)
                    time.sleep(0.01)

        thread = threading.Thread(target=answer, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        return path

    def test_protocols_are_read_across_packets(self):
        data = announce("wl_compositor") + announce(wayland.PROTOCOL) + struct.pack("=IHHI", 3, 0, 12, 1)
        path = self.desktop(data[:5], data[5:41], data[41:])
        self.assertEqual(wayland.protocols(path), {"wl_compositor", wayland.PROTOCOL})
        self.assertEqual(self.request, struct.pack("=IHHI", 1, 1, 12, 2) + struct.pack("=IHHI", 1, 0, 12, 3))

    def test_a_broken_desktop_does_not_block(self):
        with self.assertRaises(OSError):
            wayland.protocols(self.desktop(struct.pack("=IHH", 2, 0, 4)))
        with self.assertRaises(OSError):
            wayland.protocols(self.folder / "absent")

    def choice(self, helper=True, found=(wayland.PROTOCOL,), **variables):
        with patch.dict(os.environ, variables, clear=True), patch("wayland.helper", return_value=helper), \
                patch("wayland.protocols", side_effect=found if isinstance(found, OSError) else None,
                      return_value=set(found) if not isinstance(found, OSError) else None):
            return wayland.choose(), os.getenv("QT_QPA_PLATFORM")

    def test_x11_is_kept_unless_layers_are_available(self):
        both = dict(WAYLAND_DISPLAY="wayland-0", DISPLAY=":0")
        self.assertEqual(self.choice(DISPLAY=":0"), (False, None))
        self.assertEqual(self.choice(**both), (True, "wayland"))
        self.assertEqual(self.choice(helper=False, **both), (False, "xcb"))
        self.assertEqual(self.choice(found=("wl_compositor",), **both), (False, "xcb"))
        self.assertEqual(self.choice(found=OSError("gone"), **both), (False, "xcb"))
        self.assertEqual(self.choice(found=(), WAYLAND_DISPLAY="wayland-0"), (False, None))
        self.assertEqual(self.choice(QT_QPA_PLATFORM="xcb", **both), (False, "xcb"))

    def test_edges_and_margins(self):
        top, bottom, left, right = (wayland.EDGES[side] for side in ("top", "bottom", "left", "right"))
        for place, wanted in ((("top_right", 32, 40), (top | right, (0, 40, 32, 0))),
                              (("bottom_left", 5, 6), (bottom | left, (5, 0, 0, 6))),
                              (("middle_middle", 0, 0), (0, (0, 0, 0, 0))),
                              (("top_middle", -8, 3), (top | left, (92, 3, 0, 0)))):
            with self.subTest(place):
                self.assertEqual(wayland.edges(*place, (200, 100)), wanted)

    def test_the_session_reaches_the_renderer(self):
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-9"}), patch.object(sandbox, "ACTIVE", False), \
                patch("library.run") as run:
            library.start_part("a" * 32, dict(scene="scene.atelier", configs=["scene.atelier"], placements={}, quality="Standard"), 0)
        self.assertIn("--setenv=WAYLAND_DISPLAY=wayland-9", run.call_args[0])


class Pointer:
    """A mouse for a desktop that has none (zwlr_virtual_pointer_manager_v1)."""

    def __init__(self, path):
        self.link = socket.socket(socket.AF_UNIX)
        self.link.settimeout(5)
        self.link.connect(str(path))
        self.send(1, 1, struct.pack("=I", 2))  # the registry is object 2
        self.send(1, 0, struct.pack("=I", 3))
        name, data = b"zwlr_virtual_pointer_manager_v1\0", b""
        while name not in data:
            data += self.link.recv(4096)
        key = struct.unpack_from("=I", data, data.index(name) - 8)[0]
        self.send(2, 0, struct.pack("=II", key, len(name)) + name.ljust((len(name) + 3) // 4 * 4, b"\0") + struct.pack("=II", 1, 4))
        self.send(4, 0, struct.pack("=II", 0, 5))  # the pointer is object 5
        time.sleep(0.5)  # the applications learn that there is a mouse

    def send(self, target, request, data=b""):
        self.link.sendall(struct.pack("=IHH", target, request, 8 + len(data)) + data)

    def click(self, x, y):
        self.send(5, 1, struct.pack("=IIIII", 1, x, y, WIDE, HIGH))
        self.send(5, 4)
        time.sleep(0.3)
        for state in (1, 0):
            self.send(5, 2, struct.pack("=III", 2, 0x110, state))
            self.send(5, 4)
            time.sleep(0.1)


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        assets = store.Assets(tempfile.mkdtemp(dir=folder.name))
        scene = templates.build("Glass", assets, Modest())
        image = QImage(64, 48, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = dict(name="Glass", author="Atelier", version="1.0.0", category="2D", description="")
        cls.scene, cls.size = cls.folder / "scene.atelier", store.window(scene["size"], WIDE, HIGH)
        store.write(cls.scene, scene, assets, portable.Project.create(meta, scene["camera"], "CC0", image))

    def start(self, command, **variables):
        """Start a program of the session and stop it at the end."""
        env = {key: value for key, value in os.environ.items()
               if key not in ("DISPLAY", "WAYLAND_DISPLAY", "QT_QPA_PLATFORM", "SWAYSOCK")}
        env.update(XDG_RUNTIME_DIR=str(self.run_dir), LIBGL_ALWAYS_SOFTWARE="1", **variables)
        process = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        def stop():
            process.terminate()
            try:
                process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()

        self.addCleanup(stop)
        return process

    def desktop(self, command, **variables):
        self.run_dir = Path(tempfile.mkdtemp(dir=self.folder))
        self.start(command, **variables)
        end = time.monotonic() + 10
        while time.monotonic() < end:
            found = [p for p in self.run_dir.glob("wayland-*") if p.is_socket()]
            if found:
                return found[0].name
            time.sleep(0.05)
        self.fail("The Wayland desktop did not start")

    def sway(self):
        config = self.folder / "sway.conf"
        config.write_text(f"output HEADLESS-1 resolution {WIDE}x{HIGH} bg #{BACK:06x} solid_color\nxwayland disable\n")
        return self.desktop(["sway", "--unsupported-gpu", "-c", str(config)], WLR_BACKENDS="headless",
                            WLR_LIBINPUT_NO_DEVICES="1", WLR_RENDERER="pixman")

    def renderer(self, display, script, place, *arguments, **variables):
        process = self.start([sys.executable, str(Path(wayland.__file__).with_name(script)), *arguments],
                             WAYLAND_DISPLAY=display, CONKY_ATELIER_PLACEMENT=json.dumps(place), **variables)
        for line in process.stdout:
            if "created window" in line:
                return process
        self.fail(f"{script} stopped with {process.wait()}")

    def area(self, display):
        """The rectangle that differs from the background: left, top, right, bottom."""
        time.sleep(0.6)
        shot = self.folder / "screen.png"
        subprocess.run(["grim", str(shot)], check=True, timeout=10,
                       env=dict(os.environ, XDG_RUNTIME_DIR=str(self.run_dir), WAYLAND_DISPLAY=display))
        image = QImage(str(shot))
        self.assertEqual((image.width(), image.height()), (WIDE, HIGH))
        points = [(x, y) for x in range(0, WIDE, 2) for y in range(0, HIGH, 2) if image.pixel(x, y) & 0xFFFFFF != BACK]
        self.assertTrue(points, "Nothing was drawn")
        xs, ys = zip(*points)
        return min(xs), min(ys), max(xs), max(ys)

    def test_a_scene_takes_its_place_on_the_desktop(self):
        display = self.sway()
        wide, high = self.size
        for place, left, top in ((("top_right", 32, 40), WIDE - 32 - wide, 40), (("bottom_left", 10, 20), 10, HIGH - 20 - high),
                                 (("middle_middle", 0, 0), (WIDE - wide) / 2, (HIGH - high) / 2),
                                 (("middle_middle", 60, -30), (WIDE - wide) / 2 + 60, (HIGH - high) / 2 - 30)):
            with self.subTest(place):
                process = self.renderer(display, "scene_player.py", place, str(self.scene))
                found = self.area(display)
                for seen, wanted in zip(found, (left, top, left + wide, top + high)):
                    self.assertAlmostEqual(seen, wanted, delta=4)
                process.terminate()
                self.assertEqual(process.wait(10), 0)

    def test_plasma_keeps_the_scene_when_it_shows_the_desktop(self):
        """KWin only spares the surfaces that carry this name."""
        process = self.start([sys.executable, str(Path(wayland.__file__).with_name("scene_player.py")), str(self.scene)],
                             WAYLAND_DISPLAY=self.sway(), WAYLAND_DEBUG="client")
        asked = next(line for line in process.stdout if "get_layer_surface" in line)
        self.assertIn('"desktop"', asked)

    def test_a_scene_follows_its_screen(self):
        config = self.folder / "two.conf"
        config.write_text("xwayland disable\n" + "".join(
            f"output HEADLESS-{i} resolution {WIDE}x{HIGH} position {(i - 1) * WIDE} 0 bg #{BACK:06x} solid_color\n" for i in (1, 2, 3)))
        display = self.desktop(["sway", "--unsupported-gpu", "-c", str(config)], WLR_BACKENDS="headless", WLR_HEADLESS_OUTPUTS="2",
                               WLR_LIBINPUT_NO_DEVICES="1", WLR_RENDERER="pixman")
        env = dict(os.environ, XDG_RUNTIME_DIR=str(self.run_dir), WAYLAND_DISPLAY=display)
        shot = self.folder / "output.png"

        def drawn(output):
            subprocess.run(["grim", "-o", output, str(shot)], check=True, timeout=10, env=env)
            image = QImage(str(shot))
            return any(image.pixel(x, y) & 0xFFFFFF != BACK for x in range(0, WIDE, 6) for y in range(0, HIGH, 6))

        def wait(output):
            end = time.monotonic() + 20
            while not drawn(output):
                self.assertLess(time.monotonic(), end, output)
                time.sleep(0.3)

        def sway(*command):
            address = next(self.run_dir.glob("sway-ipc.*.sock"))
            subprocess.run(["swaymsg", *command], check=True, timeout=10, capture_output=True, env=dict(env, SWAYSOCK=str(address)))

        for script, arguments, variables in (("scene_player.py", [str(self.scene)], {}),
                                             ("reactor.py", [], studio.environment(dict(design=studio.REACTOR)))):
            with self.subTest(script):
                process = self.renderer(display, script, ("top_right", 32, 40), *arguments,
                                        CONKY_ATELIER_SCREEN='["HEADLESS-2", ""]', **variables)
                wait("HEADLESS-2")
                self.assertFalse(drawn("HEADLESS-1"))
                sway("output", "HEADLESS-2", "disable")  # its screen goes away for the applications
                wait("HEADLESS-1")
                self.assertIsNone(process.poll())
                sway("output", "HEADLESS-2", "enable")
                wait("HEADLESS-2")
                self.assertFalse(drawn("HEADLESS-1"))
                process.terminate()
                process.wait(10)
                time.sleep(0.5)

    def test_applications_stay_above_the_scene(self):
        display = self.sway()
        self.renderer(display, "scene_player.py", ("top_right", 32, 40), str(self.scene))
        self.area(display)
        alone = QImage(str(self.folder / "screen.png"))
        self.start(["weston-simple-shm"], WAYLAND_DISPLAY=display)
        left, top, right, bottom = self.area(display)
        # A tiled application gets the whole screen, and hides the scene.
        self.assertTrue(left < 30 and top < 30 and right > WIDE - 30 and bottom > HIGH - 30)
        both = QImage(str(self.folder / "screen.png"))
        points = [(x, y) for x in range(WIDE - 30 - self.size[0], WIDE - 34, 9) for y in range(42, 38 + self.size[1], 9)]
        self.assertGreater(sum(alone.pixel(*p) != both.pixel(*p) for p in points), 0.95 * len(points))

    def test_reactor_takes_its_place_on_the_desktop(self):
        display = self.sway()
        self.renderer(display, "reactor.py", ("top_left", 12, 16),
                      **studio.environment(dict(design=studio.REACTOR)))
        left, top, right, bottom = self.area(display)
        self.assertTrue(12 <= left < 120 and 16 <= top < 160 and right <= 12 + 384 and bottom <= 16 + 568, (left, top, right, bottom))

    def test_clicks_reach_the_buttons_and_pass_through_the_rest(self):
        display = self.sway()
        shims = self.run_dir / "bin"
        shims.mkdir()
        with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "tools"), *sys.path]), \
                patch.dict(os.environ, ATELIER_FAKE_UNITS=str(shims)):
            import fake_session
        for name in fake_session.COMMANDS:
            (shims / name).symlink_to(Path(fake_session.__file__).resolve())
        variables = dict(PATH=f"{shims}:{os.environ['PATH']}", ATELIER_FAKE_UNITS=str(shims))
        # The second scene covers the first one. Its small button is in the middle.
        for action, side in (("folder:trash", 1.5), ("folder:computer", 0.4)):
            scene = store.empty()
            scene["objects"] = [store.item("Card", sx=side, sy=side, action=action)]
            path = self.run_dir / (action[7:] + ".atelier")
            assets = store.Assets(tempfile.mkdtemp(dir=self.folder))
            store.write(path, scene, assets, store.load(self.scene, assets)[1])
            self.renderer(display, "scene_player.py", ("middle_middle", 0, 0), str(path), **variables)
        time.sleep(1)
        pointer = Pointer(self.run_dir / display)
        self.addCleanup(pointer.link.close)
        log = shims / "clicks.log"
        for x, wanted in ((WIDE // 2, "computer:///"), (WIDE // 2 + 80, "trash:///")):
            log.unlink(missing_ok=True)
            pointer.click(x, HIGH // 2)
            end = time.monotonic() + 5
            while not log.exists() and time.monotonic() < end:
                time.sleep(0.05)
            time.sleep(0.2)
            self.assertEqual(log.read_text() if log.exists() else "", f"gio open {wanted}\n")

    def test_a_desktop_without_layers_still_shows_the_scene(self):
        display = self.desktop(["weston", "--backend=headless", "--renderer=pixman", "--socket=wayland-w",
                                f"--width={WIDE}", f"--height={HIGH}"])
        with patch.dict(os.environ, {"XDG_RUNTIME_DIR": str(self.run_dir)}):
            self.assertNotIn(wayland.PROTOCOL, wayland.protocols(self.run_dir / display))
        self.assertIsNone(self.renderer(display, "scene_player.py", ("top_right", 0, 0), str(self.scene)).poll())


if not READY and not os.getenv("ATELIER_WAYLAND"):
    del DesktopTests  # the package check sets ATELIER_WAYLAND and installs sway, weston and grim


if __name__ == "__main__":
    unittest.main()
