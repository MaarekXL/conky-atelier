"""Choose the city of the weather."""

import threading

import language
import weather
from language import tr
from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)


class Search(QObject):
    """A request in the background. It outlives a window closed before the answer."""

    done = pyqtSignal(object)  # the cities, or None when the service did not answer

    def start(self, name):
        threading.Thread(target=self.run, args=(name,), daemon=True).start()

    def run(self, name):
        try:
            cities = weather.search(name, language.current)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            cities = None
        self.done.emit(cities)


class CityDialog(QDialog):
    """Nothing is sent before the search button."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("City for the weather"))
        self.resize(460, 380)
        layout = QVBoxLayout(self)
        note = QLabel(tr("The name you search for and the approximate position of the city are sent to Open-Meteo.com, "
                         "which provides the weather (CC BY 4.0). Without a city, Atelier contacts nobody."))
        note.setWordWrap(True)
        layout.addWidget(note)
        line = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setMaxLength(80)
        self.name.setPlaceholderText(tr("City"))
        self.button = QPushButton(tr("Search"))
        self.button.setDefault(True)
        self.button.clicked.connect(self.search)
        line.addWidget(self.name, 1)
        line.addWidget(self.button)
        layout.addLayout(line)
        self.list = QListWidget()
        self.list.itemSelectionChanged.connect(self.selected)
        self.list.itemDoubleClicked.connect(lambda _: self.save())
        layout.addWidget(self.list, 1)
        self.state = QLabel()
        layout.addWidget(self.state)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.keep = buttons.button(QDialogButtonBox.StandardButton.Save)
        self.forget = buttons.addButton(tr("Remove the city"), QDialogButtonBox.ButtonRole.ResetRole)
        self.forget.clicked.connect(self.clear)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        for b in buttons.buttons():
            b.setAutoDefault(False)
        self.worker = Search()
        self.worker.done.connect(self.found)
        self.finished.connect(lambda: self.worker.blockSignals(True))
        known = weather.place()
        self.state.setText(tr("Current city: {name}").format(name=known[0]) if known else tr("No city chosen."))
        self.forget.setEnabled(bool(known))
        self.selected()

    def search(self):
        name = self.name.text().strip()
        if len(name) > 1:
            self.button.setEnabled(False)
            self.state.setText(tr("Searching…"))
            self.worker.start(name)

    def found(self, cities):
        self.button.setEnabled(True)
        self.list.clear()
        for title, *city in cities or ():
            entry = QListWidgetItem(title, self.list)
            entry.setData(Qt.ItemDataRole.UserRole, city)
        self.list.setCurrentRow(0)
        self.state.setText(tr("The weather service did not answer. Check your connection.") if cities is None
                           else "" if cities else tr("No city has this name."))

    def selected(self):
        self.keep.setEnabled(self.list.currentItem() is not None)

    def save(self):
        if self.list.currentItem():
            weather.choose(*self.list.currentItem().data(Qt.ItemDataRole.UserRole))
            self.accept()

    def clear(self):
        weather.choose()
        self.accept()
