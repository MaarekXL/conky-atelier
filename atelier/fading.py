"""Fade one object, a group, a plane or the whole theme: a slider, a blur, soft edges and rules."""

import metrics
import rules
import scene_store as store
from fold import Fold
from language import decimal, tr
from metric_picker import choose, shown
from motion_panel import Caption, Section
from PyQt6.QtCore import QSignalBlocker, Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QSlider, QSpinBox, QVBoxLayout, QWidget

WHENS = {"above": "is above", "below": "is below", "between": "is between", "missing": "is not available"}
SHOWN = ("opacity", "blur", "feather")


class Dose(QWidget):
    """A slider and its number. A whole drag is one change."""

    changed = pyqtSignal(int, bool)  # value, and whether the gesture is over

    def __init__(self):
        super().__init__()
        line = QHBoxLayout(self)
        line.setContentsMargins(0, 0, 0, 0)
        self.slider, self.number = QSlider(Qt.Orientation.Horizontal), QSpinBox()
        for part in (self.slider, self.number):
            part.setRange(0, 100)
        self.number.setSuffix(" %")
        self.number.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.number.setKeyboardTracking(False)
        self.number.setFixedWidth(58)
        line.addWidget(self.slider, 1)
        line.addWidget(self.number)
        self.slider.valueChanged.connect(lambda value: self.send(value, not self.slider.isSliderDown()))
        self.slider.sliderReleased.connect(lambda: self.changed.emit(self.slider.value(), True))
        self.number.valueChanged.connect(lambda value: self.send(value, True))

    def show_value(self, value):
        for part in (self.slider, self.number):
            with QSignalBlocker(part):
                part.setValue(round(value))

    def send(self, value, done):
        self.show_value(value)
        self.changed.emit(value, done)


class Rules(Section):
    """Conditions that fade the same target."""

    def __init__(self, edit, sampler):
        super().__init__("rules", "Fade by itself", "+ Rule", edit)
        self.sampler = sampler
        self.add.setToolTip(tr("Fades while a reading meets a condition, and comes back at once afterwards."))
        source = Caption()
        source.setStyleSheet("text-align:left;")
        source.clicked.connect(self.replace)
        self.row("source", "Source", source)
        self.reading = QLabel()
        self.reading.setObjectName("muted")
        self.form.addRow(tr("Now"), self.reading)
        self.combo("when", "Condition", [(name, tr(text)) for name, text in WHENS.items()])
        self.spin("level", "Threshold", *rules.RANGES["level"])
        self.spin("until", "And", *rules.RANGES["until"])
        self.spin("opacity", "Fades to", 0, 100, decimals=0, suffix=" %")
        self.spin("wait", "After", *rules.RANGES["wait"], decimals=0, suffix=" s")

    def caption(self, entry):
        text = metrics.label(entry["source"]) + " " + tr(WHENS[entry["when"]])
        ends = {"missing": (), "between": ("level", "until")}.get(entry["when"], ("level",))
        return (text + " " + f" {tr('And').lower()} ".join(decimal(entry[key], int(entry[key] % 1 != 0)) for key in ends)).strip()

    def options(self):
        for name, (source, *_) in rules.READY.items():
            if self.sampler.available(source):
                self.menu.addAction(tr(name), lambda n=name: self.create(rules.ready(n, self.obj["id"]), False))
        self.menu.addSeparator()
        self.menu.addAction(tr("Another measurement…"), self.insert)

    def insert(self):
        source = choose(self)
        if source:
            self.create(rules.rule(source, self.obj["id"]), False)

    def replace(self):
        source = choose(self, self.entry["source"])
        if source:
            fresh = rules.rule(source, "")
            self.update_entry({key: fresh[key] for key in ("source", "level", "until")})

    def arrange(self, entry):
        self.fields["source"].show_text(metrics.label(entry["source"]))
        when = entry["when"]
        self.show_row("level", when != "missing")
        self.show_row("until", when == "between")
        unit = tr(metrics.unit(entry["source"]))
        for key in ("level", "until"):
            with QSignalBlocker(self.fields[key]):
                self.fields[key].setSuffix(" " + unit if unit else "")
        self.reading.setText("…")

    def show_reading(self, readings):
        entry = self.entry
        if entry and entry["id"] in readings:
            self.reading.setText(shown(entry["source"], readings[entry["id"]]))


class Fading(QWidget):
    changed = pyqtSignal(str, object, bool)  # setting, value, and whether the gesture is over

    def __init__(self, edit, sampler, names=SHOWN, fixed=True):
        """fixed keeps the settings open, where nothing else is shown."""
        super().__init__()
        self.names = names
        whole = QVBoxLayout(self)
        whole.setContentsMargins(0, 0, 0, 0)
        whole.setSpacing(6)
        self.fold = Fold("Fading", fixed=fixed)
        whole.addWidget(self.fold)
        layout = self.fold.inside
        self.about = QLabel()
        self.about.setObjectName("muted")
        self.about.setWordWrap(True)
        layout.addWidget(self.about)
        self.form = QFormLayout()
        self.form.setVerticalSpacing(4)
        layout.addLayout(self.form)
        self.doses = {}
        for key, text, hint in (
            ("backdrop", "Background", "At 0 %, only the objects remain on your desktop."),
            ("opacity", "Opacity", "Fades everything as one picture: nothing shows through its own parts."),
            ("blur", "Blur", "Softens what is behind sharp readings. A still picture is computed only once."),
            ("feather", "Soft edges", "The edges disappear little by little into what is behind."),
        ):
            if key in names:
                dose = self.doses[key] = Dose()
                dose.setToolTip(tr(hint))
                dose.changed.connect(lambda value, done, k=key: self.changed.emit(k, value, done))
                self.form.addRow(tr(text), dose)
        self.sides = QComboBox()
        for name in store.EDGES:
            self.sides.addItem(tr("All around" if name == "All" else name), name)
        self.sides.activated.connect(lambda _: self.changed.emit("sides", self.sides.currentData(), True))
        self.form.addRow(tr("Edges"), self.sides)
        self.rules = Rules(edit, sampler)
        whole.addWidget(self.rules)

    def load(self, target, about, values, data, names=None):
        """Show what fades this target. names are the settings that it accepts."""
        names = self.names if names is None else names
        self.fold.setVisible(bool(names))
        marks = [tr(text) + f" {round(values[key])} %" for key, text in (("opacity", "Opacity"), ("blur", "Blur"), ("feather", "Soft edges"))
                 if key in names and values[key] != store.VEIL[key]]
        self.fold.show_state(bool(marks), marks[0] + (" …" if marks[1:] else "") if marks else "")
        self.about.setText(about)
        self.about.setVisible(bool(about))
        for key, dose in self.doses.items():
            self.form.setRowVisible(dose, key in names)
            dose.show_value(values.get(key, 100))
        self.form.setRowVisible(self.sides, "feather" in names and values["feather"] > 0)
        self.sides.setCurrentIndex(self.sides.findData(values["sides"]))
        self.rules.load({"id": target}, data)
