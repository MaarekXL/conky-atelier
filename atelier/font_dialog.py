"""Choose a font of Google Fonts for a scene."""

import google_fonts
from background import Background
from language import tr
from metric_picker import plain
from PyQt6.QtCore import QByteArray, Qt, QTimer
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import (
    QComboBox,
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

SAMPLE = "12:45 · 68 % · 1 234 MHz"
CATEGORY_LABELS = {"Sans Serif": "Without serifs", "Serif": "With serifs", "Display": "Titles", "Handwriting": "Handwritten",
                   "Monospace": "Fixed width"}


class FontDialog(QDialog):
    """Nothing is downloaded before the button. The chosen font is in font."""

    def __init__(self, parent=None, current=""):
        super().__init__(parent)
        self.setWindowTitle("Google Fonts")
        self.resize(520, 600)
        self.font = self.shown = None
        self.wanted = current
        layout = QVBoxLayout(self)
        note = QLabel(tr("The list and each font you select are downloaded from Google, which sees your IP address like any website. "
                         "They stay on this computer, and the scene keeps its own copy."))
        note.setWordWrap(True)
        layout.addWidget(note)
        self.button = QPushButton(tr("Show the fonts"))
        self.button.clicked.connect(self.ask)
        layout.addWidget(self.button)
        line = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search for a font"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.fill)
        self.category = QComboBox()
        self.category.addItem(tr("Every style"), "")
        for name in google_fonts.CATEGORIES:
            self.category.addItem(tr(CATEGORY_LABELS[name]), name)
        self.category.currentIndexChanged.connect(self.fill)
        line.addWidget(self.search, 1)
        line.addWidget(self.category)
        layout.addLayout(line)
        self.list = QListWidget()
        self.list.setUniformItemSizes(True)
        self.list.currentItemChanged.connect(lambda *_: self.select())
        self.list.itemDoubleClicked.connect(lambda _: self.accept())
        layout.addWidget(self.list, 1)
        self.sample = QLabel(SAMPLE)
        self.sample.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sample.setFixedHeight(72)
        self.sample.setMinimumWidth(1)  # wide letters do not enlarge the window
        layout.addWidget(self.sample)
        self.state = QLabel()
        self.state.setWordWrap(True)
        self.state.setObjectName("muted")
        layout.addWidget(self.state)
        buttons = QDialogButtonBox()
        self.ok = buttons.addButton(tr("Use this font"), QDialogButtonBox.ButtonRole.AcceptRole)
        self.ok.setObjectName("primary")
        buttons.addButton(tr("Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.worker = Background()
        self.worker.done.connect(self.received)
        # The list is walked with the arrow keys without downloading every font on the way.
        self.pause = QTimer(self, singleShot=True, interval=350)
        self.pause.timeout.connect(self.download)
        self.finished.connect(self.stop)
        self.families = google_fonts.known()
        self.fill()
        if self.families and not google_fonts.recent():
            self.button.setText(tr("Update the list"))
        else:
            self.button.setVisible(not self.families)

    def ask(self):
        self.button.setEnabled(False)
        self.state.setText(tr("Downloading the list…"))
        self.worker.start(None, google_fonts.catalog)

    def fill(self):
        """Families that hold every word, in the chosen category."""
        words, category = plain(self.search.text()).split(), self.category.currentData()
        self.list.clear()
        for family in self.families:
            if (not category or family.category == category) and all(word in plain(family.name) for word in words):
                entry = QListWidgetItem(family.name, self.list)
                entry.setData(Qt.ItemDataRole.UserRole, family)
                if family.name == self.wanted:
                    self.list.setCurrentItem(entry)
        for part in (self.search, self.category, self.list):
            part.setEnabled(bool(self.families))
        self.select()

    def select(self):
        self.font = None
        self.ok.setEnabled(False)
        entry = self.list.currentItem()
        if not entry:
            self.pause.stop()
            self.preview(None)
            self.state.setText(tr("Select a font to see it.") if self.families else "")
            return
        self.wanted = entry.text()
        font = google_fonts.stored(self.wanted)
        if font:
            self.pause.stop()
            self.received(self.wanted, font)
        else:
            self.preview(None)
            self.state.setText(tr("Downloading {name}…").format(name=self.wanted))
            self.pause.start()

    def download(self):
        entry = self.list.currentItem()
        if entry:
            family = entry.data(Qt.ItemDataRole.UserRole)
            self.worker.start(family.name, google_fonts.obtain, family.name, family.weights)

    def received(self, name, answer):
        if name is None:
            self.button.setEnabled(True)
            if answer:
                self.button.hide()
                self.families = answer
                self.fill()
            else:
                self.state.setText(tr("Google Fonts did not answer. Check your connection."))
        elif self.list.currentItem() and self.list.currentItem().text() == name:
            if answer and self.preview(answer):
                self.font = answer
                self.ok.setEnabled(True)
                license = google_fonts.LICENSES[answer.license]
                self.state.setText(f"{answer.author} · {license}" if answer.author else license)
            else:
                self.state.setText(tr("This font could not be downloaded or is too large."))

    def preview(self, font):
        """Write the sample with the font. False when Qt cannot read it."""
        if self.shown is not None:
            QFontDatabase.removeApplicationFont(self.shown)
            self.shown = None
        self.sample.setVisible(font is not None)
        if font is None:
            return False
        self.shown = QFontDatabase.addApplicationFontFromData(QByteArray(font.files[0]))
        names = QFontDatabase.applicationFontFamilies(self.shown) if self.shown >= 0 else []
        if not names:
            self.shown = None
            self.sample.hide()
            return False
        face = QFont(names[0])
        face.setPixelSize(30)
        # The style sheet of the window would keep its own font.
        self.sample.setStyleSheet(f'font-family: "{names[0]}"; font-size: 30px; font-weight: normal;')
        self.sample.setFont(face)
        return True

    def accept(self):
        if self.font:
            super().accept()

    def stop(self):
        self.pause.stop()
        self.worker.blockSignals(True)
        self.preview(None)
