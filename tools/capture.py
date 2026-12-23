"""Exercise real previews in an isolated X server, without desktop activation."""
import os
from pathlib import Path
import sys
import time
import tempfile

from PyQt6.QtCore import QLibraryInfo, QTranslator
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

import app
import language
import library
import studio
from model_viewer import Models
from model_fixtures import fixtures


def preview_image(widget, theme):
    deadline = time.monotonic() + 8
    while widget.pending is not None and time.monotonic() < deadline:
        QTest.qWait(20)
    image = widget.image
    height = int(studio.environment(theme)["CONKY_ATELIER_HEIGHT"])
    if widget.pending or image.isNull() or (image.width(), image.height()) != (382, height):
        error = bytes(widget.process.readAllStandardError()).decode(errors="replace")
        raise ValueError(f"{theme['name']} · aperçu invalide · {widget.message} {error}")
    pixels = image.toImage()
    colors = {pixels.pixel(x, y) for x in range(0, 382, 5) for y in range(0, height, 5)}
    if len(colors) < 8:
        raise ValueError(f"{theme['name']} · aperçu vide ou uniforme")
    return image


def save(image, path):
    if not image.save(str(path)):
        raise OSError(f"Écriture impossible · {path}")
    print(path.name, image.width(), image.height())


def capture_models(out):
    with tempfile.TemporaryDirectory() as work:
        source = fixtures(Path(work))
        viewer = Models(Path(work) / "library")
        try:
            viewer.show()
            for item in ("external/logo.gltf", "Turbine.glb"):
                viewer.open_model(source / item)
                deadline = time.monotonic() + 10
                while not viewer.save.isVisible() and time.monotonic() < deadline:
                    QTest.qWait(20)
                if not viewer.save.isVisible():
                    raise RuntimeError(viewer.placeholder.text())
                if item.endswith(".gltf"):
                    viewer.store()
                else:
                    viewer.scene.setProperty("yaw", -23.0)
                    viewer.scene.setProperty("pitch", 14.0)
                    viewer.scene.magnify(1.37)
                    QApplication.processEvents()
                    frame = viewer.canvas.grabFramebuffer()
                    colors = {frame.pixel(x, y) for x in range(0, frame.width(), 4)
                              for y in range(0, frame.height(), 4)}
                    if len(colors) < 300:
                        raise ValueError("Aperçu de la turbine incomplet")
                    save(viewer.grab(), out / "Modèles 3D.png")
        finally:
            viewer.reject()


def capture(out):
    if os.environ.get("ATELIER_HARNESS") != "1":
        sys.exit("Utilisez ./harness render")
    qt = QApplication([])
    translation = QTranslator()
    if translation.load("qtbase_fr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        qt.installTranslator(translation)
    qt.setStyle("Fusion")
    qt.setStyleSheet(app.STYLE)
    state = library.load()
    language.select("fr")
    window = app.Window(state)
    window.show()
    try:
        by_design = {theme["design"]: uid for uid, theme in state["themes"].items()}
        for design in (*studio.DESIGNS, studio.REACTOR):
            uid = by_design[design]
            window.refresh(uid)
            theme = state["themes"][uid]
            image = preview_image(window.preview, theme)
            save(image, out / f"{design}.png")
        save(window.grab(), out / "Bibliothèque.png")
        editor = app.Editor(state["themes"][by_design[studio.REACTOR]], window)
        try:
            editor.show()
            preview_image(editor.preview, editor.theme)
            save(editor.grab(), out / "Éditeur.png")
        finally:
            editor.reject()
    finally:
        window.preview.stop()
        window.tray.hide()
        window.hide()
    capture_models(out)


if __name__ == "__main__":
    capture(Path(sys.argv[1]))
