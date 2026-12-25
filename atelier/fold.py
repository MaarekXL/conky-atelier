"""A part of the inspector that opens and closes, with a summary of what it holds."""

from language import tr
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget


class Brief(QLabel):
    """A line shortened to the room it has."""

    def __init__(self):
        super().__init__()
        self.whole = ""
        self.setObjectName("muted")
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def write(self, text):
        self.whole = text
        self.setToolTip(text)
        self.resizeEvent()

    def resizeEvent(self, event=None):
        self.setText(self.fontMetrics().elidedText(self.whole, Qt.TextElideMode.ElideRight, self.width()))


class Fold(QWidget):
    chosen = {}  # what was opened or closed by hand, by title, until the application closes

    def __init__(self, title, beside=None, fixed=False):
        """beside is a button that stays visible. A fixed part has no arrow and is always open."""
        super().__init__()
        self.title, self.fixed, self.used = title, fixed, False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 0)
        layout.setSpacing(6)
        line = QHBoxLayout()
        line.setSpacing(6)
        self.head = QPushButton()
        self.head.setObjectName("fold")
        self.head.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.head.clicked.connect(self.toggle)
        line.addWidget(self.head)
        self.about = Brief()
        line.addWidget(self.about, 1)
        if beside:
            line.addWidget(beside)
        layout.addLayout(line)
        self.body = QWidget()
        layout.addWidget(self.body)
        self.inside = QVBoxLayout(self.body)
        self.inside.setContentsMargins(0, 0, 0, 0)
        self.inside.setSpacing(6)
        self.show_state(fixed)

    def show_state(self, used, about="", empty=False):
        """used opens it unless it was closed by hand. An empty part has nothing to open."""
        self.used, self.empty = used, empty
        opened = not empty and (self.fixed or self.chosen.get(self.title, used))
        self.body.setVisible(opened)
        arrow = "" if self.fixed or empty else "▾ " if opened else "▸ "
        self.head.setText(arrow + tr(self.title).upper())
        self.head.setEnabled(bool(arrow))
        self.about.write("" if opened else about)
        self.summary = about

    def toggle(self):
        self.open(self.body.isHidden())

    def open(self, opened=True):
        self.chosen[self.title] = opened
        self.show_state(self.used, self.summary, self.empty)
