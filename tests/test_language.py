"""Every window in both languages, and the guides that quote its labels."""

import ast
import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

import app
import assistant
import blocks
import drivers
import font_dialog
import language
import library as lib
import metric_picker
import metrics
import model_import
import motion
import motion_panel
import performance
import portable
import scene_store as store
import studio
import templates
import weather
import visual_editor
from assistant import Assistant
from desktop import ROOT, DesktopCase
from editor import Editor, SceneEditor
from gallery import Gallery
from model_viewer import Models
from placement import Placement
from project_dialog import ProjectDialog
from scene_canvas import Canvas
from PyQt6.QtCore import QLibraryInfo, QTranslator
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import (QAbstractButton, QAbstractSpinBox, QApplication, QComboBox, QDialog, QLabel, QListWidget, QMenu,
                             QTreeWidget, QTreeWidgetItemIterator, QWidget)

sys.path.insert(0, str(ROOT / "tools"))
from model_fixtures import fixtures

SOURCES = Path(language.__file__).resolve().parent
# Written the same way in both languages, or names.
SHARED = {"Studio 2D", "Studio 3D", "Rotation", "Torii", "Messages", "Branches", "Widgets",
          "Archive…", "Options", "Placement", "Texture…", "Local", "Position", "Rotation °", "Zoom", "Version",
          "Description", "Date", "Cube", "Chrome", "Image", "°", "%", "°C", "MHz", "W", "V", "h", "min", "s", ""}
UNITS = re.compile(r"\d\s?(FPS|KiB|MiB|GiB|images/s|Kio|Mio|Gio)\b")


def sources():
    """Text given to tr in the code, including the names stored in tables."""
    found = {"Quality hint " + name for name in performance.QUALITIES}
    for path in SOURCES.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr" \
                    and isinstance(node.args[0], ast.Constant):
                found.add(node.args[0].value)
    found.update(store.KINDS, store.FINISHES, performance.QUALITIES, motion.ANIMATIONS)
    found.update(assistant.MATCHES)
    found.update(blocks.PALETTES, blocks.BLOCKS, blocks.LAYOUTS, store.SIZES, store.FONTS)
    found.update(templates.TEMPLATES, (entry.about for entry in templates.TEMPLATES.values()), [templates.LICENSE])
    found.update(name for names in store.STYLES.values() for name in names if name)
    found.update(store.USUAL.values(), (name for _, name, _ in weather.SKIES))
    found.update("Text on the " + side for side in store.ALIGNS if side != "center")
    found.update(motion_panel.PROPERTY_LABELS.values())
    found.update(font_dialog.CATEGORY_LABELS.values())
    found.update(drivers.OWNERS.values(), drivers.PLACES.values(), drivers.REASONS.values(), [metric_picker.NOTICE])
    found.update(metrics.TEXTS.values(), metric_picker.GROUPS.values())
    for name, unit, _, _ in metrics.METRICS.values():
        found.update((name, unit))
    return found


class TableTests(unittest.TestCase):
    def test_every_source_text_has_a_translation(self):
        self.assertEqual(sources() - language.FRENCH.keys() - SHARED, set())

    def test_placeholders_and_line_breaks_are_kept(self):
        for source, text in language.FRENCH.items():
            source = language.ENGLISH.get(source, source)
            with self.subTest(source):
                self.assertEqual(sorted(re.findall(r"{\w*}", source)), sorted(re.findall(r"{\w*}", text)))
                self.assertEqual(source.count("\n"), text.count("\n"))
                self.assertEqual(source.endswith("…"), text.endswith("…"))

    def test_french_uses_the_same_form_of_address_as_the_guides(self):
        informal = re.compile(r"(^|[.\n] ?|ou )(Ajoute|Choisis|Enregistre|Attends|Indique|Dépose|Utilise|"
                              r"[Ss]électionne|Exporte|Importe|Déplace|[Rr]etire)\b|\b(tu|ton|ta|tes)\b")
        self.assertEqual([text for text in language.FRENCH.values() if informal.search(text)], [])

    def test_numbers_follow_the_interface(self):
        for code, whole, part in (("en", "1,234,567", "1,234.5"), ("fr", "1\xa0234\xa0567", "1\xa0234,5")):
            with patch.object(language, "current", code):
                self.assertEqual((language.decimal(1234567), language.decimal(1234.5, 1)), (whole, part))


def rows(text):
    """Table rows of a guide: the names in the first cell, then the numbers of the others."""
    for line in text.splitlines():
        if line.startswith("| `"):
            first, *cells = re.split(r"(?<!\\)\|", line.strip("|"))
            rest = re.sub(r"#[0-9a-f]{6}", "", " | ".join(cells)).replace("−", "-")
            yield re.findall(r"`([^`]+)`", first), [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", rest)], line


class GuideTests(unittest.TestCase):
    def labels(self, name):
        text = (ROOT / "docs" / name).read_text()
        return {part.rstrip("…") for label in re.findall(r"\*\*(.+?)\*\*", text) for part in label.split(" → ")}

    def test_guides_name_existing_controls(self):
        shared = {"Studio 3D", "Google Fonts", "+ Widget", "1.3", "2D", "3D"} | SHARED
        for names, table, key in ((("guide.fr.md", "tutoriel-ventilateur.md"), language.FRENCH.values(), "Échap"),
                                  (("guide.md", "fan-tutorial.md"), language.FRENCH, "Esc")):
            known = {re.sub("^[▶❚■]+ ", "", text).rstrip("…") for text in {*table, *shared}} | {key}
            for name in names:
                with self.subTest(name):
                    found = self.labels(name)
                    self.assertGreater(len(found), 20)
                    self.assertEqual(found - known, set())

    def test_both_languages_cover_the_same_ground(self):
        for pair in (("guide.fr.md", "guide.md"), ("tutoriel-ventilateur.md", "fan-tutorial.md"),
                     ("modeles-communaute.md", "community-models.md"), ("capteurs.md", "sensors.md")):
            texts = [(ROOT / "docs" / name).read_text() for name in pair]
            for mark in ("\n## ", "\n### ", "\n| ", "\n- ", "\n1. "):
                with self.subTest(pair=pair, mark=mark):
                    self.assertEqual(*(text.count(mark) for text in texts))

    def test_local_links_lead_somewhere(self):
        def anchors(text):
            titles = re.findall(r"^#+ (.+)$", text, re.M)
            return {re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") for title in titles}

        for page in (*ROOT.glob("README*.md"), *ROOT.glob("docs/*.md")):
            for link in re.findall(r"\]\(([^)]+)\)", page.read_text()):
                if "://" in link:
                    continue
                path, _, anchor = link.partition("#")
                with self.subTest(page=page.name, link=link):
                    target = page.parent / unquote(path) if path else page
                    self.assertTrue(target.exists())
                    if anchor:
                        self.assertIn(anchor, anchors(target.read_text()))

    def test_release_notes_and_readmes_offer_the_published_package(self):
        # Notes are written for a release only. The code can already be ahead.
        published = {tuple(map(int, path.stem[1:].split("."))) for path in ROOT.glob("releases/v*.md")}
        version = ".".join(map(str, max(published)))
        self.assertLessEqual(max(published), tuple(map(int, portable.VERSION.split("."))))
        package = f"conky-atelier_{version}-1_all.deb"
        self.assertTrue((ROOT / "packages" / package).is_file())
        notes = ROOT / f"releases/v{version}.md"
        for page in (notes, *ROOT.glob("README*.md")):
            with self.subTest(page.name):
                self.assertEqual(set(re.findall(r"conky-atelier_[\d.]+-\d+_all\.deb", page.read_text())), {package})
        links = re.findall(r"/blob/v([\d.]+)/([^)]+)", notes.read_text())
        self.assertTrue(links)
        for tag, path in links:
            self.assertEqual(tag, version)
            self.assertTrue((ROOT / path).is_file(), path)

    def test_quality_tables_match_the_code(self):
        for name, table in (("guide.fr.md", language.FRENCH), ("guide.md", {})):
            text = re.sub(r"(?<=\d)[ ,](?=\d{3})", "", (ROOT / "docs" / name).read_text())
            for quality, value in performance.QUALITIES.items():
                row = re.search(rf"^\| \*\*{table.get(quality, quality)}\*\* \| (\d+) \| (\w+) \| (\d+)", text, re.M)
                self.assertEqual((int(row[1]), row[2] in ("Oui", "Yes"), int(row[3])),
                                 (value.fps, value.shadows, value.triangles))

    def test_format_description_matches_the_code(self):
        for page in ("format-atelier-v2.md", "atelier-format.md"):
            text = (ROOT / "docs" / page).read_text()
            text, _, first = text.partition("## Version 1\n")
            head, text = text.split("## scene.json\n")
            scene, _, text = text.partition("## animations.json\n")
            moves, _, links = text.partition("## bindings.json\n")

            def table(part):
                return {key: (numbers, line) for keys, numbers, line in rows(part) for key in keys}

            with self.subTest(page):
                members = table(head)
                self.assertEqual({key: members[key][0][0] * 1024 for key in store.BASE}, store.BASE)
                self.assertEqual({key: members[key][0][-1] for key in portable.META if key != "version"},
                                 {key: limit for key, limit in portable.META.items() if key != "version"})
                self.assertIn(f" {store.MAX_ASSETS} ", head)
                fields = table(scene)
                expected = {**store.RANGES, **portable.CAMERA, "light": (0, 10), "azimuth": (-180, 180),
                            "elevation": (-90, 90)}
                # The finish table repeats these keys in its header.
                ranges = {key: numbers for keys, numbers, _ in rows(scene) for key in keys if len(numbers) in (2, 3)}
                for key, limits in expected.items():
                    self.assertEqual(tuple(ranges[key][:2]), limits, key)
                self.assertEqual(ranges["light"][2], store.empty()["light"])
                self.assertLessEqual({*store.item("Cube"), *store.KINDS, *store.empty()} - {*store.MOTION},
                                     fields.keys())
                for name, (color, *values) in store.FINISHES.items():
                    self.assertEqual(fields[name][0], values)
                    self.assertIn(color, fields[name][1])
                entries = table(moves)
                self.assertLessEqual({*motion.animation("Spin", ""), *motion.ANIMATIONS}, entries.keys())
                for key, limits in motion.RANGES.items():
                    self.assertEqual(tuple(entries[key][0][:2]), limits, key)
                self.assertEqual(entries["low"][0], [*motion.levels("Glow"), *motion.levels("Resize")])
                for kind, used in motion.ANIMATIONS.items():
                    cells = entries[kind][1].split("|")
                    self.assertEqual(tuple(re.findall("`(.+?)`", cells[2])), used)
                    self.assertEqual(self.kinds(cells[3]), {k for k in store.KINDS if kind in motion.presets_for(k)})
                entries = table(links.split("1.3.1")[0])
                self.assertLessEqual({*motion.binding("cpu.load", "", "scale")}, entries.keys())
                properties = {key: (numbers, line) for keys, numbers, line in rows(links.split("`property` |")[-1])
                              for key in keys if key in motion.PROPERTIES}
                self.assertEqual(properties.keys(), motion.PROPERTIES.keys())
                for key, (limits, _) in motion.PROPERTIES.items():
                    numbers, line = properties[key]
                    self.assertEqual(tuple(numbers[:2]), limits, key)
                    self.assertEqual(self.kinds(line.split("|")[3]),
                                     {k for k in store.KINDS if key in motion.properties_for(k)}, key)
                self.assertEqual({key: tuple(entries[key][0]) for key in entries if key in metrics.METRICS},
                                 {key: value[2:] for key, value in metrics.METRICS.items()})
                texts = {name for name in metrics.TEXTS if f"`{name}`" in links}
                self.assertEqual(texts, metrics.TEXTS.keys())
                elements = links[links.index("1.3.1"):]
                self.assertEqual(set(re.findall(r"`([a-z]+\.[a-z]+)`", elements.split("\n\n")[1])),
                                 metrics.ITEMS.keys())
                for example in re.findall(r"`(\w+\.\w+:[^`]+)`", elements):
                    self.assertTrue(metrics.valid(example), example)
                scene, bindings = (json.loads(block) for block in re.findall(r"```json\n(.+?)```", links, re.S))
                store.validate({**store.unpack(scene), "animations": [], "bindings": bindings})
                for key in model_import.SUPPORTED:
                    self.assertIn(key, links)
                if first:
                    old = table(first)
                    self.assertEqual({key: old[key][0][0] * 1024 for key in portable.LIMITS if key != portable.MODEL},
                                     {key: limit for key, limit in portable.LIMITS.items() if key != portable.MODEL})

    @staticmethod
    def kinds(cell):
        """Read a cell such as “All except `Light`” or “Shapes and `Model`”."""
        named = set(re.findall("`(.+?)`", cell))
        if re.search("Tous|All", cell):
            return set(store.KINDS) - named
        return named | (set(store.SHAPES) if re.search("Formes|Shapes", cell) else set())


class WindowTests(DesktopCase):
    def texts(self, window):
        """What a window shows: titles, labels, buttons, menus, lists, hints and suffixes."""
        found = set()
        for widget in [window, *window.findChildren(QWidget)]:
            for name in ("windowTitle", "text", "title", "toolTip", "placeholderText"):
                read = getattr(widget, name, None)
                if callable(read):
                    found.add(read())
            if isinstance(widget, QAbstractSpinBox):
                found.add(widget.suffix())
            if isinstance(widget, QComboBox):
                found.update(widget.itemText(i) for i in range(widget.count()))
            if isinstance(widget, QListWidget):
                found.update(widget.item(i).text() for i in range(widget.count()))
            if isinstance(widget, QTreeWidget):
                rows = QTreeWidgetItemIterator(widget)
                while rows.value():
                    found.update(rows.value().text(column) for column in range(widget.columnCount()))
                    rows += 1
            if isinstance(widget, QMenu):
                found.update(action.text() for action in widget.actions())
        return {text.strip() for text in found if isinstance(text, str)}

    def cut(self, window):
        """Labels and buttons narrower than their text."""
        return {w.text() for w in window.findChildren(QWidget)
                if isinstance(w, (QLabel, QAbstractButton)) and w.isVisible() and w.text()
                and not (isinstance(w, QLabel) and (w.wordWrap() or w.objectName() == "doc"))
                and w.width() < w.minimumSizeHint().width()}

    def test_selected_tools_keep_their_width(self):
        # Qt sizes a button for its unchecked style. Bold text would be cut once selected.
        self.assertNotRegex(visual_editor.STYLE, r":checked[^{]*{[^}]*font-weight")

    def windows(self):
        lib.STATE.unlink(missing_ok=True)  # profiles are named at the first launch
        state = lib.load()
        manager = app.Window(state)
        self.addCleanup(manager.tray.hide)
        self.addCleanup(manager.preview.stop)
        manager.present()
        yield "welcome", manager.welcome
        manager.welcome.close()
        manager.show()
        yield "manager", manager
        shown = []
        with patch.object(QDialog, "exec", lambda dialog: shown.append(dialog) or 0):
            manager.settings()
        yield "settings", shown[0]
        for name in ("Canopée", "Reactor 3D"):
            theme = next(t for t in state["themes"].values() if t["name"] == name)
            editor = Editor(theme, manager)
            self.addCleanup(editor.reject)
            editor.show()
            yield name, editor
        uid = state["active"][0]
        placement = Placement(uid, state["themes"][uid], 0, manager)
        placement.show()
        yield "placement", placement
        scene = SceneEditor(dict(name="Test", style={}), manager, 1234.5)
        scene.show()
        yield "scene quality", scene
        editor = self.studio()
        yield "studio", editor
        for kind in store.SHAPES + store.WIDGETS[:-1] + ("Light", "Particles"):
            editor.add(kind)
            target = editor.doc.items[-1]["id"]
            editor.edit_motion(lambda data: (
                data["animations"].append(motion.animation(motion.presets_for(kind)[0], target)),
                data["bindings"].append(motion.binding("memory.free", target, motion.properties_for(kind)[0]))))
            yield "studio " + kind, editor
        picker = metric_picker.MetricPicker(editor, text=True)
        picker.show()
        QTest.qWait(300)
        yield "measurements", picker
        picker.reject()
        google = font_dialog.FontDialog(editor)
        google.show()
        yield "Google Fonts", google
        google.reject()
        editor.show_measures()
        yield "measurements to drag", editor.measures
        editor.measures.reject()
        editor.flat.setChecked(True)
        yield "studio 2D", editor
        editor.doc.selected = []
        editor.refresh()
        yield "scene in 2D", editor
        editor.show_elements()
        for row in range(editor.library.headings.count()):
            editor.library.headings.setCurrentRow(row)
            editor.library.drawing.stop()  # the pictures have their own test
            yield "elements " + editor.library.headings.item(row).text(), editor.library
        editor.library.reject()
        guide = Assistant(editor, Canvas())
        guide.show()
        yield "assistant", guide
        choice = Gallery(editor, Canvas())
        choice.setStyleSheet(visual_editor.STYLE)
        yield "gallery", choice
        choice.reject()
        guide.reject()
        details = ProjectDialog(editor)
        details.show()
        yield "export", details
        viewer = Models(self.work / "models")
        self.addCleanup(viewer.reject)
        viewer.show()
        viewer.open_model(fixtures(self.work) / "Turbine.glb")
        for _ in range(300):
            QTest.qWait(20)
            if viewer.controls.isVisible():
                break
        yield "models", viewer

    def test_windows_speak_one_language_and_show_whole_labels(self):
        english = {language.ENGLISH.get(key, key): text for key, text in language.FRENCH.items()}
        # Standard buttons come from Qt. Each program loads this file when it starts in French.
        buttons = QTranslator()
        folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        self.assertTrue(buttons.load("qtbase_fr", folder))
        self.addCleanup(QApplication.removeTranslator, buttons)
        for code, others in (("fr", english), ("en", {text: key for key, text in english.items()})):
            own = set(english.values()) if code == "fr" else set(english)
            foreign = {text for text, translated in others.items() if text != translated} - own - set(studio.DESIGNS)
            units = {"FPS", "KiB", "MiB", "GiB"} if code == "fr" else {"images/s", "Kio", "Mio", "Gio"}
            (QApplication.installTranslator if code == "fr" else QApplication.removeTranslator)(buttons)
            with patch.dict("os.environ", LANGUAGE=code), patch.object(language, "current", code):
                for name, window in self.windows():
                    with self.subTest(language=code, window=name):
                        QTest.qWait(30)
                        texts = self.texts(window)
                        self.assertEqual(texts & foreign, set())
                        self.assertEqual({t for t in texts if set(UNITS.findall(t)) & units}, set())
                        self.assertEqual(texts & units, set())
                        self.assertEqual(self.cut(window), set())
            self.stop_all()


if __name__ == "__main__":
    unittest.main()
