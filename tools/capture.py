"""Exercise real previews in an isolated X server, without desktop activation."""
from copy import deepcopy
import os
from pathlib import Path
import sys
import time
import tempfile

from PyQt6.QtCore import QLibraryInfo, QTranslator
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

import app
import blocks
import language
import library
import studio
import motion
import scene_store
from assistant import Assistant
from gallery import Gallery
from metric_picker import MetricPicker
from model_viewer import Models
from scene_canvas import Canvas
from visual_editor import STYLE, Studio
from project_dialog import ProjectDialog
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


def capture_project(viewer, out, work, frame):
    meta = dict(name="Turbine", author="Conky Atelier", category="Démo 3D",
                description="Ventilateur à neuf pales", version="1.0.0")
    license = ("Modèle de démonstration pour les essais locaux de Conky Atelier.\n"
               "Géométrie générée par tools/fan_fixture.py, sans ressource externe.")
    dialog = ProjectDialog(viewer)
    for key, value in meta.items():
        dialog.fields[key].setText(value)
    dialog.license.setPlainText(license)
    dialog.show()
    QApplication.processEvents()
    save(dialog.grab(), out / "Export Atelier.png")
    dialog.reject()
    path = out / "Turbine.atelier"
    viewer.export_project(path, meta, license, frame)
    viewer.hide()
    other = Models(work / "second-library")
    try:
        other.show()
        other.open_model(path)
        deadline = time.monotonic() + 10
        while not other.save.isVisible() and time.monotonic() < deadline:
            QTest.qWait(20)
        if not other.save.isVisible() or other.project != viewer.exported:
            raise RuntimeError(other.placeholder.text())
        QApplication.processEvents()
        if other.save.width() < other.save.sizeHint().width():
            raise ValueError("Bouton d’import tronqué")
        save(other.grab(), out / "Import Atelier.png")
        other.store()
        if not other.saved:
            raise RuntimeError("Échec du transfert .atelier")
        QApplication.processEvents()
        save(other.grab(), out / "Projet Atelier.png")
    finally:
        other.reject()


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
                    capture_project(viewer, out, Path(work), frame)
        finally:
            viewer.reject()


def build_fan(editor, model):
    """Reference scene of the 1.3 plan. The fan follows the processor load."""
    editor.import_model(model)
    editor.change("name", "Ventilateur")
    editor.change("sx", .8)
    editor.change("sy", .8)
    editor.change("sz", .8)
    fan = editor.doc.items[0]["id"]
    editor.add("Gauge", x=0, y=-2, z=70, sx=.6, sy=.6, text=" %", color="#ffc666")
    gauge = editor.doc.items[1]["id"]
    editor.edit_motion(lambda data: data["bindings"].extend((
        motion.binding("cpu.load", fan, "spin z"), motion.binding("cpu.load", gauge, "value"))))
    editor.edit_motion(lambda data: data["animations"].append(motion.animation("Float", fan)))


def write_fan(path):
    """The reference scene alone, for ./harness bench."""
    from fan_fixture import fan
    qt = QApplication([])
    editor = Studio(demo=False)
    editor.show()
    model = path.with_name("Turbine.glb")
    fan(model)
    build_fan(editor, model)
    deadline = time.monotonic() + 8
    while not editor.canvas.panel.modelsReady() and time.monotonic() < deadline:
        QTest.qWait(20)
    editor.save_to(path)
    editor.close()
    del qt


def capture_fan(editor, model, out, ready):
    build_fan(editor, model)
    editor.doc.select([0])
    editor.refresh()
    ready(editor.canvas)
    editor.save_to(out / "Ventilateur.atelier")
    editor.simulate.setChecked(True)
    editor.level.setValue(80)
    editor.canvas.play("playing")
    QTest.qWait(700)
    editor.scroll.ensureWidgetVisible(editor.bindings)
    QApplication.processEvents()
    if editor.canvas.frames[1].get("value") != 80:
        raise ValueError("Jauge non reliée au processeur")
    save(editor.grab(), out / "Studio Animation.png")
    picker = MetricPicker(editor, "cpu.load:0")
    picker.show()
    QTest.qWait(1300)
    save(picker.grab(), out / "Mesures.png")
    picker.reject()
    guide = Assistant(editor, Canvas())
    guide.setStyleSheet(STYLE)
    guide.show()
    for index, name in enumerate(blocks.LAYOUTS):
        guide.layouts.buttons()[index].click()
        guide.palettes.buttons()[(0, 4, 7, 6)[index]].click()
        QTest.qWait(1200)
        save(guide.grab(), out / f"Assistant {name}.png")
    guide.reject()
    choice = Gallery(editor, Canvas())
    choice.setStyleSheet(STYLE)
    choice.show()
    for row in range(choice.list.count()):
        choice.list.setCurrentRow(row)
        QTest.qWait(500)
    choice.list.setCurrentItem(choice.find("XP style"))
    QTest.qWait(1500)
    save(choice.grab(), out / "Galerie.png")
    choice.reject()
    editor.quality.setCurrentIndex(editor.quality.findData("Ultra"))
    QApplication.processEvents()
    editor.scroll.ensureWidgetVisible(editor.advice)
    QApplication.processEvents()
    save(editor.grab(), out / "Studio Qualité.png")
    scene = dict(name="Ventilateur", scene="scene", style=dict(quality="Economy"))
    dialog = app.SceneEditor(scene, None, 12.5)
    dialog.show()
    QApplication.processEvents()
    save(dialog.grab(), out / "Qualité.png")
    dialog.reject()
    editor.simulate.setChecked(False)
    editor.canvas.play("stopped")


def capture_studio(out):
    def ready(canvas):
        deadline = time.monotonic() + 8
        while not canvas.panel.modelsReady() and time.monotonic() < deadline:
            QTest.qWait(20)
        QTest.qWait(180)
        frame = canvas.picture()
        colors = {frame.pixel(x, y) for x in range(0, frame.width(), 4)
                  for y in range(0, frame.height(), 4)}
        if len(colors) < 300:
            raise ValueError("Rendu Studio incomplet")

    editor = Studio()
    try:
        editor.show()
        ready(editor.canvas)
        editor.save_to(out / "Orbite.atelier")
        QTest.qWait(80)
        save(editor.grab(), out / "Studio 3D.png")
        editor.new(False)
        with tempfile.TemporaryDirectory() as work:
            source = fixtures(Path(work))
            editor.import_model(source / "Turbine.glb")
            for key, value in (("sx", .74), ("sy", .74), ("sz", .74), ("x", -36), ("ry", -20)):
                editor.change(key, value)
            editor.add("Light", x=60, y=80, power=3)
            editor.add("Gauge", x=58, z=0, value=76, text=" %", color="#63ead9")
            editor.add("Text", x=58, z=0, y=40, text="C H A R G E", sy=.6, sx=.65)
            editor.add("Chart", x=58, y=-44, z=0, sx=.75, color="#8adfcf")
            editor.add("Text", x=0, y=84, z=0, text="T U R B I N E   /   0 2", sx=.78, sy=.78)
            editor.add("Bar", x=0, y=-84, z=0, sx=2.2, sy=.55, value=76, color="#ffc666")
            expected = deepcopy(editor.doc.data)
            editor.history(False)
            if len(editor.doc.items) != 6:
                raise ValueError("Échec de l’annulation")
            editor.history(True)
            ready(editor.canvas)
            path = out / "Turbine-Studio.atelier"
            editor.save_to(path)
            editor.new(False)
            capture_fan(editor, source / "Turbine.glb", out, ready)
            editor.new(False)
        editor.new(scene_store.fan)
        ready(editor.canvas)
        editor.save_to(out / "Exemple.atelier")
        editor.simulate.setChecked(True)
        editor.canvas.play("playing")
        QTest.qWait(700)
        QApplication.processEvents()
        save(editor.grab(), out / "Studio Exemple.png")
        editor.simulate.setChecked(False)
        editor.open_path(path)
        if expected != editor.doc.data:
            raise ValueError("Scène modifiée après réouverture")
        editor.doc.select([0])
        editor.refresh()
        ready(editor.canvas)
        save(editor.grab(), out / "Studio Turbine.png")
        editor.test_desktop()
        ready(editor.preview.findChild(Canvas))
        save(editor.preview.grab(), out / "Test bureau.png")
        editor.preview.reject()
        if not editor.isVisible():
            raise ValueError("Le Studio ne s’est pas rouvert")
    finally:
        if editor.preview:
            editor.preview.reject()
        editor.saved = deepcopy(editor.doc.data)
        editor.close()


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
    window.present()  # the first launch
    qt.processEvents()
    save(window.welcome.grab(), out / "Bienvenue.png")
    window.welcome.close()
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
    capture_studio(out)


if __name__ == "__main__":
    if sys.argv[1] == "--scene":
        write_fan(Path(sys.argv[2]))
    else:
        capture(Path(sys.argv[1]))
