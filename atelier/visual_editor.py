"""Conky Atelier Studio. All scene edits operate on data, never on user QML."""

import sys
import tempfile
import uuid
from copy import deepcopy
from pathlib import Path

import actions
import blocks
import click_dialog
import community
import elements
import fading
import fold
import language
import library
import metrics
import model_import
import motion
import performance
import pictures
import portable
import scene_store as store
import templates
from assistant import Assistant, swatches
from font_dialog import FontDialog
from gallery import Gallery
from language import tr
from layers import Layers, glyph
from metric_picker import MetricPicker, agree, dragged
from motion_panel import Animations, Bindings
from project_dialog import ProjectDialog
from PyQt6.QtCore import (
    QElapsedTimer,
    QEventLoop,
    QLibraryInfo,
    QMimeData,
    QProcess,
    QSignalBlocker,
    Qt,
    QTimer,
    QTranslator,
)
from PyQt6.QtGui import QColor, QIcon, QKeySequence, QPalette, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)
from reactor import see_through
from scene_actions import Document
from scene_canvas import Canvas

STYLE = """
QMainWindow, QDialog, QWidget#side, QScrollArea, QWidget#inspector {background:#162328;}
QWidget {font-size:13px; color:#e4efea;}
QWidget#center {background:#0d191e;}
QPushButton#tab {background:transparent; border:0; border-bottom:3px solid transparent; border-radius:0; padding:7px 14px;
 font-size:15px; font-weight:600; color:#9fb6b8;}
QPushButton#tab:hover {color:#e4efea; background:#1d2e33;}
QPushButton#tab:checked {background:#1d2e33; color:#bcedb1; border-bottom:3px solid #b4edaf;}
QPushButton#part {font-weight:600; background:#2d4a49; border-color:#55877e;}
QPushButton#part:hover {background:#3a5e5b;}
QFrame#start {background:#e6162328; border:1px solid #3a555a; border-radius:10px;}
QLabel#big {font-size:17px; font-weight:600; color:#e4efea;}
QLabel#head {color:#92cec1; letter-spacing:1px; font-size:12px; font-weight:700;}
QPushButton#fold {background:transparent; border:0; padding:4px 0; text-align:left; color:#92cec1; letter-spacing:1px;
 font-size:12px; font-weight:700;}
QPushButton#fold:hover {color:#d5f5ec;}
QPushButton#fold:disabled {color:#92cec1; background:transparent;}
QLabel#muted {color:#a1b6ba; font-size:12px;}
QLabel#doc {color:#d8e6e5; font-weight:600; font-size:15px;}
QPushButton, QComboBox, QLineEdit, QDoubleSpinBox, QSpinBox {background:#23363b; border:1px solid #354c50;
 padding:6px; border-radius:5px;}
QPushButton:hover, QComboBox:hover {background:#314b4e; border-color:#55877e;}
QPushButton#swatch {padding:2px;}
QPushButton#swatch:checked {background:#23363b; border:2px solid #b4edaf;}
QPushButton:checked, QPushButton#primary {background:#b4edaf; border-color:#b4edaf; color:#132e27;}
QPushButton#primary {font-weight:600;}
QPushButton:disabled, QPushButton#primary:disabled {border-color:#354c50; color:#667c80; background:#1b292e;}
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
QDoubleSpinBox, QSpinBox {padding:5px 1px 5px 3px; font-size:12px;}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {width:16px;}
QTreeWidget::indicator:unchecked {width:11px; height:11px; border:1px solid #7d999d; background:#101d22;}
QMenu {background:#203239; border:1px solid #425958;}
QMenu::item {padding:6px 18px;}
QToolTip {color:#152329; background:#dbefea;}
"""
CLIP = "application/x-atelier-objects"  # copied objects: a small .atelier file
XYZ = ("x", "y", "z", "rx", "ry", "rz", "sx", "sy", "sz")
FILE_FILTER = "Conky Atelier (*.atelier *.ATELIER)"


def dark():
    """Colors of what the style sheet leaves to the system: check marks and arrows."""
    palette, role = QPalette(), QPalette.ColorRole
    for name, color in ((role.Window, "#162328"), (role.Base, "#101d22"), (role.Button, "#2d4a49"), (role.Text, "#e0fff3"),
                        (role.WindowText, "#e4efea"), (role.ButtonText, "#e4efea"), (role.Highlight, "#5fae8f"), (role.Light, "#435960"),
                        (role.Dark, "#0d191e")):
        palette.setColor(name, QColor(color))
    return palette


def dress(qt):
    """The dark colors of the Studio, with an outline that shows an empty check box."""
    qt.setPalette(dark())
    boxes = dark()
    boxes.setColor(QPalette.ColorRole.Window, QColor("#9dbcc0"))
    qt.setPalette(boxes, "QCheckBox")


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
    for option in options:
        if option:
            m.addAction(tr(option[0]), option[1])
        else:
            m.addSeparator()
    b.setMenu(m)
    return b


def icon_button(name, hint, fn):
    b = QPushButton()
    b.setIcon(glyph(name))
    b.setToolTip(tr(hint))
    b.setAccessibleName(tr(hint))
    b.clicked.connect(fn)
    return b


class Tab(QPushButton):
    """One of the two sides of a switch. A click on the one in use does nothing."""

    def __init__(self, text, other=None):
        super().__init__(tr(text))
        self.setObjectName("tab")
        self.setCheckable(True)
        if other:
            other.toggled.connect(lambda on: self.setChecked(not on))
            self.toggled.connect(lambda on: other.setChecked(not on))

    def nextCheckState(self):
        self.setChecked(True)


ALIGNMENTS = (("left", "Align on the left"), ("center", "Center from left to right"), ("right", "Align on the right"),
              ("top", "Align at the top"), ("middle", "Center from top to bottom"), ("bottom", "Align at the bottom"),
              ("spread x", "Same space from left to right"), ("spread y", "Same space from top to bottom"))


class Studio(QMainWindow):
    def __init__(self, path=None, demo=True, flat=False):
        super().__init__()
        area = self.screen().availableGeometry()
        self.resize(min(1240, area.width() - 24), min(805, area.height() - 48))
        self.setMinimumSize(1040, 640)
        self.setStyleSheet(STYLE)
        self.setAcceptDrops(True)
        self.folder = library.BASE / "models"
        self.preview = None
        self.measures = None
        self.library = None
        self.had_object = False
        self.plane = ""  # a plane chosen in the layers
        self.gesture = None  # the scene before a slider moved
        self.chosen = None
        self.temp = None
        self.spins = {}
        self.frame = {}
        self.tools = {}
        self.later = QTimer(self, singleShot=True, interval=0)
        self.later.timeout.connect(self.refresh)
        self._building = True
        self.layout_ui()
        self.shortcuts()
        self._building = False
        self.simulation()
        self.flat.setChecked(flat)
        self.new(demo and not path)
        if path:
            QTimer.singleShot(0, lambda: self.open_path(Path(path)))

    def layout_ui(self):
        body = QWidget()
        self.setCentralWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(14, 8, 14, 10)
        layout.setSpacing(9)
        self.title = label("", "doc")
        self.title.setMinimumWidth(55)
        self.title.setMaximumWidth(230)
        self.undo = button("Undo", lambda: self.history(False))
        self.redo = button("Redo", lambda: self.history(True))
        self.flat = Tab("Studio 2D")
        self.flat.setToolTip(tr("Compose a dashboard as on a sheet: places in pixels, alignment, texts, widgets and ready-made elements."))
        self.deep = Tab("Studio 3D", self.flat)
        self.deep.setToolTip(tr("Compose a scene in space: shapes, GLB models, materials, lights and camera."))
        self.deep.setChecked(True)
        self.flat.toggled.connect(self.set_flat)
        files = menu_button(
            "File",
            [
                ("Gallery…", self.gallery),
                ("New dashboard…", self.assistant),
                ("New scene", lambda: self.new(False)),
                ("Orbit example", lambda: self.new(True)),
                ("Fan example", lambda: self.new(store.fan)),
                None,
                ("Open…", self.open_dialog),
                ("Save as…", lambda: self.save(True)),
                ("Duplicate project…", self.copy_project),
                None,
                ("Export .atelier", self.share),
                ("Project details", self.details),
            ],
        )
        save = button("Save", lambda: self.save())
        save.setToolTip("Ctrl+S")
        trial = button("Desktop test", self.test_desktop)
        trial.setToolTip(tr("Show the scene over the desktop for a moment, without changing the current theme."))
        start = button("Activate", self.activate, True)
        start.setToolTip(tr("Put the scene on the desktop. It replaces the current theme."))
        layout.addLayout(row(self.flat, self.deep, files, self.title, None, self.undo, self.redo, save, trial, start))
        columns = QHBoxLayout()
        columns.setSpacing(12)
        layout.addLayout(columns, 1)
        left = QWidget()
        left.setFixedWidth(226)
        columns.addWidget(left)
        self.sidebar(left)
        center = QWidget()
        center.setObjectName("center")
        columns.addWidget(center, 1)
        self.stage(center)
        right = QWidget()
        right.setFixedWidth(276)
        columns.addWidget(right)
        side = QVBoxLayout(right)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(4)
        self.on_object = Tab("Selection")
        self.on_scene = Tab("Scene", self.on_object)
        self.on_object.toggled.connect(lambda _: self.show_panel())
        side.addLayout(row(self.on_object, self.on_scene, None))
        self.scroll = scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        side.addWidget(scroll, 1)
        panel = QWidget()
        panel.setObjectName("inspector")
        scroll.setWidget(panel)
        self.inspector(panel)
        self.instructions = tr("Drag to edit · Right button to orbit · Middle button to pan · Wheel to zoom")
        self.help = label(self.instructions, "muted")
        self.count = label("", "muted")
        layout.addLayout(row(self.help, None, self.count))

    def sidebar(self, panel):
        """What can be added, then what the scene contains."""
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(6)
        section(side, "Add")
        parts = button("Elements…", self.show_elements)
        parts.setObjectName("part")
        parts.setToolTip(tr("Windows, menus, taskbars, icons, gauges and skies, ready to place and to change."))
        side.addWidget(parts)
        self.add_block = button("+ Block")
        self.add_block.setToolTip(tr("A linked card for the processor, the memory, the music…"))
        menu = QMenu(self.add_block)
        for name in blocks.BLOCKS:
            menu.addAction(tr(name), lambda n=name: self.insert_block(n))
        compact = menu.addMenu(tr("Compact"))
        for name in blocks.BLOCKS:
            compact.addAction(tr(name), lambda n=name: self.insert_block(n, "Column"))
        self.add_block.setMenu(menu)
        measures = button("Measurements…", self.show_measures)
        measures.setToolTip(tr("Every reading of this computer, with the widget that suits it."))
        side.addLayout(row(self.add_block, measures))

        def grid(target, entries, across):
            holder = QWidget()
            cells = QGridLayout(holder)
            cells.setContentsMargins(0, 0, 0, 0)
            cells.setSpacing(5)
            for i, (name, action) in enumerate(entries):
                b = button(name, action)
                b.setMinimumWidth(0)
                b.setStyleSheet("padding:6px 2px;")
                cells.addWidget(b, i // across, i % across)
            target.addWidget(holder)
            return holder

        def adds(*kinds):
            return [("Image…" if kind == "Image" else kind, lambda _=False, k=kind: self.add(k)) for kind in kinds]

        self.flat_tools = grid(side, adds("Text", "Image", "Card", "Clock", "Date", "Dial", "Gauge", "Bar", "Chart", "Counter", "Shader"), 3)
        self.deep_tools = QWidget()
        side.addWidget(self.deep_tools)
        deep = QVBoxLayout(self.deep_tools)
        deep.setContentsMargins(0, 0, 0, 0)
        deep.setSpacing(5)
        grid(deep, adds(*store.SHAPES), 3)
        grid(deep, adds("Light", "Particles"), 2)
        deep.addWidget(
            menu_button(
                "+ Widget",
                [
                    ("Image / icon…" if kind == "Image" else kind, lambda _=False, k=kind: self.add(k))
                    for kind in store.WIDGETS
                ],
            )
        )
        deep.addWidget(button("Import GLB / glTF…", self.import_dialog))
        deep.addWidget(button("Model library…", self.library_dialog))
        section(side, "Layers")
        self.layers = Layers()
        self.layers.chosen.connect(self.selection)
        self.layers.shown.connect(lambda rows, on: self.mark(rows, "visible", on))
        self.layers.locked.connect(lambda rows, on: self.mark(rows, "locked", on))
        self.layers.renamed.connect(self.rename)
        self.layers.plane.connect(self.choose_plane)
        self.layers.planed.connect(self.set_plane)
        self.layers.dropped.connect(self.drop_layers)
        self.layers.setMinimumHeight(72)
        self.layers.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.layers.customContextMenuRequested.connect(lambda at: self.context(self.layers.viewport().mapToGlobal(at)))
        side.addWidget(self.layers, 1)

        def act(text, mode, hint):
            b = button(text, lambda: self.action(mode))
            b.setToolTip(tr(hint))
            b.setAccessibleName(tr(hint))
            return b

        side.addLayout(row(act("↑", "forward", "Bring forward"), act("↓", "backward", "Send backward"),
                           act("Duplicate", "duplicate", "Ctrl+D"), act("−", "delete", "Delete")))
        side.addLayout(row(act("Group", "group", "Ctrl+G"), act("Ungroup", "ungroup", "Ctrl+Shift+G")))

    def stage(self, center):
        """The scene, its tools above and the playback below."""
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
        axes = menu_button("Align", [(tr("Axis") + " " + axis.upper(), lambda a=axis: self.action(a)) for axis in "xyz"])
        self.space_tools = QWidget()
        self.space_tools.setLayout(row(*self.tools.values(), axes))
        self.space_tools.layout().setContentsMargins(0, 0, 0, 0)
        self.aligns = [icon_button(name, hint, lambda _=False, n=name: self.action(n)) for name, hint in ALIGNMENTS]
        self.sheet_tools = QWidget()
        self.sheet_tools.setLayout(row(*self.aligns))
        self.sheet_tools.layout().setContentsMargins(0, 0, 0, 0)
        self.snap = QCheckBox(tr("Snap"))
        self.snap.setToolTip(tr("Moves and sizes follow the grid."))
        self.snap.toggled.connect(lambda v: setattr(self.doc, "snapping", v))
        grid = QCheckBox(tr("Grid"))
        grid.setChecked(True)
        grid.toggled.connect(lambda v: self.canvas.panel.setProperty("grid", v))
        middle.addLayout(row(self.space_tools, self.sheet_tools, None, self.snap, grid, button("Fit view", self.reset_camera)))
        self.canvas = Canvas()
        middle.addWidget(self.canvas, 1)
        self.starter(self.canvas)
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
        self.canvas.panel.beginEdit.connect(self.begin)
        self.canvas.panel.motion.connect(self.drag_motion)
        self.canvas.panel.endEdit.connect(self.end)
        self.canvas.panel.enter.connect(self.enter)
        self.canvas.panel.sweep.connect(self.sweep)
        # The menu opens once the click is over, or the scene would keep the button pressed.
        self.canvas.panel.menu.connect(lambda i: QTimer.singleShot(0, lambda: self.open_menu(i)))

    def starter(self, canvas):
        """What to do with an empty scene. It leaves with the first object."""
        over = QVBoxLayout(canvas)
        self.start_panel = QFrame()
        self.start_panel.setObjectName("start")
        over.addWidget(self.start_panel, 0, Qt.AlignmentFlag.AlignCenter)
        inside = QVBoxLayout(self.start_panel)
        inside.setContentsMargins(22, 18, 22, 18)
        inside.setSpacing(8)
        inside.addWidget(label("Where to start?", "big"))
        for text, hint, action in (
            ("Choose a model…", "A complete theme that you can then change.", self.gallery),
            ("Choose elements…", "Windows, menus, icons, gauges: compose your own.", self.show_elements),
            ("Choose measurements…", "Processor, memory, network: each one with its name.", self.show_measures),
        ):
            b = button(text, lambda _=False, a=action: a())
            inside.addWidget(b)
            inside.addWidget(label(hint, "muted"))

    def inspector(self, panel):
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 8, 2)
        layout.setSpacing(7)
        self.nothing = label("Click an object of the scene or a line of the layers to change it.", "muted")
        self.nothing.setWordWrap(True)
        layout.addWidget(self.nothing)
        self.plane_panel = QWidget()
        layout.addWidget(self.plane_panel)
        inside = QVBoxLayout(self.plane_panel)
        inside.setContentsMargins(0, 0, 0, 0)
        inside.setSpacing(6)
        self.plane_name = label("", "big")
        inside.addWidget(self.plane_name)
        self.plane_visible = QCheckBox(tr("Visible"))
        self.plane_visible.toggled.connect(lambda on: self._building or self.set_plane(self.plane, "visible", on))
        self.plane_locked = QCheckBox(tr("Locked"))
        self.plane_locked.toggled.connect(lambda on: self._building or self.set_plane(self.plane, "locked", on))
        inside.addLayout(row(self.plane_visible, self.plane_locked, None))
        self.plane_all = button("Select its objects", self.choose_inside)
        inside.addWidget(self.plane_all)
        sampler = metrics.Sampler()
        self.plane_fading = fading.Fading(self.edit_motion, sampler)
        self.plane_fading.changed.connect(lambda key, value, done: self.fade(self.plane, key, value, done))
        inside.addWidget(self.plane_fading)
        self.object_panel = QWidget()
        layout.addWidget(self.object_panel)
        form = QVBoxLayout(self.object_panel)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)
        self.name = QLineEdit()
        self.name.setMaxLength(120)
        self.name.setToolTip(tr("Name of this object in the layers"))
        self.name.editingFinished.connect(
            lambda: self.change("name", self.name.text().strip() or tr("Object"))
        )
        form.addWidget(self.name)
        self.inside = label("", "muted")
        self.inside.setWordWrap(True)
        form.addWidget(self.inside)
        self.place = fold.Fold("Position and size")
        self.space_place = QWidget()
        self.place.inside.addWidget(self.space_place)
        place = QVBoxLayout(self.space_place)
        place.setContentsMargins(0, 0, 0, 0)
        place.setSpacing(6)
        for prefix, caption in (("", "Position"), ("r", "Rotation °"), ("s", "Scale")):
            place.addWidget(label(caption, "muted"))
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
            place.addLayout(row(*cells))
        self.sheet_place = QWidget()
        self.place.inside.addWidget(self.sheet_place)
        cells = QGridLayout(self.sheet_place)
        cells.setContentsMargins(0, 0, 0, 0)
        cells.setSpacing(5)
        for i, (key, text, low) in enumerate((("left", "From the left", -9999), ("top", "From the top", -9999),
                                              ("width", "Width", 1), ("height", "Height", 1), ("turn", "Rotation", -360))):
            spin = QDoubleSpinBox()
            spin.setRange(low, 360 if key == "turn" else 9999)
            spin.setDecimals(0)
            spin.setSuffix("°" if key == "turn" else " px")
            spin.setKeyboardTracking(False)
            spin.setMinimumWidth(0)
            spin.valueChanged.connect(lambda value, k=key: self.reframe(k, value))
            self.frame[key] = spin
            cells.addWidget(label(text, "muted"), i // 2 * 2, i % 2)
            cells.addWidget(spin, i // 2 * 2 + 1, i % 2)
        self.text = QLineEdit()
        self.text.setMaxLength(120)
        self.text.editingFinished.connect(lambda: self.change("text", self.text.text()))
        form.addWidget(self.text)
        self.align = QComboBox()
        for name in store.ALIGNS:
            self.align.addItem(tr("Text on the " + name) if name != "center" else tr("Centered text"), name)
        self.align.activated.connect(lambda _: self.change("align", self.align.currentData()))
        form.addWidget(self.align)
        self.look = QComboBox()
        self.look.activated.connect(lambda _: self.change("style", self.look.currentData()))
        form.addWidget(self.look)
        self.number = QCheckBox(tr("Show the value"))
        self.number.toggled.connect(lambda value: self.change("number", value))
        form.addWidget(self.number)
        self.finish = QComboBox()
        for name in store.FINISHES:
            if name == next(iter(store.EFFECTS)):
                self.finish.insertSeparator(self.finish.count())
            self.finish.addItem(tr(name), name)
        self.finish.activated.connect(lambda _: self.change("finish", self.finish.currentData()))
        self.original = QCheckBox(tr("Original materials"))
        self.original.toggled.connect(lambda value: self.change("original", value))
        form.addWidget(self.original)
        form.addWidget(self.finish)
        self.color = button("", lambda: self.choose_color("color"))
        form.addWidget(self.color)
        self.clicks = button("")
        self.clicks.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)  # a long name does not widen the panel
        self.clicks.setMenu(QMenu(self.clicks))
        self.clicks.menu().aboutToShow.connect(lambda: self.fill_clicks(self.clicks.menu()))
        self.clicks.setToolTip(tr("What a click on this object does once the scene is on the desktop. "
                                  "The clicks made elsewhere still reach your desktop."))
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
            ("scroll", "Scroll a long text"),
            ("rate", "Images per second"),
            ("pixels", "Pixel art, lines"),
        ):
            control = self.spin(key, *store.RANGES[key], step=0.25 if key == "power" else 1)
            settings.addRow(tr(text), control)
        self.spins["scroll"].setSpecialValueText(tr("Off"))
        self.spins["scroll"].setToolTip(tr("Moves a text wider than its frame. 20 is easy to read."))
        self.spins["pixels"].setSpecialValueText(tr("Off"))
        self.spins["pixels"].setToolTip(tr("Draws the shader with this number of large pixels from top to bottom."))
        form.addLayout(settings)
        self.texture = button("Texture…", lambda: self.texture_file())
        self.clear = button("×", lambda: self.change("texture", ""))
        form.addLayout(row(self.texture, self.clear))
        self.shadow = QCheckBox(tr("Cast shadows"))
        self.shadow.toggled.connect(lambda value: self.change("shadow", value))
        form.addWidget(self.shadow)
        form.addWidget(self.clicks)
        self.fading = fading.Fading(self.edit_motion, sampler, fixed=False)
        self.fading.changed.connect(lambda key, value, done: self.fade(self.target(), key, value, done))
        self.animations = Animations(self.edit_motion, self.show_moment)
        self.bindings = Bindings(self.edit_motion)
        self.canvas.sampled.connect(self.bindings.show_reading)
        form.addWidget(self.bindings)
        form.addWidget(self.place)
        form.addWidget(self.fading)
        form.addWidget(self.animations)
        self.scene_panel = QWidget()
        layout.addWidget(self.scene_panel)
        self.scene_settings(QVBoxLayout(self.scene_panel))
        layout.addStretch()

    def scene_settings(self, layout):
        """What belongs to the whole scene."""
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(7)
        section(layout, "Look")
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
            action = faces.addAction(tr(name), lambda n=name: self.set_font(n, {}))
            action.setCheckable(True)
            action.setData(name)
        faces.addSeparator()
        self.google = faces.addAction("Google Fonts…", self.choose_font)
        self.google.setCheckable(True)
        self.fonts.setMenu(faces)
        layout.addLayout(row(self.colors, self.fonts))
        self.bg = button("", lambda: self.choose_color("background"))
        layout.addWidget(self.bg)
        self.theme_fading = fading.Fading(self.edit_motion, metrics.Sampler(), ("backdrop", "opacity", "feather"))
        self.theme_fading.changed.connect(lambda key, value, done: self.fade(store.SCENE, key, value, done))
        layout.addWidget(self.theme_fading)
        for part in (self.fading, self.plane_fading, self.theme_fading):
            self.canvas.sampled.connect(part.rules.show_reading)
        section(layout, "On the desktop")
        self.size = QComboBox()
        self.size.setToolTip(tr("Every size except the standard one follows the screen."))
        self.size.activated.connect(self.resize_scene)
        layout.addWidget(label("Size on the desktop", "muted"))
        layout.addWidget(self.size)
        self.sides = {}
        for key, text in (("wide", "Width"), ("high", "Height")):
            spin = QDoubleSpinBox()
            spin.setRange(*store.SIDES)
            spin.setDecimals(0)
            spin.setSuffix(" px")
            spin.setPrefix(tr(text) + " ")
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(self.set_sides)
            self.sides[key] = spin
            layout.addWidget(spin)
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
        self.lighting = QWidget()
        layout.addWidget(self.lighting)
        light = QVBoxLayout(self.lighting)
        light.setContentsMargins(0, 0, 0, 0)
        light.setSpacing(7)
        section(light, "Light and camera")
        self.shadows = QCheckBox(tr("Scene shadows"))
        self.shadows.toggled.connect(lambda value: self.change("shadows", value, True))
        light.addWidget(self.shadows)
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
        light.addLayout(global_form)

    def spin(self, key, low, high, step, global_field=False):
        spin = QDoubleSpinBox()
        spin.setRange(low, high)
        spin.setDecimals(2 if step < 1 else 1)
        spin.setSingleStep(step)
        spin.setKeyboardTracking(False)
        spin.valueChanged.connect(lambda value: self.change(key, round(value) if key == "pixels" else value, global_field))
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
            ("Ctrl+C", self.copy_objects),
            ("Ctrl+X", lambda: self.copy_objects() and self.action("delete")),
            ("Ctrl+V", self.paste_objects),
            ("Ctrl+A", self.choose_all),
            ("Ctrl+G", lambda: self.action("group")),
            ("Ctrl+Shift+G", lambda: self.action("ungroup")),
            ("Ctrl+PgUp", lambda: self.action("forward")),
            ("Ctrl+PgDown", lambda: self.action("backward")),
        ):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(fn)
        # The arrows move the objects while the scene has the keyboard, and the lists otherwise.
        for key, x, y in (("Left", -1, 0), ("Right", 1, 0), ("Up", 0, 1), ("Down", 0, -1)):
            for prefix, step in (("", 1), ("Shift+", 10)):
                shortcut = QShortcut(QKeySequence(prefix + key), self.canvas)
                shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
                shortcut.activated.connect(lambda dx=x * step, dy=y * step: self.nudge(dx, dy))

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

    def target(self):
        """What the fading settings change: the chosen object, or its whole group."""
        doc = self.doc
        if doc.current < 0:
            return ""
        obj = doc.items[doc.current]
        whole = obj["group"] and len(doc.units()) == 1 and len(doc.selected) > 1
        return obj["group"] if whole else obj["id"]

    def fade(self, target, key, value, done):
        """Change the fading while a slider moves. The whole gesture is one step of the history."""
        if self._building or not target:
            return
        doc = self.doc
        self.gesture = self.gesture or doc.snapshot()
        obj = next((o for o in doc.items if o["id"] == target), None)
        if key == "backdrop":
            doc.data["backdrop"] = value
        elif obj:
            obj[key] = value
        else:
            doc.data["veils"][target] = {**store.VEIL, **doc.data["veils"].get(target, {}), key: value}
        if done:
            before, self.gesture = self.gesture, None
            doc.commit(before)
        self.refresh(False)

    def choose_plane(self, name):
        self.doc.select([])
        self.plane = name
        self.refresh(False)

    def choose_inside(self):
        self.doc.select([i for i, obj in enumerate(self.doc.items) if obj["plane"] == self.plane])
        self.refresh()

    def set_plane(self, name, key, on):
        self.doc.set_plane(name, key, on)
        self.later.start()  # the list is still handling the click

    def drop_layers(self, rows, plane, near, ahead):
        self.doc.move_to(rows, plane, near, ahead)
        self.later.start()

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

    def show_moment(self, entry, at):
        """Hold the scene on one keyframe while it is being edited."""
        if entry is not None:
            self.canvas.seek(motion.clock(entry), motion.moment(entry, at))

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
            for tab, on in ((self.flat, blocks.is_flat(data)), (self.deep, not blocks.is_flat(data))):
                block(tab, "setChecked", on)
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
        if not self.temp:
            return
        camera = self.doc.data["camera"]
        if on and (camera["yaw"] or camera["pitch"]):
            self.edit_motion(lambda data: data["camera"].update(yaw=0, pitch=0))
        self.show_flat()
        self.refresh(False)

    def show_flat(self):
        """Show the tools of one tab. The scene stays the same."""
        on = self.flat.isChecked()
        self.doc.flat = on
        self.canvas.panel.setProperty("flat", on)
        for widget in (self.space_tools, self.space_place, self.deep_tools, self.lighting):
            widget.setVisible(not on)
        for widget in (self.sheet_tools, self.sheet_place, self.flat_tools):
            widget.setVisible(on)
        if on:
            self.tools["move"].click()
        self.help.setText(self.instructions if not on else
                          tr("Drag to move · Handles to resize · Double-click inside a group · Right click for the menu"))
        if self.library:
            self.library.reject()  # its list depends on the tab

    def show_panel(self):
        """The settings of the chosen object or those of the scene."""
        chosen = self.on_object.isChecked()
        self.object_panel.setVisible(chosen and self.doc.current >= 0)
        self.plane_panel.setVisible(chosen and self.doc.current < 0 and bool(self.plane))
        self.nothing.setVisible(chosen and self.doc.current < 0 and not self.plane)
        self.scene_panel.setVisible(not chosen)

    def set_sides(self, _):
        if not self._building:
            size = [round(self.sides[key].value()) for key in ("wide", "high")]
            self.edit_motion(lambda data: data.update(size=size))

    def repaint_all(self, name):
        self.edit_motion(lambda data: blocks.paint(data, name))

    def palette(self):
        """New blocks take the colors of the scene, even those of a wallpaper. A new scene has the usual ones."""
        data = self.doc.data
        known = data["objects"] or blocks.current(data) or data["background"] in blocks.MADE
        return blocks.seen(data) if known else blocks.DEFAULT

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

    def show_elements(self):
        if not self.library:
            self.library = elements.Elements(self, Canvas(), self.bindings.sampler, not self.flat.isChecked())
            self.library.picked.connect(self.insert_element)
            self.library.finished.connect(self.forget_elements)
        self.library.show()
        self.library.raise_()

    def forget_elements(self):
        self.library.deleteLater()
        self.library = None

    def insert_element(self, part, assets, spot=None):
        """Add a part of a model. A wallpaper goes behind everything and covers the window."""
        doc, empty = self.doc, not self.doc.items
        try:
            objects, bindings, animations, groups, fading = elements.clone(part, assets, doc.assets)
        except (OSError, ValueError) as exc:
            self.message(exc)
            return
        a, b, c, d = blocks.bounds({"objects": [{**obj, "visible": True} for obj in objects]})

        def settle(data):
            wide, high = store.view(data)
            if part.size:
                if empty:
                    data["size"] = list(part.size)
                    wide, high = store.view(data)
                obj = objects[0]
                scale = max(wide / (c - a), high / (d - b))
                obj.update(x=0, y=0, locked=True, plane="Background", sx=round(obj["sx"] * scale, 3), sy=round(obj["sy"] * scale, 3))
                data["objects"][:] = [obj, *data["objects"][:-1]]
                doc.selected = [0]
            elif empty and spot is None:
                blocks.fit(data)

        if not part.size:
            size = c - a, d - b
            x, y = spot or blocks.free_spot(doc.data, size) or (doc.data["camera"]["panX"], doc.data["camera"]["panY"])
            blocks.shift(objects, x - (a + c) / 2, y - (b + d) / 2)
        try:
            doc.insert(objects, bindings, settle, animations, groups, fading)
        except ValueError as exc:
            self.message(exc)
        self.refresh()
        if self.canvas.mode != "playing":
            self.canvas.play("playing")

    def selected_part(self, name):
        return elements.cut(self.doc.data, sorted(self.doc.selected), name)

    def keep(self, path, name, about=""):
        """Write the chosen objects to a small project."""
        meta = {"name": name, "author": tr("Local"), "version": "1.0.0", "description": about,
                "category": "2D" if self.flat.isChecked() else "3D"}
        project = portable.Project.create(meta, store.DEFAULT_CAMERA.copy(), tr("Private project. Check rights before sharing."),
                                          self.canvas.picture())
        elements.write(path, self.selected_part(name), self.doc.assets, project)

    def copy_objects(self):
        """Copy the chosen objects, also for another window of the Studio."""
        if not self.doc.selected:
            return False
        try:
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "copy.atelier"
                self.keep(path, tr("Objects"))
                data = QMimeData()
                data.setData(CLIP, path.read_bytes())
                QApplication.clipboard().setMimeData(data)
        except (OSError, ValueError) as exc:
            self.message(exc)
            return False
        return True

    def paste_objects(self):
        data = QApplication.clipboard().mimeData()
        if not data.hasFormat(CLIP):
            return
        try:
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "copy.atelier"
                path.write_bytes(bytes(data.data(CLIP)))
                part, assets = elements.read(path)
                self.insert_element(part, assets)
        except (OSError, ValueError) as exc:
            self.message(exc)

    def keep_element(self):
        """Add the chosen objects to the gallery, where the elements find them again."""
        name, done = QInputDialog.getText(self, tr("Keep as an element"), tr("Name"),
                                          text=self.doc.data["groups"].get(self.doc.items[self.doc.current]["group"])
                                          or self.doc.items[self.doc.current]["name"])
        name = name.strip()[:100]
        if not done or not name:
            return
        try:
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "element.atelier"
                self.keep(path, name)
                community.add(path)
        except (OSError, ValueError) as exc:
            self.message(exc)
            return
        self.help.setText(tr("“{name}” is now in Elements, under Added.").format(name=name))
        if self.library:
            self.library.reject()

    def choose_all(self):
        self.doc.select([i for i, obj in enumerate(self.doc.items) if not store.held(self.doc.data, obj)])
        self.refresh()

    def nudge(self, x, y):
        """One pixel in the front view, one unit in space."""
        unit = 1 / store.PIXELS if self.flat.isChecked() else 1
        if self.doc.selected and not any(store.held(self.doc.data, self.doc.items[i]) for i in self.doc.selected):
            self.doc.nudge(x * unit, y * unit)
            self.refresh(False)

    def enter(self, row):
        """Reach one object inside its group."""
        self.doc.select([row], alone=True)
        self.refresh()

    def sweep(self, left, bottom, right, top):
        """Choose what is entirely inside the rectangle drawn on the scene."""
        rows = []
        for obj in {obj["group"] or obj["id"]: obj for obj in self.doc.items
                    if store.seen(self.doc.data, obj) and not store.held(self.doc.data, obj)}.values():
            unit = [i for i, o in enumerate(self.doc.items) if o is obj or (obj["group"] and o["group"] == obj["group"])]
            a, b, c, d = self.doc.frame(unit)
            if left <= a and bottom <= b and c <= right and d <= top:
                rows += unit
        self.doc.select(rows)
        self.refresh()

    def open_menu(self, row):
        if row >= 0 and row not in self.doc.selected:
            self.doc.select([row])
        elif row < 0:
            self.doc.select([])
        self.refresh()
        self.context(self.cursor().pos())

    def context(self, place):
        """Everything that applies to the chosen objects."""
        doc, menu = self.doc, QMenu(self)

        def entry(text, action, key="", on=True):
            made = menu.addAction(tr(text) + ("\t" + key if key else ""), action)
            made.setEnabled(on)

        def act(mode):
            return lambda: self.action(mode)

        some = bool(doc.selected)
        entry("Copy", self.copy_objects, "Ctrl+C", some)
        entry("Paste", self.paste_objects, "Ctrl+V", QApplication.clipboard().mimeData().hasFormat(CLIP))
        entry("Duplicate", act("duplicate"), "Ctrl+D", some)
        entry("Delete", act("delete"), tr("Del"), some)
        menu.addSeparator()
        entry("Bring to front", act("front"), "", some)
        entry("Bring forward", act("forward"), "Ctrl+PgUp", some)
        entry("Send backward", act("backward"), "Ctrl+PgDown", some)
        entry("Send to back", act("back"), "", some)
        menu.addSeparator()
        if some:
            planes = QMenu(tr("Plane"), menu)
            for name in reversed(store.PLANES):
                made = planes.addAction(tr(store.PLANE_LABELS[name]), lambda n=name: (doc.move_to(doc.selected, n), self.refresh()))
                made.setCheckable(True)
                made.setChecked(all(doc.items[i]["plane"] == name for i in doc.selected))
            menu.addMenu(planes)
        entry("Group", act("group"), "Ctrl+G", len(doc.selected) > 1)
        entry("Ungroup", act("ungroup"), "Ctrl+Shift+G", any(doc.items[i]["group"] for i in doc.selected))
        shut = some and all(doc.items[i]["locked"] for i in doc.selected)
        entry("Unlock" if shut else "Lock", act("unlock" if shut else "lock"), "", some)
        entry("Keep as an element…", self.keep_element, "", some)
        if some:
            clicks = QMenu(tr("On click"), menu)
            self.fill_clicks(clicks)
            menu.addMenu(clicks)
        menu.addSeparator()
        entry("Select all", self.choose_all, "Ctrl+A", bool(doc.items))
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.popup(place)

    def fill_clicks(self, menu):
        rows, found = sorted(self.doc.selected), self.click_actions()
        menu.clear()
        for old in menu.findChildren(QMenu):
            old.deleteLater()
        click_dialog.fill(menu, found.pop() if len(found) == 1 else None, lambda action: self.mark(rows, "action", action), self)

    def click_actions(self):
        return {self.doc.items[i]["action"] for i in self.doc.selected}

    def mark(self, rows, key, on):
        """Show, hide or lock lines of the layers, or choose what their click does."""
        before = self.doc.snapshot()
        for i in rows:
            self.doc.items[i][key] = on
        self.doc.commit(before)
        self.later.start()  # the list is still handling the click

    def rename(self, rows, name):
        before = self.doc.snapshot()
        group = self.doc.items[rows[0]]["group"]
        if len(rows) > 1:
            self.doc.data["groups"][group] = name or tr("Objects")
        elif name:
            self.doc.items[rows[0]]["name"] = name[:120]
        self.doc.commit(before)
        self.later.start()

    def insert_block(self, name, style="Tiles"):
        self.insert(*blocks.block(name, style, self.palette(), self.bindings.sampler))

    def insert_measure(self, source, spot=None):
        if agree(self, source):
            self.insert(*blocks.widget(source, self.palette(), self.bindings.sampler), spot)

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
        if doc.current >= 0:
            self.plane = ""
        self.canvas.render_scene(doc)
        self.canvas.panel.setProperty("guides", doc.guides)
        if rebuild:
            self.layers.load(doc, self.plane)
        self.start_panel.setVisible(not doc.items)
        self.playback.setEnabled(self.canvas.animated())
        self.simulate.setEnabled(bool(doc.data["bindings"] or doc.data["rules"]))
        self.count.setText(tr("Objects · {n}     Selected · {s}").format(n=len(doc.items), s=len(doc.selected)))
        self.undo.setEnabled(bool(doc.undo_stack))
        self.redo.setEnabled(bool(doc.redo_stack))
        title = self.source.stem + (" *" if doc.data != self.saved else "")
        self.title.setText(title if len(title) <= 24 else title[:19] + "…" + title[-4:])
        self.setWindowTitle(title + " · Conky Atelier Studio")
        if (doc.current >= 0 or bool(self.plane)) != self.had_object:
            self.had_object = doc.current >= 0 or bool(self.plane)
            self.on_object.setChecked(self.had_object)
        self.show_panel()
        for i, b in enumerate(self.aligns):
            b.setEnabled(bool(doc.selected) and (i < 6 or len(doc.units()) > 2))
        self.advise()
        for key in ("yaw", "pitch", "zoom"):
            block(self.spins[key], "setValue", doc.data["camera"][key])
        for key in ("light", "azimuth", "elevation"):
            block(self.spins[key], "setValue", doc.data[key])
        block(self.shadows, "setChecked", doc.data["shadows"])
        face = doc.data["typeface"].get("family", "")
        for action in self.fonts.menu().actions():
            action.setChecked(not face and action.data() == doc.data["font"])
        self.google.setText(f"Google Fonts · {face}…" if face else "Google Fonts…")
        self.google.setChecked(bool(face))
        with QSignalBlocker(self.size):
            self.size.clear()
            size = tuple(doc.data["size"])
            for name, sides in store.SIZES.items():
                self.size.addItem(tr("{name} · {w} × {h}").format(name=tr(name), w=sides[0], h=sides[1]), sides)
            if size not in store.SIZES.values():
                self.size.insertItem(0, tr("{name} · {w} × {h}").format(name=tr("Fitted"), w=size[0], h=size[1]), size)
            if doc.items:
                self.size.addItem(tr("Fit to the content"), "fit")
            for key, side in zip(("wide", "high"), size):
                block(self.sides[key], "setValue", side)
            self.size.setCurrentIndex(0 if size not in store.SIZES.values() else [*store.SIZES.values()].index(size))
        self.swatch(self.bg, tr("Background"), doc.data["background"])
        self.theme_fading.load(store.SCENE, "", {**store.VEIL, **doc.data["veils"].get(store.SCENE, {}), "backdrop": doc.data["backdrop"]}, doc.data)
        self.theme_fading.rules.show_reading(self.canvas.readings)
        if self.plane:
            self.show_plane()
        if doc.current >= 0:
            obj = doc.items[doc.current]
            for k in (*XYZ, "opacity", "metal", "rough", "reflection", "emission", "power", "value", "scroll", "rate", "pixels"):
                block(self.spins[k], "setValue", obj[k])
            self.name.setText(obj["name"])
            self.show_frame()
            self.text.setText(obj["text"])
            self.text.setVisible(obj["kind"] in ("Text", "Counter", "Gauge", "Chart"))
            self.text.setPlaceholderText(
                tr("Comma-separated values") if obj["kind"] == "Chart" else tr("Text or suffix")
            )
            self.align.setVisible(obj["kind"] in blocks.LETTERS)
            self.align.setCurrentIndex(store.ALIGNS.index(obj["align"]))
            self.look.setVisible(obj["kind"] in store.STYLES)
            self.look.clear()
            for name in store.STYLES.get(obj["kind"], ()):
                self.look.addItem(tr("Style {name}").format(name=tr(name or store.USUAL[obj["kind"]])), name)
            self.look.setCurrentIndex(self.look.findData(obj["style"]))
            self.number.setVisible(obj["kind"] == "Gauge")
            block(self.number, "setChecked", obj["number"])
            shape = obj["kind"] in store.SHAPES or obj["kind"] == "Model"
            self.original.setVisible(obj["kind"] == "Model")
            block(self.original, "setChecked", obj["original"])
            self.finish.setVisible(shape)
            self.finish.setCurrentIndex(self.finish.findData(obj["finish"]))
            self.shadow.setVisible(shape)
            block(self.shadow, "setChecked", obj["shadow"])
            used = store.EFFECTS.get(obj["finish"]) if not obj["original"] else None
            self.texture.setVisible(shape and not used or obj["kind"] == "Image")
            self.texture.setText(tr("Change texture…") if obj["texture"] else tr("Texture…"))
            self.clear.setVisible(shape and not used and bool(obj["texture"]))
            found = self.click_actions()
            self.clicks.setText(tr("On click: {name}").format(name=actions.label(found.pop()) if len(found) == 1 else tr("Several actions")))
            self.clicks.setVisible(obj["kind"] != "Light")
            self.swatch(self.color, tr("Color"), obj["color"])
            self.color.setVisible(obj["kind"] != "Image")
            self.settings.setRowVisible(self.spins["opacity"], obj["kind"] != "Light" and self.target() == obj["id"])  # a group has its own slider
            self.settings.setRowVisible(self.spins["value"], obj["kind"] in ("Counter", "Gauge", "Bar", "Shader"))
            self.settings.setRowVisible(self.spins["pixels"], obj["kind"] == "Shader")
            self.settings.setRowVisible(self.spins["power"], obj["kind"] == "Light")
            self.settings.setRowVisible(self.spins["scroll"], obj["kind"] == "Text")
            self.settings.setRowVisible(self.spins["rate"], obj["frames"] > 1)
            for key in ("metal", "rough", "reflection", "emission"):
                self.settings.setRowVisible(self.spins[key], shape and (not used or key in used))
            self.show_fading(obj)
            self.animations.load(obj, doc.data, [doc.items[i] for i in doc.selected])
            self.bindings.load(obj, doc.data)
            self.bindings.show_reading(self.canvas.readings)
        self._building = False

    def show_plane(self):
        data, inside = self.doc.data, [obj for obj in self.doc.items if obj["plane"] == self.plane]
        state = data["planes"].get(self.plane, store.OPEN)
        self.plane_name.setText(tr(store.PLANE_LABELS[self.plane]))
        block(self.plane_visible, "setChecked", state["visible"])
        block(self.plane_locked, "setChecked", state["locked"])
        self.plane_all.setEnabled(bool(inside))
        about = (tr("{n} objects").format(n=len(inside)) if len(inside) > 1 else tr("1 object") if inside
                 else tr("Empty. Drag lines of the layers here."))
        if any(obj["kind"] not in store.WIDGETS for obj in inside):
            about += "\n" + tr("3D objects only take the opacity. They stay behind the 2D objects of every plane.")
        self.plane_fading.load(self.plane, about, {**store.VEIL, **data["veils"].get(self.plane, {})}, data)
        self.plane_fading.rules.show_reading(self.canvas.readings)

    def show_fading(self, obj):
        """The fading of the chosen group as a whole, or of one object."""
        data, target = self.doc.data, self.target()
        alone = target == obj["id"]
        members = [obj] if alone else [self.doc.items[i] for i in self.doc.selected]
        flat = any(o["kind"] in store.WIDGETS for o in members)
        names = ([] if alone else ["opacity"]) + (["blur", "feather"] if flat else [])
        about = "" if alone else tr("The whole group “{name}”").format(name=data["groups"].get(target) or tr("Objects"))
        self.fading.setVisible(obj["kind"] != "Light" or not alone)
        self.fading.load(target, about, obj if alone else {**store.VEIL, **data["veils"].get(target, {})}, data, names)
        self.fading.rules.show_reading(self.canvas.readings)

    @staticmethod
    def swatch(widget, name, color):
        widget.setText(name + "    " + color.upper())
        widget.setStyleSheet("text-align:left;")
        picture = QPixmap(16, 16)
        picture.fill(QColor(color))
        widget.setIcon(QIcon(picture))

    def show_frame(self):
        """Place and size of the whole choice, in pixels from the top left of the window."""
        doc = self.doc
        a, b, c, d = doc.frame()
        wide, high = store.view(doc.data)
        for key, value in (("left", a + wide / 2), ("top", high / 2 - d), ("width", c - a), ("height", d - b)):
            block(self.frame[key], "setValue", value * store.PIXELS)
        block(self.frame["turn"], "setValue", doc.items[doc.current]["rz"])
        obj = doc.items[doc.current]
        spot = (f"{(a + wide / 2) * store.PIXELS:.0f}, {(high / 2 - d) * store.PIXELS:.0f} · {(c - a) * store.PIXELS:.0f} × {(d - b) * store.PIXELS:.0f}"
                if self.flat.isChecked() else " · ".join(f"{obj[axis]:.0f}" for axis in "xyz"))
        self.place.show_state(False, spot)
        fixed = any(store.held(doc.data, doc.items[i]) for i in doc.selected)
        self.sheet_place.setEnabled(not fixed)
        self.space_place.setEnabled(not fixed)
        group = doc.items[doc.current]["group"]
        name = doc.data["groups"].get(group) or tr("Objects")
        units = doc.units()
        if fixed:
            text = tr("Locked. Right-click it in the layers to unlock it.")
        elif doc.inside():
            text = tr("Alone, inside “{name}”").format(name=name)
        elif len(units) > 1:
            text = tr("{n} elements chosen. Colors and texts change the last one.").format(n=len(units))
        elif len(doc.selected) > 1:
            text = tr("In “{name}”, {n} objects that move together. Double-click one to change it alone.").format(name=name, n=len(doc.selected))
        else:
            text = tr("In front of a 2D scene, this 3D object is adjusted in Studio 3D.") if (
                doc.flat and doc.items[doc.current]["kind"] not in store.WIDGETS) else ""
        self.inside.setText(text)
        self.inside.setVisible(bool(text))

    def reframe(self, key, value):
        if self._building or self.doc.current < 0:
            return
        doc = self.doc
        if key == "turn":
            self.change("rz", value)
            return
        before = doc.snapshot()
        a, b, c, d = doc.frame()
        wide, high = store.view(doc.data)
        value /= store.PIXELS
        doc.fit_frame(before[0]["objects"], {
            "left": (value - wide / 2, b, value - wide / 2 + c - a, d), "top": (a, high / 2 - value - (d - b), c, high / 2 - value),
            "width": (a, b, a + value, d), "height": (a, d - value, c, d),
        }[key])
        doc.commit(before)
        self.refresh(False)

    def selection(self, rows, alone):
        self.doc.select(rows, alone)
        self.refresh(False)

    def set_font(self, name, typeface):
        self.edit_motion(lambda data: data.update(font=name, typeface=typeface))

    def choose_font(self):
        dialog = FontDialog(self, self.doc.data["typeface"].get("family", ""))
        try:
            if dialog.exec():
                self.set_font("Sans", self.doc.assets.add_font(dialog.font))
        except ValueError as error:
            self.message(error)
        finally:
            dialog.deleteLater()
            self.refresh(False)  # the click has changed the mark of the menu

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
        if key == "finish" and value in store.FLOWING and self.canvas.mode == "stopped":
            self.canvas.play("playing")

    def choose_color(self, key):
        is_bg = key == "background"
        source = self.doc.data if is_bg else self.doc.items[self.doc.current]
        color = QColorDialog.getColor(QColor(source[key]), self)
        if color.isValid():
            self.change(key, color.name(), is_bg)

    def begin(self, row, mode, axis, extend):
        self.canvas.setFocus()
        chosen = self.doc.selected
        self.doc.begin(row, mode, axis, extend)
        if self.doc.selected != chosen:
            self.layers.mark(self.doc.selected)
            self.plane = ""
        self.refresh(False)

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
            values.setdefault("color", blocks.named(self.palette()).surface)
        try:
            self.doc.add(store.item(kind, **values))
        except ValueError as exc:
            self.message(exc)
        self.refresh()

    def texture_file(self, new=False):
        picture = new or self.doc.items[self.doc.current]["kind"] == "Image"
        kinds, files = ("PNG / GIF / JPEG", pictures.FILES) if picture else ("PNG / JPEG", "*.png *.jpg *.jpeg")
        name, _ = QFileDialog.getOpenFileName(self, tr("Texture…"), "", f"{kinds} ({files} {files.upper()})")
        if not name:
            return
        try:
            data, frames, rate = pictures.read(Path(name)) if picture else (store.png(Path(name)), 1, store.MOVING["rate"])
            values = dict(texture=self.doc.assets.add(data, ".png"), frames=frames, rate=rate)
            if new:
                self.add("Image", **values, name=Path(name).stem[:120])
            else:
                before = self.doc.snapshot()
                self.doc.items[self.doc.current].update(values, original=False)
                self.doc.commit(before)
                self.refresh(False)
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

        if dragged(event) or event.mimeData().hasFormat(elements.MIME):
            event.acceptProposedAction()
        else:
            drag_enter(event)

    def dropEvent(self, event):
        from model_viewer import drag_enter, dropped_path

        source = dragged(event)
        if event.mimeData().hasFormat(elements.MIME) and self.library and self.library.part():
            place = self.canvas.mapFrom(self, event.position().toPoint())
            if self.canvas.rect().contains(place):
                event.acceptProposedAction()
                self.insert_element(self.library.part(), self.library.current.assets, self.under(place))
            return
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

    def under(self, place):
        """Point of the scene under the pointer."""
        self.canvas.panel.setProperty("current", -1)
        point = self.canvas.ground(place.x(), place.y())
        return point.x(), point.y()

    def drop_measure(self, source, place):
        point = self.under(place)
        # A question cannot open before the end of the drag.
        if source == "net.public":
            QTimer.singleShot(0, lambda: self.insert_measure(source, point))
        else:
            self.insert_measure(source, point)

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
            self, "Conky Atelier", tr("Save changes before leaving?"), b.Save | b.Discard | b.Cancel, b.Save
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
                and QMessageBox.question(self, "Conky Atelier", tr("Replace the existing file?"))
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
                "category": self.origin.kind if self.origin else "2D" if blocks.is_flat(self.doc.data) else "3D",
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
        if store.sheer(self.doc.data):
            see_through(canvas, preview)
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
        for window in (self.measures, self.library):
            if window:
                window.reject()
        self.later.stop()
        self.canvas.shutdown()
        performance.unload(self.canvas)
        self.temp.cleanup()
        event.accept()


def main():
    from app import ICON

    qt = QApplication(sys.argv[:1])
    qt.setStyle("Fusion")
    dress(qt)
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
    flat = path == "--flat"
    view = Studio(None if guided or copy or flat else path, demo=not (guided or copy or flat), flat=flat)
    if guided:
        QTimer.singleShot(0, lambda: (view.guide(lambda: guided(view)), view.isVisible() or qt.quit()))
    else:
        view.show()
    if copy:
        QTimer.singleShot(0, lambda: view.open_copy(Path(sys.argv[3])))
    return qt.exec()


if __name__ == "__main__":
    sys.exit(main())
