from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QComboBox, QDialog, QDialogButtonBox, QGridLayout,
                             QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout)
from language import tr
import library as lib
import screens
import studio


class DragBox(QDialog):
    def __init__(self, rect, parent=None):
        super().__init__(parent, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.screen_rect = QApplication.primaryScreen().virtualGeometry()
        self.setGeometry(self.screen_rect)
        self.box = QRect(*rect).translated(-self.screen_rect.topLeft())
        self.offset = None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(10, 20, 22, 65))
        p.setPen(QPen(QColor("#c1f787"), 3))
        p.setBrush(QColor(48, 85, 67, 175))
        p.drawRoundedRect(self.box.adjusted(2, 2, -2, -2), 8, 8)
        text_rect = self.rect().adjusted(20, 20, -20, -20)
        p.setPen(QColor("white"))
        p.fillRect(QRect(text_rect.x(), text_rect.y(), 590, 40), QColor("#202e31"))
        p.drawText(text_rect.adjusted(12, 9, 0, 0), Qt.AlignmentFlag.AlignTop,
                   tr("Drag the frame • Enter to apply • Escape to cancel"))

    def mousePressEvent(self, event):
        point = event.position().toPoint()
        if event.button() == Qt.MouseButton.LeftButton and self.box.contains(point):
            self.offset = point - self.box.topLeft()

    def mouseMoveEvent(self, event):
        if self.offset is not None:
            pt = event.position().toPoint() - self.offset
            self.box.moveTo(max(0, min(pt.x(), self.width() - self.box.width())),
                            max(0, min(pt.y(), self.height() - self.box.height())))
            self.update()

    def mouseReleaseEvent(self, event):
        self.offset = None

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.accept()
        else:
            super().keyPressEvent(event)


class Placement(QDialog):
    def __init__(self, uid, theme, index, parent):
        super().__init__(parent)
        self.setWindowTitle(tr("Theme placement"))
        self.uid, self.index = uid, index
        self.result_place = None
        self.drag_target = None
        cfg = theme["configs"][index]
        ours = bool(theme.get("scene")) or theme.get("design") == studio.REACTOR  # Conky has its own screen setting
        self.anchor, x, y = theme["placements"].get(cfg, screens.CORNER if ours else ["top_left", 0, 0])
        self.result_screen = screens.chosen(theme)
        self.screens = None
        main = QVBoxLayout(self)
        if ours:
            self.screens = QComboBox()
            for text, choice in screens.options(self.result_screen):
                self.screens.addItem(text, choice)
                if choice == self.result_screen:
                    self.screens.setCurrentIndex(self.screens.count() - 1)
            self.screens.setEnabled(self.screens.count() > 1)
            self.screens.setToolTip(tr("When this screen is unplugged, the theme goes to the main one, then comes back.")
                                    if self.screens.isEnabled() else tr("Only one screen is connected."))
            line = QHBoxLayout()
            line.addWidget(QLabel(tr("Screen")))
            line.addWidget(self.screens, 1)
            main.addLayout(line)
        main.addWidget(QLabel(tr("Anchor point and margins in pixels")))
        grid = QGridLayout()
        group = QButtonGroup(self)
        self.anchors = {}
        for row, vert in enumerate(("top", "middle", "bottom")):
            for col, horiz in enumerate(("left", "middle", "right")):
                anchor = vert + "_" + horiz
                b = QPushButton("↖ ↑ ↗ ← • → ↙ ↓ ↘".split()[3 * row + col])
                b.setCheckable(True)
                b.setChecked(anchor == self.anchor)
                group.addButton(b)
                self.anchors[anchor] = b
                grid.addWidget(b, row, col)
        main.addLayout(grid)
        self.anchors[self.anchor].setFocus()
        margins = QHBoxLayout()
        self.spins = []
        for label, value in (("X", x), ("Y", y)):
            spin = QSpinBox()
            spin.setRange(-32000, 32000)
            spin.setValue(value)
            self.spins.append(spin)
            margins.addWidget(QLabel(label))
            margins.addWidget(spin)
        main.addLayout(margins)
        drag = QPushButton(tr("Drag into position on the desktop…"))
        drag.setEnabled(lib.unit(uid, index) in lib.active_units())
        drag.clicked.connect(self.drag)
        main.addWidget(drag)
        reset = QPushButton(tr("Restore the theme’s original position"))
        reset.clicked.connect(self.restore)
        main.addWidget(reset)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Apply)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.apply_grid)
        main.addWidget(buttons)

    def restore(self):
        self.result_screen = None
        self.accept()

    def apply_grid(self):
        if self.screens:
            self.result_screen = self.screens.currentData()
        self.result_place = [next(a for a, b in self.anchors.items() if b.isChecked()),
                             *(s.value() for s in self.spins)]
        self.accept()

    def drag(self):
        from PyQt6.QtWidgets import QMessageBox
        try:
            rect = lib.window_rect(self.uid, self.index)
        except Exception as error:
            QMessageBox.warning(self, tr("Placement"), str(error))
            return
        main = self.parentWidget()
        main.hide()
        self.hide()
        overlay = DragBox(rect)
        if overlay.exec():
            point = overlay.box.topLeft() + overlay.screen_rect.topLeft()
            self.drag_target = (point.x(), point.y())
            area = QApplication.screenAt(point) or QApplication.primaryScreen()
            origin = area.availableGeometry().topLeft()
            main_screen = QApplication.primaryScreen()
            now = screens.find(self.result_screen, QApplication.screens()) or main_screen
            if self.screens and area.name() != now.name():
                self.result_screen = None if area.name() == main_screen.name() else screens.saved(area)
            self.result_place = ["top_left", point.x() - origin.x(), point.y() - origin.y()]
            self.accept()
        else:
            self.show()
        main.show()
