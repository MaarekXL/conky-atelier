"""The twelve models of the gallery. Each one adapts to what this computer can measure."""

from math import cos, radians, sin, tau
from typing import NamedTuple

import blocks
import forms
import metrics
import motion
import scene_store as store
from language import tr

LICENSE = "Template supplied with Conky Atelier. You may use, modify and share it freely."


class Kit(blocks.Maker):
    """Objects, links and animations of a scene under construction. Coordinates start at its center."""

    def __init__(self, assets, sampler, palette, size, font="Sans"):
        super().__init__(blocks.PALETTES[palette], sampler)
        self.assets = assets
        self.known = {}
        self.scene = store.empty()
        self.scene.update(background=self.palette.background, font=font, size=list(size))
        self.wide, self.high = store.view(self.scene)
        self.group = ""
        self.front = []

    def add(self, kind, x, y, width, height, color, **values):
        self.front.append(super().add(kind, x, y, width, height, color, **values))
        return self.front[-1]

    def has(self, source):
        """Whether this computer gives the measurement. A rate needs two readings, so its device is enough."""
        if source not in self.known:
            name = metrics.split(source)[0]
            if self.sampler is None:
                self.known[source] = True
            elif name in metrics.COUNTERS:
                self.known[source] = self.sampler.counts(name)
                self.sampler.prime([source])
            else:
                self.known[source] = self.sampler.sample([source])[source] is not None
        return self.known[source]

    def programs(self, count):
        """The most active programs, or facts about the system where programs cannot be read."""
        found = [f"process.cpu:{rank}" for rank in range(1, count + 1)]
        if not self.has(found[0]):
            found = [source for source in ("system.name", "system.kernel", "system.host") if self.has(source)]
        return found[:count]

    def first(self, *sources):
        return next((source for source in sources if self.has(source)), None)

    def solid(self, kind, finish="Plastic", color=None, **values):
        """A 3D object. s is a common scale."""
        size = values.pop("s", None)
        obj = store.item(kind, **({} if size is None else dict(sx=size, sy=size, sz=size)))
        store.finish(obj, finish)
        obj.update(values, **({"color": color} if color else {}))
        self.objects.append(obj)
        return obj

    def form(self, points, finish, color=None, **values):
        name, unit = forms.model(self.assets, points)
        return self.solid("Model", finish, color, model=name, s=round(unit, 5), **values)

    def shine(self, kind, color, level=95, **values):
        """A shape that gives its own color: the lights of the scene hardly change it."""
        looks = dict(metal=100, rough=100, reflection=0, emission=level, shadow=False, **values)
        return (self.solid if isinstance(kind, str) else self.form)(kind, "Neon", color, **looks)

    def picture(self, texture, x, y, width, height, **values):
        return self.add("Image", x, y, width, height, "#ffffff", texture=texture, **values)

    def move(self, obj, kind, **values):
        self.scene["animations"].append({**motion.animation(kind, obj["id"]), **values})

    def drive(self, obj, source, prop, low, high, limits=None, smooth=0.6, fallback=None, color=None):
        """Link a movement or a color. fallback keeps a missing sensor from looking broken."""
        entry = blocks.link(self.sampler, source, obj["id"], prop)
        entry.update(out_low=low, out_high=high, smooth=smooth, fallback=fallback)
        if limits:
            entry["in_low"], entry["in_high"] = limits
        if color:
            entry["color"] = color
        self.bindings.append(entry)

    def line(self, x, y, width, height=0.6, color=None):
        return self.add("Card", x, y, width, height, color or self.palette.surface, name=tr("Line"))

    def gauge(self, source, x, y, side, color):
        self.link(self.add("Gauge", x, y, side, side, color, text=blocks.unit_text(source),
                           name=metrics.label(source)[:120]), source)

    def bar(self, source, x, y, width, height, color):
        self.link(self.add("Bar", x, y, width, height, color, name=metrics.label(source)[:120]), source)

    def graph(self, source, x, y, width, height, color, top=None):
        self.link(self.add("Chart", x, y, width, height, color, name=metrics.label(source)[:120]), source)
        if top:
            self.bindings[-1].update(in_high=top, out_high=top)

    def done(self, **camera):
        self.scene["objects"] = self.objects
        self.scene["bindings"] = self.bindings
        self.scene["camera"].update(camera)
        self.face(self.scene["camera"])
        return self.scene

    def face(self, camera):
        """Place the objects of the front layer in the plane that faces a turned camera."""
        yaw, pitch, zoom = radians(camera["yaw"]), radians(camera["pitch"]), camera["zoom"]
        for obj in self.front:
            x, y = camera["panX"] + obj["x"] / zoom, camera["panY"] + obj["y"] / zoom
            up, back = y * cos(pitch), y * sin(pitch)
            obj.update(x=round(x * cos(yaw) + back * sin(yaw), 2), y=round(up, 2), z=round(back * cos(yaw) - x * sin(yaw), 2),
                       sx=round(obj["sx"] / zoom, 3), sy=round(obj["sy"] / zoom, 3))


def title(source):
    """A short name, as on the cards of the assistant."""
    name = metrics.split(source)[0]
    return tr({"cpu.load": "Processor", "memory.used": "Memory", "disk.used": "Disk", "battery.charge": "Battery",
               "cpu.temp": "Temperature", "memory.swap": "Swap", "gpu.load": "Graphics", "gpu.active": "Graphics",
               "wifi.signal": "Wi-Fi", "net.down": "Download", "net.up": "Upload", "disk.read": "Disk read",
               "disk.write": "Disk write"}[name])


def graphics(kit):
    return kit.first("gpu.load", "gpu.active")


def rates(kit):
    """Speeds shown by the graphs, with a range for an ordinary use."""
    return [(source, top) for source, top in (("net.down", 1024), ("net.up", 512), ("disk.read", 100), ("disk.write", 50))
            if kit.has(source)]


# --- 2D -----------------------------------------------------------------------------------------------------------

def minimal(assets, sampler=None):
    kit = Kit(assets, sampler, "Graphite", (760, 330), "Thin")
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    left = -kit.wide / 2 + 18
    kit.add("Card", left - 8, 0, 2, 126, accents[0], name=tr("Line"))
    kit.add("Clock", left + 98, 24, 196, 76, ink, align="left")
    kit.add("Date", left + 98, -20, 196, 17, muted, align="left")
    shown = [s for s in ("cpu.load", "memory.used", "disk.used", "battery.charge") if kit.has(s)][:3]
    for i, source in enumerate(shown):
        y = 38 - 38 * i
        kit.reading(source, kit.wide / 2 - 72, y + 5, 108, 23, "right")
        kit.label(title(source), kit.wide / 2 - 72, y - 11, 108, 9.5, "right")
    for source in kit.programs(1):
        kit.reading(source, left + 98, -48, 196, 11, "left", accents[0])
    return kit.done()


def needles(assets, sampler=None):
    kit = Kit(assets, sampler, "Graphite", (980, 440))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    looks = "#0c0d10", "#dfe3ea", "#ff5a4f"
    # A picture close to its size on screen stays sharp.
    faces = {side: [forms.dial(assets, *looks, side, low) for low in (False, True)] for side in (512, 256)}
    hands = {side: forms.needle(assets, accents[0], side) for side in faces}

    def meter(source, x, y, side):
        pixels = 512 if side > 150 else 256
        kit.picture(faces[pixels][source == "battery.charge"], x, y, side, side, name=title(source))
        needle = kit.picture(hands[pixels], x, y, side, side, name=tr("Needle"))
        limits = (30, 110) if source == "cpu.temp" else (0, 100)
        # A positive angle turns to the left.
        kit.drive(needle, source, "turn z", 135, -135, limits, smooth=0.2, fallback=135)
        kit.label(title(source), x, y - side * 0.2, side * 0.6, side * (0.065 if side > 150 else 0.085))
        kit.reading(source, x, y - side * 0.34, side * 0.5, side * (0.125 if side > 150 else 0.14))

    small = [s for s in ("cpu.temp", "battery.charge", graphics(kit), "disk.used", "memory.swap")
             if s and kit.has(s)][:2]
    edge = kit.wide / 2 - 108 if small else 152
    meter("cpu.load", -edge, 0, 196)
    meter("memory.used", edge, 0, 196)
    for source, y in zip(small, (38, -60)):
        meter(source, 0, y, 94)
    kit.add("Clock", 0, 100 if small else 6, 64 if small else 92, 17 if small else 26, ink)
    if not small:
        kit.add("Date", 0, -16, 92, 10, muted)
    return kit.done()


def terminal(assets, sampler=None):
    kit = Kit(assets, sampler, "Terminal", (720, 640), "Monospace")
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    left, right = -kit.wide / 2 + 16, kit.wide / 2 - 16
    y = kit.high / 2 - 20
    line = right - left

    def text(value, x, width, color, high=11, align="left"):
        kit.add("Text", x + width / 2, y, width, high, color, text=value, name=value, align=align)

    def prompt(command):
        text("$ " + command, left, line * 0.66, accents[1])

    if kit.has("system.host"):
        kit.reading("system.host", left + line * 0.33, y, line * 0.66, 13, "left", accents[0])
    kit.add("Clock", right - 40, y, 80, 15, accents[0], align="right")
    y -= 20
    kit.reading("system.name", left + line * 0.33, y, line * 0.66, 10, "left", muted)
    kit.add("Date", right - 45, y, 90, 10, muted, align="right")
    y -= 24
    prompt("sensors --bars")
    for name, source in (("CPU", "cpu.load"), ("MEM", "memory.used"), ("SWP", "memory.swap"), ("DSK", "disk.used"),
                         ("GPU", graphics(kit)), ("BAT", "battery.charge")):
        if source and kit.has(source):
            y -= 17
            text(name, left, 34, ink)
            kit.bar(source, left + 40 + (line - 100) / 2, y, line - 100, 7, accents[0])
            kit.reading(source, right - 24, y, 48, 11, "right")
    y -= 25
    prompt("netstat --live")
    y -= 17
    for x, source, arrow in ((left, "net.down", " ↓"), (left + line / 2, "net.up", " ↑")):
        if kit.has(source):
            kit.reading(source, x + line / 4, y, line / 2, 11, "left", suffix=arrow)
        else:
            text("—", x, line / 2, muted)
    y -= 25
    prompt("top --rows 4" if kit.has("process.cpu:1") else "uname -a")
    for source in kit.programs(4):
        y -= 16
        kit.reading(source, left + line / 2, y, line, 11, "left")
    return blocks.fitted(kit.done(), wide=True)


def sidebar(assets, sampler=None):
    kit = Kit(assets, sampler, "Ocean", (340, 1000))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    left, right = -kit.wide / 2 + 12, kit.wide / 2 - 12
    line, y = right - left, kit.high / 2 - 28

    def section(name, color):
        nonlocal y
        y -= 13
        kit.add("Card", left + 1.5, y, 3, 9, color, name=tr("Line"))
        kit.label(name, left + 7 + line / 4, y, line / 2, 9.5, "left")

    kit.add("Clock", 0, y, line, 34, ink, align="left")
    y -= 24
    kit.add("Date", 0, y, line, 10.5, muted, align="left")
    y -= 14
    section(tr("Processor"), accents[0])
    kit.reading("cpu.load", right - line / 4, y, line / 2, 11, "right")
    y -= 24
    kit.graph("cpu.load", 0, y, line, 30, accents[0])
    y -= 22
    if kit.has("cpu.temp"):
        kit.reading("cpu.temp", left + line / 4, y, line / 2, 9.5, "left", muted)
    if kit.has("cpu.freq"):
        kit.reading("cpu.freq", right - line / 4, y, line / 2, 9.5, "right", muted)
    y -= 7
    for name, source, more, color in (("Memory", "memory.used", "memory.free", accents[1]),
                                      ("Graphics", graphics(kit), "gpu.temp", accents[2]),
                                      ("Disk", "disk.used", "disk.free", accents[2]),
                                      ("Battery", "battery.charge", "battery.power", accents[3])):
        if not source or not kit.has(source):
            continue
        section(tr(name), color)
        kit.reading(source, right - line / 4, y, line / 2, 11, "right")
        y -= 12
        kit.bar(source, 0, y, line, 5, color)
        if kit.has(more):
            y -= 12
            kit.reading(more, right - line / 4, y, line / 2, 9, "right", muted)
        y -= 4
    if kit.has("net.down"):
        section(tr("Network"), accents[0])
        kit.reading("net.down", right - line / 4, y, line / 2, 10, "right", suffix=" ↓")
        y -= 12
        kit.reading("net.up", right - line / 4, y, line / 2, 10, "right", suffix=" ↑")
        y -= 18
        kit.graph("net.down", 0, y, line, 20, accents[0], 1024)
        y -= 14
    section(tr("Programs" if kit.has("process.cpu:1") else "System"), accents[1])
    for source in kit.programs(4):
        y -= 13
        kit.reading(source, 0, y, line, 9.5, "left")
    return blocks.fitted(kit.done(), wide=True)


def streams(assets, sampler=None):
    kit = Kit(assets, sampler, "Night", (980, 520))
    accents = kit.palette.accents
    sources = rates(kit)
    for spare in ("cpu.load", "memory.used", "cpu.temp", "disk.used"):  # a computer without a network
        if len(sources) < 4 and kit.has(spare):
            sources.append((spare, 100))
    gap, columns = 8, 2 if len(sources) > 1 else 1
    rows = (len(sources) + 1) // 2
    wide = (kit.wide - gap * (columns + 1)) / columns
    high = (kit.high - gap * (rows + 1)) / rows
    for i, (source, top) in enumerate(sources):
        x = -kit.wide / 2 + gap + wide / 2 + (i % columns) * (wide + gap)
        y = kit.high / 2 - gap - high / 2 - (i // columns) * (high + gap)
        kit.add("Card", x, y, wide, high, kit.palette.surface, name=title(source))
        kit.label(title(source), x - wide / 4, y + high / 2 - 14, wide / 2 - 18, 11, "left")
        kit.reading(source, x + wide / 4, y + high / 2 - 14, wide / 2 - 18, 15, "right", accents[i])
        kit.graph(source, x, y - 12, wide - 18, high - 42, accents[i], top)
    return kit.done()


def glass(assets, sampler=None):
    kit = Kit(assets, sampler, "Violet", (900, 520))
    ink, accents = kit.palette.ink, kit.palette.accents
    back = forms.glow(assets, 900, 520, "#120d26", (
        (0.16, 0.2, 0.36, "#7a3cff"), (0.86, 0.16, 0.34, "#ff5fa8"), (0.62, 0.95, 0.42, "#1fb6d9"), (0.08, 0.98, 0.26, "#ff9a5c")))
    kit.picture(back, 0, 0, kit.wide, kit.high, name=tr("Background"))

    def pane(x, y, wide, high, name):
        kit.add("Card", x, y, wide, high, "#ffffff", opacity=15, name=name)
        kit.add("Card", x, y + high / 2 - 0.4, wide - 10, 0.8, "#ffffff", opacity=45, name=tr("Line"))

    pane(0, 62, kit.wide - 28, 118, tr("Clock"))
    kit.add("Clock", -92, 70, 210, 66, ink)
    kit.add("Date", -92, 22, 200, 13, ink, opacity=75)
    for i, source in enumerate(kit.programs(3)):
        kit.reading(source, 124, 88 - 24 * i, 170, 12.5, "left")
    shown = [s for s in ("cpu.load", "memory.used", "disk.used", "battery.charge", graphics(kit), "cpu.temp", "memory.swap")
             if s and kit.has(s)][:4]
    gap = 10
    wide = (kit.wide - 28 - gap * (len(shown) - 1)) / len(shown)
    for i, source in enumerate(shown):
        x = -kit.wide / 2 + 14 + wide / 2 + i * (wide + gap)
        pane(x, -64, wide, 112, title(source))
        kit.gauge(source, x, -58, 74, accents[i])
        kit.add("Text", x, -108, wide - 12, 10, ink, text=title(source), name=title(source), opacity=80)
    return kit.done()


# --- 3D -----------------------------------------------------------------------------------------------------------

def fusion(assets, sampler=None):
    kit = Kit(assets, sampler, "Night", (560, 640))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    core = kit.solid("Sphere", "Neon", "#ff9a2e", name=tr("Core"), y=22, s=0.62, emission=50, metal=60)
    kit.drive(core, "cpu.load", "emission", 30, 75)
    kit.drive(core, "cpu.load", "scale", 88, 122)
    kit.drive(core, "cpu.temp", "color", 0, 100, (45, 95), fallback=0, color=accents[3])
    for i, (size, tilt, turn, speeds, color, name) in enumerate((
            (1.08, 72, 18, (6, 90), accents[0], "Neon"), (1.42, 64, -34, (-4, -60), "#5d7f95", "Plastic"),
            (1.78, 78, 8, (3, 40), accents[2], "Neon"))):
        look = dict(y=22, rx=tilt, rz=turn, sx=size, sy=size, sz=0.5 - 0.1 * i)
        ring = kit.shine("Ring", color, 70, **look) if name == "Neon" else kit.solid("Ring", name, color, **look)
        kit.drive(ring, "cpu.load", "spin " + "xyx"[i], *speeds)
        if name == "Neon":
            kit.move(ring, "Glow", low=40, high=95, duration=3 + 2 * i)
    kit.solid("Light", color=accents[1], y=22, x=0, z=70, power=4)
    kit.solid("Particles", color=accents[0], y=22, s=1.25)
    kit.reading("cpu.load", 0, -92, 120, 32, color=accents[0])
    kit.label(tr("Processor"), 0, -115, 120, 11)
    low = -kit.high / 2 + 22
    shown = [s for s in ("cpu.temp", "memory.used", graphics(kit), "battery.charge", "disk.used") if s and kit.has(s)][:3]
    for i, source in enumerate(shown):
        x = (i - (len(shown) - 1) / 2) * 88
        kit.reading(source, x, low + 8, 80, 15)
        kit.add("Text", x, low - 7, 80, 9, muted, text=title(source), name=title(source))
    kit.add("Clock", 0, kit.high / 2 - 20, 120, 20, ink)
    return kit.done()


def planets(assets, sampler=None):
    kit = Kit(assets, sampler, "Ocean", (820, 620))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    sun = kit.shine("Sphere", "#e8850f", 55, name=tr("Processor"), s=0.46)
    kit.drive(sun, "cpu.load", "scale", 90, 135)
    kit.drive(sun, "cpu.temp", "color", 0, 100, (45, 95), fallback=0, color="#d8341a")
    kit.solid("Light", color="#ffd9a0", x=0, y=30, z=0, power=5)
    choices = ("memory.used", "disk.used", graphics(kit), "battery.charge", "wifi.signal", "memory.swap")
    shown = [s for s in choices if s and kit.has(s)][:5]
    looks = (("#58c7ff", 0.17), (accents[1], 0.2), ("#c9a2ff", 0.24), (accents[3], 0.19), ("#ffe08a", 0.16))
    path = forms.band(100, 0.8, 0.2)
    for i, (source, (color, size)) in enumerate(zip(shown, looks)):
        radius, phase, speed = 56 + 25 * i, radians(200 + 137.5 * i), (6.5, 4.4, 3.1, 2.2, 1.6)[i]
        orbit = kit.shine(path, "#3f6ea8", rx=90, name=tr("Orbit"))
        orbit.update({key: round(orbit[key] * radius / 100, 5) for key in ("sx", "sy", "sz")})
        x, z = radius * cos(phase), radius * sin(phase)
        planet = kit.solid("Sphere", "Plastic", color, name=title(source), x=round(x, 2), z=round(z, 2), s=size, emission=22)
        kit.drive(planet, source, "scale", 75, 150)
        lift = size * 50 * 1.5 + 9
        name = kit.add("Text", x, lift + 9, 74, 9, ink, text=title(source), name=title(source))
        value = kit.add("Counter", x, lift, 60, 10.5, ink, text=blocks.unit_text(source), name=metrics.label(source)[:120])
        kit.link(value, source)
        kit.front.remove(name)
        kit.front.remove(value)
        for obj in (planet, name, value):
            obj["z"] = round(z, 2)
            # The circle is centered on the sun and starts from the place of the planet.
            kit.move(obj, "Orbit", axis="y", amount=radius, speed=speed, cx=-obj["x"], cz=-obj["z"])
    kit.solid("Particles", color="#9fc4ff", z=-160, s=3.2, opacity=55)
    kit.add("Clock", -kit.wide / 2 + 50, kit.high / 2 - 18, 76, 18, ink, align="left")
    kit.add("Date", -kit.wide / 2 + 57, kit.high / 2 - 34, 90, 9, muted, align="left")
    kit.reading("cpu.load", kit.wide / 2 - 62, kit.high / 2 - 18, 100, 20, "right", "#ffb13d")
    kit.label(tr("Processor"), kit.wide / 2 - 62, kit.high / 2 - 34, 100, 9, "right")
    return kit.done(pitch=-26, zoom=1.02, panY=6)


def city(assets, sampler=None):
    kit = Kit(assets, sampler, "Violet", (720, 620))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    cores = [s for s in (f"cpu.load:{item}" for item in (kit.sampler.items("cpu.load") if kit.sampler else range(8)))][:16]
    if not cores:
        cores = ["cpu.load"]
    side = next(n for n in range(1, 5) if n * n >= len(cores))
    step, tall = 136 / side, 62
    width = step * 0.6
    # The buildings sink into this block when their processor rests.
    kit.solid("Cube", "Carbon", "#1d1638", name=tr("Ground"), y=-tall / 2 - 3, sx=1.6, sy=(tall + 6) / 100, sz=1.6)
    kit.shine("Cube", accents[0], name=tr("Edge"), y=-0.6, sx=1.62, sy=0.012, sz=1.62)
    kit.solid("Cube", "Carbon", "#1d1638", name=tr("Ground"), y=0.05, sx=1.58, sy=0.014, sz=1.58)
    for i, source in enumerate(cores):
        row, column = divmod(i, side)
        x = (column - (side - 1) / 2) * step
        z = (row - ((len(cores) + side - 1) // side - 1) / 2) * step
        color = accents[(i + row) % 4]
        name = tr("CPU {n}").format(n=metrics.split(source)[1] or "0")
        tower = kit.solid("Cube", "Brushed metal", "#5b4f8f", name=name, x=round(x, 2), z=round(z, 2),
                          y=round(5 - tall / 2, 2), sx=width / 100, sy=tall / 100, sz=width / 100)
        roof = kit.shine("Cube", color, name=name, x=round(x, 2), z=round(z, 2), y=6, sx=width / 100, sy=0.03,
                         sz=width / 100)
        for obj in (tower, roof):
            kit.drive(obj, source, "move y", 0, tall - 8, fallback=0)
        kit.drive(roof, source, "emission", 45, 100, fallback=45)
    kit.solid("Light", color="#ff9fd6", x=-90, y=90, z=90, power=5)
    kit.solid("Light", color="#7fe7ff", x=110, y=70, z=-30, power=4)
    top = kit.high / 2 - 20
    kit.label(tr("Processor"), -kit.wide / 4, top + 1, kit.wide / 2 - 32, 13, "left")
    kit.reading("cpu.load", kit.wide / 4, top, kit.wide / 2 - 32, 21, "right")
    if kit.has("cpu.temp"):
        kit.reading("cpu.temp", kit.wide / 4, top - 20, kit.wide / 2 - 32, 11, "right", muted)
    kit.add("Clock", -kit.wide / 4, -top, kit.wide / 2 - 32, 17, ink, align="left")
    for source in kit.programs(1):
        kit.reading(source, kit.wide / 4, -top, kit.wide / 2 - 32, 11, "right", muted)
    return kit.done(yaw=38, pitch=-32, zoom=1.02, panY=-8)


def turbine(assets, sampler=None):
    fans = [f"sensor.fan:{item}" for item in sampler.items("sensor.fan")][:3] if sampler else []
    kit = Kit(assets, sampler, "Forest", (900, 460) if len(fans) > 1 else (560, 640))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    blades = forms.fan(assets)
    sources = fans or ["cpu.load"]
    size = {1: 0.98, 2: 0.86, 3: 0.7}[len(sources)]
    middle = 26 if len(sources) == 1 else 18
    for i, source in enumerate(sources):
        x = (i - (len(sources) - 1) / 2) * (kit.wide - 16) / len(sources)
        color = accents[i]
        halo = kit.shine(forms.band(size * 80, 2.4, 2), color, name=tr("Edge"), x=round(x, 2), y=middle)
        kit.move(halo, "Glow", low=40, high=100, duration=4)
        fan = kit.solid("Model", "Brushed metal", name=tr("Fan"), model=blades, original=True, x=round(x, 2), y=middle, s=size)
        limits = (0, 3000) if fans else (0, 100)
        kit.drive(fan, source, "spin z", 0 if fans else 8, 150, limits)
        below = middle - size * 80 - 21
        kit.reading(source, x, below, 120, 24, color=color)
        kit.label(metrics.item_label(source) if fans else tr("Processor"), x, below - 19, 130, 10)
    low = -kit.high / 2 + 16
    if len(sources) == 1:
        shown = [s for s in ("cpu.temp", "memory.used", graphics(kit), "battery.charge", "disk.used") if s and kit.has(s)][:3]
        for i, source in enumerate(shown):
            x = (i - (len(shown) - 1) / 2) * 88
            kit.reading(source, x, low + 8, 80, 14)
            kit.add("Text", x, low - 5, 80, 8.5, muted, text=title(source), name=title(source))
    kit.add("Clock", 0, kit.high / 2 - 14, 110, 17, ink)
    return kit.done()


def crystal(assets, sampler=None):
    kit = Kit(assets, sampler, "Ocean", (560, 640))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    gem = kit.form(forms.crystal(), "Neon", "#46c8ff", name=tr("Crystal"), y=30, opacity=88, metal=45, rough=22, reflection=90,
                   emission=18)
    gem.update({key: round(gem[key] * 1.12, 5) for key in ("sx", "sy", "sz")})
    kit.drive(gem, "memory.used", "emission", 4, 42)
    kit.drive(gem, "memory.pressure", "color", 0, 100, (0, 40), fallback=0, color="#ff4f6d")
    kit.move(gem, "Spin", axis="y", speed=4)
    kit.solid("Cylinder", "Carbon", "#123055", name=tr("Base"), y=-37, sx=1.15, sy=0.1, sz=1.15)
    ring = kit.shine(forms.band(63, 3, 3), "#46c8ff", name=tr("Edge"), y=-32, rx=90)
    kit.drive(ring, "memory.swap", "color", 0, 100, (0, 80), fallback=0, color="#ffb13d")
    kit.move(ring, "Glow", low=30, high=90, duration=5)
    kit.solid("Light", color="#9fe4ff", x=-80, y=90, z=90, power=6)
    kit.solid("Light", color="#b79bff", x=90, y=10, z=60, power=4)
    kit.solid("Particles", color="#8fdcff", y=20, s=1.1)
    kit.reading("memory.used", 0, -82, 130, 32, color="#7fd8ff")
    kit.label(tr("Memory"), 0, -105, 130, 11)
    low = -kit.high / 2 + 20
    shown = [s for s in ("memory.free", "memory.cache", "memory.swap") if kit.has(s)]
    names = {"memory.free": tr("Available"), "memory.cache": tr("Cache"), "memory.swap": tr("Swap")}
    for i, source in enumerate(shown):
        x = (i - (len(shown) - 1) / 2) * 88
        kit.reading(source, x, low + 8, 82, 14)
        kit.add("Text", x, low - 6, 82, 9, muted, text=names[source], name=names[source])
    kit.add("Clock", 0, kit.high / 2 - 20, 120, 20, ink)
    return kit.done(pitch=-12)


def clockwork(assets, sampler=None):
    kit = Kit(assets, sampler, "Sunset", (600, 660))
    muted = kit.palette.muted
    brass, steel, copper = "#d9a441", "#9eb0bd", "#c9714a"
    middle = 18
    kit.solid("Cylinder", "Carbon", "#2b1826", name=tr("Dial"), y=middle, z=-26, rx=90, sx=2.42, sy=0.04, sz=2.42)
    kit.solid("Ring", "Brushed metal", brass, name=tr("Edge"), y=middle, z=-8, sx=2.62, sy=2.62, sz=1.1)
    # Neighbors turn in opposite directions, at speeds that match their teeth.
    pitch, drive = 2.35, 3.0
    wheels = ((24, 0, 0, brass), (16, 205, 0, steel), (12, 330, 0, copper), (18, 82, 0, copper))
    for teeth, angle, _, color in wheels:
        radius = teeth * pitch * 0.82
        away = 0 if teeth == 24 else 24 * pitch * 0.82 + radius
        a = radians(angle)
        # Half a tooth of offset puts a tooth in front of a gap at the contact point.
        rest = 0 if not away else angle * (1 + 24 / teeth) + 180 + 180 / teeth
        wheel = kit.form(forms.gear(teeth, radius), "Brushed metal", color, name=tr("Gear"), x=round(away * cos(a), 2),
                         y=round(middle + away * sin(a), 2), z=-14, rz=round(rest % 360, 3), metal=80, rough=30)
        kit.move(wheel, "Spin", axis="z", speed=drive if not away else -drive * 24 / teeth)
    for hour in range(12):
        a, main = tau * hour / 12, hour % 3 == 0
        kit.solid("Cube", "Neon", "#ffd98f" if main else "#a97d58", name=tr("Mark"), x=round(107 * sin(a), 2),
                  y=round(middle + 107 * cos(a), 2), z=0, rz=round(-30 * hour, 1), sx=0.045 if main else 0.025,
                  sy=0.13 if main else 0.08, sz=0.03, emission=50)
    for source, length, width, z, color, top, finish in (
            ("time.hour", 58, 8, 4, "#fff0dc", 12, "Neon"), ("time.minute", 88, 5.5, 9, "#fff0dc", 60, "Neon"),
            ("time.second", 96, 2, 14, "#ff6b4a", 60, "Neon")):
        arm = kit.form(forms.hand(length, width), finish, color, name=metrics.label(source), y=middle, z=z, emission=35)
        kit.drive(arm, source, "turn z", 0, -360, (0, top), smooth=0)
    kit.solid("Sphere", "Chrome", y=middle, z=17, s=0.1, name=tr("Axis"))
    kit.solid("Light", color="#ffd9a8", x=-90, y=110, z=120, power=7)
    kit.add("Date", 0, -kit.high / 2 + 26, 180, 15, kit.palette.ink)
    kit.reading("uptime", 0, -kit.high / 2 + 10, 180, 9.5, color=muted)
    return kit.done()


class Template(NamedTuple):
    kind: str
    about: str
    build: object


TEMPLATES = {
    "Minimal": Template("2D", "Time, date and three values. Discreet and very light.", minimal),
    "Needles": Template("2D", "Car dials for the processor, the memory and the temperature.", needles),
    "Terminal": Template("2D", "Green text, bars and the busiest programs.", terminal),
    "Sidebar": Template("2D", "The whole computer in a column along the edge of the screen.", sidebar),
    "Streams": Template("2D", "Large live graphs of the network and the disks.", streams),
    "Glass": Template("2D", "Translucent cards on a colored light.", glass),
    "Fusion": Template("3D", "A glowing core. Its rings spin faster with the processor.", fusion),
    "Planets": Template("3D", "The processor is the sun. Each planet grows with its reading.", planets),
    "City": Template("3D", "One building for each processor. It rises with the load.", city),
    "Turbine": Template("3D", "The real fans of the computer, or the processor when none is declared.", turbine),
    "Crystal": Template("3D", "A crystal that lights up with the memory and reddens when it runs short.", crystal),
    "Clockwork": Template("3D", "Meshed gears and hands that give the time.", clockwork),
}


def build(name, assets, sampler=None):
    return TEMPLATES[name].build(assets, sampler)
