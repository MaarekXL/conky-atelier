"""The screen of a theme: chosen in the library, found again by the renderer, followed when it is unplugged."""

import json
import os
import sys

from language import tr
from PyQt6.QtCore import QObject, QTimer
from PyQt6.QtGui import QGuiApplication

VARIABLE = "CONKY_ATELIER_SCREEN"
CORNER = ["top_right", 32, 32]  # place of a theme until the user chooses
AGAIN = 75  # exit code of a renderer that must start again on another Wayland screen
SETTLE = 1200  # milliseconds: a screen changes several times while it is plugged in


def identity(screen):
    """The monitor itself, whatever its socket. Empty when it does not tell."""
    return " ".join(part.strip() for part in (screen.manufacturer(), screen.model(), screen.serialNumber()) if part.strip())


def saved(screen):
    return [screen.name(), identity(screen)]


def valid(choice):
    return choice if isinstance(choice, list) and len(choice) == 2 and all(isinstance(part, str) for part in choice) and choice[0] else None


def chosen(theme):
    """The screen chosen on this computer, or None for the main one. It is not part of a shared project."""
    return valid(theme.get("style", {}).get("screen"))


def keep(theme, choice):
    style = {key: value for key, value in theme.get("style", {}).items() if key != "screen"}
    theme["style"] = {**style, "screen": choice} if choice else style


def find(choice, screens):
    """The chosen screen among those connected, or None. A monitor may have changed socket, and a socket its monitor."""
    if not choice:
        return None
    name, monitor = choice
    for match in (lambda s: saved(s) == choice, lambda s: monitor and identity(s) == monitor, lambda s: s.name() == name):
        found = [screen for screen in screens if match(screen)]
        if len(found) == 1:
            return found[0]
    return None


def describe(screen):
    size, ratio = screen.size(), screen.devicePixelRatio()
    maker = screen.model().strip() or screen.manufacturer().strip()
    return " · ".join(filter(None, (screen.name(), maker, f"{round(size.width() * ratio)} × {round(size.height() * ratio)}")))


def options(choice):
    """Lines of the list of screens: text and choice to save. The saved one is there even when it is unplugged."""
    screens, main = QGuiApplication.screens(), QGuiApplication.primaryScreen()
    lines = [(tr("Main screen") + " · " + main.name(), None)]
    here = find(choice, screens)
    if len(screens) > 1 or choice:
        lines += [(describe(screen), choice if screen is here else saved(screen)) for screen in screens]
    if choice and not here:
        lines.append((tr("{name} · not connected").format(name=choice[0]), choice))
    return lines


def target(app):
    """The screen of this renderer."""
    try:
        choice = valid(json.loads(os.getenv(VARIABLE, "null")))
    except ValueError:
        choice = None
    return find(choice, app.screens()) or app.primaryScreen()


class Follower(QObject):
    """Call arrange when the screen of a renderer appears, goes away or changes size. Without it, end with AGAIN."""

    def __init__(self, view, app, arrange=None):
        super().__init__(view)
        self.app, self.arrange = app, arrange
        self.timer = QTimer(self, singleShot=True, interval=SETTLE)
        self.timer.timeout.connect(self.check)
        self.place = self.seen()
        app.screenAdded.connect(self.watch)
        app.screenRemoved.connect(self.lost)
        app.primaryScreenChanged.connect(self.wait)
        for screen in app.screens():
            self.watch(screen, False)

    def wait(self, *_):
        self.timer.start()

    def seen(self):
        screen = target(self.app)
        area = screen.availableGeometry() if screen else None
        return (screen.name(), area.getRect()) if area and screen.name() and not area.isEmpty() else None

    def watch(self, screen, new=True):
        for signal in (screen.geometryChanged, screen.availableGeometryChanged):
            signal.connect(self.wait)
        if new:
            self.wait()

    def lost(self, screen):
        if self.place and screen.name() == self.place[0]:
            self.place = None  # its window may be gone, even if the same screen comes back
        self.wait()

    def check(self):
        place = self.seen()
        if place and place != self.place:  # without any screen, wait for the next one
            if self.arrange:
                self.place = place
                self.arrange()
            else:
                self.app.exit(AGAIN)  # no effect while the scene still loads
                self.wait()


def restart():
    """Replace this program by itself. The service keeps its process."""
    sys.stdout.flush()
    os.execv(sys.executable, [sys.executable, *sys.argv])
