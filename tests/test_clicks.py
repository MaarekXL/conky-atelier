"""Clicks on the objects of a desktop scene, with the pointer of the virtual desktop. Applications are never opened."""

import os
import re
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import actions
import blocks
import click_dialog
import clicks
import elements
import language
import library as lib
import media
import scene_store as store
import templates
from desktop import DesktopCase
from language import tr
from PyQt6.QtCore import QRect
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMenu, QWidget


class Below(QWidget):
    """Stands for the desktop icons under the scene."""

    def __init__(self):
        super().__init__()
        self.count = 0

    def mousePressEvent(self, _):
        self.count += 1


class ActionTests(unittest.TestCase):
    def test_only_the_actions_of_the_list_are_accepted(self):
        for action in ("", "folder:home", "program:browser", "media:play", "volume:mute", "session:shutdown", "app:org.gnome.gedit.desktop"):
            self.assertTrue(actions.valid(action), action)
        for action in (None, 3, "home", "folder:", "folder:/etc", "run:xterm", "app:../x.desktop", "app:-x.desktop", "app:x.desktop --y",
                       "app:x.desktop\n", "app:/usr/share/applications/x.desktop", "media:Quit", "https://example.org"):
            self.assertFalse(actions.valid(action), action)
            with patch.object(actions, "start") as start:
                self.assertFalse(actions.run(action))
                start.assert_not_called()

    def test_every_action_has_a_name_in_both_languages(self):
        self.addCleanup(language.select, language.current)
        for code in ("en", "fr"):
            language.select(code)
            names = [actions.label(f"{family}:{name}") for family, (_, known) in actions.FAMILIES.items() for name in known]
            self.assertEqual(len(set(names)), len(names))
            self.assertTrue(all(names))

    def test_the_session_always_asks_before_it_closes(self):
        with patch.object(actions.shutil, "which", return_value="/usr/bin/x"):
            for desktop in ("X-Cinnamon", "ubuntu:GNOME", "KDE", "XFCE", "MATE"):
                with patch.dict(os.environ, XDG_CURRENT_DESKTOP=desktop):
                    for name in ("logout", "shutdown"):
                        words = " ".join(actions.session(name))
                        self.assertNotRegex(words, "force|no-prompt|--fast|poweroff|systemctl|loginctl")
            with patch.dict(os.environ, XDG_CURRENT_DESKTOP="sway"):
                self.assertIsNone(actions.session("shutdown"))
                self.assertEqual(actions.session("lock"), ("loginctl", "lock-session"))

    def test_the_sound_uses_the_server_that_answers(self):
        """wpctl and pactl may be installed without their servers."""
        for working in ("wpctl", "pactl", "amixer", None):
            with patch.object(actions.subprocess, "run", side_effect=lambda words, w=working, **_: Mock(returncode=int(words[0] != w))):
                for name in actions.VOLUME:
                    found = actions.volume(name)
                    self.assertEqual(found and found[0], working)

    def test_applications_come_from_their_description(self):
        with tempfile.TemporaryDirectory() as folder:
            place = Path(folder, "applications/kde")
            place.mkdir(parents=True)
            (place / "draw.desktop").write_text("[Desktop Entry]\nType=Application\nName=Draw\nName[fr]=Dessin\nExec=draw %F\nIcon=draw\n"
                                                "[Desktop Action New]\nName=New window\n")
            (place / "tool.desktop").write_text("[Desktop Entry]\nType=Application\nName=Tool\nNoDisplay=true\nExec=tool\n")
            with patch.dict(os.environ, XDG_DATA_HOME=folder, XDG_DATA_DIRS=folder), \
                    patch.object(actions, "folders", lambda: [Path(folder, "applications")]):
                self.addCleanup(language.select, language.current)
                language.select("fr")
                self.assertEqual(actions.visible(), [("kde-draw.desktop", "Dessin", "draw")])
                self.assertEqual(actions.command("app:kde-draw.desktop"), ("gio", "launch", str(place / "draw.desktop")))
                self.assertIn("Dessin", actions.label("app:kde-draw.desktop"))
                self.assertIn("gone", actions.label("app:gone.desktop"))
                self.assertIsNone(actions.command("app:gone.desktop"))

    def test_the_flatpak_only_reaches_the_music(self):
        with patch.object(actions.sandbox, "ACTIVE", True), patch.object(actions, "start") as start, \
                patch.object(media, "press", return_value=True) as press:
            self.assertFalse(actions.run("folder:home"))
            start.assert_not_called()
            self.assertTrue(actions.run("media:next"))
            press.assert_called_once_with("Next")


@unittest.skipUnless(shutil.which("xdotool"), "xdotool moves the pointer")
class SceneTests(DesktopCase):
    def scene(self, *objects):
        """Activate a scene above a window that counts the clicks it receives."""
        below = Below()
        below.setGeometry(QApplication.primaryScreen().geometry())
        below.show()
        self.addCleanup(below.close)
        QTest.qWait(100)
        window = self.manager()
        scene = store.empty()
        scene["objects"] = [store.item(kind, **values) for kind, values in objects]
        uid, path = self.project("Clics")
        assets = store.Assets(self.work)
        store.write(path, scene, assets, store.load(path, assets)[1], overwrite=True)
        window.activate_scene(path)
        self.assertEqual(self.errors, [])
        QTest.qWait(200)
        x, y, width, height = lib.window_rect(uid, 0)
        return window, uid, below, (x + width / 2, y + height / 2)

    def click(self, center, x, y, *more):
        """Press the mouse at a place in scene units."""
        subprocess.run(["xdotool", "mousemove", str(round(center[0] + x * store.PIXELS)), str(round(center[1] - y * store.PIXELS)),
                        "click", *more, "1"], check=True, timeout=10)
        QTest.qWait(250)

    def opened(self, count):
        log = Path(os.environ["ATELIER_FAKE_UNITS"], "clicks.log")
        end = time.monotonic() + 4
        while True:
            lines = log.read_text().splitlines() if log.exists() else []
            if len(lines) >= count or time.monotonic() > end:
                return lines
            QTest.qWait(50)

    def test_only_the_chosen_objects_receive_the_clicks(self):
        window, uid, below, center = self.scene(
            ("Card", dict(x=-60, y=60, sx=0.6, sy=0.6, action="folder:trash")),
            ("Card", dict(x=60, y=60, sx=0.6, sy=0.6)),
            ("Text", dict(x=-60, y=60, text="Corbeille")))
        self.click(center, 60, 60)  # this card has no action
        self.click(center, 0, -60)  # nothing here
        self.assertEqual((below.count, self.opened(0)), (2, []))
        self.click(center, -60, 60)
        self.assertEqual(self.opened(1), ["gio open trash:///"])
        self.assertEqual(below.count, 2)
        self.click(center, -60, 60, "--repeat", "2", "--delay", "60")  # a double click opens once
        self.assertEqual(self.opened(3), ["gio open trash:///"] * 2)
        self.assertEqual(len(self.titles()), 1)
        window.deactivate_uid(uid)
        self.click(center, -60, 60)
        self.assertEqual(below.count, 3)

    def test_solid_shapes_and_repeated_clicks(self):
        volume = "wpctl set-volume"
        shims = Path(os.environ["PATH"].split(":")[0])
        (shims / "wpctl").symlink_to("/bin/true")
        _, _, below, center = self.scene(("Cube", dict(sx=0.5, sy=0.5, sz=0.5, action="volume:up")))
        self.click(center, 0, 0, "--repeat", "2", "--delay", "60")
        lines = self.opened(2)
        self.assertEqual(len(lines), 2)
        self.assertTrue(all(line.startswith(volume) for line in lines), lines)
        self.click(center, 0, 70)
        self.assertEqual(below.count, 1)

    def test_closing_the_session_needs_a_second_click(self):
        _, _, _, center = self.scene(("Card", dict(sx=0.6, sy=0.6, action="session:shutdown")))
        shims = Path(os.environ["PATH"].split(":")[0])
        (shims / "cinnamon-session-quit").symlink_to("/bin/true")
        for key, count in (("Escape", 0), ("Return", 0)):  # Return answers with the default button
            with self.subTest(key):
                self.click(center, 0, 0)
                box = subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "^Conky Atelier$"], capture_output=True, text=True)
                window = box.stdout.split()[-1]
                subprocess.run(["xdotool", "mousemove", "--window", window, "5", "5", "key", key], check=True, timeout=10)
                QTest.qWait(300)
                self.assertEqual((len(self.opened(count)), len(self.titles())), (count, 1))
        self.assertEqual(subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "^Conky Atelier$"], capture_output=True).stdout, b"")

    def test_a_theme_can_ignore_the_clicks(self):
        card = ("Card", dict(sx=0.6, sy=0.6, action="folder:trash"))
        window, uid, below, center = self.scene(card)
        self.click(center, 0, 0)
        self.assertEqual(len(self.opened(1)), 1)
        window.deactivate_uid(uid)
        window.state["themes"][uid].setdefault("style", {})["clicks"] = False
        window.activate(uid)
        self.assertEqual(self.errors, [])
        QTest.qWait(200)
        self.click(center, 0, 0)
        self.assertEqual((below.count, len(self.opened(1))), (1, 1))


class QuestionTests(DesktopCase):
    def test_only_the_named_button_closes_the_session(self):
        done, view = [], QWidget()
        view.panel = Mock()
        self.addCleanup(view.close)
        mouse = clicks.Clicks(view, store.empty(), done.append)
        for action, (_, name) in actions.CONFIRM.items():
            for answer, wanted in ((tr("Cancel"), []), (tr(name), [action])):
                done.clear()
                mouse.press(QRect(0, 0, 5, 5), action)
                self.assertEqual((done, mouse.box.defaultButton().text()), ([], tr("Cancel")))
                next(b for b in mouse.box.buttons() if b.text() == answer).click()
                self.assertEqual((done, mouse.box), (wanted, None))


class StudioTests(DesktopCase):
    def test_the_menu_sets_the_action_of_the_whole_selection(self):
        editor = self.studio()
        editor.add("Card")
        editor.add("Text")
        editor.doc.select([0, 1])
        editor.refresh()
        self.assertEqual(editor.clicks.text(), tr("On click: {name}").format(name=tr("Nothing")))
        menu = QMenu()
        editor.fill_clicks(menu)
        inside = {action.text(): action.menu() for action in menu.actions() if action.menu()}
        self.assertEqual(list(inside), [tr(title) for title, _ in actions.FAMILIES.values()])
        next(a for a in inside[tr("Folder")].actions() if a.text() == tr("Trash")).trigger()
        QTest.qWait(50)
        self.assertEqual([obj["action"] for obj in editor.doc.items], ["folder:trash"] * 2)
        self.assertIn(tr("Trash"), editor.clicks.text())
        editor.mark([1], "action", "media:play")
        QTest.qWait(50)
        self.assertIn(tr("Several actions"), editor.clicks.text())
        editor.fill_clicks(menu)
        self.assertFalse(any(action.isChecked() for action in menu.actions()))
        editor.history(False)
        self.assertEqual(editor.doc.items[1]["action"], "folder:trash")

    def test_an_installed_application_is_found_by_its_name(self):
        with patch.object(actions, "visible", return_value=[("a.desktop", "Agenda", ""), ("d.desktop", "Dessin", "")]):
            dialog = click_dialog.Programs(None, "app:d.desktop")
            self.assertEqual(dialog.action(), "app:d.desktop")
            dialog.search.setText("agen")
            self.assertEqual(dialog.action(), "app:a.desktop")
            dialog.search.setText("zzz")
            self.assertFalse(dialog.ok.isEnabled())
            dialog.deleteLater()

    def test_the_menus_of_the_models_and_the_ready_made_buttons_work(self):
        with tempfile.TemporaryDirectory() as folder:
            assets = store.Assets(folder)
            for name, wanted in (("XP style", {"folder:documents", "program:browser", "session:shutdown"}),
                                 ("Windows 7 style", {"folder:trash", "session:shutdown"}),
                                 ("95 style", {"folder:computer", "session:shutdown"}),
                                 ("Windows 11 style", {"program:files", "session:shutdown"})):
                scene = templates.build(name, assets)
                store.validate(scene)
                self.assertLessEqual(wanted, {obj["action"] for obj in scene["objects"]}, name)
            for part in elements.buttons(assets, None):
                self.assertTrue(all(obj["action"] for obj in part.objects), part.name)
        block = blocks.block("Music", "Tiles", blocks.DEFAULT, None)[0]
        self.assertEqual([obj["action"] for obj in block if obj["action"]], ["media:previous", "media:play", "media:next"])


class FormatTests(unittest.TestCase):
    def test_the_documented_actions_are_the_ones_of_the_code(self):
        for name in ("format-atelier-v2.md", "atelier-format.md"):
            text = (Path(__file__).resolve().parents[1] / "docs" / name).read_text()
            found = {family: re.findall("`([a-z]+)`", names) for family, names in re.findall(r"^\| `([a-z]+):` \+ (`.+?`) \|", text, re.M)}
            self.assertEqual(found, {family: list(names) for family, (_, names) in actions.FAMILIES.items()}, name)

    def test_the_action_is_checked_and_asks_for_this_version(self):
        scene = store.empty()
        scene["objects"].append(store.item("Card", action="folder:home"))
        store.validate(scene)
        self.assertEqual(store.minimum(scene), "1.10.0")
        self.assertEqual(store.unpack(store.pack(scene)), scene)
        scene["groups"] = {}
        scene["objects"][0]["locked"] = True  # since 1.9.0, which is older than 1.10.0
        self.assertEqual(store.minimum(scene), "1.10.0")
        scene["objects"][0]["action"] = "run:xterm"
        with self.assertRaises(ValueError):
            store.validate(scene)
        scene["objects"][0]["action"] = ""
        self.assertEqual(store.minimum(scene), "1.9.0")
        self.assertNotIn("action", store.pack(scene)["objects"][0])


if __name__ == "__main__":
    unittest.main()
