import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

import app
import library as lib


def theme(name):
    return dict(name=name, configs=["conky.conf"], preview="", placements={})


class ThemeTests(unittest.TestCase):
    def test_incomplete_forge_archive_leaves_library_empty(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            archive = folder / "incomplete.zip"
            with zipfile.ZipFile(archive, "w") as export:
                export.writestr("conky_anim.conf", """
conky.config = {
    lua_draw_hook_pre = 'conky_main_visuals',
    lua_load = '/old/path/visuals.lua',
}
conky.text = [[]]
""")
                export.writestr("visuals.lua", "function conky_main_visuals() end")
            with patch.object(lib, "SKINS", folder / "themes"):
                with self.assertRaisesRegex(ValueError, "missing conky_datos.conf"):
                    lib.import_theme("forge", str(archive))
                self.assertEqual(list(lib.SKINS.iterdir()), [])

    def test_live_process_with_failed_lua_load_is_stopped(self):
        name = lib.unit("example", 0)
        log = "conky: llua_load: specified script file './missing.lua' doesn't exist"
        with patch.object(lib, "active_units", side_effect=[set(), {name}]), \
                patch.object(lib, "start_part"), patch.object(lib.time, "sleep"), \
                patch.object(lib, "invocation_log", return_value=log), \
                patch.object(lib, "stop_unit") as stop:
            with self.assertRaisesRegex(RuntimeError, "could not load the theme"):
                lib.ensure_theme("example", theme("Example"))
            stop.assert_called_once_with(name)


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        self.state = dict(themes={key: theme(key) for key in ("first", "second", "new")},
                          active=["first", "second"], fixed=[], mode="last")
        self.window = app.Window(self.state)
        self.window.error = lambda _: None
        self.addCleanup(self.window.tray.hide)

    def test_restore_keeps_failed_theme_selected_for_next_login(self):
        with patch.object(lib, "ensure_theme", side_effect=[RuntimeError("temporarily unavailable"), None]), \
                patch.object(lib, "stop_theme"), patch.object(lib, "save") as save:
            self.window.restore(session=True)
        self.assertEqual(self.window.displayed, {"second"})
        self.assertEqual(save.call_args.args[0]["active"], ["first", "second"])

    def test_failed_replace_restores_previous_theme(self):
        self.window.displayed = {"first", "second"}
        desk = self.window.displayed.copy()

        def start(uid, theme_data):
            desk.add(uid)

        def stop(uid, theme_data):
            desk.discard(uid)
            if uid == "second":
                raise RuntimeError("stop failed after changing the desktop")

        with patch.object(lib, "ensure_theme", side_effect=start), \
                patch.object(lib, "stop_theme", side_effect=stop), patch.object(lib, "save") as save:
            self.window.activate("new", ["first", "second"])
        self.assertEqual(desk, {"first", "second"})
        self.assertEqual(self.window.displayed, desk)
        self.assertEqual(self.state["active"], ["first", "second"])
        save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
