"""Open the desktop and the projects of the real earlier packages with the current version."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import language
import library as lib
import blocks
import google_fonts
import motion
import portable
import scene_store as store
import studio
from desktop import ROOT, DesktopCase
from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication

sys.path.insert(0, str(ROOT / "tools"))
from model_fixtures import fixtures

CONFIG = """conky.config = {{
    out_to_x = true, own_window = true, own_window_type = 'desktop', double_buffer = true,
    own_window_title = 'Conky Atelier · {title}', alignment = '{side}', gap_x = 5, gap_y = 5,
    minimum_width = 120, minimum_height = 40, update_interval = 1, {extra}
}}
conky.text = [[{title}]]
"""
CLASSIC = "Tableau de bord Conky"


def unpack(version, folder):
    """The code of a published package."""
    code = folder / version
    subprocess.run(["dpkg-deb", "-x", str(ROOT / f"packages/conky-atelier_{version}-1_all.deb"), str(code)], check=True)
    return code / "usr/share/conky-atelier"


def run(code, tool, *args):
    return subprocess.run(["/usr/bin/python3", "-B", str(ROOT / "tools" / tool), *map(str, args)],
                          env={**os.environ, "PYTHONPATH": str(code)}, capture_output=True, text=True, timeout=60)


class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])  # some models draw texts

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        samples = fixtures(self.work)
        self.sources = samples / "Turbine.glb", next(samples.rglob("*.png"))
        self.path = self.work / "projet.atelier"
        (self.work / "assets").mkdir()
        self.assets = store.Assets(self.work / "assets")

    def earlier(self, version, action, *args):
        result = run(unpack(version, self.work), "earlier_project.py", action, self.path, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_scene_saved_by_1_2_8_opens_unchanged(self):
        saved = self.earlier("1.2.8", "scene", *self.sources)
        scene, project, imported = store.load(self.path, self.assets)
        self.assertFalse(imported)
        self.assertEqual({key: store.pack(scene)[key] for key in saved}, saved)
        self.assertEqual((scene["animations"], scene["bindings"]), ([], []))
        self.assertEqual((project.meta["name"], project.license), ("Ancien projet", "CC0"))
        self.assertEqual({obj["kind"] for obj in scene["objects"]}, set(store.KINDS) - {"Card", "Dial", "Shader"})

    def test_model_saved_by_1_2_7_opens_in_the_viewer_and_the_studio(self):
        saved = self.earlier("1.2.7", "model", self.sources[0])
        project, model = portable.load(self.path, self.work / "aperçu.glb")
        self.assertEqual((project.object_id, project.camera), (saved["object"], saved["camera"]))
        self.assertGreater(model.triangles, 1000)
        scene, project, imported = store.load(self.path, self.assets)
        self.assertTrue(imported)
        self.assertEqual((scene["objects"][0]["id"], scene["camera"]), (saved["object"], saved["camera"]))

    def test_1_2_8_opens_a_still_scene_and_refuses_an_animated_one(self):
        import earlier_project

        earlier_project.main("scene", self.path, *self.sources)
        scene, project, _ = store.load(self.path, self.assets)
        self.assertEqual(self.earlier("1.2.8", "open")["objects"], store.pack(scene)["objects"])
        scene["animations"] = [motion.animation("Spin", scene["objects"][0]["id"])]
        store.write(self.path, scene, self.assets, project, overwrite=True)
        result = run(self.work / "1.2.8/usr/share/conky-atelier", "earlier_project.py", "open", self.path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Unsupported .atelier version", result.stderr)


    def test_1_3_0_opens_its_links_and_refuses_the_new_measurements(self):
        import earlier_project

        earlier_project.main("scene", self.path, *self.sources)
        scene, project, _ = store.load(self.path, self.assets)
        target = scene["objects"][0]["id"]
        scene["bindings"] = [motion.binding("cpu.load", target, "scale")]
        store.write(self.path, scene, self.assets, project, overwrite=True)
        self.assertEqual(self.earlier("1.3.0", "open")["bindings"], scene["bindings"])
        scene["bindings"].append(motion.binding("cpu.load:0", target, "opacity"))
        store.write(self.path, scene, self.assets, project, overwrite=True)
        result = run(self.work / "1.3.0/usr/share/conky-atelier", "earlier_project.py", "open", self.path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Unsupported .atelier version", result.stderr)


    def test_1_3_1_opens_usual_scenes_and_refuses_dashboards(self):
        import earlier_project

        earlier_project.main("scene", self.path, *self.sources)
        scene, project, _ = store.load(self.path, self.assets)
        store.write(self.path, scene, self.assets, project, overwrite=True)
        self.assertEqual(self.earlier("1.3.1", "open")["objects"], store.pack(scene)["objects"])
        dashboard = blocks.dashboard("Tiles", "Night", "Sans", list(blocks.BLOCKS))
        store.write(self.path, dashboard, self.assets, project, overwrite=True)
        result = run(self.work / "1.3.1/usr/share/conky-atelier", "earlier_project.py", "open", self.path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Unsupported .atelier version", result.stderr)

    def as_read(self, scene, *absent):
        """The scene without the fields that an earlier version does not know."""
        known = [{key: value for key, value in obj.items() if key not in ("locked", "pixels", "action", *absent, *store.MOVING, *store.FADING)}
                 for obj in scene["objects"]]
        later = ("groups", "backdrop", "planes", "veils", "rules", "typeface")
        return {**{key: value for key, value in scene.items() if key not in later}, "objects": known,
                "animations": list(map(motion.pack, scene["animations"]))}

    def test_1_6_0_opens_a_styled_dashboard_and_refuses_movement(self):
        code = unpack("1.6.0", self.work)
        image = QImage(64, 48, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = dict(name="Tableau", author="Atelier", version="1.0.0", category="3D", description="")
        project = portable.Project.create(meta, store.DEFAULT_CAMERA, "CC0", image)
        scene = blocks.dashboard("Tiles", "Night", "Sans", ["Clock", "Processor", "Weather"], looks={"Gauge": "Needle"})
        store.write(self.path, scene, self.assets, project, overwrite=True)
        result = run(code, "earlier_project.py", "open", self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), self.as_read(scene))
        scene["objects"].append(store.item("Text", scroll=20))
        store.write(self.path, scene, self.assets, project, overwrite=True)
        result = run(code, "earlier_project.py", "open", self.path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Unsupported .atelier version", result.stderr)

    def test_1_7_0_opens_its_scenes_and_refuses_shaders(self):
        code = unpack("1.7.0", self.work)
        image = QImage(64, 48, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = dict(name="Fond", author="Atelier", version="1.0.0", category="3D", description="")
        project = portable.Project.create(meta, store.DEFAULT_CAMERA, "CC0", image)
        scene = {**store.starter(), "objects": [store.item("Text", scroll=20), store.item("Bar", style="Gel")],
                 "animations": [], "bindings": []}
        store.write(self.path, scene, self.assets, project, overwrite=True)
        result = run(code, "earlier_project.py", "open", self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        for obj in (store.item("Shader"), store.item("Bar", style="Hearts")):
            with self.subTest(obj["kind"]):
                store.write(self.path, {**scene, "objects": [obj]}, self.assets, project, overwrite=True)
                result = run(code, "earlier_project.py", "open", self.path)
                self.assertEqual(result.returncode, 1)
                self.assertIn("Unsupported .atelier version", result.stderr)

    def test_1_3_2_opens_usual_models_and_refuses_the_new_styles(self):
        import templates

        from test_gallery import COMPUTERS

        image = QImage(64, 48, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = dict(name="Modèle", author="Atelier", version="1.0.0", category="3D", description="")
        code, opened = unpack("1.3.2", self.work), []
        for name in templates.TEMPLATES:
            with self.subTest(name):
                scene = templates.build(name, self.assets, COMPUTERS["complete"])
                path = self.work / f"{name}.atelier"
                store.write(path, scene, self.assets, portable.Project.create(meta, scene["camera"], templates.LICENSE, image))
                result = run(code, "earlier_project.py", "open", path)
                if portable.version(store.minimum(scene)) >= (1, 6, 0):
                    self.assertEqual(result.returncode, 1)
                    # Earlier versions count the files of the archive before they read its version.
                    many = len(self.assets.verify(scene)) > store.FORMER_ASSETS
                    self.assertIn("Invalid or incomplete" if many else "Unsupported .atelier version", result.stderr)
                    continue
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), self.as_read(scene, "style", "number"))
                opened.append(name)
        # These use no new setting: neither a style, the name of a group nor a plane.
        deep = [name for name, model in templates.TEMPLATES.items() if model.kind == "3D"]
        self.assertEqual(opened, ["Minimal", "Terminal", "Sidebar", "Streams", *deep])

    def test_1_8_0_opens_a_dashboard_and_refuses_named_groups(self):
        code = unpack("1.8.0", self.work)
        image = QImage(64, 48, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = dict(name="Tableau", author="Atelier", version="1.0.0", category="2D", description="")
        project = portable.Project.create(meta, store.DEFAULT_CAMERA, "CC0", image)
        scene = blocks.dashboard("Tiles", "Night", "Sans", [name for name in blocks.BLOCKS if name != "Music"])
        store.write(self.path, scene, self.assets, project, overwrite=True)
        result = run(code, "earlier_project.py", "open", self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        for change in ({"groups": {scene["objects"][0]["group"]: "Clock"}},
                       {"objects": [store.item("Card", style="Raised")], "bindings": [], "animations": []}):
            with self.subTest(list(change)[0]):
                store.write(self.path, {**scene, **change}, self.assets, project, overwrite=True)
                result = run(code, "earlier_project.py", "open", self.path)
                self.assertEqual(result.returncode, 1)
                self.assertIn("Unsupported .atelier version", result.stderr)


    def test_1_9_0_opens_a_group_and_refuses_a_button(self):
        code = unpack("1.9.0", self.work)
        image = QImage(64, 48, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = dict(name="Bouton", author="Atelier", version="1.0.0", category="2D", description="")
        project = portable.Project.create(meta, store.DEFAULT_CAMERA, "CC0", image)
        group = "a" * 32
        scene = {**store.empty(), "objects": [store.item("Card", group=group)], "groups": {group: "Clock"}}
        for action, wanted in (("", 0), ("folder:home", 1)):
            with self.subTest(action):
                scene["objects"][0]["action"] = action
                store.write(self.path, scene, self.assets, project, overwrite=True)
                result = run(code, "earlier_project.py", "open", self.path)
                self.assertEqual(result.returncode, wanted, result.stderr)
                self.assertIn("Unsupported .atelier version" if wanted else "", result.stderr)

    def test_1_12_0_opens_a_rule_and_refuses_a_font_or_a_new_measurement(self):
        code = unpack("1.12.0", self.work)
        image = QImage(64, 48, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = dict(name="Police", author="Atelier", version="1.0.0", category="2D", description="")
        project = portable.Project.create(meta, store.DEFAULT_CAMERA, "CC0", image)
        scene = {**store.empty(), "objects": [store.item("Gauge", plane="Foreground")]}
        letters = Path(store.__file__).with_name("Pixel.ttf").read_bytes()
        font = self.assets.add_font(google_fonts.Font("Example", "ofl", "", (letters,)))
        link = motion.binding("cpu.power", scene["objects"][0]["id"], "value")
        for change, accepted in (({}, True), ({"typeface": font}, False), ({"bindings": [link]}, False)):
            with self.subTest(list(change)):
                store.write(self.path, {**scene, **change}, self.assets, project, overwrite=True)
                result = run(code, "earlier_project.py", "open", self.path)
                self.assertEqual(result.returncode, 0 if accepted else 1, result.stderr)
                if not accepted:
                    self.assertRegex(result.stderr, "Unsupported .atelier version|Invalid or incomplete")

    def test_1_10_0_opens_a_button_and_refuses_a_plane(self):
        code = unpack("1.10.0", self.work)
        image = QImage(64, 48, QImage.Format.Format_RGB32)
        image.fill(0)
        meta = dict(name="Plan", author="Atelier", version="1.0.0", category="2D", description="")
        project = portable.Project.create(meta, store.DEFAULT_CAMERA, "CC0", image)
        scene = {**store.empty(), "objects": [store.item("Card", action="folder:home")]}
        for plane, wanted in (("Middle", 0), ("Foreground", 1)):
            with self.subTest(plane):
                scene["objects"][0]["plane"] = plane
                store.write(self.path, scene, self.assets, project, overwrite=True)
                result = run(code, "earlier_project.py", "open", self.path)
                self.assertEqual(result.returncode, wanted, result.stderr)
                self.assertIn("Unsupported .atelier version" if wanted else "", result.stderr)


class UpgradeTests(DesktopCase):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(studio, "power_source", return_value=None))
        self.enterContext(patch.object(language, "current", language.current))

    def earlier(self, version):
        """Personalise the desktop of an earlier version and leave its themes running."""
        folder = self.work / "Import"
        folder.mkdir()
        (folder / "conky.conf").write_text(CONFIG.format(title="Import", side="top_right", extra=""))
        archive = self.work / "Forge.zip"
        hook = "lua_load = '/old/visuals.lua',\n    lua_draw_hook_pre = 'conky_main_visuals',"
        # ConkyForge writes one option per line.
        with zipfile.ZipFile(archive, "w") as export:
            export.writestr("conky_anim.conf", CONFIG.format(title="Forge", side="top_right", extra="\n    " + hook + "\n"))
            export.writestr("conky_datos.conf", CONFIG.format(title="Forge data", side="top_right", extra=""))
            export.writestr("visuals.lua", "function conky_main_visuals() end\n")
        code = unpack(version, self.work)
        result = run(code, "earlier_desktop.py", folder, archive)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((code / "metric_picker.py").exists())
        return json.loads(lib.STATE.read_text())

    @staticmethod
    def files():
        return {str(p.relative_to(lib.SKINS)): p.read_bytes() for p in lib.SKINS.rglob("*") if p.is_file()}

    @staticmethod
    def processes():
        import fake_session
        with patch.object(fake_session, "UNITS", Path(os.environ["ATELIER_FAKE_UNITS"])):
            return fake_session.running()

    def test_upgrade_from_1_2_5_keeps_settings_and_replaces_themes(self):
        self.upgrade("1.2.5")

    def test_upgrade_from_1_2_8_keeps_settings_and_replaces_themes(self):
        self.upgrade("1.2.8")

    def test_upgrade_from_1_3_0_keeps_settings_and_replaces_themes(self):
        self.upgrade("1.3.0")

    def upgrade(self, version):
        saved, files, running = self.earlier(version), self.files(), self.processes()
        group = [CLASSIC, "Conky Atelier · Forge", "Conky Atelier · Forge data", "Conky Atelier · Import"]
        self.assertEqual(sorted(self.titles()), sorted(group))
        blue, conky, forge = saved["active"]
        places = {uid: lib.window_rect(uid, 0) for uid in saved["active"]}
        self.assertEqual(len(set(places.values())), 3)

        # The manager restarts: nothing moves on the desktop.
        window = self.manager()
        self.assertEqual(self.state, saved)
        self.assertEqual(json.loads(lib.STATE.read_text()), saved)
        self.assertEqual(self.files(), files)
        self.assertEqual(self.processes(), running)
        language.select(self.state["language"])
        self.assertEqual(language.current, "fr")

        # Next sign-in: the fixed selection starts, with its positions.
        self.stop_all()
        window.restore(session=True)
        self.assertEqual(window.displayed, {blue, forge})
        self.assertEqual(sorted(self.titles()), sorted(group[:3]))
        self.assertEqual({uid: lib.window_rect(uid, 0) for uid in (blue, forge)},
                         {uid: places[uid] for uid in (blue, forge)})

        # Every theme replaces the previous one. A Forge theme has two layers.
        for uid, theme in saved["themes"].items():
            with self.subTest(theme=theme["name"]):
                window.activate(uid)
                self.assertEqual(self.errors, [])
                self.assertEqual(self.state["active"], [uid])
                self.assertEqual(lib.active_units(), {lib.unit(uid, i) for i in range(len(theme["configs"]))})
                expected = {forge: group[1:3], conky: group[3:]}.get(uid, [CLASSIC])
                if theme.get("design") == studio.REACTOR:
                    expected = ["Conky Atelier · Reactor 3D"]
                self.assertEqual(sorted(self.titles()), sorted(expected))

        # A Studio scene and an explicit group follow the same rule.
        uid, path = self.project("Scène")
        window.activate_scene(path)
        self.assertEqual(self.titles(), ["Conky Atelier · Scène"])
        window.apply_profile("Travail")
        self.assertEqual(self.errors, [])
        self.assertEqual(sorted(self.titles()), sorted(group))
        self.assertEqual({key: lib.window_rect(key, 0) for key in places}, places)
        del self.state["themes"][uid]
        self.assertEqual({**self.state, "profile": saved["profile"]}, saved)
        self.assertEqual({k: v for k, v in self.files().items() if not k.startswith(uid)}, files)


if __name__ == "__main__":
    unittest.main()
