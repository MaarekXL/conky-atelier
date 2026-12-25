"""Ready-made models with a live preview. The chosen one opens in the Studio or goes to the desktop."""

import tempfile
from html import escape
from pathlib import Path

import community
import language
import metrics
import performance
import scene_store as store
import templates
from language import decimal, tr
from metric_picker import plain
from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)
from scene_actions import Document

THUMBNAIL = QSize(148, 111)
NAME = Qt.ItemDataRole.UserRole
SHARED = "shared:"  # starts the name of a model added by the user


def thumbnail(name):
    return store.EXAMPLES / "gallery" / f"{language.current}-{name}.jpg"


class Gallery(QDialog):
    """The chosen model is in scene, with its assets. activate tells which button closed the window."""

    def __init__(self, parent, canvas, sampler=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Gallery"))
        self.resize(1120, 700)
        self.activate = False
        self.name = self.scene = self.assets = self.temp = self.project = None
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
        self.search.setPlaceholderText(tr("Search: clock, anime, pixel, 3D…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        bar.addWidget(self.search, 1)
        self.kinds = QButtonGroup(self)
        for kind in ("", "2D", "3D", SHARED):
            b = QPushButton(tr("Added") if kind == SHARED else kind or tr("All"))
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
        self.entries = {}
        for name, entry in templates.TEMPLATES.items():
            self.show_entry(name, entry, tr(name), tr(entry.about), QIcon(str(thumbnail(name))))
        for entry in community.entries():
            self.show_shared(entry)
        self.list.currentItemChanged.connect(self.choose)
        self.list.itemDoubleClicked.connect(self.finish)
        left.addWidget(self.list, 1)
        self.empty = QLabel(tr("No model matches this search."))
        self.empty.setObjectName("muted")
        self.empty.hide()
        left.addWidget(self.empty)
        row = QHBoxLayout()
        self.add = QPushButton(tr("Add a model…"))
        self.add.setToolTip(tr("Add an .atelier file you received to this gallery"))
        self.add.clicked.connect(self.add_file)
        self.remove = QPushButton(tr("Remove from the gallery"))
        self.remove.clicked.connect(self.remove_shared)
        for b in (self.add, self.remove):
            b.setAutoDefault(False)
            row.addWidget(b)
        row.addStretch()
        left.addLayout(row)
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
        self.terms = QPlainTextEdit(readOnly=True)
        self.terms.setAccessibleName(tr("License"))
        self.terms.setMaximumHeight(76)
        for label in (self.heading, self.about, self.cost):
            label.setTextFormat(Qt.TextFormat.PlainText)  # some texts come from other people
            right.addWidget(label)
        right.addWidget(self.terms)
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

    def show_entry(self, name, entry, title, about, icon):
        self.entries[name] = entry
        item = QListWidgetItem(icon, title)
        item.setData(NAME, name)
        item.setToolTip(escape(about))
        self.list.addItem(item)
        return item

    def show_shared(self, entry):
        picture = QPixmap()
        picture.loadFromData(entry.preview, "PNG")
        return self.show_entry(SHARED + entry.uid, entry, entry.name, entry.about, QIcon(picture))

    def find(self, name):
        return next((item for item in map(self.list.item, range(self.list.count())) if item.data(NAME) == name), None)

    def add_file(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Add a model"), "", "Conky Atelier (*.atelier)")
        if path:
            self.receive(Path(path))

    def receive(self, path):
        try:
            try:
                entry = community.add(path)
            except FileExistsError as exc:
                question = tr("“{name}” is already in the gallery. Replace it?").format(name=exc)
                if QMessageBox.question(self, "Conky Atelier", question) != QMessageBox.StandardButton.Yes:
                    return
                entry = community.add(path, replace=True)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Conky Atelier", str(exc))
            return
        self.forget(SHARED + entry.uid)
        item = self.show_shared(entry)
        self.search.clear()
        self.kinds.buttons()[0].setChecked(True)
        self.filter()
        self.list.setCurrentItem(item)

    def remove_shared(self):
        entry = self.entries[self.name]
        question = tr("Remove “{name}” from the gallery? The file you added is not deleted.").format(name=entry.name)
        if QMessageBox.question(self, "Conky Atelier", question) == QMessageBox.StandardButton.Yes:
            community.remove(entry.uid)
            self.forget(SHARED + entry.uid)
            self.filter()

    def forget(self, name):
        """Take a model out of the list and drop its unpacked files."""
        item = self.find(name)
        if item:
            row = self.list.row(item)
            self.list.setCurrentRow(row - 1 if row else 1)
            self.list.takeItem(row)
            del self.entries[name]
            self.costs.pop(name, None)
            if name in self.built:
                self.built.pop(name)[0].cleanup()

    def filter(self, *_):
        words = plain(self.search.text()).split()
        kind = self.kinds.checkedButton().property("kind")
        first = None
        for row in range(self.list.count()):
            item = self.list.item(row)
            name = item.data(NAME)
            entry = self.entries[name]
            text = plain(" ".join((item.text(), self.describe_entry(name), entry.kind, getattr(entry, "author", ""))))
            shown = (kind in ("", entry.kind) or name.startswith(kind)) and all(word in text for word in words)
            item.setHidden(not shown)
            first = first or (item if shown else None)
        self.empty.setText(tr("Add an .atelier file you received to this gallery") if kind == SHARED and not words
                           else tr("No model matches this search."))
        self.empty.setVisible(first is None)
        if first and self.list.currentItem().isHidden():
            self.list.setCurrentItem(first)
        self.allow()

    def allow(self):
        ready = self.scene is not None and not self.list.currentItem().isHidden()
        for b in (self.edit, self.start):
            b.setEnabled(ready)
        self.remove.setVisible(self.name.startswith(SHARED))
        self.remove.setEnabled(not self.list.currentItem().isHidden())

    def describe_entry(self, name):
        entry = self.entries[name]
        return entry.about if name.startswith(SHARED) else tr(entry.about)

    def choose(self, item, _=None):
        self.name = name = item.data(NAME)
        entry, shared = self.entries[name], name.startswith(SHARED)
        about = self.describe_entry(name)
        try:
            if name not in self.built:
                temp = tempfile.TemporaryDirectory()
                assets = store.Assets(temp.name)
                if shared:
                    scene, project, _ = store.load(community.file(entry.uid), assets)
                else:
                    scene, project = templates.build(name, assets, self.sampler), None
                self.built[name] = temp, assets, scene, project
            self.temp, self.assets, self.scene, self.project = self.built[name]
        except (OSError, ValueError) as exc:
            self.temp = self.assets = self.scene = self.project = None
            about = str(exc)
        self.heading.setText(item.text())
        self.about.setText(about)
        self.terms.setVisible(shared)
        if shared:
            self.terms.setPlainText(tr("Author: {name}").format(name=entry.author) + "\n" + entry.license)
        self.allow()
        document = Document(self.scene or store.empty(), self.assets)
        document.selected = []
        self.canvas.play("stopped")
        self.canvas.render_scene(document)
        self.canvas.play("playing")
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
        if self.scene is None or self.name in self.costs or not self.canvas.isVisible():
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
