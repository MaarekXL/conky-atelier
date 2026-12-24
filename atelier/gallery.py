"""Twelve ready-made models with a live preview. The chosen one opens in the Studio or goes to the desktop."""

import tempfile

import language
import metrics
import performance
import scene_store as store
import templates
from language import decimal, tr
from metric_picker import plain
from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QButtonGroup,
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

THUMBNAIL = QSize(148, 111)
NAME = Qt.ItemDataRole.UserRole


def thumbnail(name):
    return store.EXAMPLES / "gallery" / f"{language.current}-{name}.jpg"


class Gallery(QDialog):
    """The chosen model is in scene, with its assets. activate tells which button closed the window."""

    def __init__(self, parent, canvas, sampler=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Gallery"))
        self.resize(1120, 700)
        self.activate = False
        self.name = self.scene = self.assets = self.temp = None
        self.sampler = sampler or metrics.Sampler()
        self.built, self.costs = {}, {}
        body = QHBoxLayout(self)
        body.setContentsMargins(16, 14, 16, 14)
        body.setSpacing(16)
        left, right = QVBoxLayout(), QVBoxLayout()
        body.addLayout(left, 1)
        body.addLayout(right, 1)
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search: clock, network, 3D…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        bar.addWidget(self.search, 1)
        self.kinds = QButtonGroup(self)
        for kind in ("", "2D", "3D"):
            b = QPushButton(kind or tr("All"))
            b.setCheckable(True)
            b.setChecked(not kind)
            b.setAutoDefault(False)
            b.setProperty("kind", kind)
            b.clicked.connect(self.filter)
            self.kinds.addButton(b)
            bar.addWidget(b)
        left.addLayout(bar)
        self.list = QListWidget()
        self.list.setViewMode(QListView.ViewMode.IconMode)
        self.list.setResizeMode(QListView.ResizeMode.Adjust)
        self.list.setMovement(QListView.Movement.Static)
        self.list.setIconSize(THUMBNAIL)
        self.list.setGridSize(THUMBNAIL + QSize(18, 34))
        for name in templates.TEMPLATES:
            item = QListWidgetItem(QIcon(str(thumbnail(name))), tr(name))
            item.setData(NAME, name)
            item.setToolTip(tr(templates.TEMPLATES[name].about))
            self.list.addItem(item)
        self.list.currentItemChanged.connect(self.choose)
        self.list.itemDoubleClicked.connect(self.finish)
        left.addWidget(self.list, 1)
        self.empty = QLabel(tr("No model matches this search."))
        self.empty.setObjectName("muted")
        self.empty.hide()
        left.addWidget(self.empty)
        self.canvas = canvas
        canvas.panel.setProperty("clean", True)
        canvas.panel.setProperty("locked", True)
        right.addWidget(canvas, 1)
        self.heading = QLabel()
        self.heading.setObjectName("doc")
        self.about = QLabel()
        self.about.setWordWrap(True)
        self.cost = QLabel()
        self.cost.setObjectName("muted")
        self.cost.setWordWrap(True)
        for label in (self.heading, self.about, self.cost):
            right.addWidget(label)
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
        self.weighing = QTimer(self, singleShot=True, interval=1200)
        self.weighing.timeout.connect(self.weigh)
        self.finished.connect(self.leave)
        self.list.setCurrentRow(0)

    def filter(self, *_):
        words = plain(self.search.text()).split()
        kind = self.kinds.checkedButton().property("kind")
        first = None
        for row in range(self.list.count()):
            item = self.list.item(row)
            entry = templates.TEMPLATES[item.data(NAME)]
            text = plain(" ".join((item.text(), tr(entry.about), entry.kind)))
            shown = (not kind or entry.kind == kind) and all(word in text for word in words)
            item.setHidden(not shown)
            first = first or (item if shown else None)
        self.empty.setVisible(first is None)
        if first and self.list.currentItem().isHidden():
            self.list.setCurrentItem(first)
        for b in (self.edit, self.start):
            b.setEnabled(first is not None)

    def choose(self, item, _=None):
        self.name = name = item.data(NAME)
        if name not in self.built:
            temp = tempfile.TemporaryDirectory()
            assets = store.Assets(temp.name)
            self.built[name] = temp, assets, templates.build(name, assets, self.sampler)
        self.temp, self.assets, self.scene = self.built[name]
        document = Document(self.scene, self.assets)
        document.selected = []
        self.canvas.play("stopped")
        self.canvas.render_scene(document)
        self.canvas.play("playing")
        self.heading.setText(tr(name))
        self.about.setText(tr(templates.TEMPLATES[name].about))
        self.weighing.start()
        self.describe()

    def describe(self):
        if self.canvas.lively():
            pace = tr("Drawn {fps} times a second").format(fps=self.canvas.quality.fps)
        else:
            pace = tr("Drawn when a reading changes")
        cost = self.costs.get(self.name)
        self.cost.setText(pace if cost is None else pace + " · "
                          + tr("{n} ms per frame on this computer").format(n=decimal(cost, 1)))

    def weigh(self):
        """Time a few frames of the preview, once for each model."""
        if self.name in self.costs or not self.canvas.isVisible():
            return
        if not self.canvas.panel.modelsReady():
            self.weighing.start()
            return
        self.costs[self.name] = performance.frame_cost(self.canvas, 0.2)
        self.describe()

    def finish(self, *_):
        if self.start.isEnabled():
            self.activate = True
            self.accept()

    def leave(self, done):
        self.weighing.stop()
        self.canvas.shutdown()
        for name, (temp, *_) in self.built.items():
            if not done or name != self.name:
                temp.cleanup()
