"""One window from an empty desktop to a personal dashboard."""

import blocks
import metrics
import scene_store as store
from language import tr
from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from scene_actions import Document


def swatch(name, size=QSize(64, 34)):
    """A card and the four accents of a palette."""
    palette = blocks.PALETTES[name]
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
    """A small panel with every palette. chosen receives the name."""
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
    return buttons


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
        readings = self.sampler.sample(wanted - {s for s in wanted if metrics.split(s)[0] in metrics.COUNTERS})
        self.missing = {source for source, value in readings.items() if value is None}
        self.missing |= {s for s in wanted if metrics.split(s)[0] in metrics.COUNTERS and not self.sampler.counts(s)}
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
        self.heading(options, "Font")
        self.font_box = QComboBox()
        for name in store.FONTS:
            self.font_box.addItem(tr(name), name)
        self.font_box.currentIndexChanged.connect(self.rebuild)
        options.addWidget(self.font_box)
        self.heading(options, "Measurements")
        self.checks = {}
        for name, sources in blocks.BLOCKS.items():
            box = QCheckBox(tr(name))
            here = not sources or sources[0] not in self.missing
            box.setChecked(here)
            if not here:
                box.setText(tr("{name} · not on this computer").format(name=tr(name)))
            box.toggled.connect(self.rebuild)
            options.addWidget(box)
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

    def names(self):
        return [name for name, box in self.checks.items() if box.isChecked()]

    def rebuild(self, *_):
        if not hasattr(self, "scene"):
            return  # still being built
        names = self.names()
        self.scene = blocks.dashboard(self.layouts.checkedButton().property("choice"),
                                      self.palettes.checkedButton().property("choice"),
                                      self.font_box.currentData(), names, self.sampler, self.missing)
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
