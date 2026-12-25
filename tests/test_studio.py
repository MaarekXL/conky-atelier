import os
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialogButtonBox, QMessageBox, QPushButton

import app
import language
import library as lib
import sandbox
import studio
from editor import Editor


class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for key, path in (("STATE", "library.json"), ("SKINS", "themes")):
            self.enterContext(patch.object(lib, key, self.root / path))
        self.enterContext(patch.dict(os.environ, LANGUAGE="en"))
        self.enterContext(patch.object(language, "current", "en"))
        self.state = lib.load()
        self.uid = self.state["active"][0]
        self.theme = self.state["themes"][self.uid]

    def window(self):
        window = app.Window(self.state)
        self.addCleanup(window.deleteLater)
        self.addCleanup(window.tray.hide)
        self.addCleanup(window.preview.stop)
        window.displayed = set(self.state["active"])
        window.error = self.fail
        return window

    def test_the_library_finds_a_theme_and_offers_what_applies_to_it(self):
        window = self.window()
        window.refresh()
        shown = lambda: [item.text().splitlines()[0] for item in map(window.list.item, range(window.list.count()))
                         if not item.isHidden()]
        self.assertEqual(len(shown()), 6)
        window.search.setText("REAC")
        self.assertEqual(shown(), ["Reactor 3D"])
        self.assertEqual(window.selected(), next(uid for uid, t in self.state["themes"].items() if t["name"] == "Reactor 3D"))
        labels = [action.text() for action in window.context_menu().actions()]
        self.assertIn("Activate", labels)
        self.assertNotIn("Remove from desktop", labels)
        window.search.setText("nothing like that")
        self.assertEqual(shown(), [])
        window.search.clear()
        self.assertEqual(len(shown()), 6)
        window.list.setCurrentRow(next(i for i in range(6) if window.list.item(i).text().startswith(self.theme["name"])))
        self.assertIn("On the desktop", window.list.currentItem().text())
        labels = [action.text() for action in window.context_menu().actions()]
        self.assertIn("Remove from desktop", labels)
        self.assertNotIn("Activate", labels)

    def test_a_desktop_without_notification_area_keeps_the_manager(self):
        window = self.window()
        for tray in (False, True):
            with self.subTest(tray=tray), patch.object(window.tray, "isSystemTrayAvailable", return_value=tray), \
                    patch.object(app.QApplication, "quit") as leave, patch.object(app.QDialog, "exec", return_value=0):
                window.show()
                window.close()
                self.assertFalse(window.isVisible())
                leave.assert_not_called()
                window.settings()
                found = [b for d in window.findChildren(app.QDialog) for b in d.findChildren(app.QPushButton) if b.text() == "Quit manager"]
                self.assertEqual(len(found), not tray)
                for b in found:
                    b.click()
                self.assertEqual(leave.called, not tray)
                for d in window.findChildren(app.QDialog):
                    d.setParent(None)

    def test_an_error_shows_the_window_without_a_notification_area(self):
        window = self.window()
        del window.error
        with patch.object(window.tray, "isSystemTrayAvailable", return_value=False), patch.object(app.QMessageBox, "warning") as told:
            window.error("Broken")
            self.assertTrue(window.welcome.isVisible())  # the first launch
            self.assertIs(told.call_args[0][0], window.welcome)
            window.welcome.close()
            window.error("Broken")
            self.assertTrue(window.isVisible())
            self.assertIs(told.call_args[0][0], window)
        self.assertEqual(told.call_count, 2)

    def test_each_way_to_create_opens_its_window(self):
        window = self.window()
        with patch.object(window, "models") as opened:
            for text, source in (("Choose a model…", "--gallery"), ("Studio 2D", "--flat"), ("Studio 3D", "--studio"),
                                 ("New dashboard…", "--assistant")):
                next(b for b in window.findChildren(QPushButton) if b.text() == text).click()
                opened.assert_called_with(source)

    def test_register_once_and_reopen(self):
        self.assertEqual(len(self.state["themes"]), 6)
        self.assertEqual(list(self.state["profiles"]), ["Desk", "Mobile", "Presentation"])
        self.assertEqual(self.state, lib.load())
        self.assertEqual(len({studio.environment(t)["CONKY_ATELIER_FACE"]
                              for t in self.state["themes"].values()}), 6)

    def test_upgrade_custom_theme_and_french_profile_names(self):
        theme = dict(bundled=True, name="Custom", configs=["conky.conf"],
                     placements={"conky.conf": ["top_left", 4, 17]}, preview="")
        old = dict(themes={"old": theme}, active=["old"], fixed=["old"], mode="fixed", language="fr")
        lib.save(old)
        result = lib.load()
        self.assertEqual(result["themes"]["old"], theme)
        self.assertEqual(result["profiles"]["Bureau"]["old"]["placements"], theme["placements"])
        self.assertEqual(result["fixed"], ["old"])
        self.assertEqual(len(result["themes"]), 7)
        self.assertEqual(result, lib.load())

    def test_pristine_upgrade_reuses_uid_and_placement(self):
        old = dict(themes={"old": dict(name="Conky Dashboard", bundled=True, configs=["conky.conf"],
                                       placements={"conky.conf": ["top_left", 4, 17]}, preview="")},
                   active=["old"], fixed=["old"], mode="last")
        with patch.object(studio, "ORIGINAL", {}):
            studio.migrate(old, lib.SKINS)
        self.assertEqual(len(old["themes"]), 6)
        self.assertEqual(old["themes"]["old"]["design"], "Canopée")
        self.assertTrue(old["themes"]["old"]["restart"])
        self.assertEqual(old["themes"]["old"]["placements"]["conky.conf"][2], 17)

    def test_profiles_are_independent(self):
        self.theme["style"]["accent"] = "112233"
        self.theme["placements"]["conky.conf"] = ["top_left", 40, 50]
        self.state["profiles"]["Work"] = studio.snapshot(self.state)
        result = studio.with_profile(self.state, "Desk")
        self.assertEqual(result["themes"][self.uid]["placements"], {})
        self.assertNotEqual(result["themes"][self.uid]["style"]["accent"], "112233")
        work = studio.with_profile(result, "Work")
        self.assertEqual(work["themes"][self.uid], self.theme)
        work["themes"][self.uid]["placements"]["conky.conf"][2] = 30
        self.assertEqual(work["profiles"]["Work"][self.uid]["placements"]["conky.conf"][2], 50)

    def test_no_official_parameters_for_imported_theme(self):
        with patch.object(sandbox, "ACTIVE", False), patch.object(lib, "run") as run:
            lib.start_part("external", dict(configs=["x.conf"], placements={}), 0)
        self.assertFalse(any("CONKY_ATELIER_" in arg for arg in run.call_args.args))

    def test_section_reflow_and_validation(self):
        self.theme["style"]["blocks"] = ["Battery", "Network"]
        env = studio.environment(self.theme)
        self.assertEqual(env["CONKY_ATELIER_HEIGHT"], "173")
        self.assertEqual(env["CONKY_ATELIER_OFFSETS"], "-1,0,-1,-1,83")
        self.theme["style"]["blocks"] = []
        with self.assertRaises(ValueError):
            studio.environment(self.theme)

    def test_profile_menu_lifecycle_and_power_mapping(self):
        win = self.window()
        with patch.object(win, "profile_name", return_value="Work"):
            win.save_profile()
        self.state["power_profiles"] = {"ac": "Work"}
        self.theme = self.state["themes"][self.uid]
        self.theme["style"]["scale"] = 80
        win.update_profile()
        with patch.object(win, "profile_name", return_value="Office"):
            win.rename_profile()
        self.assertEqual(lib.load()["profiles"]["Office"][self.uid]["style"]["scale"], 80)
        self.assertEqual(self.state["power_profiles"]["ac"], "Office")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            win.delete_profile()
        self.assertNotIn("Office", lib.load()["profiles"])
        self.assertIsNone(self.state["power_profiles"]["ac"])
        self.assertEqual(self.state["active"], [self.uid])

    def test_failed_switch_restores_desktop_and_state(self):
        win = self.window()
        original = deepcopy(self.state)
        with patch.object(lib, "ensure_theme", side_effect=[RuntimeError("boom"), None]) as start, \
                patch.object(lib, "stop_theme"), patch.object(win, "error") as error:
            win.apply_profile("Mobile")
        error.assert_called_once_with("boom")
        start.assert_called_with(self.uid, self.theme)
        self.assertEqual(win.displayed, {self.uid})
        self.assertEqual(original, self.state)
        self.assertEqual(original, lib.load())

    def test_edit_save_failure_restores_running_theme(self):
        win = self.window()
        updated = deepcopy(self.state)
        updated["themes"][self.uid]["style"]["scale"] = 110
        with patch.object(lib, "save", side_effect=OSError("disk full")), \
                patch.object(lib, "ensure_theme") as start, patch.object(lib, "stop_theme") as stop, \
                patch.object(win, "error") as error:
            win.change_desktop(updated)
        error.assert_called_once_with("disk full")
        self.assertEqual(stop.call_count, 2)
        start.assert_called_with(self.uid, self.theme)
        self.assertEqual(self.theme["style"]["scale"], 100)

    def test_presentation_stops_all_themes(self):
        win = self.window()
        with patch.object(lib, "stop_theme") as stop:
            win.apply_profile("Presentation")
        stop.assert_called_once_with(self.uid, self.theme)
        self.assertEqual(win.displayed, set())
        self.assertEqual(lib.load()["active"], [])

    def test_power_transition_skips_unsaved_changes(self):
        win = self.window()
        self.state["power_profiles"] = dict(ac="Desk", battery="Mobile")
        with patch.object(studio, "power_source", side_effect=["ac", "battery", "ac"]), \
                patch.object(win, "apply_profile") as apply:
            win.configure_power()
            win.check_power()
            apply.assert_called_once_with("Mobile")
            self.theme["style"]["scale"] = 82
            win.check_power()
            apply.assert_called_once_with("Mobile")
        win.power_timer.stop()

    def test_editor_cancel_and_block_validation(self):
        editor = Editor(self.theme, None)
        editor.spins["scale"].setValue(80)
        for check in editor.checks.values():
            check.setChecked(False)
        save = editor.buttons.button(QDialogButtonBox.StandardButton.Save)
        self.assertFalse(save.isEnabled())
        editor.checks["Battery"].setChecked(True)
        self.assertTrue(save.isEnabled())
        editor.reject()
        self.assertEqual(self.theme["style"], studio.defaults("Canopée"))

    @unittest.skipUnless(Path(sandbox.CONKY).exists(), "Conky not installed")
    def test_real_cairo_previews(self):
        editor = Editor(self.theme, None)
        self.addCleanup(editor.reject)
        for design in studio.DESIGNS:
            editor.theme["design"] = design
            editor.populate(studio.defaults(design))
            for _ in range(100):
                QTest.qWait(30)
                if editor.preview.pending is None:
                    break
            self.assertIsNone(editor.preview.pending)
            image = editor.preview.image
            self.assertEqual((image.width(), image.height()), (382, studio.DESIGNS[design][-1] + 442))

    def test_library_activation_stops_previous_before_start_and_persists_only_new(self):
        win = self.window()
        first, second, target = list(self.state["themes"])[:3]
        self.state["active"] = [first, second]
        win.displayed = {first, second}
        win.refresh(target)
        events = []
        with patch.object(lib, "stop_theme", side_effect=lambda u, t: events.append(("stop", u))), \
                patch.object(lib, "ensure_theme", side_effect=lambda u, t: events.append(("start", u))):
            win.activate_button.click()
        self.assertCountEqual(events[:2], [("stop", first), ("stop", second)])
        self.assertEqual(events[2:], [("start", target)])
        self.assertEqual(win.displayed, {target})
        self.assertEqual(lib.load()["active"], [target])
        self.assertFalse(win.activate_button.isEnabled())

    def test_tray_activation_replaces_pending_and_active_themes(self):
        win = self.window()
        first, pending, target = list(self.state["themes"])[:3]
        self.state["active"].append(pending)
        win.refresh()
        menu = next(a.menu() for a in win.tray_menu.actions()
                    if a.text() == self.state["themes"][target]["name"])
        with patch.object(lib, "stop_theme") as stop, patch.object(lib, "ensure_theme") as start:
            menu.actions()[0].trigger()
        stop.assert_called_once_with(first, self.theme)
        start.assert_called_once_with(target, self.state["themes"][target])
        self.assertEqual(lib.load()["active"], [target])
        self.assertEqual(win.displayed, {target})

    def test_failed_activation_restarts_previous_and_keeps_saved_selection(self):
        win = self.window()
        target = list(self.state["themes"])[1]
        with patch.object(lib, "stop_theme"), patch.object(win, "error") as error, \
                patch.object(lib, "ensure_theme", side_effect=[RuntimeError("failed"), None]) as ensure:
            win.activate(target)
        error.assert_called_once_with("failed")
        ensure.assert_called_with(self.uid, self.theme)
        self.assertEqual(win.displayed, {self.uid})
        self.assertEqual(lib.load()["active"], [self.uid])

    def test_restore_cleans_up_legacy_overlap_in_activation_order(self):
        win = self.window()
        ids = list(self.state["themes"])
        self.state["active"] = [ids[0], ids[3], ids[1]]
        with patch.object(lib, "stop_theme"), patch.object(lib, "ensure_theme") as start:
            win.restore(session=False)
        start.assert_called_once_with(ids[1], self.state["themes"][ids[1]])
        self.assertEqual(lib.load()["active"], [ids[1]])
        self.assertEqual(win.selected(), ids[1])

    def test_restore_preserves_an_explicit_group_until_direct_activation(self):
        win = self.window()
        first, second = list(self.state["themes"])[:2]
        self.state["active"] = [first, second]
        self.state["profiles"]["Two"] = studio.snapshot(self.state)
        with patch.object(lib, "stop_theme"), patch.object(lib, "ensure_theme"):
            win.restore(session=True)
            self.assertEqual(win.displayed, {first, second})
            win.activate(first)
        self.assertEqual(win.displayed, {first})
        self.assertEqual(list(lib.load()["profiles"]["Two"]), [first, second])
