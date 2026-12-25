"""The objects of a scene as a list of three planes. The first line is in front, and a group opens to show what it contains."""

import scene_store as store
from language import tr
from PyQt6.QtCore import QPointF, QRectF, QSignalBlocker, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QIcon, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QAbstractItemView, QHeaderView, QTreeWidget, QTreeWidgetItem

ROW = Qt.ItemDataRole.UserRole  # index of an object, or identifier of a group or a plane
KNOWN = ROW + 1  # name and state before an edit
ON, OFF, SOME = Qt.CheckState.Checked, Qt.CheckState.Unchecked, Qt.CheckState.PartiallyChecked


def drawn(paint, color="#dcebe6", side=18):
    """A small icon painted on a square of 18."""
    icon = QIcon()
    for mode, tint in ((QIcon.Mode.Normal, color), (QIcon.Mode.Disabled, "#5f7579")):
        picture = QPixmap(side * 2, side * 2)
        picture.fill(Qt.GlobalColor.transparent)
        p = QPainter(picture)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(2 * side / 18, 2 * side / 18)
        p.setPen(QPen(QColor(tint), 1.4))
        p.setBrush(QColor(tint))
        paint(p)
        p.end()
        icon.addPixmap(picture, mode)
    return icon


def bars(p, boxes, line):
    """Two blocks and the line that aligns them."""
    p.drawLine(QPointF(*line[:2]), QPointF(*line[2:]))
    p.setPen(Qt.PenStyle.NoPen)
    for box in boxes:
        p.drawRoundedRect(QRectF(*box), 1, 1)


def padlock(p, shut=True):
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(6 if shut else 8.5, 2.5, 6, 9), 0, 180 * 16)
    p.setBrush(p.pen().color())
    p.drawRoundedRect(QRectF(4, 8, 10, 7), 1.5, 1.5)


GLYPHS = {
    "left": lambda p: bars(p, ((4.5, 4, 10, 4), (4.5, 10, 6, 4)), (2.5, 2, 2.5, 16)),
    "center": lambda p: bars(p, ((3.5, 4, 11, 4), (6, 10, 6, 4)), (9, 1.5, 9, 16.5)),
    "right": lambda p: bars(p, ((3.5, 4, 10, 4), (7.5, 10, 6, 4)), (15.5, 2, 15.5, 16)),
    "top": lambda p: bars(p, ((4, 4.5, 4, 10), (10, 4.5, 4, 6)), (2, 2.5, 16, 2.5)),
    "middle": lambda p: bars(p, ((4, 3.5, 4, 11), (10, 6, 4, 6)), (1.5, 9, 16.5, 9)),
    "bottom": lambda p: bars(p, ((4, 3.5, 4, 10), (10, 7.5, 4, 6)), (2, 15.5, 16, 15.5)),
    "spread x": lambda p: bars(p, ((2, 5, 3, 8), (7.5, 5, 3, 8), (13, 5, 3, 8)), (2, 15.5, 16, 15.5)),
    "spread y": lambda p: bars(p, ((5, 2, 8, 3), (5, 7.5, 8, 3), (5, 13, 8, 3)), (2.5, 2, 2.5, 16)),
    "lock": padlock,
    "unlock": lambda p: padlock(p, False),
}


def glyph(name):
    return drawn(GLYPHS[name])


class Layers(QTreeWidget):
    chosen = pyqtSignal(list, bool)  # rows, and whether they are taken out of their group
    shown = pyqtSignal(list, bool)
    renamed = pyqtSignal(list, str)  # the rows of a whole group, or one object
    locked = pyqtSignal(list, bool)
    plane = pyqtSignal(str)  # chosen alone
    planed = pyqtSignal(str, str, bool)  # plane, visible or locked, new state
    dropped = pyqtSignal(list, str, int, bool)  # rows, plane, row next to them or -1, and whether they pass in front of it

    def __init__(self):
        super().__init__()
        self.rows, self.groups, self.homes, self.opened = {}, {}, {}, set(store.PLANES)
        self.setColumnCount(2)
        self.setHeaderHidden(True)
        self.setIndentation(12)
        self.header().setStretchLastSection(False)
        self.header().setMinimumSectionSize(20)
        self.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.header().resizeSection(1, 24)
        self.setIconSize(QSize(14, 14))
        self.setUniformRowHeights(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setToolTip(tr("The first line is in front. Double-click to rename, Ctrl + click for multiple selection, "
                           "right-click for the actions. The second column locks an object. Drag a line to another plane."))
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.key = drawn(padlock, "#f2c86b")
        self.itemSelectionChanged.connect(self.choose)
        self.itemChanged.connect(self.edited)
        self.itemClicked.connect(self.toggle)
        self.itemExpanded.connect(lambda item: self.opened.add(item.data(0, ROW)))
        self.itemCollapsed.connect(lambda item: self.opened.discard(item.data(0, ROW)))

    def line(self, parent, name, key, checked, locked):
        item = QTreeWidgetItem([name, ""])
        parent.insertChild(0, item) if parent else self.insertTopLevelItem(0, item)
        item.setData(0, ROW, key)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | (
            Qt.ItemFlag.ItemIsEditable if parent else Qt.ItemFlag.ItemIsEnabled))
        if not parent:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDragEnabled)
        item.setCheckState(0, checked)
        item.setData(0, KNOWN, (name, checked))
        if locked:
            item.setIcon(1, self.key)
            item.setToolTip(1, tr("Locked: a click on the scene passes through it."))
        return item

    def load(self, doc, plane=""):
        """Show the objects again. Open groups stay open."""
        with QSignalBlocker(self):
            place = self.verticalScrollBar().value()
            self.clear()
            self.rows, self.groups, self.homes, self.members = {}, {}, {}, {}
            for name in store.PLANES:
                state = doc.data["planes"].get(name, store.OPEN)
                count = sum(obj["plane"] == name for obj in doc.items)
                item = self.homes[name] = self.line(None, f"{tr(store.PLANE_LABELS[name])}  ·  {count}", name, ON if state["visible"] else OFF, state["locked"])
                font = item.font(0)
                font.setBold(True)
                item.setFont(0, font)
                item.setExpanded(name in self.opened)
                item.setToolTip(0, tr("Click a plane to fade it. Its box shows or hides everything it contains."))
            for i, obj in enumerate(doc.items):
                self.members.setdefault(obj["group"], []).append(i)
            for i, obj in enumerate(doc.items):
                parent, group = self.homes[obj["plane"]], obj["group"]
                if group and len(self.members[group]) > 1:
                    if group not in self.groups:
                        inside = [doc.items[k] for k in self.members[group]]
                        seen = {o["visible"] for o in inside}
                        self.groups[group] = self.line(parent, doc.data["groups"].get(group) or tr("Objects"), group,
                                                       SOME if len(seen) > 1 else ON if seen == {True} else OFF,
                                                       all(o["locked"] for o in inside))
                        self.groups[group].setToolTip(0, tr("{n} objects").format(n=len(inside)))
                        self.groups[group].setExpanded(group in self.opened)
                    parent = self.groups[group]
                self.rows[i] = self.line(parent, obj["name"], i, ON if obj["visible"] else OFF, obj["locked"])
                if not store.seen(doc.data, obj):
                    self.rows[i].setForeground(0, QBrush(QColor("#7d9296")))
            self.mark(doc.selected, plane)
            self.verticalScrollBar().setValue(place)

    def mark(self, rows, plane=""):
        """Highlight what the scene has selected: a whole group is one line."""
        with QSignalBlocker(self):
            self.clearSelection()
            if plane and not rows:
                self.homes[plane].setSelected(True)
                self.setCurrentItem(self.homes[plane])
            rows, last = set(rows), None
            for group, item in self.groups.items():
                if rows >= set(self.members[group]):
                    item.setSelected(True)
                    rows -= set(self.members[group])
                    last = item
            for i in rows:
                if i in self.rows:
                    last = self.rows[i]
                    up = last.parent()
                    while up:
                        up.setExpanded(True)
                        up = up.parent()
                    last.setSelected(True)
            if last:
                self.scrollToItem(last)

    def covered(self, item):
        key = item.data(0, ROW)
        return self.members[key] if isinstance(key, str) else [key]

    def is_plane(self, item):
        return item.data(0, ROW) in store.PLANES

    def choose(self):
        found = []
        lines = self.selectedItems()
        if len(lines) == 1 and self.is_plane(lines[0]):
            self.plane.emit(lines[0].data(0, ROW))
            return
        for item in lines:
            if not self.is_plane(item):
                found += self.covered(item)
        current = self.currentItem()
        if current and current.isSelected() and not self.is_plane(current):
            for i in self.covered(current):  # the last one chosen gives its settings
                found.remove(i)
                found.append(i)
        self.chosen.emit(list(dict.fromkeys(found)), True)

    def edited(self, item, column):
        if column:
            return
        name, state = item.data(0, KNOWN)
        if self.is_plane(item):
            if item.checkState(0) != state:
                self.planed.emit(item.data(0, ROW), "visible", item.checkState(0) == ON)
            return
        rows = self.covered(item)
        if item.checkState(0) != state:
            self.shown.emit(rows, item.checkState(0) == ON)
        elif item.text(0) != name:
            self.renamed.emit(rows, item.text(0).strip())

    def toggle(self, item, column):
        if column == 1 and self.is_plane(item):
            self.planed.emit(item.data(0, ROW), "locked", item.icon(1).isNull())
        elif column == 1:
            self.locked.emit(self.covered(item), item.icon(1).isNull())

    def dragEnterEvent(self, event):
        if event.source() is self:
            super().dragEnterEvent(event)

    def dropEvent(self, event):
        """The list never moves its own lines: the scene does, and the list is read again."""
        rows = [i for item in self.selectedItems() if not self.is_plane(item) for i in self.covered(item)]
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()
        place = self.landing(self.itemAt(event.position().toPoint()), self.dropIndicatorPosition())
        if rows:
            self.dropped.emit(sorted(set(rows)), *place)

    def landing(self, item, spot):
        """Plane, neighbor and side of what is dropped next to this line."""
        spots = QAbstractItemView.DropIndicatorPosition
        if item is None or spot == spots.OnViewport:
            return store.PLANES[0], *self.bottom(store.PLANES[0])
        name = item.data(0, ROW)
        if self.is_plane(item):
            above = store.PLANES.index(name) + 1
            if spot == spots.AboveItem and above < len(store.PLANES):
                return store.PLANES[above], *self.bottom(store.PLANES[above])
            return name, -1, True
        home = item
        while home.parent():
            home = home.parent()
        behind = spot == spots.BelowItem
        rows = self.covered(item)
        return home.data(0, ROW), min(rows) if behind else max(rows), not behind

    def bottom(self, plane):
        rows = [row for item in self.lines(self.homes[plane]) for row in self.covered(item)]
        return (min(rows), False) if rows else (-1, True)

    @staticmethod
    def lines(item):
        return [item.child(i) for i in range(item.childCount())]
