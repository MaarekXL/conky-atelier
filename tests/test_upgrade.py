"""Open the desktop of the real 1.2.5 package with the current version."""

import json
import os
import subprocess
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import language
import library as lib
import studio
from desktop import ROOT, DesktopCase

PACKAGE = ROOT / "packages/conky-atelier_1.2.5-1_all.deb"
CONFIG = """conky.config = {{
    out_to_x = true, own_window = true, own_window_type = 'desktop', double_buffer = true,
    own_window_title = 'Conky Atelier · {title}', alignment = '{side}', gap_x = 5, gap_y = 5,
    minimum_width = 120, minimum_height = 40, update_interval = 1, {extra}
}}
conky.text = [[{title}]]
"""
CLASSIC = "Tableau de bord Conky"


class UpgradeTests(DesktopCase):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(studio, "power_source", return_value=None))
        self.enterContext(patch.object(language, "current", language.current))

    def earlier(self):
        """Personalise a 1.2.5 desktop and leave its themes running."""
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
        code = self.work / "1.2.5"
        subprocess.run(["dpkg-deb", "-x", str(PACKAGE), str(code)], check=True)
        code /= "usr/share/conky-atelier"
        result = subprocess.run(["/usr/bin/python3", "-B", str(ROOT / "tools/earlier_desktop.py"),
                                 str(folder), str(archive)], env={**os.environ, "PYTHONPATH": str(code)},
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((code / "scene_player.py").exists())
        return json.loads(lib.STATE.read_text())

    @staticmethod
    def files():
        return {str(p.relative_to(lib.SKINS)): p.read_bytes() for p in lib.SKINS.rglob("*") if p.is_file()}

    @staticmethod
    def processes():
        import fake_session
        with patch.object(fake_session, "UNITS", Path(os.environ["ATELIER_FAKE_UNITS"])):
            return fake_session.running()

    def test_upgrade_keeps_settings_and_replaces_themes_without_overlap(self):
        saved, files, running = self.earlier(), self.files(), self.processes()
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
