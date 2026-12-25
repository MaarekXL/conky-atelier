"""Preset animations and system bindings. Declarative data in, per-object offsets out."""

import math
import re
import uuid
from copy import deepcopy

import metrics
from portable import check, valid_id

SHAPES = ("Cube", "Sphere", "Cylinder", "Ring", "Cone", "Plane", "Model")
WIDGETS = ("Text", "Clock", "Date", "Counter", "Bar", "Gauge", "Chart", "Card", "Dial", "Shader", "Image")
MAX_ENTRIES = 64
HISTORY = 24
MIN_KEYS, MAX_KEYS = 2, 12

# Settings shown for each preset. Unused fields keep their default in the file.
ANIMATIONS = {
    "Spin": ("axis", "speed", "repeat", "direction", "ease", "delay"),
    "Pulse": ("amount", "speed", "repeat", "delay"),
    "Float": ("amount", "speed", "repeat", "delay"),
    "Orbit": ("axis", "amount", "speed", "cx", "cy", "cz", "repeat", "direction", "ease", "delay"),
    "Color change": ("color", "duration", "repeat", "ease", "delay"),
    "Glow": ("low", "high", "duration", "repeat", "ease", "delay"),
    "Resize": ("low", "high", "duration", "repeat", "ease", "delay"),
    "Fade in": ("low", "high", "duration", "repeat", "direction", "ease", "delay"),
    "Keyframes": ("keys", "color", "duration", "repeat", "direction", "ease", "delay"),
}
PRESETS = {
    "Spin": {"speed": 20},
    "Pulse": {"amount": 10, "speed": 30},
    "Float": {"amount": 8, "speed": 15},
    "Orbit": {"axis": "y", "amount": 50, "speed": 6},
    "Color change": {"duration": 4},
    "Glow": {"low": 10, "high": 90, "duration": 3},
    "Resize": {"low": 80, "high": 120, "duration": 3},
    "Fade in": {"low": 0, "high": 100, "duration": 2, "repeat": 1},
    "Keyframes": {"duration": 4, "ease": "Smooth", "keys": [{"at": 0}, {"at": 50, "move y": 20}, {"at": 100}]},
}
# Optional in the file, since 1.7.0. Entries with the same sync share their clock.
EXTRAS = {"direction": "Forward", "ease": "Usual", "delay": 0, "sync": "", "keys": []}
DIRECTIONS = ("Forward", "Backward", "Alternate")


def bounce(t):
    for start, middle, low in ((2.5, 2.625, 0.984375), (2, 2.25, 0.9375), (1, 1.5, 0.75), (0, 0, 0)):
        if t >= start / 2.75:
            return 7.5625 * (t - middle / 2.75) ** 2 + low


# Progress from 0 to 1. The usual one is even for a turn and soft for a round trip.
EASES = {
    "Usual": lambda t: t,
    "Linear": lambda t: t,
    "Accelerate": lambda t: t ** 3,
    "Slow down": lambda t: 1 - (1 - t) ** 3,
    "Smooth": lambda t: t * t * (3 - 2 * t),
    "Overshoot": lambda t: 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2,
    "Bounce": bounce,
}
RANGES = {
    "speed": (-600, 600),
    "amount": (0, 2000),
    "duration": (0.1, 600),
    "delay": (0, 600),
    **{key: (-2000, 2000) for key in ("cx", "cy", "cz")},
}
# Output range, then the values proposed for a new link.
PROPERTIES = {
    **{"spin " + axis: ((-600, 600), (10, 120)) for axis in "xyz"},
    **{"turn " + axis: ((-3600, 3600), (0, 360)) for axis in "xyz"},
    **{"move " + axis: ((-2000, 2000), (0, 40)) for axis in "xyz"},
    "scale": ((1, 500), (80, 120)),
    "opacity": ((0, 100), (20, 100)),
    "emission": ((0, 100), (0, 100)),
    "power": ((0, 100), (0, 100)),
    "color": ((0, 100), (0, 100)),
    "value": ((-1_000_000, 1_000_000), (0, 100)),
    "text": ((0, 100), (0, 100)),
}


def presets_for(kind):
    names = list(ANIMATIONS)
    if kind not in SHAPES + ("Light",):
        names.remove("Glow")
    if kind == "Light":
        names = [n for n in names if n not in ("Spin", "Pulse", "Resize", "Fade in")]
    if kind == "Image":
        names.remove("Color change")
    return names


def properties_for(kind):
    names = ["move " + axis for axis in "xyz"]
    if kind == "Light":
        return ["power", "color"] + names
    if kind in WIDGETS:
        names = ["spin z", "turn z", "scale", "opacity"] + names  # drawn facing the screen
        if kind in ("Counter", "Bar", "Gauge", "Chart", "Shader"):
            names.insert(0, "value")
        if kind == "Text":
            return names + ["color", "text"]
    else:
        names = [m + " " + a for m in ("spin", "turn") for a in "zxy"] + ["scale", "opacity"] + names
        if kind in SHAPES:
            names.append("emission")
    return names if kind == "Image" else names + ["color"]


def keyed(kind):
    """Properties that a keyframe can set."""
    return [name for name in properties_for(kind) if not name.startswith("spin") and name not in ("value", "text")]


def neutral(obj, prop):
    """Value of a property that a keyframe leaves out."""
    if prop == "emission":
        return obj["emission"]
    return 100 if prop in ("scale", "opacity", "power") else 0


def pose(entry, obj, at):
    """Values between two keyframes. Before the first and after the last, they stay still."""
    keys = entry["keys"]
    after = next((i for i, key in enumerate(keys) if key["at"] > at), len(keys))
    first, second = keys[max(0, after - 1)], keys[min(after, len(keys) - 1)]
    span = second["at"] - first["at"]
    part = EASES[entry["ease"]]((at - first["at"]) / span) if span else 0
    values = {}
    for prop in dict.fromkeys(name for key in keys for name in key if name != "at"):
        a, b = (key.get(prop, neutral(obj, prop)) for key in (first, second))
        low, high = PROPERTIES[prop][0]
        values[prop] = max(low, min(high, a + (b - a) * part))
    return values


def clock(entry):
    return entry["sync"] or entry["id"]


def moment(entry, at):
    """Seconds on the clock of an animation when it first reaches this part of its keyframes."""
    return entry["delay"] + entry["duration"] * (100 - at if entry["direction"] == "Backward" else at) / 100


def choices(kind, source):
    """A text reading only fills a Text object. A number drives everything else."""
    return [name for name in properties_for(kind) if (name == "text") == metrics.is_text(source)]


def animation(kind, target):
    entry = dict(id=uuid.uuid4().hex, target=target, kind=kind, axis="z", speed=20, amount=10,
                 low=0, high=100, duration=3, repeat=0, color="#ffb356", cx=0, cy=0, cz=0, **EXTRAS)
    return deepcopy({**entry, **PRESETS[kind]})


def binding(source, target, prop):
    if metrics.is_text(source):
        low, high = 0, 1
    else:
        low, high = metrics.METRICS[metrics.split(source)[0]][2:]
    out = (low, high) if prop == "value" else PROPERTIES[prop][1]
    return dict(id=uuid.uuid4().hex, target=target, source=source, property=prop,
                in_low=low, in_high=high, out_low=out[0], out_high=out[1],
                smooth=0 if source.startswith("time.") or prop == "text" else 0.8, fallback=None, color="#ff6d5a")


def within(value, low, high):
    check(type(value) in (float, int) and low <= value <= high)


def levels(kind):
    return (1, 500) if kind == "Resize" else (0, 100)


def validate(animations, bindings, objects):
    kinds = {obj["id"]: obj["kind"] for obj in objects}
    ids = set()
    for entries in (animations, bindings):
        check(isinstance(entries, list) and len(entries) <= MAX_ENTRIES)
    fields, links = animation("Spin", "").keys(), binding("cpu.load", "", "scale").keys()
    for entry in animations + bindings:
        check(isinstance(entry, dict) and entry.keys() in (fields, links))
        valid_id(entry["id"])
        check(entry["id"] not in ids)
        ids.add(entry["id"])
        check(isinstance(entry["target"], str) and entry["target"] in kinds)
        check(isinstance(entry["color"], str) and re.fullmatch("#[0-9a-fA-F]{6}", entry["color"]))
    for entry in animations:
        check(entry.keys() == fields and entry["kind"] in presets_for(kinds[entry["target"]]))
        check(entry["axis"] in ("x", "y", "z"))
        for key, limits in RANGES.items():
            within(entry[key], *limits)
        for key in ("low", "high"):
            within(entry[key], *levels(entry["kind"]))
        check(type(entry["repeat"]) is int and 0 <= entry["repeat"] <= 1000)
        check(entry["direction"] in DIRECTIONS and entry["ease"] in tuple(EASES))
        if entry["sync"] != "":
            valid_id(entry["sync"])
        validate_keys(entry, kinds[entry["target"]])
    for entry in bindings:
        check(entry.keys() == links and metrics.valid(entry["source"]))
        check(entry["property"] in choices(kinds[entry["target"]], entry["source"]))
        for key in ("in_low", "in_high"):
            within(entry[key], -1_000_000, 1_000_000)
        check(entry["in_low"] < entry["in_high"])
        limits = PROPERTIES[entry["property"]][0]
        for key in ("out_low", "out_high"):
            within(entry[key], *limits)
        within(entry["smooth"], 0, 10)
        if entry["fallback"] is not None:
            check(entry["property"] != "text")
            within(entry["fallback"], *limits)


def validate_keys(entry, kind):
    keys = entry["keys"]
    check(isinstance(keys, list))
    if entry["kind"] != "Keyframes":
        check(not keys)
        return
    check(MIN_KEYS <= len(keys) <= MAX_KEYS)
    allowed, last = {"at", *keyed(kind)}, -1
    for key in keys:
        check(isinstance(key, dict) and "at" in key and key.keys() <= allowed)
        within(key["at"], 0, 100)
        check(key["at"] > last)
        last = key["at"]
        for prop in key.keys() - {"at"}:
            within(key[prop], *PROPERTIES[prop][0])


def pack(entry):
    """An animation without the settings that keep their usual value."""
    return {key: value for key, value in entry.items() if key not in EXTRAS or value != EXTRAS[key]}


def unpack(entries):
    check(isinstance(entries, list) and all(isinstance(entry, dict) for entry in entries))
    return [{**entry, **{key: deepcopy(value) for key, value in EXTRAS.items() if key not in entry}}
            for entry in entries]


def output(link, reading):
    """Linear mapping. Readings outside the input range stay at its ends."""
    if reading is None:
        return link["fallback"]
    part = (reading - link["in_low"]) / (link["in_high"] - link["in_low"])
    return link["out_low"] + max(0, min(1, part)) * (link["out_high"] - link["out_low"])


def mix(first, second, part):
    part = max(0, min(1, part))
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (first, second))
    return "#" + "".join(f"{round(x + (y - x) * part):02x}" for x, y in zip(a, b))


class Motion:
    """Playback state is private to a viewport and never stored in the project."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.elapsed = {}
        self.current = {}
        self.angles = {}
        self.history = {}
        self.moving = False

    def step(self, scene, dt, readings):
        """readings maps a binding id to a number, or to None for a missing sensor.

        A binding without an entry has not been sampled yet and has no effect."""
        rows = {obj["id"]: (obj, {}) for obj in scene["objects"]}
        self.moving = False
        for uid in {clock(entry) for entry in scene["animations"]}:
            self.elapsed[uid] = self.elapsed.get(uid, -dt) + dt
        for entry in scene["animations"]:
            self.animate(entry, *rows[entry["target"]], self.elapsed[clock(entry)])
        for link in scene["bindings"]:
            if link["id"] in readings:
                self.drive(link, *rows[link["target"]], readings[link["id"]], dt)
        live = {clock(entry) for entry in scene["animations"]} | {link["id"] for link in scene["bindings"]}
        for memory in (self.elapsed, self.current, self.angles, self.history):
            for uid in memory.keys() - live:
                del memory[uid]
        return [frame for _, frame in rows.values()]

    def still(self, scene, dt, readings):
        """Current values without movement: no animation, rotation speed or transition."""
        self.current.clear()
        links = [link for link in scene["bindings"] if not link["property"].startswith("spin")]
        return self.step({**scene, "animations": [], "bindings": links}, dt, readings)

    @staticmethod
    def animate(entry, obj, frame, elapsed):
        kind = entry["kind"]
        speed = entry["speed"]
        rate = abs(speed) / 60 if "speed" in ANIMATIONS[kind] else 1 / entry["duration"]
        turns = max(0, elapsed - entry["delay"]) * rate
        if entry["repeat"] and turns >= entry["repeat"]:
            cycle, part = entry["repeat"] - 1, 1  # the last repetition stays at its end
        else:
            cycle, part = divmod(turns, 1)
        if entry["direction"] == "Backward" or entry["direction"] == "Alternate" and cycle % 2:
            part = 1 - part
        ease = EASES[entry["ease"]]
        angle = math.tau * ease(part) * (-1 if speed < 0 else 1)
        if entry["ease"] == "Usual":
            wave = (1 - math.cos(math.tau * part)) / 2
        else:
            wave = ease(1 - abs(2 * part - 1))
        level = entry["low"] + (entry["high"] - entry["low"]) * (ease(part) if kind == "Fade in" else wave)
        bottom, top = levels(kind)
        level = max(bottom, min(top, level))

        def shift(key, value):
            frame[key] = frame.get(key, 0) + value

        if kind == "Spin":
            shift("r" + entry["axis"], math.degrees(angle) % 360)
        elif kind == "Pulse":
            frame["k"] = frame.get("k", 1) * max(0.01, 1 + entry["amount"] / 100 * math.sin(angle))
        elif kind == "Float":
            shift("y", entry["amount"] * math.sin(angle))
        elif kind == "Orbit":
            a, b = {"x": "yz", "y": "zx", "z": "xy"}[entry["axis"]]
            for key in "xyz":
                shift(key, entry["c" + key])
            radius, right, up = entry["amount"], -entry["c" + a], -entry["c" + b]
            if abs(math.hypot(right, up) - radius) <= radius / 100:
                angle += math.atan2(up, right)  # the object already stands on its circle: start from there
            shift(a, radius * math.cos(angle))
            shift(b, radius * math.sin(angle))
        elif kind == "Color change":
            frame["color"] = mix(obj["color"], entry["color"], wave)
        elif kind == "Glow":
            if obj["kind"] == "Light":
                frame["power"] = level / 100
            else:
                frame["emission"] = level
        elif kind == "Resize":
            frame["k"] = frame.get("k", 1) * level / 100
        elif kind == "Fade in":
            frame["fade"] = frame.get("fade", 1) * level / 100
        elif kind == "Keyframes":
            for prop, value in pose(entry, obj, 100 * part).items():
                Motion.put(obj, frame, prop, value, entry["color"])

    @staticmethod
    def put(obj, frame, prop, value, color):
        """Add the value of one property to the changes of its object."""
        if prop.startswith("turn"):
            axis = "r" + prop[-1]
            frame[axis] = frame.get(axis, 0) + value
        elif prop.startswith("move"):
            frame[prop[-1]] = frame.get(prop[-1], 0) + value
        elif prop == "scale":
            frame["k"] = frame.get("k", 1) * value / 100
        elif prop == "opacity":
            frame["fade"] = frame.get("fade", 1) * value / 100
        elif prop == "power":
            frame["power"] = value / 100
        elif prop == "emission":
            frame["emission"] = value
        elif prop == "color":
            frame["color"] = mix(obj["color"], color, value / 100)

    def drive(self, link, obj, frame, reading, dt):
        uid, prop = link["id"], link["property"]
        if prop == "text":
            frame.update({"missing": True} if reading is None else {"text": reading})
            return
        value = output(link, reading)
        if value is None:
            self.current.pop(uid, None)
            if prop == "value":
                frame["missing"] = True
            elif prop.startswith("spin"):
                axis = "r" + prop[-1]
                frame[axis] = frame.get(axis, 0) + self.angles.get(uid, 0)
            return
        last = self.current.get(uid, value)
        if link["smooth"]:
            target, value = value, last + (value - last) * (1 - math.exp(-dt / link["smooth"]))
            if abs(target - value) > abs(link["out_high"] - link["out_low"]) / 200:
                self.moving = True
            else:
                value = target
        self.current[uid] = value
        if prop.startswith("spin"):
            self.angles[uid] = (self.angles.get(uid, 0) + value * 6 * dt) % 360
            prop, value = "turn " + prop[-1], self.angles[uid]
        if prop != "value":
            self.put(obj, frame, prop, value, link["color"])
        elif obj["kind"] == "Chart":
            frame["text"] = self.chart(link, value, dt)
        else:
            frame["value"] = round(value, 1 if abs(link["out_high"] - link["out_low"]) < 20 else None)

    def chart(self, link, value, dt):
        """One column per second, scaled to the output range."""
        low, high = sorted((link["out_low"], link["out_high"]))
        height = round(100 * (value - low) / (high - low)) if high > low else 0
        age, columns = self.history.get(link["id"], (1, []))
        age += dt
        if age >= 1:
            count = min(int(age), HISTORY)  # readings are less frequent on battery
            age, columns = age % 1, (columns + [height] * count)[-HISTORY:]
        self.history[link["id"]] = (age, columns)
        return ",".join(map(str, [0] * (HISTORY - len(columns)) + columns))
