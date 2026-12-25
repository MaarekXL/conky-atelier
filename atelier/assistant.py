"""One window from an empty desktop to a personal dashboard."""

from pathlib import Path

import blocks
import metrics
import scene_store as store
import wallpaper
import weather
from language import tr
from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from scene_actions import Document
from weather_dialog import CityDialog


def matched(parent, pick=False):
    """The palette of the wallpaper, or of a picture that the user chooses. None when they give up."""
    found = None if pick else wallpaper.find()
    try:
        if found:
            return wallpaper.palette(wallpaper.load(found))
    except (OSError, ValueError):
        pass  # a format that Qt cannot read
    title = tr("Choose a picture") if pick else tr("Wallpaper not found or unreadable: choose its picture")
    name, _ = QFileDialog.getOpenFileName(
        parent, title, "", tr("Pictures") + f" ({wallpaper.patterns()})")
    if not name:
        return None
    try:
        return wallpaper.palette(wallpaper.load(Path(name)))
    except (OSError, ValueError):
        QMessageBox.warning(parent, "Conky Atelier", tr("This picture cannot be read."))
        return None


def swatch(palette, size=QSize(64, 34)):
    """A card and the four accents of a palette."""
    palette = blocks.named(palette)
    icon = QPixmap(size * 2)
    icon.setDevicePixelRatio(2)
    icon.fill(QColor(palette.background))
    painter = QPainter(icon)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(palette.surface))
    painter.drawRoundedRect(4, 4, size.width() - 8, size.height() - 8, 4, 4)
    step = (size.width() - 16) / 4
    radius = min(step, size.height() - 12) * 0.36
    for i, color in enumerate(palette.accents):
        painter.setBrush(QColor(color))
        painter.drawEllipse(int(8 + step * (i + 0.5) - radius), int(size.height() / 2 - radius),
                            int(2 * radius), int(2 * radius))
    painter.end()
    return QIcon(icon)


def swatches(panel, chosen):
    """A small panel with every palette. chosen receives its name, or the palette of a picture."""
    def match(pick):
        panel.window().close()
        palette = matched(panel.parentWidget() and panel.window().parentWidget(), pick)
        if palette:
            chosen(palette)

    grid = QGridLayout(panel)
    grid.setContentsMargins(8, 8, 8, 8)
    buttons = {}
    for i, name in enumerate(blocks.PALETTES):
        b = buttons[name] = QPushButton(swatch(name), "")
        b.setObjectName("swatch")
        b.setIconSize(QSize(54, 30))
        b.setToolTip(tr(name))
        b.setAccessibleName(tr(name))
        b.clicked.connect(lambda _=False, n=name: (panel.window().close(), chosen(n)))
        grid.addWidget(b, i // 4, i % 4)
    for i, name in enumerate(MATCHES):
        b = buttons[name] = QPushButton(tr(name))
        b.clicked.connect(lambda _=False, pick=bool(i): match(pick))
        grid.addWidget(b, len(blocks.PALETTES) // 4 + 1, 2 * i, 1, 2)
    return buttons


MATCHES = ("My wallpaper", "From a picture…")


class Assistant(QDialog):
    """The chosen dashboard is in scene. activate tells which button closed the window."""

    def __init__(self, parent, canvas):
        super().__init__(parent)
        self.setWindowTitle(tr("New dashboard"))
        self.resize(940, 640)
        self.activate = False
        self.sampler = metrics.Sampler()
        wanted = {source for sources in blocks.BLOCKS.values() for source in sources}
        self.sampler.prime(wanted & metrics.COUNTERS)
        self.missing = {source for source in wanted if not self.sampler.available(source)}
        # Without a battery there is no time left either. A charging battery gives none for now.
        if "battery.charge" not in self.missing:
            self.missing.discard("battery.time")
        body = QHBoxLayout(self)
        body.setContentsMargins(16, 14, 16, 14)
        body.setSpacing(16)
        side = QWidget()
        side.setFixedWidth(300)
        options = QVBoxLayout(side)
        options.setContentsMargins(0, 0, 0, 0)
        options.setSpacing(7)
        body.addWidget(side)
        self.heading(options, "Layout")
        self.layouts = self.choices(options, blocks.LAYOUTS, 2)
        self.heading(options, "Colors")
        self.palettes = self.choices(options, blocks.PALETTES, 4, swatch)
        self.match = None  # palette of a picture
        line = QHBoxLayout()
        self.wall, self.photo = self.pictures = [QPushButton(tr(name)) for name in MATCHES]
        self.source = None  # the one of these buttons in use
        for b in self.pictures:
            b.setCheckable(True)
            b.setIconSize(QSize(36, 20))
            b.setAutoDefault(False)
            b.clicked.connect(lambda _=False, b=b: self.use_picture(b))
            line.addWidget(b)
        self.palettes.buttonClicked.connect(self.use_usual)
        options.addLayout(line)
        self.heading(options, "Font")
        self.font_box = QComboBox()
        for name in store.FONTS:
            self.font_box.addItem(tr(name), name)
        self.font_box.currentIndexChanged.connect(self.rebuild)
        options.addWidget(self.font_box)
        self.heading(options, "Style of the measurements")
        self.look_box = QComboBox()
        self.look_box.setMaxVisibleItems(16)
        options.addWidget(self.look_box)
        self.list_looks()
        self.look_box.currentIndexChanged.connect(self.rebuild)
        for b in self.layouts.buttons():
            b.clicked.connect(self.list_looks)
        self.heading(options, "Measurements")
        self.checks = {}
        grid = QGridLayout()
        grid.setSpacing(7)
        options.addLayout(grid)
        place = 0
        for name, sources in blocks.BLOCKS.items():
            box = QCheckBox(tr(name))
            here = not sources or sources[0] not in self.missing
            box.setChecked(here and name != "Music")
            wide = 1
            if name == "Weather":
                box.clicked.connect(self.ask_city)
            elif not here:
                box.setText(tr("{name} · not on this computer").format(name=tr(name)))
                wide, place = 2, place + place % 2
            box.toggled.connect(self.rebuild)
            grid.addWidget(box, place // 2, place % 2, 1, wide)
            place += wide
            self.checks[name] = box
        options.addStretch()
        right = QVBoxLayout()
        body.addLayout(right, 1)
        self.canvas = canvas
        canvas.panel.setProperty("clean", True)
        canvas.panel.setProperty("locked", True)
        right.addWidget(canvas, 1)
        self.size_text = QLabel()
        self.size_text.setObjectName("muted")
        right.addWidget(self.size_text)
        actions = QHBoxLayout()
        self.cancel = QPushButton(tr("Cancel"))
        self.cancel.clicked.connect(self.reject)
        self.edit = QPushButton(tr("Edit in Studio"))
        self.edit.clicked.connect(self.accept)
        self.start = QPushButton(tr("Activate on desktop"))
        self.start.setObjectName("primary")
        self.start.setDefault(True)
        self.start.clicked.connect(self.finish)
        actions.addWidget(self.cancel)
        actions.addStretch()
        actions.addWidget(self.edit)
        actions.addWidget(self.start)
        right.addLayout(actions)
        self.scene = None
        self.rebuild()
        QTimer.singleShot(0, lambda: canvas.play("playing"))
        self.finished.connect(canvas.shutdown)

    @staticmethod
    def heading(layout, text):
        label = QLabel(tr(text).upper())
        label.setObjectName("head")
        layout.addWidget(label)

    def choices(self, layout, names, columns, icon=None):
        group = QButtonGroup(self)
        grid = QGridLayout()
        grid.setSpacing(6)
        for i, name in enumerate(names):
            b = QPushButton()
            b.setCheckable(True)
            b.setProperty("choice", name)
            b.setAutoDefault(False)
            if icon:
                b.setIcon(icon(name))
                b.setIconSize(QSize(54, 30))
                b.setToolTip(tr(name))
                b.setAccessibleName(tr(name))
                b.setObjectName("swatch")
            else:
                b.setText(tr(name))
            b.setChecked(i == 0)
            b.clicked.connect(self.rebuild)
            group.addButton(b)
            grid.addWidget(b, i // columns, i % columns)
        layout.addLayout(grid)
        return group

    def use_picture(self, button):
        """The colors of the wallpaper, or those of another picture. Giving up changes nothing."""
        palette = matched(self, button is self.photo)
        if palette:
            self.match, self.source = palette, button
            self.palettes.setExclusive(False)  # no usual palette is chosen any more
            for b in self.palettes.buttons():
                b.setChecked(False)
            self.palettes.setExclusive(True)
        self.show_source()

    def use_usual(self, _):
        self.match = self.source = None
        self.show_source()

    def show_source(self):
        for b in self.pictures:
            b.setChecked(b is self.source)
            b.setIcon(swatch(self.match) if b is self.source else QIcon())
        self.rebuild()

    def list_looks(self):
        """The styles of the gauges or of the bars, depending on the layout."""
        kind = blocks.MAIN.get(self.layouts.checkedButton().property("choice"))
        names = store.STYLES.get(kind, ("",))
        if [self.look_box.itemData(i) for i in range(self.look_box.count())] != list(names):
            self.look_box.clear()
            for name in names:
                self.look_box.addItem(tr(name or store.USUAL.get(kind, "Usual")), name)
        self.look_box.setEnabled(bool(kind))

    def ask_city(self, wanted):
        """The weather needs a city, chosen here the first time."""
        if wanted and not weather.place():
            CityDialog(self).exec()
        sources = blocks.BLOCKS["Weather"]
        self.missing = self.missing - {*sources} | {s for s in sources if not self.sampler.available(s)}
        self.checks["Weather"].setChecked(wanted and bool(weather.place()))
        self.rebuild()

    def names(self):
        return [name for name, box in self.checks.items() if box.isChecked()]

    def rebuild(self, *_):
        if not hasattr(self, "scene"):
            return  # still being built
        names, layout = self.names(), self.layouts.checkedButton().property("choice")
        self.scene = blocks.dashboard(layout, self.match or self.palettes.checkedButton().property("choice"),
                                      self.font_box.currentData(), names, self.sampler, self.missing,
                                      {blocks.MAIN.get(layout): self.look_box.currentData()})
        document = Document(self.scene, store.Assets("."))
        document.selected = []
        self.canvas.render_scene(document)
        for b in (self.edit, self.start):
            b.setEnabled(bool(names))
        area = self.screen().availableGeometry()
        size = store.window(self.scene["size"], area.width(), area.height())
        self.size_text.setText(tr("{w} × {h} pixels on this screen").format(w=size[0], h=size[1]))

    def finish(self):
        self.activate = True
        self.accept()
