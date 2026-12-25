"""Colors taken from the wallpaper. The settings of the desktops are simulated."""

import subprocess
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import assistant
import blocks
import sandbox
import scene_store as store
import wallpaper
from desktop import DesktopCase
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtWidgets import QApplication

SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160"><rect width="3840" height="2160" fill="#1d5a80"/></svg>'
XFCE = """<?xml version="1.1" encoding="UTF-8"?>

<channel name="xfce4-desktop" version="1.0"><property name="backdrop" type="empty"><property name="screen0" type="empty">
<property name="monitorOLD-1" type="empty"><property name="workspace0" type="empty">
<property name="last-image" type="string" value="/old.png"/></property></property>
<property name="monitor{screen}" type="empty"><property name="workspace0" type="empty"><property name="image-style" type="int" value="{style}"/>
<property name="rgba1" type="array"><value type="double" value="0.2"/><value type="double" value="0.4"/><value type="double" value="1"/>
<value type="double" value="1"/></property><property name="last-image" type="string" value="{image}"/></property></property></property>
</property></channel>"""
PLASMA = """[Containments][7]
lastScreen=-1
wallpaperplugin=org.kde.image

[Containments][7][Wallpaper][org.kde.image][General]
Image=/somewhere/else.png

[Containments][1]
lastScreen=0
wallpaperplugin={plugin}

[Containments][1][Wallpaper][{plugin}][General]
{line}
"""


class WallpaperCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def paint(self, *colors, name="a picture.png"):
        """Bands of the same height."""
        image = QImage(400, 100 * len(colors), QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        for i, color in enumerate(colors):
            painter.fillRect(0, 100 * i, 400, 100, QColor(color))
        painter.end()
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        self.assertTrue(image.save(str(path)))
        return path


class PlaceTests(WallpaperCase):
    def find(self, desktop, settings=None):
        def answer(command, **_):
            value = (settings or {}).get(command[-1])
            if value is None:
                raise subprocess.CalledProcessError(1, command)
            return subprocess.CompletedProcess(command, 0, f"'{value}'\n")

        with patch.dict("os.environ", XDG_CURRENT_DESKTOP=desktop, XDG_CONFIG_HOME=str(self.folder / "config"),
                        XDG_CONFIG_DIRS=str(self.folder / "system"), XDG_DATA_DIRS=str(self.folder / "share")), patch("wallpaper.subprocess.run", answer):
            return wallpaper.find()

    def test_cinnamon_gnome_and_mate(self):
        light, dark = self.paint("#ffffff"), self.paint("#000000", name="dark.png")
        address = light.as_uri()
        self.assertIn("%20", address)
        self.assertEqual(self.find("X-Cinnamon", {"picture-options": "zoom", "picture-uri": address}), light)
        gnome = {"picture-options": "zoom", "picture-uri": address, "picture-uri-dark": dark.as_uri()}
        self.assertEqual(self.find("ubuntu:GNOME", {**gnome, "color-scheme": "default"}), light)
        self.assertEqual(self.find("GNOME", {**gnome, "color-scheme": "prefer-dark"}), dark)
        self.assertEqual(self.find("MATE", {"picture-options": "zoom", "picture-filename": str(light)}), light)
        color = self.find("X-Cinnamon", {"picture-options": "none", "picture-uri": address, "primary-color": "#204060"})
        self.assertEqual(color.name(), "#204060")
        plain = {"picture-options": "zoom", "picture-filename": "", "primary-color": "#5891BC"}  # MATE has no "none"
        self.assertEqual(self.find("MATE", plain).name(), "#5891bc")
        with patch("wallpaper.place") as place:
            self.find("MATE", {"picture-options": "zoom", "picture-filename": "${prefix}/share/a.png"})
            place.assert_called_once_with("/usr/share/a.png")

    def test_a_slideshow_gives_its_first_picture(self):
        light = self.paint("#ffffff")
        for body in (f"<file>{light}</file>", f'<file><size width="9" height="9">{light}</size></file>'):
            show = self.folder / "show.xml"
            show.write_text(f"<background><static><duration>9</duration>{body}</static></background>")
            self.assertEqual(self.find("X-Cinnamon", {"picture-options": "zoom", "picture-uri": show.as_uri()}), light)

    def test_xfce(self):
        usual = self.paint("#ffffff", name="share/backgrounds/xfce/xfce-verticals.png")
        self.assertEqual(self.find("XFCE"), usual)
        chosen, screen = self.paint("#ffffff"), self.app.primaryScreen().name()
        for place in ("system", "config"):  # the distribution, then the user
            file = self.folder / place / "xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml"
            file.parent.mkdir(parents=True)
            file.write_text(XFCE.format(style=5, image=chosen, screen=screen))
            self.assertEqual(self.find("XFCE"), chosen)
            chosen = self.paint("#ffffff", name="mine.png")
        file.write_text(XFCE.format(style=0, image=chosen, screen=screen))
        self.assertEqual(self.find("XFCE").name(), "#3366ff")
        file.write_text("<channel")
        self.assertIsNone(self.find("XFCE"))

    def test_plasma(self):
        self.paint("#ffffff", name="share/wallpapers/Next/contents/images/1080x1920.png")
        wide = self.paint("#ffffff", name="share/wallpapers/Next/contents/images/5120x2880.png")
        self.assertEqual(self.find("KDE"), wide)
        # The picture of the distribution, that Plasma does not write in the settings of the user
        usual = self.paint("#ffffff", name="share/wallpapers/DebianTheme/contents/images/1920x1080.png")
        theme = self.folder / "share/plasma/look-and-feel/org.debian.desktop/contents/defaults"
        theme.parent.mkdir(parents=True)
        theme.write_text("[kdeglobals][General]\nColorScheme=A\n\n[Wallpaper]\nImage=DebianTheme\n")
        (self.folder / "config/kdedefaults").mkdir(parents=True)
        for name, picture in (("org.debian.desktop", usual), ("org.unknown", wide)):
            (self.folder / "config/kdedefaults/package").write_text(name)
            self.assertEqual(self.find("KDE"), picture)
        chosen = self.paint("#ffffff")
        file = self.folder / "config/plasma-org.kde.plasma.desktop-appletsrc"
        for line in (f"Image={chosen}", f"Image={chosen.as_uri()}"):
            file.write_text(PLASMA.format(plugin="org.kde.image", line=line))
            self.assertEqual(self.find("KDE"), chosen)
        file.write_text(PLASMA.format(plugin="org.kde.image", line=f"Image={wide.parents[2]}/"))
        self.assertEqual(self.find("KDE"), wide)
        file.write_text(PLASMA.format(plugin="org.kde.color", line="Color=10,20,30"))
        self.assertEqual(self.find("KDE").name(), "#0a141e")

    def test_nothing_is_found_without_error(self):
        self.assertIsNone(self.find(""))
        self.assertIsNone(self.find("sway"))
        self.assertIsNone(self.find("X-Cinnamon"))  # gsettings fails
        for address in ("file:///nowhere.png", "https://example.org/a.png"):
            self.assertIsNone(self.find("X-Cinnamon", {"picture-options": "zoom", "picture-uri": address}))
        with patch.object(sandbox, "ACTIVE", True):
            self.assertIsNone(self.find("XFCE"))


class ColorTests(WallpaperCase):
    def palette(self, *colors):
        return wallpaper.palette(wallpaper.load(self.paint(*colors)))

    def test_every_palette_is_readable(self):
        pictures = [(f"#{r:02x}{g:02x}{b:02x}",) for r in (0, 90, 180, 255) for g in (0, 90, 180, 255) for b in (0, 90, 180, 255)]
        pictures += [("#ff0000", "#00ff00", "#0000ff"), ("#d8b16a", "#000000", "#000000"), ("#ff8800", "#ffaa00"), ("#101010", "#f0f0f0")]
        for colors in pictures:
            with self.subTest(colors):
                palette = self.palette(*colors)
                self.assertEqual(len(set(blocks.roles(palette))), 8)
                for color in (palette.ink, palette.muted, *palette.accents):
                    store.color(color)
                    for behind in (palette.background, palette.surface):
                        self.assertGreaterEqual(blocks.contrast(color, behind), 4.5, color)

    def test_the_mood_of_the_picture_is_kept(self):
        def hue(color):
            return wallpaper.oklch(*(int(color[i:i + 2], 16) for i in (1, 3, 5)))[2]

        for color in ("#1d5a80", "#2a8f4f", "#7a2a90", "#a07010"):
            palette = self.palette(color)
            self.assertLess(wallpaper.apart(hue(palette.accents[0]), hue(color)), 12, color)
            self.assertLess(blocks.luminance(palette.background), 0.05)
        both = self.palette("#1d5a80", "#1d5a80", "#c04a80")
        self.assertLess(wallpaper.apart(hue(both.accents[1]), hue("#c04a80")), 12)
        self.assertGreater(blocks.luminance(self.palette("#e8f0ff").background), 0.7)

    def test_a_plain_color_a_drawing_and_unreadable_files(self):
        self.assertEqual(wallpaper.palette(wallpaper.load(QColor("#1d5a80"))), self.palette("#1d5a80"))
        drawing = self.folder / "background"  # Debian gives no extension to its wallpaper
        drawing.write_text(SVG)
        self.assertEqual(wallpaper.palette(wallpaper.load(drawing)), self.palette("#1d5a80"))
        for data in (b"", b"text", b"\x89PNG\r\n\x1a\n"):
            drawing.write_bytes(data)
            self.assertRaises(ValueError, wallpaper.load, drawing)
        self.assertRaises(ValueError, wallpaper.palette, wallpaper.load(self.paint("transparent")))

    def test_a_scene_keeps_the_role_of_its_colors(self):
        scene = blocks.dashboard("Tiles", "Night", "Sans", ["Clock", "Processor", "Network"])
        before = deepcopy(scene)
        palette = self.palette("#1d5a80", "#c04a80")
        blocks.paint(scene, palette)
        self.assertIsNone(blocks.current(scene))
        self.assertLessEqual({o["color"] for o in scene["objects"]}, set(blocks.roles(palette)))
        self.assertEqual(blocks.seen(scene), palette)
        blocks.MADE.clear()  # opened again later, the scene tells its own palette
        found = blocks.seen(scene)
        self.assertEqual(found[:4], palette[:4])
        blocks.paint(scene, "Night")
        kinds = {"Card", "Text", "Counter", "Clock", "Date"}
        self.assertEqual([o["color"] for o in scene["objects"] if o["kind"] in kinds],
                         [o["color"] for o in before["objects"] if o["kind"] in kinds])


class WindowTests(DesktopCase):
    def setUp(self):
        super().setUp()
        image = QImage(8, 8, QImage.Format.Format_RGB32)
        image.fill(QColor("#1d5a80"))
        self.picture = self.work / "wall.png"
        image.save(str(self.picture))
        self.palette = wallpaper.palette(image)

    def test_studio_repaints_the_scene_in_one_step(self):
        v = self.studio()
        v.insert_block("Processor")
        before = deepcopy(v.doc.data)
        with patch.object(wallpaper, "find", return_value=self.picture):
            v.palettes["My wallpaper"].click()
        self.assertEqual(v.doc.data["background"], self.palette.background)
        v.insert_block("Memory")
        self.assertLessEqual({o["color"] for o in v.doc.items if o["kind"] in ("Card", "Text", "Counter")}, set(blocks.roles(self.palette)))
        v.undo.click()
        v.undo.click()
        self.assertEqual(v.doc.data, before)

    def test_the_first_block_of_an_empty_scene_follows(self):
        v = self.studio()
        with patch.object(wallpaper, "find", return_value=self.picture):
            v.palettes["My wallpaper"].click()
        v.insert_block("Processor")
        self.assertLessEqual({o["color"] for o in v.doc.items}, set(blocks.roles(self.palette)))
        self.assertEqual(v.doc.items[0]["color"], self.palette.surface)

    def test_another_picture_and_an_unreadable_one(self):
        v = self.studio()
        with patch("assistant.QFileDialog.getOpenFileName", return_value=(str(self.picture), "")) as asked, \
                patch("assistant.QMessageBox.warning") as warned, patch.object(wallpaper, "find") as found:
            v.palettes["From a picture…"].click()
            self.assertEqual(v.doc.data["background"], self.palette.background)
            found.assert_not_called()
            found.return_value = None  # the desktop does not tell its wallpaper
            v.palettes["My wallpaper"].click()
            self.assertEqual(asked.call_count, 2)
            before = deepcopy(v.doc.data)
            broken = self.work / "broken.png"
            broken.write_bytes(b"no")
            asked.return_value = (str(broken), "")
            v.palettes["My wallpaper"].click()
            warned.assert_called_once()
            asked.return_value = ("", "")
            v.palettes["From a picture…"].click()
            self.assertEqual((v.doc.data, warned.call_count), (before, 1))

    def test_assistant(self):
        v = self.studio()
        window = assistant.Assistant(v, type(v.canvas)())
        self.addCleanup(window.reject)
        with patch.object(wallpaper, "find", return_value=self.picture):
            window.wall.click()
            window.wall.click()  # stays chosen
        self.assertTrue(window.wall.isChecked())
        self.assertIsNone(window.palettes.checkedButton())
        self.assertEqual(window.scene["background"], self.palette.background)
        with patch("assistant.QFileDialog.getOpenFileName", return_value=("", "")) as asked:
            window.photo.click()  # given up
            self.assertEqual((window.wall.isChecked(), window.photo.isChecked()), (True, False))
            asked.return_value = (str(self.picture), "")
            window.photo.click()
            self.assertEqual((window.wall.isChecked(), window.photo.isChecked()), (False, True))
        window.palettes.buttons()[2].click()
        self.assertFalse(window.wall.isChecked() or window.photo.isChecked())
        self.assertEqual(blocks.current(window.scene), "Ocean")


if __name__ == "__main__":
    unittest.main()
