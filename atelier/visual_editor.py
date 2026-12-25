"""Conky Atelier Studio. All scene edits operate on data, never on user QML."""

import json
import sys
import tempfile
import time
import uuid
from copy import deepcopy
from pathlib import Path

import blocks
import language
import library
import metrics
import model_import
import performance
import portable
import scene_store as store
import studio
import templates
from assistant import Assistant, swatches
from gallery import Gallery
from language import tr
from metric_picker import MetricPicker, dragged
from motion import Motion
from motion_panel import Animations, Bindings
from project_dialog import ProjectDialog
from PyQt6.QtCore import (
    QDate,
    QElapsedTimer,
    QEventLoop,
    QLibraryInfo,
    QObject,
    QProcess,
    QSignalBlocker,
    Qt,
    QThread,
    QTime,
    QTimer,
    QTranslator,
    QUrl,
    pyqtSignal,
    pyqtSlot,
)
from PyQt6.QtGui import QColor, QIcon, QKeySequence, QShortcut
from PyQt6.QtQuickWidgets import QQuickWidget
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)
from reactor import Band
from scene_actions import Document

STYLE = """
QMainWindow, QDialog, QWidget#side, QScrollArea, QWidget#inspector {background:#162328;}
QWidget {font-size:13px; color:#e4efea;}
QWidget#center {background:#0d191e;}
QLabel#brand {color:#bcedb1; font-size:21px; font-weight:700;}
QLabel#head {color:#92cec1; letter-spacing:1px; font-size:12px; font-weight:700;}
QLabel#muted {color:#a1b6ba; font-size:12px;}
QLabel#doc {color:#d8e6e5; font-weight:600; font-size:15px;}
QPushButton, QComboBox, QLineEdit, QDoubleSpinBox {background:#23363b; border:1px solid #354c50;
 padding:6px; border-radius:5px;}
QPushButton:hover, QComboBox:hover {background:#314b4e; border-color:#55877e;}
QPushButton#swatch {padding:2px;}
QPushButton#swatch:checked {background:#23363b; border:2px solid #b4edaf;}
QPushButton:checked, QPushButton#primary {background:#b4edaf; border-color:#b4edaf; color:#132e27;}
QPushButton#primary {font-weight:600;}
QPushButton:disabled {color:#667c80; background:#1b292e;}
QListWidget, QTreeWidget, QPlainTextEdit, QComboBox QAbstractItemView {background:#101d22; border:1px solid #2b4046; border-radius:6px; outline:0;}
QListWidget::item {padding:6px 3px; border-radius:4px;}
QTreeWidget::item {padding:4px 3px;}
QHeaderView::section {background:#162328; color:#a1b6ba; border:0; padding:5px;}
QListWidget::item:selected, QTreeWidget::item:selected, QMenu::item:selected {background:#315654; color:#e0fff3;}
QCheckBox {spacing:6px;}
QScrollArea {border:0;}
QScrollBar:vertical {width:8px; background:#162328;}
QScrollBar::handle:vertical {background:#435960; border-radius:4px; min-height:36px;}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height:0;}
QDoubleSpinBox {padding:5px 1px 5px 3px; font-size:12px;}
QMenu {background:#203239; border:1px solid #425958;}
QMenu::item {padding:6px 18px;}
QToolTip {color:#152329; background:#dbefea;}
"""
XYZ = ("x", "y", "z", "rx", "ry", "rz", "sx", "sy", "sz")
DRIFT = 360 / 76  # particle rotation in degrees per second
FILE_FILTER = "Conky Atelier (*.atelier *.ATELIER)"


def button(text, fn=None, primary=False):
    b = QPushButton(tr(text))
    if primary:
        b.setObjectName("primary")
    if fn:
        b.clicked.connect(fn)
    return b


def label(text, style=""):
    w = QLabel(tr(text))
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setObjectName(style)
    return w


def row(*widgets):
    layout = QHBoxLayout()
    layout.setSpacing(5)
    for w in widgets:
        if w is None:
            layout.addStretch()
        else:
            layout.addWidget(w)
    return layout


def section(layout, text):
    layout.addSpacing(5)
    layout.addWidget(label(tr(text).upper(), "head"))


def block(widget, method, value):
    with QSignalBlocker(widget):
        getattr(widget, method)(value)


def menu_button(text, options):
    b = button(text)
    m = QMenu(b)
    for name, function in options:
        m.addAction(tr(name), function)
    b.setMenu(m)
    return b


# Properties of Studio.qml that follow motion.py, with their value at rest.
LIVE_COMMON = {"x": ("shiftX", 0.0), "y": ("shiftY", 0.0), "z": ("shiftZ", 0.0), "rz": ("turnZ", 0.0),
               "k": ("swell", 1.0), "fade": ("fade", 1.0), "color": ("tint", "")}
LIVE_NODE = {**LIVE_COMMON, "rx": ("turnX", 0.0), "ry": ("turnY", 0.0),
             "emission": ("glow", -1.0), "power": ("gain", 1.0)}
LIVE_WIDGET = {**LIVE_COMMON, "value": ("reading", float("nan")), "text": ("columns", ""),
               "missing": ("missing", False)}


class Measure(QThread):
    """Read sensors away from the interface. A battery can take 100 ms to answer."""

    done = pyqtSignal(object, bool)

    def __init__(self, parent):
        super().__init__(parent)
        self.sampler = metrics.Sampler()
        self.names = ()
        self.primed = set()

    def run(self):
        unplugged = studio.power_source() == "battery"
        # A new counter needs two readings. The others answer at once.
        fresh = {name for name in self.names if metrics.split(name)[0] in metrics.COUNTERS} - self.primed
        if fresh:
            self.sampler.prime(fresh)
            self.primed |= fresh
            self.msleep(350)
        self.done.emit(self.sampler.sample(self.names), unplugged)


class Meshes(QObject):
    """Shapes that Qt Quick 3D does not provide."""

    @pyqtSlot(QObject, result=QObject)
    def ring(self, owner):
        band = Band(46, 8, 7)
        band.setParent(owner)  # freed with its object
        return band


class Canvas(QQuickWidget):
    sampled = pyqtSignal(dict)
    state = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.setAcceptDrops(False)  # the window receives them, a Qt Quick view would swallow them
        self.meshes = Meshes(self)
        self.rootContext().setContextProperty("meshes", self.meshes)
        self.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name("Studio.qml").resolve())))
        self.panel = self.rootObject()
        if self.panel is None:
            raise RuntimeError("\n".join(e.toString() for e in self.errors()))
        self.panel.setProperty("comma", "," if language.current == "fr" else ".")
        self.clock = QTimer(self, interval=1000)
        self.clock.timeout.connect(self.tick)
        self.clock.start()
        self.scene = store.empty()
        self.motion = Motion()
        self.measure = Measure(self)
        self.measure.done.connect(self.measured)
        self.values = {}
        self.readings = {}
        self.simulated = None
        self.mode = "stopped"
        self.frames = []
        self.items = []
        self.shown = []
        self.last = time.monotonic()
        self.unplugged = False
        self.suspended = False
        self.quality = performance.QUALITIES[performance.DEFAULT]
        self.animation = QTimer(self)
        self.animation.setTimerType(Qt.TimerType.PreciseTimer)
        self.animation.timeout.connect(self.animate)
        self.sampling = QTimer(self)
        self.sampling.timeout.connect(self.request)
        self.panel.modelLoaded.connect(self.hold_clips)
        self.tick()

    def play(self, mode):
        """stopped shows the edited pose, paused holds the current frame."""
        if mode == "stopped":
            self.motion.reset()
            self.panel.setProperty("drift", 0)
        self.mode = mode
        self.last = time.monotonic()
        self.schedule()
        self.advance(0)
        self.state.emit(mode)

    def set_quality(self, name):
        self.quality = quality = performance.QUALITIES[name]
        self.panel.setProperty("samples", quality.samples)
        self.panel.setProperty("shadowsAllowed", quality.shadows)
        self.panel.setProperty("particleCount", quality.particles)
        self.schedule()

    def suspend(self, hidden):
        """Stop drawing and measuring while a fullscreen application hides the scene."""
        self.suspended = hidden
        self.last = time.monotonic()
        self.schedule()

    def hold_clips(self):
        """Clips embedded in a GLB start on their own, render at full speed and
        add their movement to the scene. Keep the first frame."""
        found = {name: [] for name in ("QQuickTimelineAnimation", "QQuickTimeline")}
        for child in self.panel.findChildren(QObject):
            found.get(child.metaObject().className(), []).append(child)
        for clip in found["QQuickTimelineAnimation"]:
            clip.setProperty("running", False)
        for timeline in found["QQuickTimeline"]:
            timeline.setProperty("currentFrame", 0)

    def ground(self, x, y):
        """Point of the plane z = 0 under a pixel."""
        return self.panel.ground(x, y)

    def animated(self):
        return any(self.scene[key] for key in store.MOTION) or any(
            obj["kind"] == "Particles" and obj["visible"] for obj in self.scene["objects"]
        )

    def lively(self):
        """Whether something moves all the time."""
        links = self.scene["bindings"]
        charts = {obj["id"] for obj in self.scene["objects"] if obj["kind"] == "Chart"}
        return bool(self.scene["animations"]) or any(
            obj["kind"] == "Particles" and obj["visible"] for obj in self.scene["objects"]
        ) or any(link["property"].startswith("spin") for link in links) or (
            any(link["smooth"] for link in links) and any(link["target"] in charts for link in links))

    def continuous(self):
        """A scene that only shows readings is drawn when they arrive, not between them."""
        return self.lively() or any(link["smooth"] for link in self.scene["bindings"])

    def schedule(self):
        """Run timers only for a scene that needs them."""
        rate = performance.frame_rate(self.quality.fps, self.unplugged)
        moving = self.mode == "playing" and self.continuous() and rate > 0 and not self.suspended
        if not moving:
            self.animation.stop()
        elif not self.animation.isActive() or self.animation.interval() != round(1000 / rate):
            self.last = time.monotonic()
            self.animation.start(round(1000 / rate))
        links = self.scene["bindings"]
        self.readings = {link["id"]: self.values[link["source"]] for link in links if link["source"] in self.values}
        if self.suspended or (not links and not moving):
            self.sampling.stop()
            return
        delay = 3000 if self.unplugged else 1000
        if not self.sampling.isActive() or self.sampling.interval() != delay:
            self.sampling.start(delay)
            self.request()
        elif len(self.readings) < len(links):
            self.request()

    def request(self):
        """The power source sets the frame rate even without a system link."""
        if self.isVisible() and not self.measure.isRunning():
            self.measure.names = {link["source"] for link in self.scene["bindings"]}
            self.measure.start()

    def measured(self, values, unplugged):
        self.values, self.unplugged = values, unplugged
        self.schedule()
        if self.mode != "paused" and not self.animation.isActive():
            self.advance(self.sampling.interval() / 1000)
        self.sampled.emit(self.readings)

    def shutdown(self):
        # A late reading must not restart the timers.
        self.mode, self.scene = "stopped", store.empty()
        for timer in (self.clock, self.animation, self.sampling):
            timer.stop()
        self.measure.done.disconnect()
        self.measure.wait()

    def inputs(self):
        if self.simulated is None:
            return self.readings
        return {
            link["id"]: self.readings.get(link["id"]) if link["property"] == "text"
            else link["in_low"] + self.simulated * (link["in_high"] - link["in_low"])
            for link in self.scene["bindings"]
        }

    def animate(self):
        now = time.monotonic()
        # A long interruption must not make the scene jump.
        elapsed, self.last = min(now - self.last, 0.25), now
        if self.isVisible():
            self.panel.setProperty("drift", (self.panel.property("drift") + elapsed * DRIFT) % 360)
            self.advance(elapsed)
            if not self.motion.moving and not self.lively():
                self.animation.stop()  # everything has reached its reading, the next one starts it again

    def advance(self, elapsed):
        step = self.motion.step if self.quality.fps else self.motion.still
        frames = [] if self.mode == "stopped" else step(self.scene, elapsed, self.inputs())
        self.frames = frames
        self.show_frames(frames)

    def show_frames(self, frames):
        """Write only the properties that changed. A still object costs nothing."""
        objects = self.scene["objects"]
        frames = frames or [{}] * len(objects)
        if not self.items:
            self.items = [self.panel.movable(row) for row in range(len(objects))]
            self.shown = [None] * len(objects)
        for row, (item, old, new) in enumerate(zip(self.items, self.shown, frames)):
            if new != old:
                live = LIVE_WIDGET if objects[row]["kind"] in store.WIDGETS else LIVE_NODE
                for key in live if old is None else old.keys() | new.keys():
                    if key in live and (old is None or old.get(key) != new.get(key)):
                        name, rest = live[key]
                        item.setProperty(name, new.get(key, rest))
        self.shown = frames

    def tick(self):
        self.panel.setProperty("stamp", QTime.currentTime().toString("HH:mm"))
        self.panel.setProperty("dateText", QDate.currentDate().toString("dd/MM/yyyy"))

    def render_scene(self, doc):
        data = deepcopy(doc.data)
        for obj in data["objects"]:
            obj["overlay"] = obj["kind"] in store.WIDGETS
            for key in ("model", "texture"):
                if obj[key]:
                    obj[key] = QUrl.fromLocalFile(str(doc.assets.paths[obj[key]].absolute())).toString()
        self.panel.setProperty("payload", json.dumps(data, allow_nan=False))
        self.panel.setProperty("current", doc.current)
        self.scene = doc.data
        self.items = []  # the objects may have been created again
        self.schedule()
        self.advance(0)

    def picture(self):
        if not self.panel.modelsReady():
            raise ValueError(tr("Wait for the 3D models to load or remove the unreadable model."))
        previous = self.panel.property("clean")
        self.panel.setProperty("clean", True)
        self.show_frames([])
        try:
            frame = self.grabFramebuffer()
            if frame.isNull():
                raise ValueError(tr("The 3D preview could not be loaded."))
            size = self.scene["size"]
            if self.panel.property("framed"):
                # Only what the desktop window shows.
                scale = min(frame.width() / size[0], frame.height() / size[1])
                wide, high = (max(1, round(side * scale)) for side in size)
                frame = frame.copy((frame.width() - wide) // 2, (frame.height() - high) // 2, wide, high)
            return frame
        finally:
            self.panel.setProperty("clean", previous)
            self.show_frames(self.frames)


class Studio(QMainWindow):
    def __init__(self, path=None, demo=True):
        super().__init__()
        area = self.screen().availableGeometry()
        self.resize(min(1240, area.width() - 24), min(805, area.height() - 48))
        self.setMinimumSize(1010, 635)
        self.setStyleSheet(STYLE)
        self.setAcceptDrops(True)
        self.folder = library.BASE / "models"
        self.preview = None
        self.measures = None
        self.chosen = None
        self.temp = None
        self.spins = {}
        self.tools = {}
        self._building = True
        self.layout_ui()
        self.shortcuts()
        self._building = False
        self.simulation()
        self.new(demo and not path)
        if path:
            QTimer.singleShot(0, lambda: self.open_path(Path(path)))

    def layout_ui(self):
        body = QWidget()
        self.setCentralWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(14, 12, 14, 10)
        layout.setSpacing(11)
        self.title = label("", "doc")
        self.title.setMinimumWidth(55)
        self.title.setMaximumWidth(195)
        self.undo = button("Undo", lambda: self.history(False))
        self.redo = button("Redo", lambda: self.history(True))
        files = menu_button(
            "File",
            [
                ("Gallery…", self.gallery),
                ("New dashboard…", self.assistant),
                ("New scene", lambda: self.new(False)),
                ("Orbit example", lambda: self.new(True)),
                ("Fan example", lambda: self.new(store.fan)),
                ("Open…", self.open_dialog),
                ("Save as…", lambda: self.save(True)),
                ("Duplicate project…", self.copy_project),
                ("Project details", self.details),
            ],
        )
        layout.addLayout(
            row(
                label("Studio 3D", "brand"),
                files,
                button("Open…", self.open_dialog),
                self.title,
                None,
                self.undo,
                self.redo,
                button("Desktop test", self.test_desktop),
                button("Activate", self.activate),
                button("Save", lambda: self.save(), True),
                button("Export .atelier", self.share),
            )
        )
        columns = QHBoxLayout()
        columns.setSpacing(13)
        layout.addLayout(columns, 1)
        left = QWidget()
        left.setFixedWidth(202)
        columns.addWidget(left)
        sidebar = QVBoxLayout(left)
        sidebar.setContentsMargins(0, 0, 0, 0)
        sidebar.setSpacing(7)
        section(sidebar, "Dashboard")
        self.add_block = button("+ Block")
        menu = QMenu(self.add_block)
        for name in blocks.BLOCKS:
            menu.addAction(tr(name), lambda n=name: self.insert_block(n))
        compact = menu.addMenu(tr("Compact"))
        for name in blocks.BLOCKS:
            compact.addAction(tr(name), lambda n=name: self.insert_block(n, "Column"))
        self.add_block.setMenu(menu)
        sidebar.addWidget(self.add_block)
        sidebar.addWidget(button("Measurements…", self.show_measures))
        section(sidebar, "Add objects")
        palette = QGridLayout()
        palette.setSpacing(5)
        for i, kind in enumerate(store.SHAPES):
            palette.addWidget(button(kind, lambda _=False, k=kind: self.add(k)), i // 2, i % 2)
        sidebar.addLayout(palette)
        sidebar.addLayout(
            row(
                button("Light", lambda: self.add("Light")), button("Particles", lambda: self.add("Particles"))
            )
        )
        sidebar.addWidget(
            menu_button(
                "+ Widget",
                [
                    ("Image / icon…" if kind == "Image" else kind, lambda _=False, k=kind: self.add(k))
                    for kind in store.WIDGETS
                ],
            )
        )
        sidebar.addWidget(button("Import GLB / glTF…", self.import_dialog))
        sidebar.addWidget(button("Model library…", self.library_dialog))
        section(sidebar, "Layers")
        self.layers = QListWidget()
        self.layers.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.layers.itemSelectionChanged.connect(self.selection)
        self.layers.itemChanged.connect(self.visibility)
        self.layers.setMinimumHeight(72)
        self.layers.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.layers.setToolTip(tr("Ctrl + click for multiple selection"))
        sidebar.addWidget(self.layers, 1)

        def act(mode):
            return lambda: self.action(mode)

        sidebar.addLayout(
            row(
                button("↑", act("up")),
                button("↓", act("down")),
                button("Duplicate", act("duplicate")),
                button("−", act("delete")),
            )
        )
        sidebar.addLayout(row(button("Group", act("group")), button("Ungroup", act("ungroup"))))
        sidebar.addWidget(
            menu_button("Align", [(tr("Axis") + " " + axis.upper(), act(axis)) for axis in "xyz"])
        )
        center = QWidget()
        center.setObjectName("center")
        columns.addWidget(center, 1)
        middle = QVBoxLayout(center)
        middle.setContentsMargins(0, 0, 0, 0)
        middle.setSpacing(6)
        tools = QButtonGroup(self)
        for key, text in (("move", "Move"), ("rotate", "Rotate"), ("scale", "Scale"), ("camera", "Camera")):
            b = button(text, lambda _=False, k=key: self.canvas.panel.setProperty("tool", k))
            b.setCheckable(True)
            tools.addButton(b)
            self.tools[key] = b
        self.tools["move"].setChecked(True)
        self.snap = QCheckBox(tr("Snap"))
        self.snap.toggled.connect(lambda v: setattr(self.doc, "snapping", v))
        self.flat = button("2D")
        self.flat.setCheckable(True)
        self.flat.setToolTip(tr("Front view without depth. Objects align with each other as you move them."))
        self.flat.toggled.connect(self.set_flat)
        middle.addLayout(row(*self.tools.values(), None, self.flat, self.snap))
        self.canvas = Canvas()
        middle.addWidget(self.canvas, 1)
        grid = QCheckBox(tr("Grid"))
        grid.setChecked(True)
        grid.toggled.connect(lambda v: self.canvas.panel.setProperty("grid", v))
        self.playback = button("▶ Play", self.toggle_play)
        self.stop = button("■ Stop", lambda: self.canvas.play("stopped"))
        self.simulate = QCheckBox(tr("Simulate"))
        self.simulate.setToolTip(tr("Replace every system reading with this share of its input range."))
        self.level = QSlider(Qt.Orientation.Horizontal)
        self.level.setRange(0, 100)
        self.level.setValue(50)
        self.level.setMaximumWidth(150)
        self.percent = label("", "muted")
        self.simulate.toggled.connect(self.simulation)
        self.level.valueChanged.connect(self.simulation)
        self.canvas.state.connect(self.playing)
        middle.addLayout(row(self.playback, self.stop, None, self.simulate, self.level, self.percent))
        self.count = label("", "muted")
        self.colors = button("Colors")
        looks = QMenu(self.colors)
        panel = QWidget()
        self.palettes = swatches(panel, self.repaint_all)
        action = QWidgetAction(looks)
        action.setDefaultWidget(panel)
        looks.addAction(action)
        self.colors.setMenu(looks)
        self.fonts = button("Font")
        faces = QMenu(self.fonts)
        for name in store.FONTS:
            action = faces.addAction(tr(name), lambda n=name: self.change("font", n, True))
            action.setCheckable(True)
            action.setData(name)
        self.fonts.setMenu(faces)
        middle.addLayout(row(self.colors, self.fonts, None, grid, button("Fit view", self.reset_camera)))
        self.canvas.panel.beginEdit.connect(self.begin)
        self.canvas.panel.motion.connect(self.drag_motion)
        self.canvas.panel.endEdit.connect(self.end)
        self.scroll = scroll = QScrollArea()
        scroll.setFixedWidth(276)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        columns.addWidget(scroll)
        panel = QWidget()
        panel.setObjectName("inspector")
        scroll.setWidget(panel)
        self.inspector(panel)
        self.instructions = tr("Drag to edit · Right button to orbit · Middle button to pan · Wheel to zoom")
        self.help = label(self.instructions, "muted")
        layout.addLayout(row(self.help, None, self.count))

    def inspector(self, panel):
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 8, 2)
        layout.setSpacing(7)
        self.object_panel = QWidget()
        layout.addWidget(self.object_panel)
        form = QVBoxLayout(self.object_panel)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)
        section(form, "Selection")
        self.name = QLineEdit()
        self.name.setMaxLength(120)
        self.name.editingFinished.connect(
            lambda: self.change("name", self.name.text().strip() or tr("Object"))
        )
        form.addWidget(self.name)
        for prefix, caption in (("", "Position"), ("r", "Rotation °"), ("s", "Scale")):
            form.addWidget(label(caption, "muted"))
            cells = []
            for axis, tint in zip("xyz", ("#ff9b88", "#9de4b1", "#8ebdff")):
                k = prefix + axis
                spin = self.spin(k, *store.RANGES[k], step=0.05 if prefix == "s" else 1)
                spin.setPrefix(axis.upper() + " ")
                spin.setStyleSheet("color:" + tint)
                spin.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
                spin.setMinimumWidth(0)
                spin.setMaximumWidth(84)
                cells.append(spin)
            form.addLayout(row(*cells))
        section(form, "Appearance")
        self.text = QLineEdit()
        self.text.setMaxLength(120)
        self.text.editingFinished.connect(lambda: self.change("text", self.text.text()))
        form.addWidget(self.text)
        self.align = QComboBox()
        for name in store.ALIGNS:
            self.align.addItem(tr("Text on the " + name) if name != "center" else tr("Centered text"), name)
        self.align.activated.connect(lambda _: self.change("align", self.align.currentData()))
        form.addWidget(self.align)
        self.finish = QComboBox()
        for name in store.FINISHES:
            self.finish.addItem(tr(name), name)
        self.finish.activated.connect(lambda _: self.change("finish", self.finish.currentData()))
        self.original = QCheckBox(tr("Original materials"))
        self.original.toggled.connect(lambda value: self.change("original", value))
        form.addWidget(self.original)
        form.addWidget(self.finish)
        self.color = button("", lambda: self.choose_color("color"))
        form.addWidget(self.color)
        settings = QFormLayout()
        settings.setVerticalSpacing(4)
        self.settings = settings
        for key, text in (
            ("opacity", "Opacity %"),
            ("metal", "Metalness %"),
            ("rough", "Roughness %"),
            ("reflection", "Reflection %"),
            ("emission", "Emission %"),
            ("power", "Intensity"),
            ("value", "Value"),
        ):
            control = self.spin(key, *store.RANGES[key], step=0.25 if key == "power" else 1)
            settings.addRow(tr(text), control)
        form.addLayout(settings)
        self.texture = button("Texture…", lambda: self.texture_file())
        self.clear = button("×", lambda: self.change("texture", ""))
        form.addLayout(row(self.texture, self.clear))
        self.shadow = QCheckBox(tr("Cast shadows"))
        self.shadow.toggled.connect(lambda value: self.change("shadow", value))
        form.addWidget(self.shadow)
        self.animations = Animations(self.edit_motion)
        self.bindings = Bindings(self.edit_motion)
        self.canvas.sampled.connect(self.bindings.show_reading)
        form.addWidget(self.animations)
        form.addWidget(self.bindings)
        section(layout, "Scene")
        self.bg = button("", lambda: self.choose_color("background"))
        layout.addWidget(self.bg)
        self.shadows = QCheckBox(tr("Scene shadows"))
        self.shadows.toggled.connect(lambda value: self.change("shadows", value, True))
        layout.addWidget(self.shadows)
        self.size = QComboBox()
        self.size.setToolTip(tr("Every size except the standard one follows the screen."))
        self.size.activated.connect(self.resize_scene)
        layout.addWidget(label("Size on the desktop", "muted"))
        layout.addWidget(self.size)
        self.quality = QComboBox()
        for name in performance.QUALITIES:
            self.quality.addItem(performance.describe(name), name)
        self.quality.setCurrentIndex(self.quality.findData(performance.DEFAULT))
        self.quality.setToolTip(tr("For the desktop test and the activation. This choice stays on this computer."))
        self.quality.currentIndexChanged.connect(self.advise)
        # Without a choice here, the scene keeps the quality set in the library.
        self.quality.activated.connect(lambda _: setattr(self, "chosen", self.quality.currentData()))
        self.advice = label("", "muted")
        self.advice.setWordWrap(True)
        layout.addWidget(label("Desktop quality", "muted"))
        layout.addWidget(self.quality)
        layout.addWidget(self.advice)
        global_form = QFormLayout()
        for key, text, lo, hi, step in (
            ("light", "Key light", 0, 10, 0.1),
            ("azimuth", "Azimuth °", -180, 180, 1),
            ("elevation", "Elevation °", -90, 90, 1),
            ("yaw", "Camera XZ °", -360, 360, 1),
            ("pitch", "Camera Y °", -89.5, 89.5, 1),
            ("zoom", "Zoom", 0.2, 12, 0.1),
        ):
            global_form.addRow(tr(text), self.spin(key, lo, hi, step=step, global_field=True))
        layout.addLayout(global_form)
        layout.addStretch()

    def spin(self, key, low, high, step, global_field=False):
        spin = QDoubleSpinBox()
        spin.setRange(low, high)
        spin.setDecimals(2 if step < 1 else 1)
        spin.setSingleStep(step)
        spin.setKeyboardTracking(False)
        spin.valueChanged.connect(lambda value: self.change(key, value, global_field))
        self.spins[key] = spin
        return spin

    def advise(self):
        lines = performance.notes(self.doc.items, self.doc.assets.stats, self.quality.currentData())
        self.advice.setText("\n".join(lines))
        self.advice.setVisible(bool(lines))

    def shortcuts(self):
        for key, fn in (
            ("Ctrl+N", lambda: self.new(False)),
            ("Ctrl+O", self.open_dialog),
            ("Ctrl+S", lambda: self.save()),
            ("Ctrl+Shift+S", lambda: self.save(True)),
            ("Ctrl+Z", lambda: self.history(False)),
            ("Ctrl+Shift+Z", lambda: self.history(True)),
            ("Ctrl+Y", lambda: self.history(True)),
            ("Ctrl+D", lambda: self.action("duplicate")),
            ("Delete", lambda: self.action("delete")),
        ):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(fn)

    def toggle_play(self):
        self.canvas.play("paused" if self.canvas.mode == "playing" else "playing")

    def playing(self, mode):
        self.playback.setText(tr("❚❚ Pause" if mode == "playing" else "▶ Play"))
        self.stop.setEnabled(mode != "stopped")

    def simulation(self):
        on = self.simulate.isChecked()
        self.level.setEnabled(on)
        self.percent.setText(f"{self.level.value()} %" if on else "")
        self.canvas.simulated = self.level.value() / 100 if on else None
        self.canvas.advance(0)

    def edit_motion(self, change, start=False):
        """Apply one undoable change to the animations or system links."""
        if self._building:
            return
        before = self.doc.snapshot()
        change(self.doc.data)
        try:
            self.doc.commit(before)
        except ValueError as exc:
            self.message(exc)
            start = False
        self.refresh(False)
        if start and self.canvas.mode != "playing":
            self.canvas.play("playing")

    def message(self, exc):
        box = QMessageBox(self)
        box.setWindowTitle("Conky Atelier")
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(str(exc))
        box.exec()

    def switch(self, data, temp, assets, project=None, path=None):
        old = self.temp
        self.temp = temp
        self.doc = Document(data, assets)
        self.canvas.play("stopped")
        self.project = project
        self.activated = None
        self.exported = None
        self.path = path
        self.legacy_source = None
        self.origin = None
        self.help.setText(self.instructions)
        self.source = path or Path(project.meta["name"] if project else tr("My scene"))
        self.doc.snapping = self.snap.isChecked()
        if data["objects"]:
            block(self.flat, "setChecked", blocks.is_flat(data))
        self.show_flat()
        self.saved = deepcopy(data)
        self.refresh()
        if old:
            old.cleanup()

    def new(self, demo=False):
        if self.temp and not self.confirm():
            return
        temp = tempfile.TemporaryDirectory()
        assets = store.Assets(temp.name)
        try:
            data = demo(assets) if callable(demo) else store.starter() if demo else store.empty()
        except (OSError, ValueError) as exc:
            temp.cleanup()
            self.message(exc)
            return
        self.switch(data, temp, assets)

    def assistant(self):
        """Build a dashboard from a few choices, then open it here or show it on the desktop."""
        if not self.confirm():
            return
        window = Assistant(self, Canvas())
        if self.ask(window):
            temp = tempfile.TemporaryDirectory()
            self.receive(window, temp, store.Assets(temp.name), tr("My dashboard"))

    def gallery(self):
        """Start from a ready-made model."""
        if not self.confirm():
            return
        window = Gallery(self, Canvas())
        if self.ask(window):
            self.receive(window, window.temp, window.assets, window.heading.text(),
                         templates.TEMPLATES.get(window.name), window.project)

    @staticmethod
    def ask(window):
        window.setStyleSheet(STYLE)
        done = window.exec()
        window.deleteLater()
        return done

    def receive(self, window, temp, assets, name, origin=None, project=None):
        activate = window.activate
        self.switch(window.scene, temp, assets, project)
        self.origin = origin
        self.source = Path(name)
        self.saved = store.empty()  # a new dashboard is not saved yet
        self.doc.select([])
        self.refresh()
        self.canvas.play("playing")
        if activate:
            wait = QElapsedTimer()
            wait.start()
            while not self.canvas.panel.modelsReady() and wait.elapsed() < 5000:
                QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents, 20)
            for _ in range(2):  # the gauges are painted after a first image
                self.canvas.grabFramebuffer()
                QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
            self.activate()

    def guide(self, choose):
        """Open the gallery or the assistant alone. This window appears only to edit the scene."""
        hidden = Qt.WidgetAttribute.WA_DontShowOnScreen
        self.setAttribute(hidden)
        self.show()
        before = self.temp
        choose()
        if self.temp is before or self.activated:
            self.saved = self.doc.data  # the library keeps the scene and can open it again
            self.close()
            return
        self.hide()
        self.setAttribute(hidden, False)
        self.show()

    def open_copy(self, path):
        """Edit a scene of the library. Its file there is replaced by an activation only."""
        temp = tempfile.TemporaryDirectory()
        assets = store.Assets(temp.name)
        try:
            data, project, _ = store.load(path, assets)
        except (OSError, ValueError) as exc:
            temp.cleanup()
            self.message(exc)
            return
        self.switch(data, temp, assets, project)

    def set_flat(self, on):
        camera = self.doc.data["camera"]
        if on and (camera["yaw"] or camera["pitch"]):
            self.edit_motion(lambda data: data["camera"].update(yaw=0, pitch=0))
        self.show_flat()
        self.refresh(False)

    def show_flat(self):
        on = self.flat.isChecked()
        self.doc.flat = on
        self.canvas.panel.setProperty("flat", on)
        for key in ("z", "rx", "ry", "sz"):
            self.spins[key].setVisible(not on)
        for key in ("x", "y", "rz", "sx", "sy"):
            self.spins[key].setMaximumWidth(260 if on else 84)
        self.tools["camera"].setVisible(not on)
        if on and self.tools["camera"].isChecked():
            self.tools["move"].click()
        self.help.setText(self.instructions if not on else
                          tr("Drag to edit · Right button to move the view · Wheel to zoom"))

    def repaint_all(self, name):
        self.edit_motion(lambda data: blocks.paint(data, name))

    def palette_name(self):
        return blocks.current(self.doc.data) or blocks.DEFAULT

    def insert(self, objects, bindings, size, spot=None):
        """Add linked objects at a place of the scene, or at the first free one."""
        data = self.doc.data
        free = spot or blocks.free_spot(data, size)
        grow = not free and self.flat.isChecked()
        if grow:
            left, bottom, *_ = blocks.bounds(data)
            free = left + size[0] / 2, bottom - blocks.GAP - size[1] / 2
        blocks.shift(objects, *(free or (0, 0)))
        try:
            self.doc.insert(objects, bindings, blocks.fit if grow else None)
        except ValueError as exc:
            self.message(exc)
        self.refresh()
        if self.canvas.mode != "playing":
            self.canvas.play("playing")

    def insert_block(self, name, style="Tiles"):
        self.insert(*blocks.block(name, style, self.palette_name(), self.bindings.sampler))

    def insert_measure(self, source, spot=None):
        self.insert(*blocks.widget(source, self.palette_name(), self.bindings.sampler), spot)

    def resize_scene(self, _):
        size = self.size.currentData()
        self.edit_motion(blocks.fit if size == "fit" else lambda data: data.update(size=list(size)))

    def show_measures(self):
        if not self.measures:
            self.measures = MetricPicker(self, text=True, stay=True)
            self.measures.picked.connect(self.insert_measure)
            self.measures.finished.connect(self.forget_measures)
        self.measures.show()
        self.measures.raise_()

    def forget_measures(self):
        self.measures.deleteLater()
        self.measures = None

    def refresh(self, rebuild=True):
        self._building = True
        doc = self.doc
        self.canvas.render_scene(doc)
        self.canvas.panel.setProperty("guides", doc.guides)
        if rebuild:
            with QSignalBlocker(self.layers):
                self.layers.clear()
                for i, obj in enumerate(doc.items):
                    entry = QListWidgetItem(("↳ " if obj["group"] else "") + obj["name"])
                    entry.setCheckState(Qt.CheckState.Checked if obj["visible"] else Qt.CheckState.Unchecked)
                    self.layers.addItem(entry)
                    entry.setSelected(i in doc.selected)
        self.playback.setEnabled(self.canvas.animated())
        self.simulate.setEnabled(bool(doc.data["bindings"]))
        self.count.setText(tr("Objects · {n}     Selected · {s}").format(n=len(doc.items), s=len(doc.selected)))
        self.undo.setEnabled(bool(doc.undo_stack))
        self.redo.setEnabled(bool(doc.redo_stack))
        title = self.source.stem + (" *" if doc.data != self.saved else "")
        self.title.setText(title if len(title) <= 24 else title[:19] + "…" + title[-4:])
        self.setWindowTitle(title + " · Conky Atelier Studio")
        self.object_panel.setVisible(doc.current >= 0)
        self.advise()
        for key in ("yaw", "pitch", "zoom"):
            block(self.spins[key], "setValue", doc.data["camera"][key])
        for key in ("light", "azimuth", "elevation"):
            block(self.spins[key], "setValue", doc.data[key])
        block(self.shadows, "setChecked", doc.data["shadows"])
        for action in self.fonts.menu().actions():
            action.setChecked(action.data() == doc.data["font"])
        with QSignalBlocker(self.size):
            self.size.clear()
            size = tuple(doc.data["size"])
            for name, sides in store.SIZES.items():
                self.size.addItem(tr("{name} · {w} × {h}").format(name=tr(name), w=sides[0], h=sides[1]), sides)
            if size not in store.SIZES.values():
                self.size.insertItem(0, tr("{name} · {w} × {h}").format(name=tr("Fitted"), w=size[0], h=size[1]), size)
            if doc.items:
                self.size.addItem(tr("Fit to the content"), "fit")
            self.size.setCurrentIndex(0 if size not in store.SIZES.values() else [*store.SIZES.values()].index(size))
        self.swatch(self.bg, tr("Background"), doc.data["background"])
        if doc.current >= 0:
            obj = doc.items[doc.current]
            for k in (*XYZ, "opacity", "metal", "rough", "reflection", "emission", "power", "value"):
                block(self.spins[k], "setValue", obj[k])
            self.name.setText(obj["name"])
            self.text.setText(obj["text"])
            self.text.setVisible(obj["kind"] in ("Text", "Counter", "Gauge", "Chart"))
            self.text.setPlaceholderText(
                tr("Comma-separated values") if obj["kind"] == "Chart" else tr("Text or suffix")
            )
            self.align.setVisible(obj["kind"] in blocks.LETTERS)
            self.align.setCurrentIndex(store.ALIGNS.index(obj["align"]))
            shape = obj["kind"] in store.SHAPES or obj["kind"] == "Model"
            self.original.setVisible(obj["kind"] == "Model")
            block(self.original, "setChecked", obj["original"])
            self.finish.setVisible(shape)
            self.finish.setCurrentIndex(self.finish.findData(obj["finish"]))
            self.shadow.setVisible(shape)
            block(self.shadow, "setChecked", obj["shadow"])
            self.texture.setVisible(shape or obj["kind"] == "Image")
            self.texture.setText(tr("Change texture…") if obj["texture"] else tr("Texture…"))
            self.clear.setVisible(shape and bool(obj["texture"]))
            self.swatch(self.color, tr("Color"), obj["color"])
            self.color.setVisible(obj["kind"] != "Image")
            self.settings.setRowVisible(self.spins["opacity"], obj["kind"] != "Light")
            self.settings.setRowVisible(self.spins["value"], obj["kind"] in ("Counter", "Gauge", "Bar"))
            self.settings.setRowVisible(self.spins["power"], obj["kind"] == "Light")
            for key in ("metal", "rough", "reflection", "emission"):
                self.settings.setRowVisible(self.spins[key], shape)
            self.animations.load(obj, doc.data)
            self.bindings.load(obj, doc.data)
            self.bindings.show_reading(self.canvas.readings)
        self._building = False

    @staticmethod
    def swatch(widget, name, color):
        widget.setText(name + "    " + color.upper())
        widget.setStyleSheet("border-left: 18px solid " + color + "; text-align:left;")

    def selection(self):
        rows = [self.layers.row(i) for i in self.layers.selectedItems()]
        current = self.layers.currentRow()
        if current in rows:
            rows.remove(current)
            rows.append(current)
        self.doc.select(rows)
        with QSignalBlocker(self.layers):
            for i in range(self.layers.count()):
                self.layers.item(i).setSelected(i in self.doc.selected)
        self.refresh(False)

    def visibility(self, entry):
        before = self.doc.snapshot()
        self.doc.items[self.layers.row(entry)]["visible"] = entry.checkState() == Qt.CheckState.Checked
        self.doc.commit(before)
        self.refresh(False)

    def change(self, key, value, global_field=False):
        if self._building:
            return
        doc = self.doc
        before = doc.snapshot()
        if global_field:
            container = doc.data["camera"] if key in store.DEFAULT_CAMERA else doc.data
            container[key] = value
        elif doc.current >= 0:
            obj = doc.items[doc.current]
            if key in XYZ:
                doc.transform(before[0]["objects"], {key: value})
            elif key == "finish":
                store.finish(obj, value)
            else:
                obj[key] = value
                if key in ("color", "opacity", "metal", "rough", "reflection", "emission", "texture"):
                    obj["original"] = False
        doc.commit(before)
        self.refresh(key == "name")

    def choose_color(self, key):
        is_bg = key == "background"
        source = self.doc.data if is_bg else self.doc.items[self.doc.current]
        color = QColorDialog.getColor(QColor(source[key]), self)
        if color.isValid():
            self.change(key, color.name(), is_bg)

    def begin(self, row, mode, axis, extend):
        self.doc.begin(row, mode, axis, extend)
        self.refresh()

    def drag_motion(self, dx, dy):
        self.doc.motion(dx, dy, 241 * self.canvas.panel.property("base"))
        self.refresh(False)

    def end(self):
        if self.doc.drag:
            self.doc.end()
            self.refresh(False)

    def history(self, redo):
        self.doc.history(redo)
        self.refresh()

    def action(self, mode):
        try:
            self.doc.action(mode)
        except ValueError as exc:
            self.message(exc)
        self.refresh()

    def reset_camera(self):
        self.change("camera", store.DEFAULT_CAMERA.copy(), True)

    def add(self, kind, **values):
        if kind == "Image" and not values.get("texture"):
            self.texture_file(True)
            return
        if kind == "Chart":
            values.setdefault("text", "15,30,17,60,45,68,87,41,63,92")
        if kind in ("Gauge", "Counter"):
            values.setdefault("text", "%")
        if self.flat.isChecked() and kind in store.WIDGETS:
            values.setdefault("z", 0)
        if kind == "Card":
            values.setdefault("color", blocks.PALETTES[self.palette_name()].surface)
        try:
            self.doc.add(store.item(kind, **values))
        except ValueError as exc:
            self.message(exc)
        self.refresh()

    def texture_file(self, new=False):
        name, _ = QFileDialog.getOpenFileName(
            self, tr("Texture…"), "", "PNG / JPEG (*.png *.jpg *.jpeg *.PNG *.JPG *.JPEG)"
        )
        if not name:
            return
        try:
            key = self.doc.assets.add(store.png(Path(name)), ".png")
            if new:
                self.add("Image", texture=key, name=Path(name).stem[:120])
            else:
                self.change("texture", key)
        except (ValueError, OSError) as exc:
            self.message(exc)

    def import_dialog(self):
        name, _ = QFileDialog.getOpenFileName(
            self, tr("Import GLB / glTF…"), "", "glTF (*.glb *.gltf *.GLB *.GLTF)"
        )
        if name:
            self.import_model(Path(name))

    def library_dialog(self):
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.message(exc)
            return
        name, _ = QFileDialog.getOpenFileName(
            self, tr("Model library…"), str(self.folder), "Conky Atelier (*.glb *.gltf *.atelier)"
        )
        if name:
            self.open_path(Path(name))

    def import_model(self, path):
        replacements = {}
        while True:
            try:
                key = self.doc.assets.import_model(path, replacements)
                self.add("Model", model=key, name=path.stem[:120])
                return
            except model_import.MissingFile as exc:
                name, _ = QFileDialog.getOpenFileName(
                    self, tr("Locate missing resource") + " · " + str(exc), str(path.parent)
                )
                if not name:
                    return
                replacements[str(exc)] = name
            except (OSError, ValueError) as exc:
                self.message(exc)
                return

    def dragEnterEvent(self, event):
        from model_viewer import drag_enter

        if dragged(event):
            event.acceptProposedAction()
        else:
            drag_enter(event)

    def dropEvent(self, event):
        from model_viewer import drag_enter, dropped_path

        source = dragged(event)
        if source:
            place = self.canvas.mapFrom(self, event.position().toPoint())
            if self.canvas.rect().contains(place):
                event.acceptProposedAction()
                self.drop_measure(source, place)
            return
        path = dropped_path(event)
        if path:
            drag_enter(event)
            self.open_path(path)

    def drop_measure(self, source, place):
        self.canvas.panel.setProperty("current", -1)
        point = self.canvas.ground(place.x(), place.y())
        self.insert_measure(source, (point.x(), point.y()))

    def open_dialog(self):
        file, _ = QFileDialog.getOpenFileName(self, tr("Open…"), "", FILE_FILTER)
        if file:
            self.open_path(Path(file))

    def open_path(self, path):
        if path.suffix.lower() != ".atelier":
            self.import_model(path)
            return
        if not self.confirm():
            return
        temp = tempfile.TemporaryDirectory()
        assets = store.Assets(temp.name)
        try:
            data, project, legacy = store.load(path, assets)
        except (OSError, ValueError) as exc:
            temp.cleanup()
            self.message(exc)
            return
        self.switch(data, temp, assets, project, None if legacy else path)
        if legacy:
            self.legacy_source = path.resolve()
            self.help.setText(tr("Version 1 imported. Save as a new Studio file."))

    def confirm(self):
        if self.doc.data == self.saved:
            return True
        b = QMessageBox.StandardButton
        answer = QMessageBox.question(
            self, "Studio 3D", tr("Save changes before leaving?"), b.Save | b.Discard | b.Cancel, b.Save
        )
        return answer == b.Discard or (answer == b.Save and self.save())

    def save(self, as_new=False):
        path = self.path
        if not path or as_new:
            file, _ = QFileDialog.getSaveFileName(
                self, tr("Save as…"), self.source.stem + ".atelier", FILE_FILTER
            )
            if not file:
                return False
            path = Path(file if file.lower().endswith(".atelier") else file + ".atelier")
            if (
                path.exists()
                and str(path) != file
                and QMessageBox.question(self, "Studio 3D", tr("Replace the existing file?"))
                != QMessageBox.StandardButton.Yes
            ):
                return False
        try:
            self.save_to(path, copy=as_new)
            return True
        except (ValueError, OSError) as exc:
            self.message(exc)
            return False

    def writable(self, path):
        if path.resolve() == self.legacy_source or (
            self.path and path.resolve() == self.path.resolve() and path != self.path
        ):
            raise ValueError(tr("Choose a different file to keep the original."))
        if path.resolve().is_relative_to(self.folder.resolve()):
            raise ValueError(tr("Choose a destination outside the local library."))

    def save_to(self, path, copy=False):
        self.writable(path)
        if copy and self.path and path.resolve() == self.path.resolve():
            raise ValueError(tr("Choose a different file to keep the original."))
        project = self.make_project(path.stem[:100], copy)
        store.write(path, self.doc.data, self.doc.assets, project, overwrite=True)
        self.project = project
        self.activated = None
        self.exported = None
        self.path = self.source = path
        self.help.setText(self.instructions)
        self.saved = deepcopy(self.doc.data)
        self.refresh(False)

    def make_project(self, name, copy=False):
        meta = (
            dict(self.project.meta)
            if self.project
            else {
                "name": name,
                "author": tr("Local"),
                "version": "1.0.0",
                "category": self.origin.kind if self.origin else "3D",
                "description": tr(self.origin.about) if self.origin else "",
            }
        )
        license = (
            self.project.license if self.project else tr(templates.LICENSE) if self.origin
            else tr("Private project. Check rights before sharing.")
        )
        if copy:
            meta["name"] = name
        # An unsaved scene keeps the identifier it was activated with.
        previous = None if copy else self.project or self.activated
        return portable.Project.create(meta, self.doc.data["camera"], license, self.canvas.picture(), previous)

    def activate(self):
        """Hand a copy of the scene to the manager, which replaces the desktop."""
        if self.preview:
            self.preview.close()
        path = library.PENDING / (uuid.uuid4().hex + ".atelier")
        try:
            if not self.doc.items:
                raise ValueError(tr("Add an object before activating the scene."))
            project = self.make_project(self.source.stem[:100])
            path.parent.mkdir(parents=True, exist_ok=True)
            store.write(path, self.doc.data, self.doc.assets, project)
            manager = str(Path(__file__).resolve().with_name("app.py"))
            started, _ = QProcess.startDetached(
                "/usr/bin/python3", [manager, "--activate", str(path), *([self.chosen] if self.chosen else [])]
            )
            if not started:
                path.unlink()
                raise ValueError(tr("The command failed."))
        except (ValueError, OSError) as exc:
            self.message(exc)
            return
        self.activated = project
        self.help.setText(tr("Scene sent to the desktop. It replaces the current theme once it is ready."))

    def copy_project(self):
        self.save(True)

    def details(self):
        if self.project:
            dlg = ProjectDialog(self, readonly=True)
            dlg.exec()
            dlg.deleteLater()
        else:
            self.message(tr("Save your project first."))

    def share(self):
        try:
            dlg = ProjectDialog(self)
            dlg.exec()
            dlg.deleteLater()
        except ValueError as exc:
            self.message(exc)

    def export_project(self, path, meta, license, frame, overwrite=False):
        self.writable(path)
        if self.path and path.resolve() == self.path.resolve():
            raise ValueError(tr("Choose a different file to keep the original."))
        export = portable.Project.create(
            meta, self.doc.data["camera"], license, frame, self.exported or self.project
        )
        store.write(path, self.doc.data, self.doc.assets, export, overwrite=overwrite)
        self.exported = export

    def test_desktop(self):
        if self.preview:
            self.preview.close()
        preview = QDialog(self, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        preview.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        preview.setWindowTitle("Conky Atelier")
        layout = QVBoxLayout(preview)
        layout.setContentsMargins(0, 0, 0, 0)
        canvas = Canvas()
        canvas.panel.setProperty("clean", True)
        canvas.set_quality(self.quality.currentData())
        canvas.render_scene(self.doc)
        layout.addWidget(canvas)
        layout.addLayout(
            row(button("Activate on desktop", self.activate, True), button("Close preview · Esc", preview.reject))
        )
        area = self.screen().availableGeometry()
        width, height = store.window(self.doc.data["size"], area.width() - 32, area.height() - 68)
        canvas.setMinimumSize(1, 1)
        preview.resize(width, height + 36)
        preview.move(area.right() - width - 18, area.top() + 16)
        preview.finished.connect(self.finish_preview)
        preview.show()
        canvas.play("playing")
        self.preview = preview
        self.hide()

    def finish_preview(self):
        self.preview.findChild(Canvas).shutdown()
        self.preview = None
        self.show()
        self.raise_()

    def closeEvent(self, event):
        if not self.confirm():
            event.ignore()
            return
        if self.preview:
            self.preview.close()
        if self.measures:
            self.measures.reject()
        self.canvas.shutdown()
        performance.unload(self.canvas)
        self.temp.cleanup()
        event.accept()


def main():
    from app import ICON

    qt = QApplication(sys.argv[:1])
    qt.setStyle("Fusion")
    qt.setWindowIcon(QIcon(ICON))
    code = language.select(sys.argv[1] if len(sys.argv) > 1 else "system")
    translator = QTranslator()
    if code == "fr" and translator.load(
        "qtbase_fr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    ):
        qt.installTranslator(translator)
    path = sys.argv[2] if len(sys.argv) > 2 else None
    guided = {"--assistant": Studio.assistant, "--gallery": Studio.gallery}.get(path)
    copy = path == "--edit"
    view = Studio(None if guided or copy else path, demo=not (guided or copy))
    if guided:
        QTimer.singleShot(0, lambda: (view.guide(lambda: guided(view)), view.isVisible() or qt.quit()))
    else:
        view.show()
    if copy:
        QTimer.singleShot(0, lambda: view.open_copy(Path(sys.argv[3])))
    return qt.exec()


if __name__ == "__main__":
    sys.exit(main())
