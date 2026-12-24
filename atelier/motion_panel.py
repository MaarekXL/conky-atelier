"""Inspector sections for preset animations and system links of the current layer."""

import metrics
import motion
from language import tr
from metric_picker import choose, shown
from PyQt6.QtCore import QSignalBlocker, QSize, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

PROPERTY_LABELS = {
    **{"spin " + a: "Rotation speed " + a.upper() for a in "xyz"},
    **{"turn " + a: "Rotation angle " + a.upper() for a in "xyz"},
    **{"move " + a: "Offset " + a.upper() for a in "xyz"},
    "scale": "Size",
    "opacity": "Opacity",
    "emission": "Emission",
    "power": "Intensity",
    "color": "Color",
    "value": "Value",
    "text": "Text",
}
AMOUNTS = {"Pulse": "Amplitude %", "Float": "Height", "Orbit": "Radius"}
LEVELS = {
    "Glow": ("Minimum %", "Maximum %"),
    "Resize": ("Minimum %", "Maximum %"),
    "Fade in": ("Starting opacity %", "Final opacity %"),
}


def unit(prop):
    head = prop.split()[0]
    return {"spin": tr("rpm"), "turn": "°", "move": "", "value": ""}.get(head, "%")


class Caption(QPushButton):
    """A button that shortens its text to the width of the panel."""

    def show_text(self, text):
        self.whole = text
        self.setToolTip(text)
        self.fit()

    def fit(self):
        room = max(20, self.width() - 22)
        self.setText(self.fontMetrics().elidedText(getattr(self, "whole", ""), Qt.TextElideMode.ElideMiddle, room))

    def minimumSizeHint(self):
        return QSize(40, super().minimumSizeHint().height())

    def sizeHint(self):
        return QSize(120, super().sizeHint().height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()


class Section(QWidget):
    """One list of entries attached to the selected object, and the form of one entry."""

    def __init__(self, key, title, add, edit):
        super().__init__()
        self.key, self.edit = key, edit
        self.obj, self.entries = None, []
        self.wanted = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 0)
        layout.setSpacing(6)
        head = QLabel(tr(title).upper())
        head.setObjectName("head")
        layout.addWidget(head)
        self.add = QPushButton(tr(add))
        self.menu = QMenu(self.add)
        self.add.setMenu(self.menu)
        layout.addWidget(self.add)
        self.body = QWidget()
        layout.addWidget(self.body)
        form = QVBoxLayout(self.body)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(6)
        line = QHBoxLayout()
        self.choice = QComboBox()
        self.choice.setMinimumWidth(0)
        self.choice.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.choice.activated.connect(self.fill)
        self.remove = QPushButton("×")
        self.remove.setFixedWidth(34)
        self.remove.setToolTip(tr("Remove"))
        self.remove.clicked.connect(self.delete)
        line.addWidget(self.choice, 1)
        line.addWidget(self.remove)
        form.addLayout(line)
        self.form = QFormLayout()
        self.form.setVerticalSpacing(4)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.addLayout(self.form)
        self.fields = {}

    def spin(self, key, text, low, high, decimals=1, suffix=""):
        spin = QDoubleSpinBox()
        spin.setDecimals(decimals)
        spin.setRange(low, high)
        spin.setSuffix(suffix)
        spin.setKeyboardTracking(False)
        spin.setMinimumWidth(0)
        spin.valueChanged.connect(lambda value: self.set(key, value))
        self.row(key, text, spin)
        return spin

    def combo(self, key, text, options=()):
        box = QComboBox()
        box.setMinimumWidth(0)
        box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        for value, name in options:
            box.addItem(name, value)
        box.activated.connect(lambda _: self.set(key, box.currentData()))
        self.row(key, text, box)
        return box

    def swatch(self, key, text):
        self.paint = QPushButton()
        self.paint.clicked.connect(self.pick)
        self.row(key, text, self.paint)

    def row(self, key, text, widget):
        self.fields[key] = widget
        self.form.addRow(tr(text), widget)

    def show_row(self, key, visible, text=None):
        self.form.setRowVisible(self.fields[key], visible)
        if text is not None:
            self.form.labelForField(self.fields[key]).setText(tr(text))

    def pick(self):
        color = QColorDialog.getColor(QColor(self.entry["color"]), self)
        if color.isValid():
            self.set("color", color.name())

    @property
    def entry(self):
        i = self.choice.currentIndex()
        return self.entries[i] if 0 <= i < len(self.entries) else None

    def load(self, obj, data):
        """Show the entries of obj, keeping the one being edited."""
        previous = self.wanted or (self.entry and self.entry["id"])
        self.wanted = None
        self.obj = obj
        self.entries = [e for e in data[self.key] if e["target"] == obj["id"]]
        with QSignalBlocker(self.choice):
            self.choice.clear()
            self.choice.addItems([self.caption(e) for e in self.entries])
            ids = [e["id"] for e in self.entries]
            if ids:
                self.choice.setCurrentIndex(ids.index(previous) if previous in ids else 0)
        self.menu.clear()
        self.options()
        self.fill()

    def fill(self):
        self.body.setVisible(self.entry is not None)
        if self.entry is None:
            return
        for key, widget in self.fields.items():
            value = self.entry.get(key)
            with QSignalBlocker(widget):
                if isinstance(widget, QComboBox):
                    widget.setCurrentIndex(widget.findData(value))
                elif isinstance(widget, QDoubleSpinBox) and value is not None:
                    widget.setValue(value)
        self.paint.setText(self.entry["color"].upper())
        self.paint.setStyleSheet("border-left: 18px solid " + self.entry["color"] + "; text-align:left;")
        self.arrange(self.entry)

    def create(self, entry, repaint):
        target = self.obj["id"]

        def change(data):
            data[self.key].append(entry)
            self.relabel(data, entry.get("source"), entry.get("property"))
            if repaint:
                # A tint needs the editable material of an imported model.
                next(o for o in data["objects"] if o["id"] == target)["original"] = False

        self.wanted = entry["id"]
        self.edit(change, True)

    def relabel(self, data, source, prop):
        """Only system links change the text of their object."""

    def delete(self):
        uid = self.entry["id"]

        def change(data):
            data[self.key] = [e for e in data[self.key] if e["id"] != uid]

        self.edit(change)

    def set(self, key, value):
        self.update_entry({key: value})

    def update_entry(self, values):
        if self.entry is None:
            return
        uid = self.entry["id"]

        def change(data):
            entry = next(e for e in data[self.key] if e["id"] == uid)
            entry.update(values)
            if values.keys() & {"source", "property"}:
                self.relabel(data, entry.get("source"), entry.get("property"))

        self.edit(change)


class Animations(Section):
    def __init__(self, edit):
        super().__init__("animations", "Animations", "+ Animation", edit)
        self.combo("axis", "Axis", [(a, a.upper()) for a in "xyz"])
        speed = self.spin("speed", "Speed", *motion.RANGES["speed"], suffix=" /min")
        speed.setToolTip(tr("Cycles per minute. A negative value reverses the direction."))
        self.spin("amount", "Amplitude %", *motion.RANGES["amount"])
        self.spin("low", "Minimum %", 0, 500)
        self.spin("high", "Maximum %", 0, 500)
        self.swatch("color", "Second color")
        self.spin("duration", "Duration", *motion.RANGES["duration"], suffix=" s")
        for axis in "xyz":
            self.spin("c" + axis, "Center " + axis.upper(), *motion.RANGES["c" + axis])
        repeat = self.spin("repeat", "Repetitions", 0, 1000, decimals=0)
        repeat.setSpecialValueText(tr("Endless"))

    def caption(self, entry):
        return tr(entry["kind"])

    def options(self):
        for kind in motion.presets_for(self.obj["kind"]):
            self.menu.addAction(tr(kind), lambda k=kind: self.create(
                motion.animation(k, self.obj["id"]), k in ("Glow", "Color change")))

    def set(self, key, value):
        super().set(key, int(value) if key == "repeat" else value)

    def arrange(self, entry):
        shown = motion.ANIMATIONS[entry["kind"]]
        labels = {"amount": AMOUNTS.get(entry["kind"])}
        labels["low"], labels["high"] = LEVELS.get(entry["kind"], (None, None))
        for key in self.fields:
            self.show_row(key, key in shown, labels.get(key))
        for key in ("low", "high"):
            with QSignalBlocker(self.fields[key]):
                self.fields[key].setRange(*motion.levels(entry["kind"]))


class Bindings(Section):
    def __init__(self, edit):
        super().__init__("bindings", "System data", "+ System link", edit)
        self.add.setMenu(None)
        self.add.clicked.connect(self.insert)
        self.sampler = metrics.Sampler()
        source = Caption()
        source.setStyleSheet("text-align:left;")
        source.clicked.connect(self.replace)
        self.row("source", "Source", source)
        self.reading = QLabel()
        self.reading.setTextFormat(Qt.TextFormat.PlainText)
        self.reading.setObjectName("muted")
        self.form.addRow(tr("Now"), self.reading)
        self.combo("property", "Property")
        for key, text in (("in_low", "Input min."), ("in_high", "Input max."),
                          ("out_low", "Output min."), ("out_high", "Output max.")):
            self.spin(key, text, -1_000_000, 1_000_000)
        self.swatch("color", "Second color")
        self.spin("smooth", "Smoothing", 0, 10, suffix=" s")
        self.use_fallback = QCheckBox(tr("Fallback if unavailable"))
        self.use_fallback.toggled.connect(
            lambda on: self.set("fallback", self.entry["out_low"] if on else None))
        self.form.addRow(self.use_fallback)
        self.spin("fallback", "Fallback", -1_000_000, 1_000_000)

    def caption(self, entry):
        return metrics.label(entry["source"]) + " → " + tr(PROPERTY_LABELS[entry["property"]])

    def options(self):
        pass  # the measurements have their own window

    def insert(self):
        source = choose(self, text=self.obj["kind"] == "Text")
        if source:
            used = {e["property"] for e in self.entries}
            names = motion.choices(self.obj["kind"], source)
            prop = next((p for p in names if p not in used), names[0])
            self.create(self.fresh(source, prop), prop in ("emission", "color"))

    def replace(self):
        source = choose(self, self.entry["source"], self.obj["kind"] == "Text")
        if source:
            self.set("source", source)

    def suffix_for(self, source):
        """A gauge or a counter shows the unit of its measurement, unless its text was edited."""
        units = {unit for _, unit, _, _ in metrics.METRICS.values()}
        known = {text for unit in units for text in (unit, " " + unit, tr(unit), " " + tr(unit))} | {""}
        if self.obj["kind"] not in ("Counter", "Gauge") or self.obj["text"] not in known:
            return None
        unit = tr(metrics.unit(source))
        return unit if unit in ("", "%") else " " + unit

    def relabel(self, data, source, prop):
        text = self.suffix_for(source) if prop == "value" else None
        if text is not None:
            next(o for o in data["objects"] if o["id"] == self.obj["id"])["text"] = text

    def fresh(self, source, prop):
        """A new link, with the input range of this computer when it is known."""
        entry = motion.binding(source, self.obj["id"], prop)
        top = self.sampler.top(source)
        if top:
            entry["in_high"] = top
            if prop == "value":
                entry["out_high"] = top
        return entry

    def set(self, key, value):
        entry = self.entry
        if entry is None or entry[key] == value:
            return
        values = {key: value}
        if key in ("source", "property"):
            # Units change with the source or the property, so take matching ranges.
            source, prop = (value, entry["property"]) if key == "source" else (entry["source"], value)
            if prop not in motion.choices(self.obj["kind"], source):
                prop = values["property"] = motion.choices(self.obj["kind"], source)[0]
            fresh = self.fresh(source, prop)
            ranges = ["in_low", "in_high", "smooth"] if key == "source" else []
            if key == "property" or entry["property"] in ("value", "text") or prop != entry["property"]:
                ranges += ["out_low", "out_high", "fallback"]
            values.update({name: fresh[name] for name in ranges})
        elif key == "in_low":
            values[key] = min(value, entry["in_high"] - 0.1)
        elif key == "in_high":
            values[key] = max(value, entry["in_low"] + 0.1)
        self.update_entry(values)

    def arrange(self, entry):
        prop, source = entry["property"], entry["source"]
        self.fields["source"].show_text(metrics.label(source))
        box = self.fields["property"]
        with QSignalBlocker(box):
            box.clear()
            for name in motion.choices(self.obj["kind"], source):
                box.addItem(tr(PROPERTY_LABELS[name]), name)
            box.setCurrentIndex(box.findData(prop))
        for key in ("in_low", "in_high"):
            self.suffix(key, tr(metrics.unit(source)))
        for key in ("in_low", "in_high", "out_low", "out_high", "smooth"):
            self.show_row(key, prop != "text")
        self.use_fallback.setVisible(prop != "text")
        for key in ("out_low", "out_high", "fallback"):
            with QSignalBlocker(self.fields[key]):
                self.fields[key].setRange(*motion.PROPERTIES[prop][0])
            self.suffix(key, unit(prop))
        with QSignalBlocker(self.use_fallback):
            self.use_fallback.setChecked(entry["fallback"] is not None)
        self.show_row("fallback", entry["fallback"] is not None)
        self.show_row("color", prop == "color")
        self.reading.setText("…")

    def suffix(self, key, text):
        with QSignalBlocker(self.fields[key]):
            self.fields[key].setSuffix(" " + text if text else "")

    def show_reading(self, readings):
        entry = self.entry
        if entry is None or entry["id"] not in readings:
            return
        self.reading.setText(shown(entry["source"], readings[entry["id"]]))
