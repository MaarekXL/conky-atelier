"""The keeper that replaces the systemd user services inside Flatpak."""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import library
import metrics
import portable
import sandbox
import scene_store as store
import templates
from PyQt6.QtGui import QImage
from test_gallery import Modest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from model_fixtures import fixtures

NAME = "conky-atelier-" + "a" * 32 + "-0.service"
OTHER = "conky-atelier-" + "b" * 32 + "-1.service"
NOTIFY = ("import os,socket,time; s=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM); a=os.environ['NOTIFY_SOCKET'];"
          "time.sleep(0.3); s.sendto(b'READY=1\\nSTATUS=2.5 ms per frame','\\0'+a[1:]); print('drawn',flush=True); time.sleep(60)")


def alive(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[0] != "Z"
    except OSError:
        return False


class SandboxCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.runtime = self.work / "app/x"  # the path of a socket is short
        self.runtime.mkdir(parents=True)
        for patcher in (patch.object(sandbox, "ACTIVE", True),
                        patch.dict(os.environ, XDG_RUNTIME_DIR=folder.name, FLATPAK_ID="x")):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.addCleanup(lambda: [sandbox.stop(name) for name in sandbox.active()])

    def until(self, check, seconds=5):
        deadline = time.monotonic() + seconds
        while not check():
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.02)

    def shell(self, text, name=NAME):
        sandbox.start(name, self.work, {}, ["/bin/sh", "-c", text], False)


class KeeperTests(SandboxCase):
    def test_themes_start_and_stop_separately(self):
        self.shell("echo $PWD; exec sleep 60")
        self.shell("exec sleep 60", OTHER)
        self.assertEqual(sandbox.active(), {NAME, OTHER})
        self.until(lambda: sandbox.log(NAME))
        self.assertEqual(sandbox.log(NAME), str(self.work) + "\n")
        sandbox.stop(NAME)
        self.assertEqual(sandbox.active(), {OTHER})
        sandbox.stop(NAME)  # already stopped
        self.assertEqual([path.suffix for path in self.runtime.iterdir()], [".unit"])

    def test_a_detached_program_still_belongs_to_the_theme(self):
        self.shell("setsid sh -c 'echo $$ > pid; exec sleep 60' & sleep 0.2")
        pid = self.work / "pid"
        self.until(lambda: pid.exists() and pid.read_text().strip())
        time.sleep(0.4)  # the program that started it has ended
        self.assertEqual(sandbox.active(), {NAME})
        sandbox.stop(NAME)
        self.assertFalse(alive(int(pid.read_text())))

    def test_the_log_survives_a_theme_that_ends(self):
        self.shell("echo 'conky: broken' >&2; exit 1")
        self.until(lambda: not sandbox.active())
        self.assertEqual(sandbox.log(NAME), "conky: broken\n")

    def test_a_chatty_theme_keeps_its_first_line(self):
        self.shell("echo 'created window (0x123)'; yes | head -n 200000; echo end; exec sleep 60")
        self.until(lambda: sandbox.log(NAME).endswith("end\n"))
        text = sandbox.log(NAME)
        self.assertTrue(text.startswith("created window (0x123)\n"))
        self.assertLessEqual(len(text), sandbox.LOG_HEAD + sandbox.LOG_TAIL)

    def test_the_start_waits_for_the_first_frame(self):
        begin = time.monotonic()
        sandbox.start(NAME, self.work, {}, [sys.executable, "-c", NOTIFY], True)
        self.assertGreater(time.monotonic() - begin, 0.3)
        self.assertEqual(sandbox.status(NAME), "2.5 ms per frame")
        self.assertEqual(library.frame_cost("a" * 32), 2.5)

    def test_a_theme_that_never_draws_is_an_error(self):
        with self.assertRaisesRegex(RuntimeError, "no graphics"):
            sandbox.start(NAME, self.work, {}, ["/bin/sh", "-c", "echo no graphics; exit 3"], True)
        self.assertEqual(sandbox.active(), set())

    def test_a_missing_program_is_an_error(self):
        with self.assertRaisesRegex(RuntimeError, "/nowhere/conky"):
            sandbox.start(NAME, self.work, {}, ["/nowhere/conky"], False)
        self.assertEqual(sandbox.active(), set())

    def test_a_stubborn_theme_is_killed(self):
        with patch.object(sandbox, "STOP_SECONDS", 5):
            self.shell("trap '' TERM; echo $$ > pid; while :; do sleep 1; done")
            pid = self.work / "pid"
            self.until(lambda: pid.exists() and pid.read_text().strip())
            sandbox.stop(NAME)
        self.assertEqual(sandbox.active(), set())
        self.assertFalse(alive(int(pid.read_text())))

    def test_a_keeper_that_was_killed_leaves_nothing_active(self):
        (self.runtime / ("a" * 32 + "-0.unit")).touch()
        self.assertEqual(sandbox.active(), set())
        self.shell("exec sleep 60")
        self.assertEqual(sandbox.active(), {NAME})

    def test_socket_names_fit(self):
        longest = Path("/run/user/4294967294/app/io.github.MaarekXL.ConkyAtelier") / sandbox.address(NAME).name
        self.assertLess(len(str(longest)), 107)


class ThemeTests(SandboxCase):
    def test_a_scene_runs_without_systemd(self):
        uid = "c" * 32
        with patch.object(library, "SKINS", self.work / "themes"), \
                patch.object(library, "run", side_effect=AssertionError("systemd is out of reach")):
            (library.SKINS / uid).mkdir(parents=True)
            assets = store.Assets(self.work / "assets")
            (self.work / "assets").mkdir()
            scene = templates.build("Minimal", assets, Modest())
            picture = QImage(480, 270, QImage.Format.Format_RGB32)
            picture.fill(0)
            meta = dict(name="Minimal", author="Atelier", version="1.0.0", category="2D", description="")
            project = portable.Project.create(meta, scene["camera"], templates.LICENSE, picture)
            store.write(library.SKINS / uid / "scene.atelier", scene, assets, project)
            theme = dict(name="Minimal", scene="scene.atelier", configs=["scene.atelier"], placements={}, quality="Light")
            library.ensure_theme(uid, theme)
            self.assertEqual(library.active_units(), {library.unit(uid, 0)})
            self.assertGreater(library.frame_cost(uid), 0)
            self.assertRegex(library.invocation_log(library.unit(uid, 0)), r"created window \(0x[0-9a-f]+\)")
            library.stop_theme(uid, theme)
            self.assertEqual(library.active_units(), set())


class ReadingTests(unittest.TestCase):
    def test_the_sandbox_never_passes_its_own_programs_off_as_the_computer(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, text in (("run/host/os-release", 'PRETTY_NAME="Linux Mint 22"\n'),
                               ("etc/os-release", 'PRETTY_NAME="KDE Flatpak runtime"\n'),
                               ("proc/7/stat", "7 (python3) S 1"),
                               ("proc/stat", "cpu  1 1 1 1 1 1 1 1 0 0\n"), ("proc/self/mounts", "/dev/sda1 /etc ext4 ro 0 0\n")):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text)
            reader = metrics.Sampler(root)
            self.assertEqual(reader.system_name(), "KDE Flatpak runtime")
            reader.boxed = True
            self.assertEqual(reader.system_name(), "Linux Mint 22")
            self.assertEqual(reader.mounts(), {})
            self.assertIsNone(reader.process_count())
            self.assertIsNone(reader.process_cpu())
            self.assertIsNone(reader.system_failed())
            self.assertIsNone(reader.system_updates())
            self.assertGreater(reader.disk_free(), 0)
        with patch.object(sandbox, "ACTIVE", True):
            self.assertTrue(metrics.Sampler().boxed)


class PortalFileTests(SandboxCase):
    def test_projects_are_saved_where_a_folder_cannot_be_created(self):
        """The file portal shares one document: files can be created next to it, folders cannot."""
        frame = QImage(8, 8, QImage.Format.Format_RGB32)
        frame.fill(0x336699)
        meta = dict(name="Partage", author="Atelier", version="1.0.0", category="3D", description="")
        project = portable.Project.create(meta, store.DEFAULT_CAMERA, "test", frame)
        scene = store.empty()
        scene["objects"].append(store.item("Cube"))
        model = fixtures(self.work) / "logo.glb"
        assets = store.Assets(self.work)
        document = self.work / "doc"
        document.mkdir()
        path = document / "Partage.atelier"
        mkdir = os.mkdir

        def refuse(folder, *rest, **more):
            if document in Path(folder).parents:
                raise PermissionError(1, "Operation not permitted", str(folder))
            mkdir(folder, *rest, **more)

        writers = (lambda: store.write(path, scene, assets, project, overwrite=True),
                   lambda: project.write(path, model, overwrite=True))
        with patch("os.mkdir", refuse):
            for write in writers:
                write()
                saved = path.read_bytes()
                with patch("os.replace", side_effect=OSError("disk")), self.assertRaises(OSError):
                    write()
                self.assertEqual(path.read_bytes(), saved)
                self.assertEqual(list(document.iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
