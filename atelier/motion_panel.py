"""Inspector sections for preset animations and system links of the current layer."""

import uuid
from copy import deepcopy

import metrics
import motion
from blocks import link
from fold import Fold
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
TINTS = ("Glow", "Color change")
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
        layout.setContentsMargins(0, 0, 0, 0)
        self.add = QPushButton(tr(add))
        self.menu = QMenu(self.add)
        self.add.setMenu(self.menu)
        self.fold = Fold(title, self.add)
        layout.addWidget(self.fold)
        self.body, form = self.fold.body, self.fold.inside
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
        self.form = self.rows()
        form.addLayout(self.form)
        self.fields, self.homes = {}, {}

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
        self.fields[key], self.homes[key] = widget, self.form
        self.form.addRow(tr(text), widget)

    def show_row(self, key, visible, text=None):
        form = self.homes[key]
        form.setRowVisible(self.fields[key], visible)
        if text is not None:
            form.labelForField(self.fields[key]).setText(tr(text))

    def finer(self, title):
        """The next rows go to a part that stays closed until it is asked for."""
        part = Fold(title)
        part.show_state(False)
        self.body.layout().addWidget(part)
        self.form = self.rows()
        part.inside.addLayout(self.form)
        return part

    @staticmethod
    def rows():
        form = QFormLayout()
        form.setVerticalSpacing(4)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        return form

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
        self.fold.show_state(True, str(len(self.entries) or ""), self.entry is None)
        if self.entry is None:
            return
        for key, widget in self.fields.items():
            value = self.entry.get(key)
            with QSignalBlocker(widget):
                if isinstance(widget, QComboBox):
                    widget.setCurrentIndex(widget.findData(value))
                elif isinstance(widget, QDoubleSpinBox) and value is not None:
                    widget.setValue(value)
        if "color" in self.entry:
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
        self.fold.open()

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
    def __init__(self, edit, show):
        super().__init__("animations", "Animations", "+ Animation", edit)
        self.show = show  # displays one moment of an animation
        self.peers, self.partners = [], 0
        self.place, self.placed = 0, None
        self.keyframes()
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
        self.combo("direction", "Direction", [(name, tr(name)) for name in motion.DIRECTIONS])
        self.combo("ease", "Pace", [(name, tr(name)) for name in motion.EASES])
        self.spin("delay", "Starts after", *motion.RANGES["delay"], decimals=2, suffix=" s")
        self.offset = QDoubleSpinBox()
        self.offset.setRange(0, 60)
        self.offset.setDecimals(2)
        self.offset.setSingleStep(0.1)
        self.offset.setValue(0.2)
        self.offset.setSuffix(" s")
        self.offset.setMinimumWidth(0)
        self.form.addRow(tr("Offset"), self.offset)
        self.share = QPushButton(tr("Synchronize the selection"))
        self.share.setToolTip(tr(
            "Gives this animation to every selected object, in place of one of the same kind. "
            "They keep the same clock and settings."))
        self.share.clicked.connect(self.synchronize)
        self.form.addRow(self.share)
        self.partner = QLabel()
        self.partner.setObjectName("muted")
        self.partner.setWordWrap(True)
        self.form.addRow(self.partner)
        self.leave = QPushButton(tr("Make independent"))
        self.leave.clicked.connect(self.detach)
        self.form.addRow(self.leave)

    def keyframes(self):
        """Rows for one keyframe at a time."""
        line = QHBoxLayout()
        line.setContentsMargins(0, 0, 0, 0)
        self.key_choice = QComboBox()
        self.key_choice.setMinimumWidth(0)
        self.key_choice.activated.connect(self.visit)
        self.key_add, self.key_remove = QPushButton("+"), QPushButton("×")
        self.key_add.setToolTip(tr("Add a keyframe after this one"))
        self.key_remove.setToolTip(tr("Remove this keyframe"))
        self.key_add.clicked.connect(self.add_key)
        self.key_remove.clicked.connect(self.remove_key)
        line.addWidget(self.key_choice, 1)
        for button in (self.key_add, self.key_remove):
            button.setFixedWidth(34)
            line.addWidget(button)
        head = QWidget()
        head.setLayout(line)
        self.key_rows = [head]
        self.form.addRow(tr("Keyframe"), head)
        self.marks = {}
        self.mark("at", "Moment", (0, 100), " %")
        for name, text in (("move", "Position"), ("turn", "Rotation °")):
            line = QHBoxLayout()
            line.setContentsMargins(0, 0, 0, 0)
            line.setSpacing(3)
            for axis in "xyz":
                spin = self.mark(name + " " + axis)
                spin.setPrefix(axis.upper() + " ")
                spin.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
                line.addWidget(spin)
            row = QWidget()
            row.setLayout(line)
            title = QLabel(tr(text))
            for widget in (title, row):
                self.form.addRow(widget)
                self.key_rows.append(widget)
        for name in ("scale", "opacity", "emission", "power", "color"):
            self.mark(name, "Tint" if name == "color" else PROPERTY_LABELS[name], suffix=" %")

    def mark(self, prop, text=None, limits=None, suffix=""):
        spin = QDoubleSpinBox()
        spin.setRange(*(limits or motion.PROPERTIES[prop][0]))
        spin.setDecimals(1)
        spin.setSuffix(suffix)
        spin.setKeyboardTracking(False)
        spin.setMinimumWidth(0)
        spin.valueChanged.connect(lambda value: self.set_key(prop, value))
        self.marks[prop] = spin
        if text:
            self.form.addRow(tr(text), spin)
        return spin

    def load(self, obj, data, selected=()):
        self.everyone = data["animations"]
        self.peers = [other for other in selected if other["id"] != obj["id"]]
        super().load(obj, data)

    def together(self, entry, data=None):
        """The entries that share the settings of this one, itself included."""
        everyone = self.everyone if data is None else data["animations"]
        return [e for e in everyone if e["id"] == entry["id"]
                or entry["sync"] and (e["sync"], e["kind"]) == (entry["sync"], entry["kind"])]

    def update_entry(self, values):
        """Synchronized objects keep the same settings. Each one keeps its own delay."""
        entry = self.entry
        if entry is None:
            return

        def change(data):
            objects = {obj["id"]: obj for obj in data["objects"]}
            for other in self.together(entry, data):
                if other["id"] != entry["id"] and values.keys() & {"delay", "sync"}:
                    continue
                other.update(self.suited(values, objects[other["target"]]))

        self.edit(change)

    @staticmethod
    def suited(values, obj):
        """Settings for this object, without the keyframe properties that it does not have."""
        values = deepcopy(values)
        if "keys" in values:
            allowed = {"at", *motion.keyed(obj["kind"])}
            values["keys"] = [{k: v for k, v in key.items() if k in allowed} for key in values["keys"]]
            if any(key.keys() & {"color", "emission"} for key in values["keys"]):
                obj["original"] = False  # a tint needs the editable material of an imported model
        return values

    def synchronize(self):
        entry, step = self.entry, self.offset.value()
        shared = entry["sync"] or uuid.uuid4().hex
        chosen = {entry["target"], *(obj["id"] for obj in self.peers)}

        def change(data):
            objects = [obj for obj in data["objects"] if obj["id"] in chosen
                       and entry["kind"] in motion.presets_for(obj["kind"])]
            # An object that already has this kind of animation keeps a single one.
            known = {e["target"]: e for e in reversed(data["animations"]) if e["kind"] == entry["kind"]}
            known.update({e["target"]: e for e in self.together(entry, data)})
            for rank, obj in enumerate(objects):
                values = self.suited({**entry, "sync": shared, "delay": round(rank * step, 3)}, obj)
                if entry["kind"] in TINTS:
                    obj["original"] = False
                own = known.get(obj["id"])
                if own is None:
                    data["animations"].append({**values, "id": uuid.uuid4().hex, "target": obj["id"]})
                else:
                    own.update({key: value for key, value in values.items() if key not in ("id", "target")})

        self.edit(change, True)

    def detach(self):
        self.update_entry({"sync": ""})

    @property
    def shown_key(self):
        return self.entry["keys"][self.place]

    def visit(self, place):
        self.place = place
        self.arrange(self.entry)
        self.show(self.entry, self.shown_key["at"])

    def set_key(self, prop, value):
        entry = self.entry
        if entry is None:
            return
        keys = deepcopy(entry["keys"])
        key = keys[self.place]
        if prop not in ("at", "emission") and value == motion.neutral(self.obj, prop):
            key.pop(prop, None)
        else:
            key[prop] = value
        self.update_keys(keys)

    def update_keys(self, keys):
        self.update_entry({"keys": keys})
        self.show(self.entry, self.shown_key["at"])

    def add_key(self):
        """The new keyframe starts from the pose already reached there."""
        entry = self.entry
        keys, place = deepcopy(entry["keys"]), self.place
        if place == len(keys) - 1 and keys[-1]["at"] == 100:
            place -= 1
        end = keys[place + 1]["at"] if place + 1 < len(keys) else 200 - keys[place]["at"]
        at = round((keys[place]["at"] + end) / 2, 1)
        if at in (keys[place]["at"], end):
            return
        pose = motion.pose(entry, self.obj, at)
        keys.insert(place + 1, {"at": at, **{
            prop: round(value, 1) for prop, value in pose.items()
            if prop == "emission" or round(value, 1) != motion.neutral(self.obj, prop)}})
        self.place = place + 1
        self.update_keys(keys)

    def remove_key(self):
        keys = deepcopy(self.entry["keys"])
        del keys[self.place]
        self.place = max(0, self.place - 1)
        self.update_keys(keys)

    def caption(self, entry):
        return tr(entry["kind"])

    def options(self):
        for kind in motion.presets_for(self.obj["kind"]):
            self.menu.addAction(tr(kind), lambda k=kind: self.create(
                motion.animation(k, self.obj["id"]), k in TINTS))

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
        self.arrange_keys(entry)
        others = [e for e in self.together(entry) if e["id"] != entry["id"]]
        self.partner.setText(tr("Synchronized objects: {count}").format(count=len(others) + 1))
        for widget, visible in ((self.offset, self.peers), (self.share, self.peers),
                                (self.partner, others), (self.leave, others)):
            self.form.setRowVisible(widget, bool(visible))

    def arrange_keys(self, entry):
        keys = entry["keys"]
        if entry["id"] != self.placed:
            self.placed, self.place = entry["id"], 0
        self.place = max(0, min(self.place, len(keys) - 1))
        for row in self.key_rows:
            self.form.setRowVisible(row, bool(keys))
        allowed = {"at", *motion.keyed(self.obj["kind"])} if keys else set()
        for prop, spin in self.marks.items():
            if prop[:4] in ("move", "turn"):
                spin.setVisible(prop in allowed)
            else:
                self.form.setRowVisible(spin, prop in allowed)
        self.show_row("color", "color" in motion.ANIMATIONS[entry["kind"]] and (not keys or "color" in allowed))
        if not keys:
            return
        with QSignalBlocker(self.key_choice):
            self.key_choice.clear()
            self.key_choice.addItems([f"{i} · {self.marks['at'].textFromValue(key['at'])} %"
                                      for i, key in enumerate(keys, 1)])
            self.key_choice.setCurrentIndex(self.place)
        self.key_add.setEnabled(len(keys) < motion.MAX_KEYS)
        self.key_remove.setEnabled(len(keys) > motion.MIN_KEYS)
        for prop in allowed:
            with QSignalBlocker(self.marks[prop]):
                if prop == "at":
                    self.marks[prop].setRange(keys[self.place - 1]["at"] + 0.1 if self.place else 0,
                                              keys[self.place + 1]["at"] - 0.1 if self.place + 1 < len(keys) else 100)
                usual = 0 if prop == "at" else motion.neutral(self.obj, prop)
                self.marks[prop].setValue(self.shown_key.get(prop, usual))


class Bindings(Section):
    def __init__(self, edit):
        super().__init__("bindings", "System data", "+ Link", edit)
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
        self.swatch("color", "Second color")
        self.fine = self.finer("Range and smoothing")
        for key, text in (("in_low", "Input min."), ("in_high", "Input max."),
                          ("out_low", "Output min."), ("out_high", "Output max.")):
            self.spin(key, text, -1_000_000, 1_000_000)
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
        return link(self.sampler, source, self.obj["id"], prop)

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
        self.fine.setVisible(prop != "text")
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
