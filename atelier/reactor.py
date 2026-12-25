"""Reactor desktop renderer. Only the packaged scene is loaded."""
import ctypes
import json
import math
import os
from pathlib import Path
import socket
import struct
import sys
import time

from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QColor, QGuiApplication, QVector3D
from PyQt6.QtQuick import QSGRendererInterface
from PyQt6.QtQuick3D import QQuick3DGeometry
from PyQt6.QtQuickWidgets import QQuickWidget
from PyQt6.QtWidgets import QApplication, QWidget

import screens
import studio
import wayland
from performance import FullscreenWatch, Screen, desktop_kind, frame_rate

HERE = Path(__file__).resolve().parent


class Band(QQuick3DGeometry):
    """Sweep a bevelled metal cross section over a set of circular arcs."""
    def __init__(self, radius, width, depth, count=1, fill=1, z=0):
        super().__init__()
        w, d = width / 2, depth / 2
        b = min(w, d) * .38
        edges = [(w, -d+b), (w, d-b), (w-b, d), (-w+b, d),
                 (-w, d-b), (-w, -d+b), (-w+b, -d), (w-b, -d)]
        data = bytearray()

        def vertex(angle, point, normal):
            c, s = math.cos(angle), math.sin(angle)
            r = radius + point[0]
            x, y, h = normal
            data.extend(struct.pack("6f", r*c, r*s, z+point[1], x*c-y*s, x*s+y*c, h))

        def quad(a, b, c, d, normal):
            for angle, point in (a, b, c, a, c, d):
                vertex(angle, point, normal)

        steps = max(3, math.ceil(144 * fill / count))
        for index in range(count):
            start = math.tau * index / count
            step = math.tau * fill / count / steps
            for a, end in zip(edges, edges[1:] + edges[:1]):
                x, h = end[1]-a[1], a[0]-end[0]
                length = math.hypot(x, h)
                for j in range(steps):
                    u = start + step*j
                    quad((u, a), (u+step, a), (u+step, end), (u, end), (x/length, 0, h/length))
            if fill < 1:
                for angle, sign in ((start, -1), (start + steps*step, 1)):
                    for a, end in zip(edges, edges[1:]+edges[:1]):
                        vertex(angle, (0, 0), (0, sign, 0))
                        for point in ((a, end) if sign < 0 else (end, a)):
                            vertex(angle, point, (0, sign, 0))
        self.setPrimitiveType(self.PrimitiveType.Triangles)
        self.setStride(24)
        for offset, semantic in ((0, self.Attribute.Semantic.PositionSemantic),
                                 (12, self.Attribute.Semantic.NormalSemantic)):
            self.addAttribute(semantic, offset, self.Attribute.ComponentType.F32Type)
        self.setVertexData(bytes(data))
        bound = radius+w
        self.setBounds(QVector3D(-bound, -bound, z-d), QVector3D(bound, bound, z+d))


def position(area, width, height, anchor, dx, dy):
    vertical, horizontal = anchor.split("_")
    x = {"left": dx, "middle": (area.width()-width)//2+dx, "right": area.width()-width-dx}
    y = {"top": dy, "middle": (area.height()-height)//2+dy, "bottom": area.height()-height-dy}
    return area.x() + x[horizontal], area.y() + y[vertical]


def desktop_window(view, clickable=False):
    """A borderless layer below the applications that lets clicks through. A clickable one is shaped by clicks.py."""
    kind = desktop_kind()
    view.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    view.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDesktop, kind == "Desktop")
    view.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDock, kind == "Dock")
    kinds = Qt.WindowType
    flags = kinds.Tool | kinds.FramelessWindowHint | kinds.WindowStaysOnBottomHint | kinds.WindowDoesNotAcceptFocus
    view.setWindowFlags(flags if clickable else flags | kinds.WindowTransparentForInput)
    view.companion = None
    if kind == "Normal" and QGuiApplication.platformName() == "xcb":
        # KDE keeps a program that also owns a Desktop window on every workspace and with "Show desktop"
        view.companion = QWidget(None, flags | kinds.WindowTransparentForInput)
        view.companion.setAttribute(Qt.WidgetAttribute.WA_X11NetWmWindowTypeDesktop)
        view.companion.setGeometry(-10, -10, 1, 1)
        view.companion.show()


def composited():
    """Whether the desktop blends the windows. Without it, a transparent window shows black."""
    if QGuiApplication.platformName() != "xcb":
        return True
    try:
        x11 = ctypes.CDLL("libX11.so.6")
    except OSError:
        return False
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XInternAtom.restype = x11.XGetSelectionOwner.restype = ctypes.c_ulong
    x11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    x11.XGetSelectionOwner.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    x11.XDefaultScreen.argtypes = x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
    link = x11.XOpenDisplay(None)
    if not link:
        return False
    try:
        name = f"_NET_WM_CM_S{x11.XDefaultScreen(link)}".encode()
        return bool(x11.XGetSelectionOwner(link, x11.XInternAtom(link, name, 0)))
    finally:
        x11.XCloseDisplay(link)


def see_through(view, window=None):
    """Let the desktop appear behind a scene. Called before the window is shown."""
    for widget in {view, window or view}:
        widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    view.setClearColor(QColor(Qt.GlobalColor.transparent))

    def look():
        view.panel.setProperty("behind", "desktop" if composited() else "paper")

    look()
    view.clock.timeout.connect(look)  # the desktop can start blending after the theme


def arrange(view, app, measure):
    """Size and place of the window on its screen. measure gives the size from the free area."""
    anchor, dx, dy = json.loads(os.getenv("CONKY_ATELIER_PLACEMENT", json.dumps(screens.CORNER)))
    area = screens.target(app).availableGeometry()
    view.resize(*measure(area))
    view.move(*position(area, view.width(), view.height(), anchor, dx, dy))
    return area, anchor, dx, dy


def place(view, app, measure):
    """To call before the window is shown. It then follows its screen."""
    view.setScreen(screens.target(app))
    spot = arrange(view, app, measure)
    if app.platformName() == "wayland":
        wayland.pin(view, *spot)
        # A window attached to the desktop cannot change screen.
        screens.Follower(view, app)
        return
    screens.Follower(view, app, lambda: arrange(view, app, measure))
    if view.companion:
        screen = Screen()
        screen.leave_taskbar(int(view.winId()))
        screen.close()


def rendered(view):
    """Return the first frame, or fail before the previous desktop is given up."""
    image = view.grabFramebuffer()
    api = view.quickWindow().rendererInterface().graphicsApi()
    if image.isNull() or api in (QSGRendererInterface.GraphicsApi.Software,
                                 QSGRendererInterface.GraphicsApi.NullRhi):
        raise RuntimeError("Qt Quick 3D could not render a frame")
    return image


def notify_ready(view, name, status=""):
    print(f"{name} created window ({int(view.winId()):#x})", flush=True)
    address = os.getenv("NOTIFY_SOCKET")
    if address:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.sendto(f"READY=1\nSTATUS={status}".encode(), "\0"+address[1:] if address.startswith("@") else address)


def cpu_sample(path=Path("/proc/stat")):
    with path.open() as stream:
        values = [int(x) for x in stream.readline().split()[1:9]]
    return sum(values), values[3] + values[4]


def cpu_percent(last, now):
    total = now[0] - last[0]
    if total <= 0:
        return 0
    return max(0, min(100, round(100 * (1-(now[1]-last[1])/total))))


def memory(path=Path("/proc/meminfo")):
    values = {row.split(":")[0]: int(row.split()[1]) for row in path.read_text().splitlines()
              if row.startswith(("MemTotal:", "MemAvailable:"))}
    return round(100 * (1 - values["MemAvailable"]/values["MemTotal"]))


def battery(root=Path("/sys/class/power_supply")):
    for supply in sorted(root.glob("*")):
        try:
            if (supply/"type").read_text().strip() == "Battery":
                return int((supply/"capacity").read_text())
        except (OSError, ValueError):
            continue
    return -1


class Reactor(QQuickWidget):
    def __init__(self, settings, demo=False):
        super().__init__()
        self.setClearColor(QColor(Qt.GlobalColor.transparent))
        self.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.setWindowTitle("Conky Atelier · Reactor 3D")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        desktop_window(self)
        self.meshes = {
            "chassis": Band(132, 13, 14, 12, .94),
            "ridges": Band(139, 3.5, 15, 48, .72),
            "edgeRail": Band(140, 1, 16, 12, .5),
            "rail": Band(122, 2.4, 5),
            "panels": Band(132, 4, 1.5, 12, .67, 7.3),
            "stripes": Band(132, 5, 1.5, 96, .33, -7.3),
            "rotor": Band(100, 8, 10, 8, .91),
            "coils": Band(100, 2.6, 12, 24, .8),
            "inner": Band(72, 4, 5, 3, .92),
            "filament": Band(65, 1.6, 2, 6, .84),
        }
        for name, mesh in self.meshes.items():
            self.rootContext().setContextProperty(name, mesh)
        self.settings = settings
        self.resize(382, 566)
        self.setSource(QUrl.fromLocalFile(str(HERE/"Reactor.qml")))
        self.panel = self.rootObject()
        if self.panel is None:
            raise RuntimeError("\n".join(e.toString() for e in self.errors()))
        for key, value in settings.items():
            if not self.panel.setProperty(key, value):
                raise ValueError(key)
        self.suspended = False
        self.angle = 0.0
        self.last = time.monotonic()
        self.tick = QTimer(self)
        self.tick.setTimerType(Qt.TimerType.PreciseTimer)
        self.tick.timeout.connect(self.animate)
        self.sample = QTimer(self)
        self.sample.timeout.connect(self.update_stats)
        if not demo:
            self.previous = cpu_sample()
            self.history = []
            self.update_stats()
            QTimer.singleShot(400, self.update_stats)

    def update_stats(self):
        if self.suspended:
            return
        now = cpu_sample()
        cpu = cpu_percent(self.previous, now)
        self.previous = now
        self.history = self.history[-34:] + [cpu]
        for key, value in (("cpu", cpu), ("ram", memory()), ("charge", battery()),
                           ("clockText", time.strftime("%H:%M")), ("history", self.history)):
            self.panel.setProperty(key, value)
        unplugged = studio.power_source() == "battery"
        self.sample.start(1000 * self.settings["batteryInterval" if unplugged else "acInterval"])
        fps = frame_rate(self.settings["fps"], unplugged)
        if not fps:
            self.tick.stop()
        elif self.tick.interval() != round(1000/fps) or not self.tick.isActive():
            self.tick.start(round(1000/fps))

    def suspend(self, hidden):
        self.suspended = hidden
        if hidden:
            self.tick.stop()
            self.sample.stop()
        else:
            self.last = time.monotonic()
            self.update_stats()

    def first_frame(self):
        return rendered(self)

    def animate(self):
        now = time.monotonic()
        speed = 16 + self.panel.property("cpu") * .64
        self.angle += min(now-self.last, .25) * speed
        self.last = now
        self.panel.setProperty("phase", self.angle)


def main():
    if not os.getenv("CONKY_ATELIER_PREVIEW"):
        wayland.choose()
    app = QApplication(sys.argv)
    settings = json.loads(os.environ["CONKY_ATELIER_REACTOR"])
    preview = os.getenv("CONKY_ATELIER_PREVIEW")
    view = Reactor(settings, demo=bool(preview))
    if preview:
        view.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        view.show()
        QTimer.singleShot(100, app.quit)
        app.exec()
        return 0 if view.first_frame().save(preview) else 1
    scale = int(os.getenv("CONKY_ATELIER_SCALE", 100))
    app.setQuitOnLastWindowClosed(False)  # an unplugged Wayland screen closes its windows
    place(view, app, lambda area: (math.ceil(382*scale/100), math.ceil(566*scale/100)))
    view.show()
    view.first_frame()
    notify_ready(view, "Reactor")
    FullscreenWatch(view).changed.connect(view.suspend)
    return app.exec()


if __name__ == "__main__":
    code = main()
    if code == screens.AGAIN:
        screens.restart()
    sys.exit(code)
