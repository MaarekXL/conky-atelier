"""Portable project metadata and explicit redistribution confirmation."""
from pathlib import Path
import re

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QCheckBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout,
                             QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton,
                             QVBoxLayout)

import actions
from language import tr
import portable


class ProjectDialog(QDialog):
    def __init__(self, viewer, readonly=False):
        super().__init__(viewer)
        self.viewer = viewer
        self.setWindowTitle(tr("Project details") if readonly else tr("Export .atelier"))
        self.resize(750, 470)
        project = viewer.project if readonly else (viewer.exported or viewer.project)
        studio = hasattr(viewer.canvas, "picture")
        if not readonly:
            self.frame = viewer.canvas.picture() if studio else viewer.canvas.grabFramebuffer()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        title = QLabel(self.windowTitle())
        title.setObjectName("name")
        layout.addWidget(title)
        columns = QHBoxLayout()
        layout.addLayout(columns)
        side = QVBoxLayout()
        columns.addLayout(side)
        picture = QLabel()
        pix = QPixmap()
        if readonly:
            pix.loadFromData(project.preview)
        else:
            pix = QPixmap.fromImage(self.frame)
        picture.setPixmap(pix.scaled(260, 230, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
        side.addWidget(picture)
        text = tr("Scene, layers, assets and camera settings.") if studio else tr("One embedded model, camera settings and a preview.")
        if studio:
            clicks = sorted({actions.label(obj["action"]) for obj in viewer.doc.items if obj["action"]})
            if clicks:
                text += "\n\n" + tr("Its buttons can: {list}.").format(list=", ".join(clicks))
        hint = QLabel(text)
        hint.setWordWrap(True)
        hint.setObjectName("muted")
        hint.setMaximumWidth(260)
        side.addWidget(hint)
        side.addStretch()
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        columns.addLayout(form, 1)
        defaults = dict(name=viewer.source.stem, category="3D", version="1.0.0")
        if project:
            defaults.update(project.meta)
        self.fields = {}
        for key, text in (("name", "Name"), ("author", "Author"), ("version", "Version"),
                          ("category", "Category"), ("description", "Description")):
            field = QLineEdit(defaults.get(key, ""))
            field.setMaxLength(portable.META[key])
            field.setReadOnly(readonly)
            form.addRow(tr(text), field)
            self.fields[key] = field
        self.license = QPlainTextEdit()
        self.license.setPlaceholderText(tr("License and credits for the model and textures"))
        self.license.setPlainText(project.license if project else "")
        self.license.setReadOnly(readonly)
        self.license.setMaximumHeight(120)
        form.addRow(tr("License"), self.license)
        self.setStyleSheet("QPushButton#customize:disabled {background:#35423f;color:#96a49f;} "
                           "QLineEdit, QPlainTextEdit { background:#243533; color:#edf2e8;"
                           "border:1px solid #485b53; border-radius:4px; padding:5px; }")
        row = QHBoxLayout()
        if not readonly:
            self.rights = QCheckBox(tr("I have permission to share the model and all included resources."))
            layout.addWidget(self.rights)
        layout.addLayout(row)
        row.addStretch()
        close = QPushButton(tr("Close") if readonly else tr("Cancel"))
        close.clicked.connect(self.reject)
        row.addWidget(close)
        if not readonly:
            self.submit = QPushButton(tr("Export .atelier"))
            self.submit.setObjectName("customize")
            self.submit.setEnabled(False)
            self.rights.toggled.connect(self.submit.setEnabled)
            self.submit.clicked.connect(self.export)
            row.addWidget(self.submit)

    def export(self):
        if not self.rights.isChecked():
            return
        meta = {key: field.text().strip() for key, field in self.fields.items()}
        license = self.license.toPlainText().strip()
        try:
            portable.validate_meta(meta)
            if not license or len(license.encode()) > portable.LIMITS["LICENSE"]:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Conky Atelier",
                                tr("Enter a name, author, category, version (1.0.0) and license."))
            return
        suggested = re.sub(r"[/\\]", "-", meta["name"]).lstrip(".") or "Project"
        name, _ = QFileDialog.getSaveFileName(self, tr("Export .atelier"),
                                               suggested + ".atelier", "Conky Atelier (*.atelier)")
        if not name:
            return
        path = Path(name)
        if path.suffix.lower() != ".atelier":
            path = Path(name + ".atelier")
            if path.exists() and QMessageBox.question(
                    self, "Conky Atelier", tr("Replace the existing file?")) != QMessageBox.StandardButton.Yes:
                return
        try:
            if path.resolve().is_relative_to(self.viewer.folder.resolve()):
                raise ValueError(tr("Choose a destination outside the local library."))
            self.viewer.export_project(path, meta, license, self.frame, overwrite=True)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Conky Atelier", str(exc))
            return
        self.accept()
