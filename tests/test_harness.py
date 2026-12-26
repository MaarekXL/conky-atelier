"""Regression tests for the development loop. No Git or Docker needed in CI."""
import importlib.util
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("harness", ROOT / "tools/atelier_harness.py")
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


class HarnessTests(unittest.TestCase):
    def test_scoped_renderers_and_new_tests(self):
        self.assertEqual(harness.select(["atelier/Reactor.qml", "README.md"]),
                         ["test_performance.py", "test_reactor.py", "test_screens.py", "test_wayland.py"])
        self.assertEqual(harness.select(["atelier/ModelView.qml"]),
                         ["test_models.py", "test_portable.py", "test_visual_editor.py"])
        self.assertEqual(harness.select(["atelier/Studio.qml"]),
                         ["test_dashboard.py", "test_effects.py", "test_fading.py", "test_moving.py", "test_performance.py", "test_shaders.py",
                          "test_studio_2d.py", "test_styles.py", "test_visual_editor.py"])
        self.assertEqual(harness.select(["atelier/motion.py"]),
                         ["test_clicks.py", "test_community.py", "test_dashboard.py", "test_desktop_scene.py", "test_effects.py", "test_fading.py",
                          "test_fonts.py", "test_gallery.py", "test_keyframes.py", "test_language.py", "test_motion.py", "test_moving.py",
                          "test_performance.py", "test_shaders.py", "test_studio_2d.py", "test_styles.py",
                          "test_visual_editor.py", "test_wallpaper.py", "test_weather.py"])
        self.assertEqual(harness.select(["docs/guide.md"]), ["test_language.py"])
        self.assertEqual(harness.select(["dashboard.lua"]), ["test_studio.py"])
        self.assertEqual(harness.select(["tests/test_regressions.py"]), ["test_regressions.py"])
        self.assertEqual(harness.select(["materiel.lua", "atelier/plasma.frag"]),
                         ["test_performance.py", "test_reactor.py", "test_screens.py", "test_studio.py", "test_wayland.py"])

    def test_shared_unknown_and_missing_files_run_all(self):
        for files in (None, [], ["README.md"], ["atelier/editor.py", "atelier/Reactor.qml"],
                      ["tests/test_deleted.py"], ["atelier/new.py"], ["packaging/control"]):
            self.assertEqual(harness.select(files), [harness.ALL])

    def test_changed_files_include_untracked_and_both_sides_of_rename(self):
        with tempfile.TemporaryDirectory() as repo:
            root = Path(repo)
            (root / ".git").mkdir()
            results = ["topic", "sha", "ancestor", "old\0new\0", "new\0other file\0"]
            with patch.object(harness, "ROOT", root), patch("shutil.which", return_value="git"), \
                    patch.object(harness, "git", side_effect=results) as git:
                self.assertEqual(harness.changes("main"), ("topic", ["new", "old", "other file"]))
                git.assert_any_call("diff", "--no-renames", "--name-only", "-z", "ancestor", "--")

    def test_private_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            with patch.dict(os.environ, {"DISPLAY": ":1", "DBUS_SESSION_BUS_ADDRESS": "real",
                                         "WAYLAND_DISPLAY": "wayland-0", "XAUTHORITY": "real"}):
                env = harness.environment(home, ROOT / "atelier")
            for key in ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY"):
                self.assertNotIn(key, env)
            self.assertIn(folder, env["DBUS_SESSION_BUS_ADDRESS"])
            for key in ("HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_RUNTIME_DIR", "TMPDIR"):
                self.assertTrue(Path(env[key]).is_relative_to(home))
                self.assertEqual(Path(env[key]).stat().st_mode & 0o077, 0)

    def test_empty_skipped_and_failed_suites_are_not_successes(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            (work / "tests").mkdir()
            env = harness.environment(work, ROOT / "atelier")
            for action, expected in (("", None), ("self.skipTest('missing')", 1), ("self.fail()", 0)):
                source = "import unittest\nclass Example(unittest.TestCase):\n"
                (work / "tests/test_demo.py").write_text(source + "    def test_one(self): " + (action or "pass"))
                result = subprocess.run([harness.PYTHON, str(ROOT / "tools/run_tests.py"), folder,
                                         "" if action else "does_not_exist", harness.ALL],
                                        cwd=work, env=env, capture_output=True, timeout=10)
                self.assertNotEqual(result.returncode, 0)
                if expected is not None:
                    data = json.loads((work / "tests.json").read_text())
                    self.assertEqual(data["skipped"], expected)
                    self.assertEqual(data["problems"], ["test_demo.Example.test_one"])
                    self.assertEqual(data["suites"], {"test_demo": 1})
                else:
                    self.assertIn(b"Aucun test", result.stderr)

    def test_package_check_covers_every_domain(self):
        found = {path.stem: 1 for path in (ROOT / "tests").glob("test_*.py")}
        self.assertEqual(harness.coverage(found).keys(), {"Import", "Rendu", "Sauvegarde", "Compatibilité"})
        for suites in ({**found, "test_upgrade": 0}, {k: v for k, v in found.items() if k != "test_models"}, {}):
            with self.assertRaisesRegex(ValueError, "suites absentes"):
                harness.coverage(suites)

    def test_versions_agree(self):
        code = re.search('^VERSION = "(.+)"$', (ROOT / "atelier/portable.py").read_text(), re.M)[1]
        self.assertEqual(harness.version(), code + "-1")

    def test_package_names_its_page_and_its_license(self):
        control = (ROOT / "packaging/control").read_text()
        page = re.search(r"^Homepage: (\S+)$", control, re.M)[1]
        rights = (ROOT / "packaging/copyright").read_text()
        self.assertIn(f"Source: {page}\n", rights)
        self.assertIn("License: GPL-3.0-or-later\n", rights)
        for readme in ROOT.glob("README*.md"):
            self.assertIn(page + "/releases", readme.read_text())
        import templates
        self.assertIn(f"{len(templates.TEMPLATES)} models", control)

    def test_timeout_stops_process(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(subprocess.TimeoutExpired):
                harness.execute(["/bin/sleep", "10"], {}, Path(folder) / "log", 0.1)

    def test_shipped_fan_matches_its_generator(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(subprocess.check_output([str(ROOT / "harness"), "fixtures", "--out", folder],
                                                text=True, timeout=10).strip())
            self.assertEqual((root / "Turbine.glb").read_bytes(),
                             (ROOT / "atelier/examples/Ventilateur.glb").read_bytes())

    def test_model_fixtures_embed_or_resolve_the_same_assets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(subprocess.check_output([str(ROOT / "harness"), "fixtures", "--out", folder],
                                                text=True, timeout=10).strip())
            glb = (root / "logo.glb").read_bytes()
            self.assertEqual(struct.unpack_from("<4sII", glb), (b"glTF", 2, len(glb)))
            size, kind = struct.unpack_from("<I4s", glb, 12)
            self.assertEqual((kind, size % 4), (b"JSON", 0))
            model = json.loads(glb[20:20+size])
            length, kind = struct.unpack_from("<I4s", glb, 20+size)
            binary = glb[28+size:]
            self.assertEqual((kind, length, length % 4), (b"BIN\0", len(binary), 0))
            self.assertNotIn("uri", model["buffers"][0])
            view = model["bufferViews"][model["images"][0]["bufferView"]]
            start = view["byteOffset"]
            for case in ("external", "missing-texture"):
                base = root / case
                source = json.loads((base / "logo.gltf").read_text())
                self.assertEqual(binary[:start], (base / source["buffers"][0]["uri"]).read_bytes())
                image = base / source["images"][0]["uri"]
                if case == "external":
                    self.assertEqual(binary[start:start+view["byteLength"]], image.read_bytes())
                else:
                    self.assertFalse(image.exists())
