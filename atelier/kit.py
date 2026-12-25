"""Building tools shared by the models of the gallery."""

from math import cos, radians, sin

import blocks
import forms
import metrics
import motion
import scene_store as store
from language import tr
from PyQt6.QtCore import QRectF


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
            self.known[source] = self.sampler is None or self.sampler.available(source)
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

    def backdrop(self, draw):
        """Paint the whole window. draw receives the painter and rect(x, y, width, height), in scene units around a center."""
        wide, high = self.scene["size"]
        scale = min(2, 1600 / max(wide, high))

        def rect(x, y, width, height):
            return QRectF(x - width / 2, -y - height / 2, width, height)

        def paint(p):
            p.scale(scale * store.PIXELS, scale * store.PIXELS)
            p.translate(self.wide / 2, self.high / 2)
            draw(p, rect)

        texture = forms.picture(self.assets, round(wide * scale), round(high * scale), paint)
        self.picture(texture, 0, 0, self.wide, self.high, name=tr("Background"))

    def percents(self, count, *first):
        """Measurements in percent that this computer gives, the ones in first before the others."""
        usual = ("cpu.load", "memory.used", "disk.used", "battery.charge", "gpu.load", "gpu.active", "memory.swap", "wifi.signal")
        found = [source for source in dict.fromkeys((*first, *usual)) if self.has(source)]
        if "gpu.load" in found and "gpu.active" in found:
            found.remove("gpu.active")
        return found[:count]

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

    def gauge(self, source, x, y, side, color, **values):
        self.link(self.add("Gauge", x, y, side, side, color, text=blocks.unit_text(source),
                           name=metrics.label(source)[:120], **values), source)

    def bar(self, source, x, y, width, height, color, **values):
        self.link(self.add("Bar", x, y, width, height, color, name=metrics.label(source)[:120], **values), source)

    def graph(self, source, x, y, width, height, color, top=None, **values):
        self.link(self.add("Chart", x, y, width, height, color, name=metrics.label(source)[:120], **values), source)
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
