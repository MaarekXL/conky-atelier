"""The first launch: click a model to see it on the desktop at once."""

import tempfile
import uuid

import blocks
import library
import portable
import scene_store as store
import templates
import wallpaper
from assistant import swatch
from gallery import thumbnail
from language import tr
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon, QImage
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QToolButton,
    QVBoxLayout,
)

# One model of each family. None of them needs a city or an account.
MODELS = ("Rings", "Floating", "Glass", "Cherry trees", "Campfire", "Fusion")
PAINTED = ("Cherry trees", "Campfire")  # drawn pictures keep their own colors


class Welcome(QDialog):
    """Shown until it is closed once. The models tried here share one entry of the library."""

    def __init__(self, window):
        super().__init__(window)
        self.window_, self.project, self.name = window, None, None
        self.first = next(iter(window.state["active"]), None)
        self.setWindowTitle(tr("Welcome"))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 18)
        layout.setSpacing(12)
        title = QLabel(tr("Welcome to Conky Atelier"))
        title.setObjectName("title")
        layout.addWidget(title)
        layout.addWidget(self.note(tr("Click a model: it appears on your desktop right away. Try as many as you like.")))
        grid = QGridLayout()
        grid.setSpacing(10)
        self.cards = QButtonGroup(self)
        for i, name in enumerate(MODELS):
            card = QToolButton()
            card.setObjectName("card")
            card.setCheckable(True)
            card.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            card.setIcon(QIcon(str(thumbnail(name))))
            card.setIconSize(QSize(184, 138))
            card.setText(tr(name))
            card.setToolTip(tr(templates.TEMPLATES[name].about))
            card.setAccessibleDescription(card.toolTip())
            card.setProperty("model", name)
            card.clicked.connect(lambda checked, n=name: self.show_model(n))
            card.setMinimumSize(card.sizeHint())
            self.cards.addButton(card)
            grid.addWidget(card, i // 3, i % 3)
        layout.addLayout(grid)
        self.palette_ = self.find_colors()
        self.match = QCheckBox(tr("Match the colors of my wallpaper"))
        self.match.setVisible(self.palette_ is not None)
        if self.palette_:
            self.match.setIcon(swatch(self.palette_))
            self.match.setIconSize(QSize(64, 34))
        self.match.toggled.connect(self.repaint_model)
        layout.addWidget(self.match)
        line = QHBoxLayout()
        self.status = self.note("")
        self.back = QPushButton()
        self.back.setAutoDefault(False)
        self.back.clicked.connect(self.go_back)
        self.back.hide()
        line.addWidget(self.status, 1)
        line.addWidget(self.back)
        layout.addLayout(line)
        if window.tray.isSystemTrayAvailable():
            stay = tr("Your theme comes back at each sign-in. Atelier stays in the panel, near the clock.")
        else:
            stay = tr("Your theme comes back at each sign-in. Atelier stays in the applications menu.")
        layout.addWidget(self.note(stay))
        row = QHBoxLayout()
        for text, action in (("All models…", lambda: window.models("--gallery")),
                             ("New dashboard…", lambda: window.models("--assistant")),
                             ("My themes", window.present), ("Done", None)):
            b = QPushButton(tr(text))
            b.setAutoDefault(False)
            b.clicked.connect(lambda checked, a=action: self.leave(a))
            if text == "My themes":
                row.addStretch()
            row.addWidget(b)
        b.setObjectName("primary")
        layout.addLayout(row)
        self.finished.connect(self.forget)
        self.tell()
        # On the left: the themes appear on the right. Wayland chooses the place by itself.
        self.adjustSize()
        area = self.screen().availableGeometry()
        self.move(area.left() + 24, area.top() + max(0, area.height() - self.height()) // 2)

    @staticmethod
    def note(text):
        label = QLabel(text)
        label.setObjectName("muted")
        label.setWordWrap(True)
        return label

    @staticmethod
    def find_colors():
        try:
            found = wallpaper.find()
            return wallpaper.palette(wallpaper.load(found)) if found else None
        except (OSError, ValueError):
            return None  # the Studio can still ask for a picture

    def tell(self):
        """Called at each change of the desktop. Say what is on the desktop, and offer the first theme again."""
        themes, active = self.window_.state["themes"], self.window_.state["active"]
        self.status.setText(tr("On your desktop: {name}").format(name=themes[active[-1]]["name"]) if active else "")
        away = self.first in themes and active != [self.first]
        self.back.setVisible(away)
        shown = self.name if self.project and active == [self.project.uid] else None
        if away:
            self.back.setText(tr("Put {name} back").format(name=themes[self.first]["name"]))
        for card in self.cards.buttons():
            self.cards.setExclusive(False)
            card.setChecked(card.property("model") == shown)
            self.cards.setExclusive(True)
        self.match.setEnabled(shown not in PAINTED)

    def write(self, name):
        """The project of a model, ready for the manager."""
        path = library.PENDING / (uuid.uuid4().hex + ".atelier")
        path.parent.mkdir(parents=True, exist_ok=True)
        model = templates.TEMPLATES[name]
        with tempfile.TemporaryDirectory() as folder:
            assets = store.Assets(folder)
            scene = templates.build(name, assets)
            if self.match.isChecked() and name not in PAINTED:
                blocks.paint(scene, self.palette_)
            meta = dict(name=tr(name), author=tr("Local"), version="1.0.0", category=model.kind, description=tr(model.about))
            project = portable.Project.create(meta, scene["camera"], tr(templates.LICENSE),
                                              QImage(str(thumbnail(name))), self.project)
            store.write(path, scene, assets, project)
        return path, project

    def show_model(self, name):
        self.status.setText(tr("One moment…"))
        self.status.repaint()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            path, project = self.write(name)
            done = self.window_.activate_scene(path)
        except (OSError, ValueError) as err:
            done = False
            self.window_.error(err)
        finally:
            QApplication.restoreOverrideCursor()
        if done:
            self.name, self.project = name, project
        self.tell()

    def repaint_model(self):
        if self.cards.checkedButton():
            self.show_model(self.name)

    def go_back(self):
        self.window_.activate(self.first)  # that calls tell

    def leave(self, action):
        self.close()
        if action:
            action()

    def forget(self):
        """Closed once, it does not come back."""
        self.window_.state.pop("welcome", None)
        library.save(self.window_.state)
        self.window_.welcome = None
        self.deleteLater()
