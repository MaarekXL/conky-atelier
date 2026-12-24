"""Show one validated Studio scene on the desktop. Started as a systemd user service."""

import signal
import sys
import tempfile
import time
from pathlib import Path

import scene_store as store
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtWidgets import QApplication
from reactor import desktop_window, notify_ready, place, rendered
from visual_editor import Canvas

SIZE = (460, 524)
LOAD_SECONDS = 9  # below the start timeout of the service


class SceneDocument:
    """What Canvas needs to draw a scene that is not being edited."""

    current = -1

    def __init__(self, path, folder):
        self.assets = store.Assets(folder)
        self.data, self.project, _ = store.load(path, self.assets)


def main():
    app = QApplication(sys.argv[:1])
    stopping = []

    def stop(*_):
        stopping.append(True)
        app.quit()

    # A normal exit removes the unpacked models. The clock timer lets Python see the signal.
    signal.signal(signal.SIGTERM, stop)
    with tempfile.TemporaryDirectory(prefix="atelier-scene-") as folder:
        document = SceneDocument(Path(sys.argv[1]), folder)
        view = Canvas()
        view.setWindowTitle("Conky Atelier · " + document.project.meta["name"])
        desktop_window(view)
        area = app.primaryScreen().availableGeometry()
        view.resize(min(SIZE[0], area.width()), min(SIZE[1], area.height()))
        view.panel.setProperty("clean", True)
        view.render_scene(document)
        place(view, app)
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
        view.play("playing")
        notify_ready(view, "Scene")
        if not stopping:
            app.exec()
        view.shutdown()
        view.hide()
        view.deleteLater()
        QTimer.singleShot(0, app.quit)
        app.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main())
