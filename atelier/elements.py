"""Parts to add to a scene: styles of widgets, icons, and what the models are made of."""

import tempfile
import uuid
from copy import deepcopy
from typing import NamedTuple

import actions
import blocks
import community
import desk
import forms
import metrics
import scene_store as store
import templates
from kit import Kit, title
from language import tr
from metric_picker import plain
from PyQt6.QtCore import QMimeData, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)
from scene_actions import Document

MIME = "application/x-atelier-element"
PLACE = Qt.ItemDataRole.UserRole
PICTURE = QSize(136, 92)
OWN = {"Bars": "Bar", "Gauges": "Gauge", "Charts": "Chart", "Dials": "Dial", "Texts": "Text", "Frames": "Card", "Skies": "Shader"}


class Part(NamedTuple):
    name: str
    objects: list
    bindings: list
    animations: list
    size: tuple = ()  # window of a wallpaper, in pixels
    veil: dict = {}  # how its group fades
    rules: list = []


def cut(scene, rows, name, size=()):
    """The objects of a scene at these places, with their links and movements."""
    objects = [scene["objects"][i] for i in rows]
    ids = {obj["id"] for obj in objects}
    groups = {obj["group"] for obj in objects}
    whole = groups.pop() if len(groups) == 1 else ""  # a group keeps its own fading
    return Part(name[:120], objects, *([e for e in scene[key] if e["target"] in ids] for key in ("bindings", "animations")), size,
                scene["veils"].get(whole, {}), [e for e in scene["rules"] if e["target"] in ids | ({whole} - {""})])


def parts(scene, deep=True):
    """What a scene is made of: its named groups, the readings with what surrounds them, and its other pictures."""
    objects, found, left = scene["objects"], [], []
    wide, high = store.view(scene)
    for key, name in scene["groups"].items():
        found.append(cut(scene, [i for i, obj in enumerate(objects) if obj["group"] == key], name))
    for i, obj in enumerate(objects):
        if obj["group"] in scene["groups"]:
            continue
        a, b, c, d = store.box(obj)
        if obj["kind"] in ("Image", "Shader") and c - a >= wide - 1 and d - b >= high - 1:
            found.insert(0, cut(scene, [i], obj["name"], tuple(scene["size"])))
        else:
            left.append(i)
    front = all(obj["kind"] in store.WIDGETS for obj in objects)
    known, bound = set(), {link["target"] for link in scene["bindings"]}
    for rows in clusters(objects, left, wide * high) if front else [[i] for i in left]:
        if len(rows) > 1:
            text = next((objects[i]["name"] for i in rows if objects[i]["kind"] == "Text"), objects[rows[0]]["name"])
            found.append(cut(scene, rows, text))
            continue
        obj = objects[rows[0]]
        look = obj["kind"], obj["style"], obj["texture"], obj["model"], obj["finish"] if obj["kind"] not in store.WIDGETS else ""
        plain_text = obj["kind"] in blocks.LETTERS and obj["id"] not in bound
        if look not in known and not plain_text and (deep or obj["kind"] in store.WIDGETS):
            known.add(look)
            found.append(cut(scene, rows, obj["name"]))
    return found


def clusters(objects, rows, room):
    """Objects that touch belong together: a value, its name and its card. The margin shrinks until no part fills the scene."""
    boxes = {i: store.box(objects[i]) for i in rows}
    small = [i for i in rows if (boxes[i][2] - boxes[i][0]) * (boxes[i][3] - boxes[i][1]) < room * 0.45]
    for margin in (5, 3, 1.5, 0, -1.5):
        found = [[i] for i in rows if i not in small]
        for i in small:
            a, b, c, d = boxes[i]
            near = [group for group in found if group[0] in small and any(
                "Image" not in (objects[i]["kind"], objects[k]["kind"]) and
                a - margin < boxes[k][2] and boxes[k][0] < c + margin and b - margin < boxes[k][3] and boxes[k][1] < d + margin for k in group)]
            found = [group for group in found if group not in near] + [sorted([i, *(k for group in near for k in group)])]
        areas = [(max(boxes[i][2] for i in group) - min(boxes[i][0] for i in group)) *
                 (max(boxes[i][3] for i in group) - min(boxes[i][1] for i in group)) for group in found if len(group) > 1]
        if max(areas, default=0) < room * 0.4:
            break
    return sorted(found)


def clone(part, source, target):
    """A copy with its own identifiers, whose files are in target. Returns the arguments of Document.insert."""
    ids, groups, objects = {}, {}, []
    whole = uuid.uuid4().hex if len(part.objects) > 1 else ""
    for obj in deepcopy(part.objects):
        ids[obj["id"]] = uuid.uuid4().hex
        obj["id"] = ids[obj["id"]]
        obj["group"] = whole
        for key in ("texture", "model"):
            if obj[key]:
                path = source.paths[obj[key]]
                target.add(path.read_bytes(), path.suffix, source.stats.get(obj[key]))
        objects.append(obj)
    if whole:
        groups[whole] = part.name
    fading = {"veils": {whole: dict(part.veil)} if whole and part.veil else {},
              "rules": [{**entry, "id": uuid.uuid4().hex, "target": ids.get(entry["target"], whole)} for entry in part.rules
                        if entry["target"] in ids or whole]}
    links = [[{**deepcopy(entry), "id": uuid.uuid4().hex, "target": ids[entry["target"]]} for entry in entries]
             for entries in (part.bindings, part.animations)]
    return objects, *links, groups, fading


def readings(sampler):
    """One labelled part for each style of bar, gauge, chart, dial, text, frame and sky."""
    found = {}
    palette = blocks.PALETTES[blocks.DEFAULT]
    for heading, kind in OWN.items():
        found[heading] = []
        for style in store.STYLES[kind]:
            make = blocks.Maker(palette, sampler)
            name = tr(style or store.USUAL[kind])
            color = palette.accents[len(found[heading]) % len(palette.accents)]
            if kind == "Bar":
                make.label(title("cpu.load"), -25, 6, 70, 11, "left")
                make.reading("cpu.load", 38, 6, 44, 11, "right")
                make.link(make.add("Bar", 0, -7, 120, 11 if style in ("Hearts", "Stairs", "Meter") else 8, color, style=style), "cpu.load")
            elif kind == "Gauge":
                make.link(make.add("Gauge", 0, 7, 62, 62, color, text="%", style=style), "cpu.load")
                make.label(title("cpu.load"), 0, -32, 84, 11)
            elif kind == "Chart":
                make.label(title("cpu.load"), -25, 24, 70, 11, "left")
                make.reading("cpu.load", 38, 24, 44, 11, "right")
                make.link(make.add("Chart", 0, -4, 120, 40, color, style=style, text="15,30,17,60,45,68,87,41,63,92"), "cpu.load")
            else:
                size = {"Dial": (80, 80), "Text": (110, 20), "Card": (110, 66), "Shader": (150, 90)}[kind]
                face = palette.ink if kind in ("Dial", "Text") else "#c0c0c0" if style in ("Raised", "Sunken") else color
                make.add(kind, 0, 0, *size, face, style=style, name=name, **({"text": name} if kind == "Text" else {}))
            found[heading].append(Part(name, make.objects, make.bindings, []))
    return found


# The icon of each button, under the action it does.
BUTTONS = {
    "program:browser": "globe", "program:mail": "letter", "program:files": "folder", "program:editor": "sheet", "program:player": "film",
    "program:photos": "picture", "program:terminal": "terminal", "program:calculator": "sums", "program:monitor": "steps",
    "program:settings": "gear", "program:printers": "printer", "folder:home": "person", "folder:documents": "documents",
    "folder:pictures": "pictures", "folder:music": "music", "folder:videos": "film", "folder:downloads": "down",
    "folder:computer": "computer", "folder:trash": "bin", "session:lock": "key", "session:logout": "run", "session:shutdown": "power",
}


def buttons(assets, sampler):
    """An icon and its name for each action, and the ones of the music and of the sound together."""
    found = []

    def start(name):
        make = Kit(assets, sampler, blocks.DEFAULT, store.SIZE)
        found.append((name, make))
        return make

    def picture(make, face, x, y, size):
        texture = forms.picture(assets, 128, 128, lambda p: desk.icon(p, face, 0, 0, 128))
        make.picture(texture, x, y, size, size, name=tr(desk.NAMES[face]))

    for name, family, faces in ((tr("Music player"), "media", dict(previous="previous", play="play", next="next")),
                                (tr("Sound"), "volume", dict(down="quieter", mute="mute", up="louder"))):
        make = start(name)
        for i, (key, face) in enumerate(faces.items()):
            with make.click(f"{family}:{key}"):
                picture(make, face, 32 * (i - 1), 0, 27)
    for action, face in BUTTONS.items():
        family, _, key = action.partition(":")
        name = tr(actions.FAMILIES[family][1][key])
        make = start(name)
        with make.click(action):
            picture(make, face, 0, 8, 32)
            make.label(name.rstrip("…"), 0, -17, 84, 11)["color"] = make.palette.ink
    return [Part(name, make.objects, [], []) for name, make in found]


class Shelf:
    """The parts of one heading and their files."""

    def __init__(self, parts, assets, background="#1b2a30", folder=None):
        self.parts, self.assets, self.background, self.folder = parts, assets, background, folder
        self.pictures, self.texts = {}, {}


class Elements(QDialog):
    """Stays open next to the scene. picked carries a part and its files."""

    picked = pyqtSignal(object, object)

    def __init__(self, parent, canvas, sampler, deep=False):
        super().__init__(parent)
        self.sampler, self.deep = sampler, deep
        self.setWindowTitle(tr("Elements"))
        self.resize(850, 620)
        self.temp = tempfile.TemporaryDirectory()
        self.own = store.Assets(self.temp.name)
        self.shelves = {}
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search in this list: menu, window, clock…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        layout.addWidget(self.search)
        body = QHBoxLayout()
        layout.addLayout(body, 1)
        self.headings = QListWidget()
        self.headings.setFixedWidth(180)
        body.addWidget(self.headings)
        self.list = Pieces()
        self.list.setViewMode(QListView.ViewMode.IconMode)
        self.list.setResizeMode(QListView.ResizeMode.Adjust)
        self.list.setIconSize(PICTURE)
        self.list.setGridSize(PICTURE + QSize(16, 32))
        self.list.setDragEnabled(True)
        self.list.setMovement(QListView.Movement.Static)
        self.list.setDragDropMode(QListView.DragDropMode.DragOnly)
        self.list.itemDoubleClicked.connect(self.pick)
        self.list.itemSelectionChanged.connect(self.allow)
        body.addWidget(self.list, 1)
        self.hint = QLabel(tr("Double-click an element or drag it onto the scene. It arrives with its texts, icons and system links, "
                              "and everything in it can be changed."))
        self.hint.setObjectName("muted")
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        buttons = QHBoxLayout()
        self.add = QPushButton(tr("Add to the scene"))
        self.add.setObjectName("primary")
        self.add.setDefault(True)
        self.add.clicked.connect(self.pick)
        close = QPushButton(tr("Close"))
        close.clicked.connect(self.reject)
        buttons.addStretch()
        buttons.addWidget(close)
        buttons.addWidget(self.add)
        layout.addLayout(buttons)
        self.canvas = canvas  # draws the pictures, away from the screen
        canvas.setParent(self)
        canvas.setWindowFlags(Qt.WindowType.Widget)
        canvas.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        canvas.setGeometry(-400, -400, PICTURE.width(), PICTURE.height())
        canvas.panel.setProperty("clean", True)
        self.queue = []
        self.drawing = QTimer(self, interval=5)
        self.drawing.timeout.connect(self.draw)
        self.fill_headings()
        self.headings.currentItemChanged.connect(self.open)
        self.finished.connect(self.leave)
        self.headings.setCurrentRow(0)

    def fill_headings(self):
        def heading(text):
            item = QListWidgetItem(text.upper())
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.headings.addItem(item)

        def entry(text, key):
            item = QListWidgetItem(text)
            item.setData(PLACE, key)
            self.headings.addItem(item)

        for name in ("Buttons", "Icons", *OWN):
            entry(tr(name), ("own", name))
        shared = community.entries()
        if shared:
            heading(tr("Added"))
            for model in shared:
                entry(model.name, ("shared", model.uid))
        heading(tr("Models"))
        for name, model in templates.TEMPLATES.items():
            if self.deep or model.kind == "2D":
                entry(tr(name), ("model", name))

    def shelf(self, key):
        """Prepare the parts of one heading, once."""
        if key in self.shelves:
            return self.shelves[key]
        kind, name = key
        if kind == "own":
            if name in ("Buttons", "Icons"):
                self.shelves[key] = Shelf(buttons(self.own, self.sampler) if name == "Buttons" else self.icons(), self.own)
            else:
                for heading, found in readings(self.sampler).items():
                    self.shelves["own", heading] = Shelf(found, self.own, blocks.PALETTES[blocks.DEFAULT].background)
            return self.shelves[key]
        folder = tempfile.TemporaryDirectory()
        assets = store.Assets(folder.name)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            if kind == "model":
                scene = templates.build(name, assets, self.sampler)
            else:
                scene, *_ = store.load(community.file(name), assets)
        except (OSError, ValueError):
            scene = store.empty()  # a file removed since the window was opened
        finally:
            QApplication.restoreOverrideCursor()
        self.shelves[key] = Shelf(parts(scene, self.deep), assets, scene["background"], folder)
        if self.sampler:  # the names of programs, of the system… as they will appear
            sources = {link["source"] for part in self.shelves[key].parts for link in part.bindings if metrics.is_text(link["source"])}
            self.shelves[key].texts = self.sampler.sample(sources)
        return self.shelves[key]

    def icons(self):
        make = Kit(self.own, self.sampler, blocks.DEFAULT, store.SIZE)
        found = []
        for name, text in desk.NAMES.items():
            texture = forms.picture(self.own, 128, 128, lambda p, n=name: desk.icon(p, n, 0, 0, 128))
            obj = make.picture(texture, 0, 0, 30, 30, name=tr(text))
            obj["group"] = ""
            found.append(Part(tr(text), [obj], [], []))
        return found

    def open(self, item, _=None):
        key = item.data(PLACE) if item else None
        if key is None:
            return
        self.current = self.shelf(tuple(key))
        self.list.clear()
        for i, part in enumerate(self.current.parts):
            entry = QListWidgetItem(self.current.pictures.get(i) or QIcon(), part.name)
            entry.setData(PLACE, i)
            entry.setSizeHint(PICTURE + QSize(14, 28))
            self.list.addItem(entry)
        self.queue = [i for i in range(len(self.current.parts)) if i not in self.current.pictures]
        self.pending = None
        self.filter()
        self.drawing.start()

    def filter(self, *_):
        words = plain(self.search.text()).split()
        first = None
        for item in map(self.list.item, range(self.list.count())):
            item.setHidden(not all(word in plain(item.text()) for word in words))
            first = first or (None if item.isHidden() else item)
        self.list.setCurrentItem(first)
        self.allow()

    def allow(self):
        self.add.setEnabled(self.part() is not None)

    def part(self):
        item = self.list.currentItem()
        return self.current.parts[item.data(PLACE)] if item and item.isSelected() and not item.isHidden() else None

    def pick(self, *_):
        if self.part():
            self.picked.emit(self.part(), self.current.assets)

    def draw(self):
        """Draw one picture at a time. The gauges and the dials appear after a few images."""
        if self.pending is None:
            if not self.queue:
                self.drawing.stop()
                return
            self.pending = self.queue.pop(0)
            part = self.current.parts[self.pending]
            objects, bindings, _, groups, fading = clone(part, self.current.assets, self.current.assets)
            scene = store.empty()
            scene.update(objects=objects, background=self.current.background, groups=groups, veils=fading["veils"])
            for obj in objects:
                obj["visible"] = True
            for link in bindings:
                if self.current.texts.get(link["source"]):
                    next(obj for obj in objects if obj["id"] == link["target"])["text"] = str(self.current.texts[link["source"]])[:120]
            blocks.fit(scene)
            document = Document(scene, self.current.assets)
            document.selected = []
            if not self.canvas.isVisible():
                self.canvas.show()
            self.canvas.render_scene(document)
            self.canvas.grabFramebuffer()
            self.waits = 2
            return
        if self.waits:
            self.waits -= 1
            self.canvas.grabFramebuffer()
            return
        if not self.canvas.panel.modelsReady():
            return
        icon = QIcon(QPixmap.fromImage(self.canvas.grabFramebuffer()))
        self.current.pictures[self.pending] = icon
        if self.pending < self.list.count():
            self.list.item(self.pending).setIcon(icon)
        self.pending = None

    def leave(self, *_):
        self.drawing.stop()
        self.canvas.shutdown()
        for shelf in self.shelves.values():
            if shelf.folder:
                shelf.folder.cleanup()
        self.temp.cleanup()


class Pieces(QListWidget):
    """The parts can be dragged onto the scene."""

    def mimeData(self, items):
        data = QMimeData()
        if items:
            data.setData(MIME, b"1")
        return data


def write(path, part, assets, project):
    """Keep a part in a file, as a small scene of its own. The folder of path receives its files."""
    target = store.Assets(path.parent)
    objects, bindings, animations, groups, fading = clone(part, assets, target)
    scene = store.empty()
    scene.update(objects=objects, bindings=bindings, animations=animations, groups=groups, **fading)
    Document(scene, target).stack()
    blocks.fit(scene)
    store.write(path, scene, target, project)


def read(path):
    """The part kept in a file, and its files next to it."""
    assets = store.Assets(path.parent)
    scene, project, _ = store.load(path, assets)
    return cut(scene, range(len(scene["objects"])), project.meta["name"]), assets
