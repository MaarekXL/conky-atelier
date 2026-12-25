"""The first launch, with real theme windows on the virtual desktop."""

import json
import unittest
from unittest.mock import patch

import app
import blocks
import language
import library as lib
import scene_store as store
import templates
import wallpaper
from desktop import DesktopCase
from PyQt6.QtGui import QColor, QImage
from welcome import MODELS, PAINTED


class WelcomeTests(DesktopCase):
    def setUp(self):
        super().setUp()
        picture = self.work / "wallpaper.png"
        image = QImage(64, 36, QImage.Format.Format_RGB32)
        image.fill(QColor("#7a2f6b"))
        image.save(str(picture))
        self.enterContext(patch.object(wallpaper, "find", return_value=picture))
        self.enterContext(patch.object(language, "current", "en"))

    def greet(self):
        self.window = self.manager()
        self.window.present()
        self.assertFalse(self.window.isVisible())
        return self.window.welcome

    def card(self, welcome, name):
        return next(card for card in welcome.cards.buttons() if card.property("model") == name)

    def scene(self):
        uid = self.state["active"][0]
        return store.load(lib.SKINS / uid / self.state["themes"][uid]["scene"], store.Assets(self.work))[0]

    def test_a_click_shows_the_model_and_the_library_keeps_one(self):
        welcome = self.greet()
        first, count = self.state["active"][0], len(self.state["themes"])
        self.assertEqual(welcome.status.text(), "On your desktop: Canopée")
        self.assertFalse(welcome.back.isVisible())
        for name in ("Rings", "Glass"):
            self.card(welcome, name).click()
            self.assertEqual(self.titles(), ["Conky Atelier · " + name])
            self.assertEqual(welcome.status.text(), "On your desktop: " + name)
            self.assertEqual([c.property("model") for c in welcome.cards.buttons() if c.isChecked()], [name])
            self.assertEqual(len(self.state["themes"]), count + 1)
        self.assertEqual(welcome.back.text(), "Put Canopée back")
        welcome.back.click()
        self.assertEqual(self.state["active"], [first])
        self.assertEqual(self.titles(), ["Tableau de bord Conky"])
        self.assertFalse(any(c.isChecked() for c in welcome.cards.buttons()))
        self.assertFalse(welcome.back.isVisible())
        self.assertEqual(self.errors, [])
        self.assertEqual(list(lib.PENDING.iterdir()), [])

    def test_the_wallpaper_colors_change_the_model_in_place(self):
        welcome = self.greet()
        self.assertTrue(welcome.match.isVisible())
        self.card(welcome, "Rings").click()
        uid = self.state["active"]
        self.assertNotEqual(self.scene()["background"], welcome.palette_.background)
        welcome.match.click()
        self.assertEqual(self.state["active"], uid)
        self.assertEqual(self.scene()["background"], welcome.palette_.background)
        self.assertGreater(blocks.contrast(welcome.palette_.ink, self.scene()["background"]), 4.5)
        self.card(welcome, PAINTED[0]).click()
        self.assertFalse(welcome.match.isEnabled())
        self.assertNotEqual(self.scene()["background"], welcome.palette_.background)

    def test_it_comes_once(self):
        welcome = self.greet()
        self.assertTrue(json.loads(lib.STATE.read_text())["welcome"])  # stopped before an answer, it comes back
        self.window.present()
        self.assertIs(self.window.welcome, welcome)
        next(b for b in welcome.findChildren(app.QPushButton) if b.text() == "My themes").click()
        self.assertTrue(self.window.isVisible())
        self.assertNotIn("welcome", json.loads(lib.STATE.read_text()))
        self.window.close()
        self.window.present()
        self.assertIsNone(self.window.welcome)

    def test_an_existing_library_is_left_alone(self):
        state = lib.load()
        del state["welcome"]
        lib.save(state)
        window = self.manager()
        window.present()
        self.assertTrue(window.isVisible())
        self.assertIsNone(window.welcome)

    def test_a_failure_keeps_the_desktop(self):
        welcome = self.greet()
        with patch.object(lib, "ensure_theme", side_effect=[RuntimeError("No room"), None]):
            self.card(welcome, "Rings").click()
        self.assertEqual(self.errors, ["No room"])
        self.assertEqual(welcome.status.text(), "On your desktop: Canopée")
        self.assertFalse(any(c.isChecked() for c in welcome.cards.buttons()))

    def test_without_a_known_wallpaper(self):
        with patch.object(wallpaper, "find", return_value=None):
            self.assertFalse(self.greet().match.isVisible())

    def test_every_button_leads_somewhere(self):
        for text, source in (("All models…", "--gallery"), ("New dashboard…", "--assistant"), ("Done", None)):
            with self.subTest(text):
                window = self.manager()
                window.state["welcome"] = True
                window.present()
                with patch.object(window, "models") as models:
                    next(b for b in window.welcome.findChildren(app.QPushButton) if b.text() == text).click()
                self.assertEqual([call.args for call in models.call_args_list], [(source,)] if source else [])
                self.assertFalse(window.isVisible())

    def test_the_models_need_no_answer(self):
        """A first try must not depend on a city, or on the drawings that imitate another system."""
        for name in MODELS:
            scene = templates.build(name, store.Assets(self.work))
            self.assertFalse([b["source"] for b in scene["bindings"] if b["source"].startswith("weather")], name)
            self.assertNotIn("Windows", templates.TEMPLATES[name].about)


if __name__ == "__main__":
    unittest.main()
