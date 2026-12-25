"""Choose a system measurement: search, live values and the elements of this computer."""

import unicodedata

import drivers
import metrics
import online
from language import decimal, tr
from PyQt6.QtCore import QMimeData, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

GROUPS = {
    "cpu": "Processor", "memory": "Memory", "disk": "Disks", "net": "Network", "wifi": "Network",
    "gpu": "Graphics card", "battery": "Battery", "sensor": "Sensors", "process": "Programs", "system": "System",
    "uptime": "System", "time": "Time", "weather": "Weather", "media": "Music",
}
WHOLE = {"cpu.freq", "gpu.freq", "gpu.fan", "sensor.fan", "process.count", "system.failed", "system.updates", "battery.charging",
         "time.day", "weather.humidity", "weather.rain", "weather.wind", "media.playing", "media.progress"}
NOTICE = ("The public address is given by api.ipify.org, which sees where the request comes from, like any website. "
          "Atelier sends nothing else. It asks every half hour and when the network changes, only while a scene shows the address.")
SOURCE = Qt.ItemDataRole.UserRole
MIME = "application/x-atelier-measurement"


def plain(text):
    """Compare without case or accents."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))


def shown(source, value):
    if value is None:
        return tr("Unavailable")
    if metrics.is_text(source):
        return value
    digits = 0 if metrics.split(source)[0] in WHOLE else 1
    return (decimal(value, digits) + " " + tr(metrics.unit(source))).strip()


def agree(parent, source):
    """The public address comes from a service on the internet: ask once before the first request."""
    if source != "net.public" or online.allowed():
        return True
    answer = QMessageBox.question(parent, tr("Public IP address"), tr(NOTICE) + "\n\n" + tr("Allow Atelier to ask for it?"))
    online.allow(answer == QMessageBox.StandardButton.Yes)
    return online.allowed()


class Reader(QThread):
    done = pyqtSignal(dict)

    def __init__(self, parent):
        super().__init__(parent)
        self.sampler = metrics.Sampler()
        self.names = []

    def run(self):
        self.done.emit(self.sampler.sample(self.names))


class Tree(QTreeWidget):
    """Lines can be dragged onto the scene."""

    def mimeData(self, rows):
        data = QMimeData()
        sources = [row.data(0, SOURCE) for row in rows if row.data(0, SOURCE)]
        if sources:
            data.setData(MIME, sources[0].encode())
        return data


def dragged(event):
    """The measurement carried by a drag, or None."""
    data = event.mimeData()
    if not data.hasFormat(MIME):
        return None
    source = bytes(data.data(MIME)).decode(errors="replace")
    return source if metrics.valid(source) else None


class MetricPicker(QDialog):
    picked = pyqtSignal(str)

    def __init__(self, parent=None, current="", text=False, stay=False):
        """stay keeps the window open next to the scene, to add several measurements."""
        super().__init__(parent)
        self.stay = stay
        self.setWindowTitle(tr("Choose a measurement"))
        self.resize(560, 620)
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search: disk, fan, download…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        layout.addWidget(self.search)
        self.tree = Tree()
        self.tree.setDragEnabled(stay)
        self.tree.setColumnCount(2)
        self.tree.setHeaderLabels([tr("Measurement"), tr("Live value")])
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.setUniformRowHeights(True)
        self.tree.itemSelectionChanged.connect(self.select)
        self.tree.itemDoubleClicked.connect(lambda *_: self.accept())
        self.tree.itemExpanded.connect(lambda _: self.request())
        layout.addWidget(self.tree)
        self.usual = (tr("Drag a line onto the scene, or double-click it. The widget that suits it is linked at once.")
                      if stay else
                      tr("Open a line to follow one processor, disk or sensor. The line itself covers the whole computer."))
        self.hint = QLabel(self.usual)
        self.hint.setWordWrap(True)
        self.hint.setMinimumHeight(2 * self.hint.fontMetrics().lineSpacing())  # the list does not move with the text
        self.hint.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.hint.setObjectName("muted")
        layout.addWidget(self.hint)
        self.missing = set()
        self.buttons = QDialogButtonBox()
        self.ok = self.buttons.addButton(tr("Add to the scene") if stay else tr("Choose"), QDialogButtonBox.ButtonRole.AcceptRole)
        self.buttons.addButton(tr("Close") if stay else tr("Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        self.ok.setObjectName("primary")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.reader = Reader(self)
        self.reader.done.connect(self.show_values)
        self.rows = {}
        self.fill(text, current)
        self.select()
        self.timer = QTimer(self, interval=1000)
        self.timer.timeout.connect(self.request)
        self.timer.start()
        self.finished.connect(self.stop)
        self.request()

    def fill(self, text, current):
        groups = {}
        for title in map(tr, GROUPS.values()):
            if title not in groups:
                groups[title] = QTreeWidgetItem(self.tree, [title])
                groups[title].setFlags(Qt.ItemFlag.ItemIsEnabled)
                groups[title].setFirstColumnSpanned(True)
                groups[title].setExpanded(True)
                font = groups[title].font(0)
                font.setBold(True)
                groups[title].setFont(0, font)
        for name in ([*metrics.TEXTS] if text else []) + [*metrics.METRICS]:
            row = self.add(groups[tr(GROUPS[name.partition(".")[0]])], name, metrics.label(name))
            for item in self.reader.sampler.items(name):
                source = name + ":" + item
                if metrics.valid(source):
                    self.add(row, source, metrics.item_label(source))
        if current and current not in self.rows:
            # A shared project can follow an element that this computer does not have.
            name = metrics.split(current)[0]
            if name in self.rows:
                self.add(self.rows[name], current, metrics.item_label(current))
        if current in self.rows:
            self.tree.setCurrentItem(self.rows[current])
            self.tree.scrollToItem(self.rows[current])

    def add(self, parent, source, title):
        row = QTreeWidgetItem(parent, [title, "…"])
        row.setData(0, SOURCE, source)
        row.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.rows[source] = row
        return row

    def filter(self, text):
        """Every word must appear in the group, the measurement or the element."""
        words = plain(text).split()
        matches = []
        for i in range(self.tree.topLevelItemCount()):
            group = self.tree.topLevelItem(i)
            for row in map(group.child, range(group.childCount())):
                head = plain(group.text(0) + " " + row.text(0))
                whole = all(word in head for word in words)
                found = False
                for item in map(row.child, range(row.childCount())):
                    match = all(word in head + " " + plain(item.text(0)) for word in words)
                    item.setHidden(not match)
                    found = found or match
                    if match and not whole:
                        matches.append(item)
                if whole:
                    matches.append(row)
                row.setHidden(not (whole or found))
                row.setExpanded(bool(words) and found and not whole)
            group.setHidden(all(group.child(n).isHidden() for n in range(group.childCount())))
        # The button must never choose a line that the search has hidden.
        if words and self.tree.currentItem() not in matches:
            self.tree.setCurrentItem(matches[0] if matches else None)
        self.select()
        self.request()

    def visible_sources(self):
        """Closed or filtered lines are not measured."""
        def visible(row):
            while row:
                if row.isHidden() or row.parent() and not row.parent().isExpanded():
                    return False
                row = row.parent()
            return True
        return [source for source, row in self.rows.items() if visible(row)]

    def request(self):
        if not self.reader.isRunning():
            self.reader.names = self.visible_sources()
            self.reader.start()

    def show_values(self, values):
        for source, value in values.items():
            row = self.rows[source]
            row.setText(1, tr("On request") if source == "net.public" and not online.allowed() else shown(source, value))
            row.setToolTip(1, drivers.reason(source) if value is None else "")
            (self.missing.add if value is None else self.missing.discard)(source)
            for column in (0, 1):
                row.setForeground(column, QBrush(QColor("#80969a")) if value is None else QBrush())

        self.explain()

    def explain(self):
        """Under the list: why the chosen measurement is missing, or how to use the list."""
        self.hint.setText(drivers.reason(self.source) if self.source in self.missing else self.usual)

    @property
    def source(self):
        row = self.tree.currentItem()
        return row.data(0, SOURCE) if row and row.isSelected() and not row.isHidden() else None

    def select(self):
        self.ok.setEnabled(self.source is not None)
        self.explain()

    def accept(self):
        if self.source and self.stay:
            self.picked.emit(self.source)
        elif self.source:
            super().accept()

    def stop(self):
        self.timer.stop()
        self.reader.done.disconnect()
        self.reader.wait()


def choose(parent, current="", text=False):
    """Return the chosen source, or None."""
    picker = MetricPicker(parent, current, text)
    try:
        return picker.source if picker.exec() and agree(parent, picker.source) else None
    finally:
        picker.deleteLater()
