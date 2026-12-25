"""Ready-made parts of a dashboard: palettes, linked blocks and complete layouts."""

import uuid
from collections import Counter
from contextlib import contextmanager
from typing import NamedTuple

import actions
import metrics
import motion
import scene_store as store
from language import tr


class Palette(NamedTuple):
    background: str
    surface: str
    ink: str
    muted: str
    accents: tuple


# Every color of a palette is different, so a scene can go from one to another and back.
PALETTES = {
    "Night": Palette("#0f1b24", "#1c2d38", "#e4f9fa", "#9ab3bd", ("#58e3cf", "#ffb356", "#7abaff", "#ff8470")),
    "Graphite": Palette("#141518", "#25272c", "#f3f4f6", "#a5aab4", ("#ff9f43", "#5fd394", "#62b3ff", "#f7717a")),
    "Ocean": Palette("#071a33", "#0f2c50", "#e8f2ff", "#93b1d6", ("#3fc1ff", "#6ff0d2", "#b79bff", "#ff8fa3")),
    "Forest": Palette("#101c14", "#1d3024", "#eef7e9", "#9fb9a2", ("#8fdc6a", "#f2c14e", "#66d1b2", "#f08a5d")),
    "Sunset": Palette("#24121f", "#3b1f33", "#fff0ea", "#d0a6b4", ("#ff8a5c", "#ffd166", "#ff6f9c", "#b18cff")),
    "Violet": Palette("#17122b", "#282046", "#f1edff", "#ada3d3", ("#b794ff", "#6ee7f9", "#ff8fd0", "#ffd27a")),
    "Terminal": Palette("#030a05", "#0c1d11", "#b9ffc4", "#6fbf7f", ("#3dff6e", "#c8ff4d", "#43ffc9", "#ffcf4a")),
    "Paper": Palette("#f1f3f4", "#ffffff", "#1c2a30", "#55666e", ("#00796b", "#b25000", "#1f63c4", "#c03540")),
    "Luna": Palette("#ece9d8", "#fbfaf4", "#10203c", "#525c6c", ("#1d7526", "#245edb", "#a0440d", "#b22a2a")),
    "Aero": Palette("#0d2b45", "#1b4564", "#f2faff", "#a9cbe2", ("#6fdc6a", "#5cc0f8", "#ffcf4d", "#ff9c8f")),
    "Synthwave": Palette("#150a2e", "#2a1452", "#ffe9ff", "#c29be0", ("#ff5cb1", "#2de2f5", "#ffd84a", "#ab80ff")),
    "Crystal display": Palette("#a3b48e", "#b3c39e", "#182012", "#36432b", ("#26331c", "#34431a", "#1d3d37", "#4c2419")),
}
DEFAULT = "Night"
MADE = {}  # palettes of pictures used since the start, by background
LETTERS = ("Text", "Clock", "Date", "Counter")
# Sources of each block. The first one tells whether this computer can feed it.
BLOCKS = {
    "Clock": (),
    "Processor": ("cpu.load", "cpu.temp"),
    "Memory": ("memory.used", "memory.free"),
    "Disk": ("disk.used", "disk.free"),
    "Network": ("net.down", "net.up"),
    "Battery": ("battery.charge", "battery.time"),
    "Programs": ("process.cpu:1", "process.cpu:2", "process.cpu:3"),
    "Weather": ("weather.temp", "weather.sky", "weather.icon", "weather.city"),
    "Music": ("media.title", "media.artist", "media.progress"),
}
LAYOUTS = ("Tiles", "Column", "Banner", "Minimal")
MAIN = {"Tiles": "Gauge", "Column": "Bar", "Banner": "Gauge"}  # widget that shows most measurements of a layout
# A counter shows the whole reading, a dial only its usual range.
WHOLE = {"KiB/s": (0, 1_000_000), "MiB/s": (0, 100_000), "°C": (-50, 200), "rpm": (0, 100_000), "km/h": (0, 500), "W": (0, 2000)}
OPEN = {"uptime": (0, 100_000), "process.count": (0, 100_000), "cpu.average": (0, 1000), "system.failed": (0, 1000),
        "system.updates": (0, 10_000)}
GAP, MARGIN = 6, 8
TITLE_SPEED = 18  # of a long song title, in scene units per second
TILE, WIDE, ROW = (112, 96), (230, 58), (156, 36)


def current(scene):
    """The palette in use, recognized by its background."""
    return next((name for name, palette in PALETTES.items() if palette.background == scene["background"]), None)


def named(palette):
    """A palette, or the usual one with this name."""
    if isinstance(palette, str):
        return PALETTES[palette]
    MADE[palette.background] = palette
    return palette


def linear(value):
    """Light of a color part between 0 and 1."""
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def luminance(color):
    red, green, blue = (linear(int(color[i:i + 2], 16) / 255) for i in (1, 3, 5))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(a, b):
    """From 1, invisible, to 21, black on white. A small text needs 4.5."""
    low, high = sorted((luminance(a), luminance(b)))
    return (high + 0.05) / (low + 0.05)


def seen(scene):
    """The palette of a scene, or one made of its own colors when it is no usual one."""
    name, background = current(scene), scene["background"]
    usual = PALETTES[name or (DEFAULT if luminance(background) < 0.18 else "Paper")]
    if name or background in MADE:
        return MADE.get(background, usual)
    cards, letters, others = Counter(), Counter(), Counter()
    for obj in scene["objects"]:
        if not obj["original"] and not obj["texture"]:
            found = cards if obj["kind"] == "Card" else letters if obj["kind"] in LETTERS else others
            found[obj["color"]] += 1
    surface = next((color for color, _ in cards.most_common(1)), usual.surface)
    letters = sorted((color for color, _ in letters.most_common() if color not in others), key=lambda color: -contrast(color, surface))
    ink = letters[0] if letters else usual.ink
    muted = next((color for color in letters if contrast(color, surface) < 0.8 * contrast(ink, surface)), usual.muted)
    free = [color for color, _ in others.most_common() if color not in (background, surface, ink, muted)]
    accents = [*free[:4], *(color for color in usual.accents if color not in free)][:4]
    return Palette(background, surface, ink, muted, tuple(accents))


def roles(palette):
    return [palette.background, palette.surface, palette.ink, palette.muted, *palette.accents]


def paint(scene, palette):
    """Give every object a color of the palette. Textures and original models keep theirs."""
    new, old = named(palette), seen(scene)
    known = dict(zip(roles(old), roles(new)))
    others = {}

    def accent(color):
        return new.accents[others.setdefault(color, len(others)) % len(new.accents)]

    def pick(obj):
        color = obj["color"]
        if color in known:
            return known[color]
        if obj["kind"] == "Card":
            return new.surface
        return new.ink if obj["kind"] in (*LETTERS, "Dial") else accent(color)

    for obj in scene["objects"]:
        if not obj["original"] and not obj["texture"]:
            obj["color"] = pick(obj)
    for entry in scene["animations"] + scene["bindings"]:
        if entry.get("property") == "color" or entry.get("kind") == "Color change":
            entry["color"] = known.get(entry["color"], new.accents[3])
    scene["background"] = new.background


class Maker:
    """Collect the objects and links of one group, around its center."""

    def __init__(self, palette, sampler=None, missing=(), looks=None):
        """looks gives the style of the bars, gauges and charts that do not set their own."""
        self.palette, self.sampler, self.missing, self.looks = palette, sampler, missing, looks or {}
        self.objects, self.bindings = [], []
        self.group = uuid.uuid4().hex
        self.action = ""

    @contextmanager
    def click(self, action):
        """The objects added inside are one button of the desktop."""
        self.action, before = action, self.action
        yield
        self.action = before

    def add(self, kind, x, y, width, height, color, **values):
        """width and height are the space on screen, in scene units."""
        base = store.extent(kind)
        if self.looks.get(kind):
            values.setdefault("style", self.looks[kind])
        obj = store.item(kind, x=round(x, 2), y=round(y, 2), z=0, sx=round(width / base[0], 3),
                         sy=round(height / base[1], 3), color=color, group=self.group, **{"action": self.action, **values})
        self.objects.append(obj)
        return obj

    def link(self, obj, source, prop="value"):
        self.bindings.append(link(self.sampler, source, obj["id"], prop))
        self.bindings[-1]["smooth"] = 0  # drawn once for each reading, to spare the battery

    def label(self, text, x, y, width, height=9, align="center"):
        return self.add("Text", x, y, width, height, self.palette.muted, text=text[:120], name=text[:120], align=align)

    def reading(self, source, x, y, width, height, align="center", color=None, suffix="", **values):
        if source in self.missing:
            return
        text = metrics.is_text(source)
        obj = self.add("Text" if text else "Counter", x, y, width, height, color or self.palette.ink, align=align,
                       name=metrics.label(source)[:120],
                       text="…" if text else unit_text(source) + suffix, **values)
        self.link(obj, source, "text" if text else "value")
        name, entry = metrics.split(source)[0], self.bindings[-1]
        limits = OPEN.get(name) or WHOLE.get(metrics.unit(source))
        if limits:
            entry["in_low"], entry["in_high"] = entry["out_low"], entry["out_high"] = limits

    def trace(self, source, x, y, width, height):
        """The last readings of a speed. Its range suits an ordinary use, not the fastest link."""
        self.link(self.add("Chart", x, y, width, height, self.palette.accents[2], name=metrics.label(source)[:120]), source)
        self.bindings[-1].update(dict.fromkeys(("in_high", "out_high"), 512 if metrics.unit(source) == "KiB/s" else 50))

    def buttons(self, x, y, size, step):
        """Previous track, play or pause, next track."""
        for i, (name, sign) in enumerate((("previous", "◀◀"), ("play", "▶"), ("next", "▶▶"))):
            with self.click("media:" + name):
                self.add("Text", x + step * (i - 1), y, step * 0.9, size, self.palette.ink, text=sign, name=actions.label("media:" + name))

    def card(self, name, size):
        self.add("Card", 0, 0, *size, self.palette.surface, name=name)

    @property
    def parts(self):
        return self.objects, self.bindings


def unit_text(source):
    unit = tr(metrics.unit(source))
    return unit if unit in ("", "%") else " " + unit


def link(sampler, source, target, prop):
    """A new link, with the input range of this computer when it is known."""
    entry = motion.binding(source, target, prop)
    top = sampler.top(source) if sampler else None
    if top:
        entry["in_high"] = top
        if prop == "value":
            entry["out_high"] = top
    return entry


def tile(name, make, clock=WIDE):
    """A card with a dial. The clock takes the width of two cards."""
    accents, ink = make.palette.accents, make.palette.ink
    title, sources = tr(name), BLOCKS[name]
    make.card(title, clock if name == "Clock" else TILE)
    if name == "Clock":
        make.add("Clock", 0, 7, 140, 34, ink)
        make.add("Date", 0, -18, 120, 11, make.palette.muted)
        return clock
    make.label(title, 0, 38, 100)
    if name == "Network":
        make.trace(sources[0], 0, 11, 96, 30)
        make.reading("net.down", 0, -18, 100, 11, suffix=" ↓")
        make.reading("net.up", 0, -34, 100, 11, suffix=" ↑")
    elif name == "Programs":
        for i, source in enumerate(sources):
            make.reading(source, 0, 16 - 21 * i, 104, 10.5)
    elif name == "Weather":
        make.reading("weather.icon", -28, 8, 40, 32, color=accents[1])
        make.reading("weather.temp", 22, 9, 62, 19)
        make.reading("weather.sky", 0, -18, 100, 11)
        make.reading("weather.city", 0, -35, 100, 9.5, color=make.palette.muted)
    elif name == "Music":
        make.reading("media.title", 0, 12, 100, 13, scroll=TITLE_SPEED)
        make.reading("media.artist", 0, -5, 100, 10.5, color=make.palette.muted)
        make.link(make.add("Bar", 0, -19, 96, 5, accents[2]), "media.progress")
        make.buttons(0, -34, 11, 26)
    else:
        color = accents[("Processor", "Memory", "Disk", "Battery").index(name)]
        make.link(make.add("Gauge", 0, 2, 56, 56, color, text="%"), sources[0])
        make.reading(sources[1], 0, -38, 96, 10)
    return TILE


def strip(name, make):
    """Every card of a banner has the same height."""
    return tile(name, make, (WIDE[0], TILE[1]))


def line(name, make):
    """A low card for a column: title, value and bar."""
    accents, ink = make.palette.accents, make.palette.ink
    title, sources = tr(name), BLOCKS[name]
    size = {"Clock": (156, 46), "Network": (156, 56), "Programs": (156, 62), "Weather": (156, 46), "Music": (156, 70)}.get(name, ROW)
    top, wide = size[1] / 2 - 11, ROW[0] - 16
    make.card(title, size)
    if name == "Clock":
        make.add("Clock", 0, 5, 96, 26, ink)
        make.add("Date", 0, -14, 96, 9, make.palette.muted)
        return size
    make.label(title, -wide / 4, top, wide / 2, 9.5, "left")
    if name == "Network":
        make.reading("net.down", wide / 4, top, wide / 2, 9.5, "right", suffix=" ↓")
        make.reading("net.up", wide / 4, top - 12, wide / 2, 9.5, "right", suffix=" ↑")
        make.trace(sources[0], 0, -16, wide, 14)
    elif name == "Programs":
        for i, source in enumerate(sources):
            make.reading(source, 0, top - 13.5 * (i + 1), wide, 9.5, "left")
    elif name == "Weather":
        make.reading("weather.temp", wide / 4, top, wide / 2, 11, "right")
        make.reading("weather.icon", -wide / 2 + 9, -8, 18, 17, color=accents[1])
        make.reading("weather.sky", 11, -8, wide - 22, 10, "left")
    elif name == "Music":
        make.reading("media.title", 0, top - 13, wide, 10.5, "left", scroll=TITLE_SPEED)
        make.reading("media.artist", wide / 4, top, wide / 2, 9.5, "right", make.palette.muted)
        make.link(make.add("Bar", 0, -9, wide, 5, accents[2]), "media.progress")
        make.buttons(0, -24, 10.5, 28)
    else:
        color = accents[("Processor", "Memory", "Disk", "Battery").index(name)]
        make.reading(sources[0], wide / 4, top, wide / 2, 9.5, "right")
        make.link(make.add("Bar", 0, -9, wide, 5, color), sources[0])
    return size


def plain(name, make):
    """Large figures without a card."""
    title, sources = tr(name), BLOCKS[name]
    if name == "Clock":
        make.add("Clock", 0, 10, 220, 56, make.palette.ink)
        make.add("Date", 0, -30, 200, 13, make.palette.muted)
        return 230, 92
    wordy = name in ("Programs", "Music")
    if wordy:
        make.reading(sources[0], 0, 7, 104, 13)
    else:
        make.reading(sources[0], 0, 8, 72, 18, color=make.palette.accents[0])
    make.label(title, 0, -9, 104 if wordy else 72, 9)
    return (110 if wordy else 76), 36


STYLES = {"Tiles": tile, "Banner": strip, "Column": line, "Minimal": plain}


def block(name, style="Tiles", palette=DEFAULT, sampler=None, missing=(), looks=None):
    """Objects, links and size of one linked block."""
    make = Maker(named(palette), sampler, missing, looks)
    size = STYLES[style](name, make)
    return *make.parts, size


def widget(source, palette=DEFAULT, sampler=None):
    """The widget that suits a measurement, with its name."""
    make = Maker(named(palette), sampler)
    name, unit = metrics.split(source)[0], metrics.unit(source)
    title = metrics.label(source)
    accents = make.palette.accents
    if unit in ("%", "°C"):
        color = accents[3] if unit == "°C" else accents[0]
        make.link(make.add("Gauge", 0, 7, 52, 52, color, text=unit_text(source), name=title[:120]), source)
        make.label(title, 0, -27, 90)
        return *make.parts, (90, 68)
    if name in ("net.down", "net.up", "disk.read", "disk.write"):
        make.trace(source, 0, 9, 90, 26)
        make.reading(source, 0, -12, 90, 11)
        make.label(title, 0, -25, 90)
        return *make.parts, (90, 60)
    make.reading(source, 0, 6, 110, 16)
    make.label(title, 0, -9, 110)
    return *make.parts, (110, 32)


def shift(objects, x, y):
    for obj in objects:
        obj["x"], obj["y"] = round(obj["x"] + x, 2), round(obj["y"] + y, 2)


def rows_of(items, count):
    return [items[i:i + count] for i in range(0, len(items), count)]


def arrange(layout, names):
    """Rows of block names. Each layout reads from top to bottom."""
    small = [name for name in names if name != "Clock"]
    clock = [["Clock"]] if "Clock" in names else []
    if layout == "Column":
        return [[name] for name in names]
    if layout == "Banner":
        return [list(names)]
    return clock + rows_of(small, 2 if layout == "Tiles" else 3)


def sized(*sides):
    """Window around a content, in pixels."""
    low, high = store.SIDES
    return [max(low, min(high, round((side + 2 * MARGIN) * store.PIXELS))) for side in sides]


def dashboard(layout, palette, font, names, sampler=None, missing=(), looks=None):
    """A complete flat scene, with a window that fits its content."""
    scene = store.empty()
    scene.update(background=named(palette).background, font=font)
    names = [name for name in BLOCKS if name in names]
    lines = []
    for row in arrange(layout, names):
        cells = [block(name, layout, palette, sampler, missing, looks) for name in row]
        lines.append((cells, sum(c[2][0] for c in cells) + GAP * (len(cells) - 1), max(c[2][1] for c in cells)))
    width = max((wide for _, wide, _ in lines), default=100)
    height = sum(high for *_, high in lines) + GAP * max(0, len(lines) - 1)
    y = height / 2
    for cells, wide, high in lines:
        x = -wide / 2
        for objects, bindings, (w, _) in cells:
            shift(objects, x + w / 2, y - high / 2)
            scene["objects"] += objects
            scene["bindings"] += bindings
            x += w + GAP
        y -= high + GAP
    scene["size"] = sized(width, height)
    return scene


def is_flat(scene):
    """Only widgets, seen from the front."""
    camera = scene["camera"]
    return bool(scene["objects"]) and camera["yaw"] == camera["pitch"] == 0 and all(
        obj["kind"] in store.WIDGETS and obj["z"] == 0 for obj in scene["objects"])


def free_spot(scene, size):
    """The first place from the top left where a block hides nothing, or None."""
    wide, high = store.view(scene)
    taken = store.boxes(scene["objects"])
    left, top = size[0] / 2 - wide / 2 + 5, high / 2 - size[1] / 2 - 5
    # Along the edges of the window and right after each block.
    columns = {left} | {c + GAP + size[0] / 2 for _, _, c, _ in taken}
    lines = {top} | {b - GAP - size[1] / 2 for _, b, _, _ in taken}
    for y in sorted((y for y in lines if -top <= y <= top), reverse=True):
        for x in sorted(x for x in columns if left <= x <= -left):
            if all(abs(x - (a + c) / 2) >= (size[0] + c - a) / 2 or abs(y - (b + d) / 2) >= (size[1] + d - b) / 2
                   for a, b, c, d in taken):
                return x, y
    return None


def bounds(scene):
    found = store.boxes(scene["objects"])
    return [f(b[i] for b in found) for i, f in enumerate((min, min, max, max))] if found else None


def fit(scene):
    """Center the objects and give the desktop window their size."""
    edges = bounds(scene)
    if edges:
        left, bottom, right, top = edges
        shift(scene["objects"], -(left + right) / 2, -(bottom + top) / 2)
        scene["size"] = sized(right - left, top - bottom)
        scene["camera"].update(panX=0, panY=0)


def fitted(scene, wide=False):
    """The same scene once its window fits. wide keeps the width."""
    width = scene["size"][0]
    fit(scene)
    if wide:
        scene["size"][0] = width
    return scene
