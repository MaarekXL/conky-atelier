"""Non-blocking preview of the packaged Cairo renderer and its Qt editor."""
from copy import deepcopy
from pathlib import Path

from PyQt6.QtCore import QProcess, QProcessEnvironment, Qt, QTemporaryDir, QTimer
from PyQt6.QtGui import QColor, QPainter, QPixmap
from PyQt6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QDialogButtonBox,
                             QFormLayout, QGridLayout, QHBoxLayout, QLabel, QPushButton,
                             QSlider, QSpinBox, QVBoxLayout, QWidget)

import performance
import sandbox
import screens
import studio
from language import decimal, tr


class Preview(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setMinimumSize(190, 160)
        self.image = QPixmap()
        self.message = ""
        self.scale = 100
        self.logical_height = 0
        self.pending = None
        self.folder = QTemporaryDir()
        if not self.folder.isValid():
            raise OSError(self.folder.errorString())
        self.output = Path(self.folder.path()) / "preview.png"
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.render_preview)
        self.process = QProcess(self)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.failed)
        self.timeout = QTimer(self, singleShot=True)
        self.timeout.timeout.connect(self.process.kill)

    def setPixmap(self, image):
        self.timer.stop()
        self.pending = None
        self.image, self.message, self.scale = image, "", 100
        self.update()

    def request(self, theme):
        self.pending = studio.environment(theme)
        self.logical_height = int(self.pending["CONKY_ATELIER_HEIGHT"])
        self.timer.start(100)

    def render_preview(self):
        if not self.pending or self.process.state() != QProcess.ProcessState.NotRunning:
            return
        env = QProcessEnvironment.systemEnvironment()
        for key, value in self.pending.items():
            env.insert(key, value)
        env.insert("CONKY_ATELIER_PREVIEW", str(self.output))
        self.output.unlink(missing_ok=True)
        self.process.setProcessEnvironment(env)
        self.running = self.pending
        self.timeout.start(4000)
        if "CONKY_ATELIER_REACTOR" in self.running:
            self.process.start("/usr/bin/python3", [str(studio.RENDERER)])
        else:
            self.process.start(sandbox.CONKY, ["-c", str(studio.DASHBOARD / "conky.conf")])

    def failed(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.finished(-1)

    def finished(self, code):
        self.timeout.stop()
        if self.pending is None:
            return
        if self.pending is not self.running:
            self.timer.start(0)
            return
        self.image = QPixmap()
        if code == 0 and self.output.exists():
            self.image.loadFromData(self.output.read_bytes())
        self.scale = int(self.pending["CONKY_ATELIER_SCALE"])
        self.message = tr("Preview unavailable") if self.image.isNull() else ""
        self.pending = None
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#10191a"))
        if self.image.isNull():
            painter.setPen(QColor("#c1d1cb"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.message)
            return
        w, h = self.image.width(), self.image.height()
        ratio = min((self.width() - 24) / w, (self.height() - 24) / h, 1)
        if self.scale < 100:
            ratio *= self.scale / 100
        else:
            ratio = min((self.width() - 24) / w, (self.height() - 24) / h, self.scale / 100)
        width, height = round(w * ratio), round(h * ratio)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap((self.width() - width) // 2, (self.height() - height) // 2,
                           width, height, self.image)

    def stop(self):
        self.timer.stop()
        self.pending = None
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()
            self.process.waitForFinished(1000)


class SceneEditor(QDialog):
    """Quality, opacity and clicks of a Studio scene on this computer."""
    def __init__(self, theme, parent, cost=None):
        super().__init__(parent)
        self.theme = deepcopy(theme)
        self.cost = cost
        self.setWindowTitle(tr("Customize") + " · " + theme["name"])
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        heading = QLabel(theme["name"])
        heading.setObjectName("name")
        layout.addWidget(heading)
        form = QFormLayout()
        layout.addLayout(form)
        self.qualities = QComboBox()
        for name in performance.QUALITIES:
            self.qualities.addItem(performance.describe(name), name)
        form.addRow(tr("Quality"), self.qualities)
        self.hint = QLabel()
        self.hint.setObjectName("muted")
        self.hint.setWordWrap(True)
        self.hint.setMinimumSize(390, 96)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.hint)
        self.clicks = QCheckBox(tr("Respond to clicks"))
        self.clicks.setToolTip(tr("Buttons of this theme can open applications and folders or control the music. "
                                  "Turned off, every click reaches the desktop."))
        self.clicks.setChecked(theme.get("style", {}).get("clicks", True))
        self.clicks.toggled.connect(self.changed)
        layout.addWidget(self.clicks)
        self.opacity = QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(10, 100)
        self.opacity.setValue(performance.opacity(theme))
        self.opacity.setToolTip(tr("The desktop shows through the theme. Its colors and its file stay the same."))
        self.share = QLabel()
        line = QHBoxLayout()
        line.addWidget(self.opacity, 1)
        line.addWidget(self.share)
        form.addRow(tr("Theme opacity"), line)
        self.opacity.valueChanged.connect(self.changed)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.qualities.currentIndexChanged.connect(self.changed)
        self.qualities.setCurrentIndex(self.qualities.findData(performance.selected(theme)))
        self.changed()

    def changed(self, *_):
        name = self.qualities.currentData()
        self.theme["style"] = {**self.theme.get("style", {}), "quality": name, "clicks": self.clicks.isChecked(),
                               "opacity": self.opacity.value()}
        self.share.setText(f"{self.opacity.value()} %")
        lines = [tr("Quality hint " + name)]
        if performance.QUALITIES[name].fps:
            lines.append(tr("On battery, animation is limited to 10 FPS."))
        if self.cost is not None:
            lines.append(tr("Measured on this computer: {n} ms per frame.").format(n=decimal(self.cost, 1)))
            if performance.fitting(self.cost, name) != name:
                lines.append(tr("This scene is too heavy for this quality."))
        self.hint.setText("\n".join(lines))


class Editor(QDialog):
    def __init__(self, theme, parent):
        super().__init__(parent)
        self.theme = deepcopy(theme)
        self.reactor = theme["design"] == studio.REACTOR
        self.setWindowTitle(tr("Customize") + " · " + theme["name"])
        self.resize(790, 594)
        outer = QVBoxLayout(self)
        body = QHBoxLayout()
        outer.addLayout(body, 1)
        column = QVBoxLayout()
        body.addLayout(column, 1)
        heading = QLabel(theme["name"])
        heading.setObjectName("name")
        column.addWidget(heading)
        form = QFormLayout()
        column.addLayout(form)
        self.colors = {}
        for key, label in (("accent", "Accent"), ("background", "Background"), ("paper", "Text")):
            button = QPushButton()
            button.clicked.connect(lambda checked=False, k=key: self.pick(k))
            form.addRow(tr(label), button)
            self.colors[key] = button
        self.fonts = QComboBox()
        self.fonts.addItems(studio.FONTS)
        self.fonts.currentTextChanged.connect(self.changed)
        form.addRow(tr("Font"), self.fonts)
        self.spins = {}
        for key, label in (("scale", "Size"), ("opacity", "Background opacity"),
                           ("ac", "On AC power"), ("battery", "On battery")):
            spin = QSpinBox()
            spin.setRange(*studio.RANGES[key])
            spin.setButtonSymbols(QSpinBox.ButtonSymbols.PlusMinus)
            spin.setSuffix(" s" if key in ("ac", "battery") else " %")
            spin.valueChanged.connect(self.changed)
            form.addRow(tr(label), spin)
            self.spins[key] = spin
        self.checks = {}
        if self.reactor:
            self.rates = QComboBox()
            for fps in studio.FRAME_RATES:
                self.rates.addItem(f"{fps} " + tr("FPS") if fps else tr("Still"), fps)
            self.rates.currentIndexChanged.connect(self.changed)
            form.addRow(tr("Animation"), self.rates)
            self.particles = QCheckBox(tr("Orbital particles"))
            self.particles.toggled.connect(self.changed)
            column.addWidget(self.particles)
            hint = QLabel(tr("On battery, animation is limited to 10 FPS."))
            hint.setObjectName("muted")
            hint.setWordWrap(True)
            column.addWidget(hint)
        else:
            column.addSpacing(6)
            column.addWidget(QLabel(tr("Visible sections")))
            grid = QGridLayout()
            column.addLayout(grid)
            for i, block in enumerate(studio.BLOCKS):
                check = QCheckBox(tr(block))
                check.toggled.connect(self.changed)
                grid.addWidget(check, i // 2, i % 2)
                self.checks[block] = check
        column.addStretch()
        reset = QPushButton(tr("Restore original design"))
        reset.clicked.connect(self.restore)
        column.addWidget(reset)
        right = QVBoxLayout()
        body.addLayout(right, 1)
        self.preview = Preview(self)
        right.addWidget(self.preview, 1)
        self.caption = QLabel()
        self.caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption.setObjectName("muted")
        right.addWidget(self.caption)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                        QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        outer.addWidget(self.buttons)
        self.finished.connect(lambda: self.preview.stop())
        self.populate(self.theme["style"])

    def restore(self):
        """The original design, on the same screen."""
        choice = screens.chosen(self.theme)
        self.populate(studio.defaults(self.theme["design"]))
        screens.keep(self.theme, choice)

    def pick(self, key):
        color = QColorDialog.getColor(QColor("#" + self.theme["style"][key]), self)
        if color.isValid():
            self.theme["style"][key] = color.name()[1:].upper()
            self.changed()

    def populate(self, style):
        self.loading = True
        self.theme["style"] = style
        self.fonts.setCurrentText(style["font"])
        for key, spin in self.spins.items():
            spin.setValue(style[key])
        if self.reactor:
            self.rates.setCurrentIndex(self.rates.findData(style["fps"]))
            self.particles.setChecked(style["particles"])
        for block, check in self.checks.items():
            check.setChecked(block in style["blocks"])
        self.loading = False
        self.changed()

    def changed(self):
        if self.loading:
            return
        style = self.theme["style"]
        style["font"] = self.fonts.currentText()
        style.update({key: spin.value() for key, spin in self.spins.items()})
        if self.reactor:
            style.update(fps=self.rates.currentData(), particles=self.particles.isChecked())
        else:
            style["blocks"] = [block for block, check in self.checks.items() if check.isChecked()]
        for key, button in self.colors.items():
            value = "#" + style[key]
            ink = "#10191a" if QColor(value).lightness() > 130 else "#ffffff"
            button.setText(value)
            button.setStyleSheet(f"background: {value}; color: {ink};")
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(self.reactor or bool(style["blocks"]))
        if not self.reactor and not style["blocks"]:
            self.caption.setText(tr("Select at least one section."))
            self.preview.setPixmap(QPixmap())
            return
        self.preview.request(self.theme)
        height = self.preview.logical_height
        scale = style["scale"]
        self.caption.setText(tr("Sample data") + f"  ·  {(382*scale+99)//100} × {(height*scale+99)//100} px")
