"""Rendering quality of desktop scenes, cost of a frame and fullscreen detection."""

import ctypes
import os
import statistics
import time
from dataclasses import dataclass

import model_import
from language import decimal, tr
from PyQt6.QtCore import QBuffer, QObject, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QGuiApplication, QImage

BATTERY_RATE = 10
DEFAULT = "Balanced"


@dataclass(frozen=True)
class Quality:
    fps: int
    samples: int  # antialiasing, 1 medium, 2 high
    shadows: bool
    particles: int
    texture: int  # longest side in pixels
    triangles: int  # a frame then takes about a fifth of its interval on Intel Iris Xe


# From the lightest to the heaviest.
QUALITIES = {
    "Still": Quality(0, 2, True, 48, 2048, model_import.MAX_TRIANGLES),
    "Economy": Quality(10, 1, False, 16, 512, model_import.MAX_TRIANGLES),
    "Balanced": Quality(24, 2, True, 48, 2048, 500_000),
    "Smooth": Quality(30, 2, True, 72, 4096, 350_000),
    "Ultra": Quality(60, 2, True, 96, 16384, 150_000),
}


def selected(theme):
    """Quality chosen on this computer. It is not part of a shared project."""
    name = theme.get("style", {}).get("quality")
    return name if name in QUALITIES else DEFAULT


def describe(name):
    fps = QUALITIES[name].fps
    return tr(name) + (f" · {fps} " + tr("FPS") if fps else "")


def notes(objects, stats, name):
    """What the Studio should say about the models of a scene at this quality."""
    models = [stats[obj["model"]] for obj in objects if obj["model"] and obj["visible"]]
    total = sum(model.triangles for model in models)
    limit = QUALITIES[name].triangles
    lines = []
    if total > limit:
        lines.append(tr("{n} triangles. Up to {limit} are recommended at this quality.").format(
            n=decimal(total), limit=decimal(limit)))
    if any(model.unsupported for model in models):
        names = sorted({item for model in models for item in model.unsupported})
        lines.append(tr("Some effects may differ.") + " " + ", ".join(names))
    if any(model.animations for model in models):
        lines.append(tr("Animations stored in a model stay on their first frame."))
    return lines


def opacity(theme):
    """Opacity of a Studio theme on this computer, in percent."""
    value = theme.get("style", {}).get("opacity", 100)
    return value if type(value) is int and 10 <= value <= 100 else 100


def frame_rate(fps, unplugged):
    return min(fps, BATTERY_RATE) if unplugged else fps


def fitting(cost, name):
    """The closest quality that leaves a margin with this frame cost in milliseconds."""
    names = list(QUALITIES)
    for candidate in reversed(names[: names.index(name) + 1]):
        fps = QUALITIES[candidate].fps
        if not fps or cost <= 800 / fps:
            return candidate


def unload(view):
    """Release the scene of a view. Qt Quick 3D 6.10 crashes if the window goes away before the next frame."""
    if view.rootObject():
        view.setSource(QUrl())
        view.grabFramebuffer()


def frame_cost(view, seconds=0.5):
    """Median time to draw and read back a frame. The camera moves to force a new one."""
    costs = []
    end = time.monotonic() + seconds
    while len(costs) < 4 or (len(costs) < 12 and time.monotonic() < end):
        view.panel.setProperty("nudge", 0.01 * (len(costs) % 2 + 1))
        start = time.perf_counter()
        view.grabFramebuffer()
        costs.append(1000 * (time.perf_counter() - start))
    view.panel.setProperty("nudge", 0)
    return statistics.median(costs[1:])


def smaller(data, limit):
    """The same picture within the limit, or None when it already fits."""
    kind = "PNG" if data.startswith(b"\x89PNG") else "JPG"
    image = QImage.fromData(data)
    if max(image.width(), image.height()) <= limit:
        return None
    image = image.scaled(
        limit, limit, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
    )
    out = QBuffer()
    out.open(QBuffer.OpenModeFlag.WriteOnly)
    if not image.save(out, kind, -1 if kind == "PNG" else 90):
        raise ValueError("Image conversion failed")
    return bytes(out.data())


def shrink(path, limit):
    """Reduce the pictures of one unpacked asset. Only used on the player's private copy."""
    if path.suffix == ".ttf":
        return
    data = path.read_bytes()
    if path.suffix == ".png":
        reduced = smaller(data, limit)
        if reduced:
            path.write_bytes(reduced)
        return
    doc, payload = model_import.decode(data, True)
    pictures = {}
    for image in doc.get("images", []):
        view = doc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        reduced = smaller(bytes(payload[start : start + view["byteLength"]]), limit)
        if reduced:
            pictures[image["bufferView"]] = reduced
    if not pictures:
        return
    blob = bytearray()
    for i, view in enumerate(doc["bufferViews"]):
        start = view.get("byteOffset", 0)
        part = pictures.get(i) or payload[start : start + view["byteLength"]]
        view.update(byteOffset=model_import.append(blob, part), byteLength=len(part))
    doc["buffers"] = [{"byteLength": len(blob)}]
    path.write_bytes(model_import.pack(doc, blob))


def wake_x11(patience=3):
    """Under Wayland, wait until the X11 server of the desktop is ready for a window.

    GNOME starts it at the first request: a theme that wakes it up itself can stay invisible."""
    if os.getenv("XDG_SESSION_TYPE") != "wayland" or not os.getenv("DISPLAY"):
        return
    try:
        screen = Screen()
    except OSError:
        return
    end = time.monotonic() + patience
    while not screen.manager() and time.monotonic() < end:
        time.sleep(0.05)
    screen.close()


class Cookie(ctypes.Structure):
    _fields_ = [("sequence", ctypes.c_uint)]


class Roots(ctypes.Structure):
    _fields_ = [("data", ctypes.POINTER(ctypes.c_uint32)), ("rem", ctypes.c_int), ("index", ctypes.c_int)]


class Screen:
    """Read window properties over a private X connection."""

    def __init__(self):
        self.xcb = xcb = ctypes.CDLL("libxcb.so.1")
        self.free = ctypes.CDLL(None).free
        self.free.argtypes = [ctypes.c_void_p]
        byte, short, word, pointer = ctypes.c_uint8, ctypes.c_int16, ctypes.c_uint32, ctypes.c_void_p
        for name, result, *args in (
            ("connect", pointer, ctypes.c_char_p, pointer),
            ("connection_has_error", ctypes.c_int, pointer),
            ("disconnect", None, pointer),
            ("get_setup", pointer, pointer),
            ("setup_roots_iterator", Roots, pointer),
            ("intern_atom", Cookie, pointer, byte, ctypes.c_uint16, ctypes.c_char_p),
            ("get_property", Cookie, pointer, byte, word, word, word, word, word),
            ("get_property_value", pointer, pointer),
            ("get_property_value_length", ctypes.c_int, pointer),
            ("get_geometry", Cookie, pointer, word),
            ("change_property", Cookie, pointer, byte, word, word, word, byte, word, pointer),
            ("translate_coordinates", Cookie, pointer, word, word, short, short),
            *((request + "_reply", pointer, pointer, Cookie, pointer)
              for request in ("intern_atom", "get_property", "get_geometry", "translate_coordinates")),
        ):
            function = getattr(xcb, "xcb_" + name)
            function.restype, function.argtypes = result, args
        self.link = xcb.xcb_connect(None, None)
        if xcb.xcb_connection_has_error(self.link):
            xcb.xcb_disconnect(self.link)
            raise OSError("No X11 display")
        self.root = xcb.xcb_setup_roots_iterator(xcb.xcb_get_setup(self.link)).data[0]
        self.atoms = {}

    def close(self):
        self.xcb.xcb_disconnect(self.link)

    def ask(self, request, read, *args):
        """Return what read extracts from the reply, or None if the window is gone."""
        cookie = getattr(self.xcb, "xcb_" + request)(self.link, *args)
        reply = getattr(self.xcb, f"xcb_{request}_reply")(self.link, cookie, None)
        if not reply:
            return None
        try:
            return read(reply)
        finally:
            self.free(reply)

    def atom(self, name):
        if not self.atoms.get(name):
            self.atoms[name] = self.ask(
                "intern_atom", lambda r: ctypes.c_uint32.from_address(r + 8).value, 0, len(name), name.encode()
            )
        return self.atoms[name]

    def values(self, window, name):
        def read(reply):
            size = self.xcb.xcb_get_property_value_length(reply) // 4
            if not size or ctypes.c_uint8.from_address(reply + 1).value != 32:
                return []
            return list((ctypes.c_uint32 * size).from_address(self.xcb.xcb_get_property_value(reply)))

        return self.ask("get_property", read, 0, window, self.atom(name), 0, 0, 4096) or []

    def text(self, window, name):
        def read(reply):
            size = self.xcb.xcb_get_property_value_length(reply)
            return ctypes.string_at(self.xcb.xcb_get_property_value(reply), size).decode(errors="replace")

        return self.ask("get_property", read, 0, window, self.atom(name), 0, 0, 64) or ""

    def manager(self):
        """The name of the window manager."""
        found = self.values(self.root, "_NET_SUPPORTING_WM_CHECK")
        return self.text(found[0], "_NET_WM_NAME") if found else ""

    def leave_taskbar(self, window):
        """To call before the window is shown."""
        states = [self.atom("_NET_WM_STATE_SKIP_" + name) for name in ("TASKBAR", "PAGER")]
        self.xcb.xcb_change_property(self.link, 2, window, self.atom("_NET_WM_STATE"), 4, 32, 2, (ctypes.c_uint32 * 2)(*states))
        self.rect(window)  # the reply tells that the server has done it

    def rect(self, window):
        size = self.ask("get_geometry", lambda r: tuple((ctypes.c_uint16 * 2).from_address(r + 16)), window)
        origin = self.ask(
            "translate_coordinates", lambda r: tuple((ctypes.c_int16 * 2).from_address(r + 12)),
            window, self.root, 0, 0,
        )
        return (*origin, *size) if size and origin else None

    def covered(self, window):
        """A fullscreen application on the current workspace hides the whole window."""
        own = self.rect(window)
        if not own:
            return False
        x, y, width, height = own
        current = self.values(self.root, "_NET_CURRENT_DESKTOP")
        for other in self.values(self.root, "_NET_CLIENT_LIST"):
            states = self.values(other, "_NET_WM_STATE")
            if self.atom("_NET_WM_STATE_FULLSCREEN") not in states or self.atom("_NET_WM_STATE_HIDDEN") in states:
                continue
            desktop = self.values(other, "_NET_WM_DESKTOP")
            if current and desktop and desktop[0] not in (current[0], 0xFFFFFFFF):
                continue
            area = self.rect(other)
            if area and area[0] <= x and area[1] <= y and (
                x + width <= area[0] + area[2] and y + height <= area[1] + area[3]
            ):
                return True
        return False


def desktop_kind():
    """The type of window that stays visible on this desktop: Desktop, Dock or Normal, always kept below."""
    names = os.getenv("XDG_CURRENT_DESKTOP", "").upper().split(":")
    if QGuiApplication.platformName() == "xcb":
        try:
            screen = Screen()
            names.append(screen.manager())
            screen.close()
        except (OSError, AttributeError):
            pass
    if {"KDE", "KWin"} & {*names}:
        return "Normal"  # the Desktop type is black where it is transparent, and goes under the wallpaper after a click
    if {"MATE", "Metacity (Marco)"} & {*names}:
        return "Dock"  # the icons cover the Desktop type after a click
    return "Desktop"


class FullscreenWatch(QObject):
    """Tell a desktop renderer when nobody can see it."""

    changed = pyqtSignal(bool)

    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.covered = False
        if QGuiApplication.platformName() != "xcb":
            return  # other windows are only known on X11
        try:
            self.screen = Screen()
        except (OSError, AttributeError):
            return  # keep drawing without X11
        self.timer = QTimer(self, interval=1000)
        self.timer.timeout.connect(self.check)
        self.timer.start()

    def check(self):
        covered = self.screen.covered(int(self.view.winId()))
        if covered != self.covered:
            self.covered = covered
            self.changed.emit(covered)
