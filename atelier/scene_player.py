"""Show one validated Studio scene on the desktop. Started as a systemd user service."""

import os
import signal
import sys
import tempfile
import time
from pathlib import Path

import clicks
import language
import performance
import scene_store as store
import screens
import wayland
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication
from reactor import desktop_window, notify_ready, place, rendered, see_through
from scene_canvas import Canvas

LOAD_SECONDS = 9  # below the start timeout of the service


class SceneDocument:
    """What Canvas needs to draw a scene that is not being edited."""

    current = -1

    def __init__(self, path, folder):
        self.assets = store.Assets(folder)
        self.data, self.project, _ = store.load(path, self.assets)


def main():
    wayland.choose()
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName(os.getenv("FLATPAK_ID", "conky-atelier"))
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().with_name("conky-atelier.png"))))
    app.setQuitOnLastWindowClosed(False)  # closing a question keeps the theme
    stopping = []
    language.select(os.getenv("CONKY_ATELIER_LANGUAGE", "system"))  # units inside text readings
    quality = os.getenv("CONKY_ATELIER_QUALITY", performance.DEFAULT)

    def stop(*_):
        stopping.append(True)
        app.quit()

    # A normal exit removes the unpacked models. The clock timer lets Python see the signal.
    signal.signal(signal.SIGTERM, stop)
    with tempfile.TemporaryDirectory(prefix="atelier-scene-") as folder:
        document = SceneDocument(Path(sys.argv[1]), folder)
        sheets = {obj["texture"] for obj in document.data["objects"] if obj["frames"] > 1}  # already reduced
        for key, asset in document.assets.paths.items():
            if key not in sheets:
                performance.shrink(asset, performance.QUALITIES[quality].texture)
        view = Canvas()
        view.set_quality(quality)
        view.setWindowTitle("Conky Atelier · " + document.project.meta["name"])
        clickable = clicks.wanted(document.data)
        desktop_window(view, clickable)
        view.panel.setProperty("clean", True)
        strength = float(os.getenv("CONKY_ATELIER_OPACITY", "100")) / 100
        view.panel.setProperty("strength", strength)
        if strength < 1 or store.sheer(document.data):
            see_through(view)
        place(view, app, lambda area: store.window(document.data["size"], area.width(), area.height()))
        view.render_scene(document)
        mouse = clicks.Clicks(view, document.data) if clickable else None
        view.prepare()
        view.play("playing")
        view.show()
        deadline = time.monotonic() + LOAD_SECONDS
        while not view.panel.modelsReady() and time.monotonic() < deadline and not stopping:
            app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        if stopping:
            view.shutdown()
            return 0
        if not view.panel.modelsReady():
            raise RuntimeError("The 3D models did not load in time")
        rendered(view)
        if mouse:
            mouse.start()
        cost = performance.frame_cost(view)
        notify_ready(view, "Scene", f"{cost:.1f} ms per frame")
        performance.FullscreenWatch(view).changed.connect(view.suspend)
        code = 0 if stopping else app.exec()
        view.shutdown()
        view.hide()
        view.deleteLater()
        QTimer.singleShot(0, app.quit)
        app.exec()
    return 0 if stopping else code


if __name__ == "__main__":
    result = main()
    if result == screens.AGAIN:
        screens.restart()  # after the unpacked models are removed
    sys.exit(result)
