"""Receive the clicks made on some objects of a desktop scene. All the others reach the desktop below."""

import ctypes
import os
import sys

import actions
import scene_store as store
from language import tr
from PyQt6.QtCore import QEvent, QObject, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QGuiApplication, QRegion
from PyQt6.QtWidgets import QMessageBox

REPEATED = ("media", "volume")  # a double click counts twice
NOWHERE = QRect(-10, -10, 1, 1)  # Wayland reads an empty region as the whole window


def wanted(scene):
    """Whether this scene has something to click, and the theme allows it."""
    return os.getenv("CONKY_ATELIER_CLICKS") != "0" and any(obj["action"] and store.seen(scene, obj) for obj in scene["objects"])


class Shape:
    """The part of an X11 window that receives the mouse. What the window shows does not change."""

    def __init__(self, window):
        self.window = window
        self.xcb, self.shape = ctypes.CDLL("libxcb.so.1"), ctypes.CDLL("libxcb-shape.so.0")
        self.xcb.xcb_connect.restype = ctypes.c_void_p
        for name in ("connection_has_error", "flush"):
            getattr(self.xcb, "xcb_" + name).argtypes = [ctypes.c_void_p]
        byte, short, word = ctypes.c_uint8, ctypes.c_int16, ctypes.c_uint32
        self.shape.xcb_shape_rectangles.argtypes = [ctypes.c_void_p, byte, byte, byte, word, short, short, word, ctypes.c_void_p]
        self.link = self.xcb.xcb_connect(None, None)
        if self.xcb.xcb_connection_has_error(self.link):
            raise OSError("No X11 display")

    def set(self, rects):
        data = (ctypes.c_int16 * (4 * len(rects)))(*(side for rect in rects for side in (rect.x(), rect.y(), rect.width(), rect.height())))
        self.shape.xcb_shape_rectangles(self.link, 0, 2, 0, self.window, 0, 0, len(rects), data)  # replace the input shape
        self.xcb.xcb_flush(self.link)


class Clicks(QObject):
    def __init__(self, view, scene, run=actions.run):
        super().__init__(view)
        self.view, self.run = view, run
        self.objects = [(row, obj) for row, obj in enumerate(scene["objects"]) if obj["action"]]
        self.zones, self.held, self.box = [], None, None
        self.shape = Shape(int(view.winId())) if QGuiApplication.platformName() == "xcb" else None
        self.open([])
        view.setCursor(Qt.CursorShape.PointingHandCursor)  # only seen above the zones
        view.installEventFilter(self)
        self.timer = QTimer(self, interval=1000)  # objects may move or change with their readings
        self.timer.timeout.connect(self.refresh)

    def start(self):
        self.refresh()
        self.timer.start()

    def open(self, rects):
        if self.shape:
            ratio = self.view.devicePixelRatioF()
            self.shape.set([QRectF(r.x() * ratio, r.y() * ratio, r.width() * ratio, r.height() * ratio).toAlignedRect() for r in rects])
        else:
            region = QRegion(NOWHERE)
            for rect in rects:
                region += rect
            self.view.windowHandle().setMask(region)

    def find(self):
        """The place of each clickable object in the window, the closest one last."""
        found, inside = [], QRectF(self.view.rect())
        for row, obj in self.objects:
            area = self.view.panel.zone(row, *store.box(obj))
            rect = QRectF(area.x(), area.y(), area.width(), area.height()).intersected(inside)
            if not rect.isEmpty():
                found.append((rect.toAlignedRect(), obj["action"]))
        return found

    def refresh(self):
        zones = self.find()
        if zones != self.zones:
            self.zones = zones
            self.open([rect for rect, _ in zones])

    def at(self, point):
        return next(((rect, action) for rect, action in reversed(self.zones) if rect.contains(point)), None)

    def eventFilter(self, _, event):
        kind = event.type()
        if kind not in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick, QEvent.Type.MouseButtonRelease, QEvent.Type.MouseMove):
            return False
        if kind == QEvent.Type.MouseMove or event.button() != Qt.MouseButton.LeftButton:
            return True
        zone = self.at(event.position().toPoint())
        if kind == QEvent.Type.MouseButtonRelease:
            held, self.held = self.held, None
            if held and zone and zone[1] == held:
                self.press(*zone)
        elif zone and (kind == QEvent.Type.MouseButtonPress or zone[1].partition(":")[0] in REPEATED):
            self.held = zone[1]
        return True

    def press(self, rect, action):
        self.view.panel.press(rect.x(), rect.y(), rect.width(), rect.height())
        if action in actions.CONFIRM:
            self.ask(action)
        else:
            self.do(action)

    def ask(self, action):
        """Closing the session needs a second click. Nothing happens if nobody answers."""
        if self.box:
            self.box.close()
        question, name = actions.CONFIRM[action]
        self.box = box = QMessageBox(QMessageBox.Icon.Question, "Conky Atelier", tr(question))
        box.setInformativeText(tr("Save your work first."))
        go = box.addButton(tr(name), QMessageBox.ButtonRole.AcceptRole)
        stay = box.addButton(tr("Cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(stay)
        box.setEscapeButton(stay)
        box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)

        def answered():
            if self.box is box:
                self.box = None
            box.deleteLater()
            if box.clickedButton() is go:
                self.do(action)

        box.finished.connect(answered)
        box.show()

    def do(self, action):
        try:
            self.run(action)
        except OSError as err:
            print(err, file=sys.stderr, flush=True)
