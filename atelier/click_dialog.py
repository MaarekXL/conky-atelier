"""Choose what a click on the selected objects does, in the Studio."""

import actions
from language import tr
from metric_picker import plain
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QVBoxLayout

KEY = Qt.ItemDataRole.UserRole


class Programs(QDialog):
    """The applications installed on this computer."""

    def __init__(self, parent=None, current=""):
        super().__init__(parent)
        self.setWindowTitle(tr("Choose an application"))
        self.resize(440, 560)
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search an application…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        layout.addWidget(self.search)
        self.list = QListWidget()
        self.list.setIconSize(QSize(24, 24))
        self.list.itemDoubleClicked.connect(lambda _: self.accept())
        layout.addWidget(self.list)
        hint = QLabel(tr("On another computer, the click only works if the same application is installed. "
                         "“Usual application” suits a project you share better."))
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        buttons = QDialogButtonBox()
        self.ok = buttons.addButton(tr("Choose"), QDialogButtonBox.ButtonRole.AcceptRole)
        self.ok.setObjectName("primary")
        buttons.addButton(tr("Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        usual = QIcon.fromTheme("application-x-executable")
        for key, name, icon in actions.visible():
            item = QListWidgetItem(QIcon(icon) if icon.startswith("/") else QIcon.fromTheme(icon, usual), name)
            item.setData(KEY, "app:" + key)
            self.list.addItem(item)
            if "app:" + key == current:
                self.list.setCurrentItem(item)
        self.list.currentItemChanged.connect(self.allow)
        self.allow()

    def filter(self, text):
        words = plain(text).split()
        shown = []
        for item in map(self.list.item, range(self.list.count())):
            item.setHidden(not all(word in plain(item.text()) for word in words))
            shown += [] if item.isHidden() else [item]
        self.list.setCurrentItem(shown[0] if words and shown else None)

    def allow(self, *_):
        self.ok.setEnabled(bool(self.action()))

    def action(self):
        item = self.list.currentItem()
        return item.data(KEY) if item and not item.isHidden() else ""


def fill(menu, current, choose, parent):
    """Every action below one menu. choose receives the one that is picked. current is None for objects that differ."""
    def entry(place, text, action):
        line = place.addAction(text, lambda: choose(action))
        line.setCheckable(True)
        line.setChecked(action == current)

    def ask():
        dialog = Programs(parent, current)
        if dialog.exec():
            choose(dialog.action())
        dialog.deleteLater()

    entry(menu, tr("Nothing"), "")
    menu.addSeparator()
    for family, (title, names) in actions.FAMILIES.items():
        inside = QMenu(tr(title), menu)
        menu.addMenu(inside)
        for name, text in names.items():
            entry(inside, tr(text), f"{family}:{name}")
    menu.addSeparator()
    if (current or "").startswith("app:"):
        entry(menu, actions.label(current), current)
    menu.addAction(tr("Installed application…"), ask)
