"""Place a renderer below the applications on Wayland desktops that offer layer-shell.

The others, such as GNOME, keep the X11 window through Xwayland."""

import os
import socket
import struct
from pathlib import Path

import sandbox
from PyQt6.QtCore import Q_ARG, Q_RETURN_ARG, QLibraryInfo, QMetaObject, QUrl, QVariant
from PyQt6.QtQml import QQmlComponent, QQmlEngine

PROTOCOL = "zwlr_layer_shell_v1"
EDGES = {"top": 1, "bottom": 2, "left": 4, "right": 8}


def text(data, at):
    """A Wayland string and the offset that follows it."""
    size = struct.unpack_from("=I", data, at)[0]
    return data[at + 4:at + 3 + size].decode(), at + 4 + (size + 3) // 4 * 4


def protocols(path, seconds=2):
    """The names of the protocols a Wayland desktop announces."""
    found = set()
    with socket.socket(socket.AF_UNIX) as link:
        link.settimeout(seconds)
        link.connect(str(path))
        # wl_display.get_registry as object 2, then wl_display.sync as object 3.
        link.sendall(struct.pack("=IHHI", 1, 1, 12, 2) + struct.pack("=IHHI", 1, 0, 12, 3))
        data = b""
        while True:
            part = link.recv(4096)
            if not part:
                return found
            data += part
            while len(data) >= 8:
                sender, event, size = struct.unpack_from("=IHH", data)
                if size < 8:
                    raise OSError("Invalid Wayland message")
                if len(data) < size:
                    break
                if sender == 3:
                    return found
                if sender == 2 and event == 0:
                    found.add(text(data[:size], 12)[0])
                data = data[size:]


def address():
    """The socket of the session, or None outside Wayland."""
    name = os.getenv("WAYLAND_DISPLAY")
    return Path(os.getenv("XDG_RUNTIME_DIR", "/run/user/%d" % os.getuid())) / name if name else None


def choose():
    """Select the Qt platform of a renderer, before its QApplication. True when it uses layer-shell."""
    path = address()
    if not path or os.getenv("QT_QPA_PLATFORM"):
        return False
    try:
        layers = PROTOCOL in protocols(path)
    except (OSError, UnicodeError, struct.error):
        layers = False
    if layers and helper():
        os.environ["QT_QPA_PLATFORM"] = "wayland"
        return True
    if os.getenv("DISPLAY"):
        os.environ["QT_QPA_PLATFORM"] = "xcb"
    return False


def helper():
    """The QML module that speaks layer-shell is a recommended package."""
    folders = [QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath)]
    if sandbox.ACTIVE:
        folders.append("/app/lib/qml")
    return any(Path(folder, "org/kde/layershell/qmldir").is_file() for folder in folders)


def edges(anchor, dx, dy, free):
    """Attached edges and margins (left, top, right, bottom). free is the room left on each axis."""
    vertical, horizontal = anchor.split("_")
    where, margins = 0, {"left": 0, "top": 0, "right": 0, "bottom": 0}
    for side, gap, start, room in ((horizontal, dx, "left", free[0]), (vertical, dy, "top", free[1])):
        if side == "middle":
            if not gap:
                continue  # the desktop centers a window without an edge
            side, gap = start, room // 2 + gap  # margins only count from an edge
        where |= EDGES[side]
        margins[side] = gap
    return where, tuple(margins.values())


def pin(view, area, anchor, dx, dy):
    """Attach a window that is not shown yet to the desktop."""
    view.winId()  # creates the window
    engine = QQmlEngine(view)
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(Path(__file__).with_name("Layer.qml").resolve())))
    layer = component.create()
    if layer is None:
        raise RuntimeError("\n".join(error.toString() for error in component.errors()))
    layer.setParent(view)
    where, margins = edges(anchor, dx, dy, (area.width() - view.width(), area.height() - view.height()))
    arguments = [Q_ARG(QVariant, value) for value in (view.windowHandle(), where, *margins)]
    if not QMetaObject.invokeMethod(layer, "pin", Q_RETURN_ARG(QVariant), *arguments):
        raise RuntimeError("The desktop layer could not be created")
