"""Standalone model library. A native 3D import cannot take down the theme manager."""
from html import escape
from pathlib import Path
import sys
import tempfile
import uuid

from PyQt6.QtCore import QLibraryInfo, Qt, QThread, QTimer, QTranslator, QUrl
from PyQt6.QtGui import QIcon
from PyQt6.QtQuickWidgets import QQuickWidget
from PyQt6.QtWidgets import (QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel,
                             QListWidget, QMessageBox, QPushButton, QStackedWidget,
                             QVBoxLayout, QWidget)

import language
from language import tr
import library
import model_import


def dropped_path(event):
    urls = event.mimeData().urls()
    if len(urls) == 1 and urls[0].isLocalFile():
        path = Path(urls[0].toLocalFile())
        if path.suffix.lower() in (".glb", ".gltf"):
            return path


def drag_enter(event):
    if dropped_path(event):
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()


class Prepare(QThread):
    def __init__(self, path, target, replacements, saved, parent):
        super().__init__(parent)
        self.args = (path, target, replacements, saved)
        self.error = None
        self.model = None

    def run(self):
        try:
            self.model = model_import.prepare(*self.args)
        except Exception as exc:
            self.error = exc


def label(text="", style=""):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(True)
    widget.setObjectName(style)
    return widget


def button(text, slot):
    widget = QPushButton(text)
    widget.setAutoDefault(False)
    widget.clicked.connect(slot)
    return widget


class Models(QDialog):
    def __init__(self, folder=None):
        super().__init__()
        self.folder = folder or library.BASE / "models"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=self.folder)
        self.preview = None
        self.worker = self.source = None
        self.saved = False
        self.setAcceptDrops(True)
        self.setWindowTitle(tr("3D models") + " · Conky Atelier")
        self.resize(990, 650)
        self.setMinimumSize(820, 540)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(22)
        panel = QWidget()
        panel.setFixedWidth(245)
        left = QVBoxLayout(panel)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(12)
        left.addWidget(label(tr("3D models"), "title"))
        self.add = button(tr("Import a model…"), self.choose)
        self.add.setObjectName("customize")
        left.addWidget(self.add)
        self.files = QListWidget()
        self.files.itemClicked.connect(lambda item: self.open_model(self.folder / item.text(), True))
        self.files.itemActivated.connect(self.activate_item)
        left.addWidget(self.files, 1)
        self.remove = button(tr("Delete from library…"), self.delete)
        left.addWidget(self.remove)
        layout.addWidget(panel)
        right = QVBoxLayout()
        right.setSpacing(12)
        layout.addLayout(right, 1)
        self.title = label("", "name")
        self.title.setMaximumHeight(62)
        right.addWidget(self.title)
        self.stack = QStackedWidget()
        self.placeholder = label("", "muted")
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder.setStyleSheet("background: #102023; border: 1px dashed #47635d; padding: 18px;")
        self.stack.addWidget(self.placeholder)
        self.canvas = QQuickWidget()
        self.canvas.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        self.stack.addWidget(self.canvas)
        right.addWidget(self.stack, 1)
        controls = QHBoxLayout()
        self.tip = label(tr("Left drag to orbit · Right drag to pan · Wheel to zoom"), "muted")
        controls.addWidget(self.tip, 1)
        controls.addWidget(button("−", lambda: self.scene.magnify(0.8)))
        controls.addWidget(button("+", lambda: self.scene.magnify(1.25)))
        controls.addWidget(button(tr("Fit view"), lambda: self.scene.resetView()))
        self.controls = QWidget()
        self.controls.setLayout(controls)
        controls.setContentsMargins(0, 0, 0, 0)
        right.addWidget(self.controls)
        self.info = label()
        self.info.setMaximumHeight(68)
        right.addWidget(self.info)
        self.notes = label("", "muted")
        self.notes.setMaximumHeight(60)
        right.addWidget(self.notes)
        actions = QHBoxLayout()
        actions.addStretch()
        self.cancel = button(tr("Cancel"), self.reset)
        self.save = button(tr("Add to library"), self.store)
        self.save.setObjectName("customize")
        actions.addWidget(self.cancel)
        actions.addWidget(self.save)
        actions.addWidget(button(tr("Close"), self.reject))
        right.addLayout(actions)
        self.deadline = QTimer(self, singleShot=True, interval=12000)
        self.deadline.timeout.connect(lambda: self.fail(tr("The 3D preview could not be loaded.")))
        self.refresh()
        self.reset()

    def refresh(self):
        self.files.clear()
        self.files.addItems(sorted(p.name for p in self.folder.glob("*.glb")
                                   if p.is_file() and not p.is_symlink()))

    def activate_item(self, item):
        if self.source != self.folder / item.text():
            self.open_model(self.folder / item.text(), True)

    def reset(self):
        self.deadline.stop()
        self.stack.setCurrentIndex(0)
        self.canvas.setSource(QUrl())
        self.scene = None
        if self.preview:
            self.preview.unlink(missing_ok=True)
        self.preview = self.source = None
        self.saved = False
        self.files.clearSelection()
        self.remove.setEnabled(False)
        self.save.hide()
        self.cancel.hide()
        self.controls.hide()
        self.title.setText(tr("3D preview"))
        self.placeholder.setText(tr("Drop a GLB or glTF file here\nor choose a model on the left."))
        self.info.setText(tr("GLB and glTF 2.0 · PNG and JPEG textures"))
        self.notes.setToolTip("")
        self.notes.setText(tr("Use trusted local files. Models are stored separately from desktop themes."))

    def dragEnterEvent(self, event):
        if not self.worker:
            drag_enter(event)

    def dropEvent(self, event):
        path = dropped_path(event)
        if path and not self.worker:
            drag_enter(event)
            self.open_model(path)

    def choose(self):
        file, _ = QFileDialog.getOpenFileName(self, tr("Import a model…"), "",
                                              "glTF 2.0 (*.glb *.gltf *.GLB *.GLTF)")
        if file:
            self.open_model(Path(file))

    def open_model(self, path, saved=False):
        if self.worker:
            return
        self.reset()
        self.saved = saved
        self.source = Path(path)
        if saved:
            self.select_source()
        self.title.setText(self.source.name)
        self.replacements = {}
        # Qt caches each mesh by source URL, even across consecutive views.
        self.preview = Path(self.temp.name) / (uuid.uuid4().hex + ".glb")
        self.prepare()

    def select_source(self):
        items = self.files.findItems(self.source.name, Qt.MatchFlag.MatchExactly)
        if items:
            self.files.setCurrentItem(items[0])
            self.remove.setEnabled(True)

    def prepare(self):
        self.placeholder.setText(tr("Importing…"))
        self.add.setEnabled(False)
        self.files.setEnabled(False)
        self.remove.setEnabled(False)
        self.worker = Prepare(self.source, self.preview, self.replacements, self.saved, self)
        self.worker.finished.connect(self.prepared)
        self.worker.start()

    def prepared(self):
        worker, self.worker = self.worker, None
        worker.deleteLater()
        self.add.setEnabled(True)
        self.files.setEnabled(True)
        self.remove.setEnabled(self.saved)
        if isinstance(worker.error, model_import.MissingFile):
            name = str(worker.error)
            file, _ = QFileDialog.getOpenFileName(self, tr("Locate missing resource") + " · " + name,
                                                  str(self.source.parent))
            if file:
                self.replacements[name] = file
                self.prepare()
            else:
                self.fail(tr("Missing resource") + " · " + name)
            return
        if worker.error:
            self.fail(str(worker.error))
            return
        self.model = worker.model
        self.canvas.setSource(QUrl.fromLocalFile(str(Path(__file__).with_name("ModelView.qml").resolve())))
        self.scene = self.canvas.rootObject()
        if self.scene is None:
            self.fail(tr("The 3D preview could not be loaded.") + "\n" +
                      "\n".join(err.toString() for err in self.canvas.errors()))
            return
        self.stack.setCurrentIndex(1)
        self.deadline.start()
        self.scene.readyChanged.connect(self.status)
        self.scene.failureChanged.connect(self.status)
        self.scene.setProperty("modelUrl", QUrl.fromLocalFile(str(self.preview)))
        self.status()

    def status(self):
        if self.scene is None:
            return
        if self.scene.property("failure"):
            self.fail(self.scene.property("failure"))
        elif self.scene.property("ready"):
            self.deadline.stop()
            self.controls.show()
            self.save.setVisible(not self.saved)
            self.cancel.setVisible(not self.saved)
            count = len(self.model.animations)
            size = f"{self.model.size / 1024:.1f} " + tr("KiB")
            faces = f"{self.model.triangles:,}".replace(",", " ")
            triangles = "triangle" if self.model.triangles == 1 else "triangles"
            clips = "animation" if count == 1 else "animations"
            self.info.setText(f"{size}  ·  {faces} {triangles}  ·  {count} {clips}")
            details = list(self.model.warnings)
            if count:
                details.append(tr("Animation clips") + " · " + ", ".join(self.model.animations))
            details.append(tr("Local copy") if self.saved else tr("Saving creates an independent GLB copy."))
            self.notes.setText("\n".join(details))
            self.notes.setToolTip("<qt>" + "<br>".join(map(escape, details)) + "</qt>")

    def fail(self, message):
        self.deadline.stop()
        self.stack.setCurrentIndex(0)
        self.placeholder.setText(message)
        self.controls.hide()
        self.save.hide()
        self.cancel.setVisible(not self.saved)

    def store(self):
        if self.saved or not self.scene or not self.scene.property("ready"):
            return
        try:
            self.source = model_import.save(self.preview, self.folder, self.source.name)
        except OSError as exc:
            QMessageBox.warning(self, "Conky Atelier", str(exc))
            return
        self.saved = True
        self.title.setText(self.source.name)
        self.refresh()
        self.select_source()
        self.status()

    def delete(self):
        if not self.saved or self.worker:
            return
        if QMessageBox.question(self, "Conky Atelier", tr("Delete this local model?")) == QMessageBox.StandardButton.Yes:
            try:
                self.source.unlink()
            except OSError as exc:
                QMessageBox.warning(self, "Conky Atelier", str(exc))
                return
            self.reset()
            self.refresh()

    def reject(self):
        if not self.worker:
            self.reset()
            self.temp.cleanup()
            super().reject()


def main():
    from app import ICON, STYLE
    qt = QApplication(sys.argv[:1])
    qt.setStyle("Fusion")
    qt.setStyleSheet(STYLE)
    qt.setWindowIcon(QIcon(ICON))
    code = language.select(sys.argv[1] if len(sys.argv) > 1 else "system")
    translation = QTranslator()
    if code == "fr" and translation.load("qtbase_fr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        qt.installTranslator(translation)
    viewer = Models()
    viewer.show()
    if len(sys.argv) > 2:
        if sys.argv[2] == "--choose":
            QTimer.singleShot(0, viewer.choose)
        else:
            viewer.open_model(Path(sys.argv[2]))
    return qt.exec()


if __name__ == "__main__":
    sys.exit(main())
