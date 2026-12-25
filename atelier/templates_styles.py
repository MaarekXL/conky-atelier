"""Models built around the drawing styles of the bars, gauges and dials."""

from math import cos, pi, sin

import blocks
import forms
import metrics
import scene_store as store
from kit import Kit, graphics, rates, title
from language import tr
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPen


def fade(p, rect, *stops):
    light = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    for at, color in stops:
        light.setColorAt(at, QColor(color))
    p.fillRect(rect, light)


def rings(assets, sampler=None):
    kit = Kit(assets, sampler, "Graphite", (900, 540))
    ink, muted = kit.palette.ink, kit.palette.muted
    colors = (*kit.palette.accents, "#b794ff")
    shown = kit.percents(5)
    middle, large = -kit.wide / 4 + 8, kit.high - 36
    for i, (source, color) in enumerate(zip(shown, colors)):
        kit.gauge(source, middle, 0, large - 37 * i, color, style="Ring", number=False)
    hole = large - 37 * len(shown)
    kit.add("Clock", middle, 4, min(84, hole * 0.8), 22, ink)
    kit.add("Date", middle, -14, min(74, hole * 0.7), 9, muted)
    x, room = kit.wide / 4 + 12, kit.wide / 2 - 44
    step = min(46, (kit.high - 40) / len(shown))
    for i, (source, color) in enumerate(zip(shown, colors)):
        y = step * ((len(shown) - 1) / 2 - i)
        kit.add("Card", x - room / 2 + 2, y, 4, 26, color, name=tr("Line"))
        kit.add("Text", x - 8, y + 7, room - 40, 14, ink, text=title(source), name=title(source), align="left")
        kit.add("Text", x - 8, y - 9, room - 40, 9.5, muted, text=metrics.label(source)[:120], name=title(source), align="left")
        kit.reading(source, x + room / 2 - 28, y, 60, 22, "right", color)
    return kit.done()


def neon(assets, sampler=None):
    kit = Kit(assets, sampler, "Synthwave", (940, 580))
    ink, accents = kit.palette.ink, kit.palette.accents
    wide, high = kit.wide, kit.high
    ground = -high * 0.12  # height of the horizon

    horizon = QRectF(-wide / 2, -high / 2, wide, high / 2 - ground)

    def sky(p, rect):
        fade(p, rect(0, 0, wide, high), (0, "#0c0524"), (1, "#0d0523"))
        fade(p, horizon, (0, "#0c0524"), (0.55, "#2b0d57"), (0.85, "#7a1b7c"), (1, "#d63a8a"))
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(70):  # stars, always at the same place
            p.setBrush(QColor(255, 235, 255, 60 + i * 37 % 150))
            p.drawEllipse(QPointF(-wide / 2 + i * 97.3 % wide, -high / 2 + i * i * 13.7 % (high * 0.42)), 0.5 + i % 3 * 0.2,
                          0.5 + i % 3 * 0.2)

    def sun(p, rect):
        radius, center = high * 0.3, QPointF(0, -ground - high * 0.06)
        p.setPen(Qt.PenStyle.NoPen)
        p.setClipRect(horizon)
        light = QLinearGradient(center - QPointF(0, radius), center + QPointF(0, radius))
        for at, color in ((0, "#ffe36b"), (0.5, "#ff8a4c"), (1, "#ff2f8e")):
            light.setColorAt(at, QColor(color))
        p.setBrush(light)
        p.drawEllipse(center, radius, radius)
        p.setCompositionMode(p.CompositionMode.CompositionMode_SourceAtop)
        for i in range(6):  # stripes that widen toward the horizon
            p.fillRect(QRectF(-radius, center.y() - radius * 0.1 + i * radius * 0.18, 2 * radius, 1 + i * 0.9), QColor("#6a197a"))

    def grid(p, rect):
        floor = QRectF(-wide / 2, -ground, wide, high / 2 + ground)
        fade(p, floor, (0, "#3a0f5e"), (1, "#0d0523"))
        p.setClipRect(floor)
        p.setPen(QPen(QColor("#ff5cb1"), 0.7))
        for i in range(-24, 25):
            p.drawLine(QPointF(i * 9, -ground), QPointF(i * 46, high / 2))
        for i in range(12):
            y = -ground + floor.height() * (i / 11) ** 2.1
            p.drawLine(QPointF(-wide / 2, y), QPointF(wide / 2, y))
        p.setClipping(False)
        p.fillRect(QRectF(-wide / 2, -ground - 0.7, wide, 1.4), QColor("#ffc1ea"))

    kit.backdrop(sky)
    kit.layer(sun, tr("Sun"))
    kit.layer(grid, tr("Ground"))
    kit.add("Clock", 0, high / 2 - 34, 170, 46, ink)
    kit.add("Date", 0, high / 2 - 64, 120, 12, "#ffd9f3")
    shown = kit.percents(4)
    step = wide / len(shown)
    size = min(94, step - 14)
    for i, source in enumerate(shown):
        x, y = -wide / 2 + step * (i + 0.5), -high * 0.13
        with kit.part(title(source)):
            kit.add("Card", x, y - 10, size + 8, size + 34, "#12062b", opacity=72, name=title(source))
            kit.gauge(source, x, y, size, accents[(1, 0, 2, 3)[i]], style="Glow")
            kit.add("Text", x, y - size / 2 - 11, size, 11, ink, text=title(source), name=title(source))
    for i, (source, top) in enumerate(rates(kit)[:2]):
        x = (-1, 1)[i] * wide / 4
        with kit.part(title(source)):
            kit.add("Card", x, -high / 2 + 24, wide / 2 - 12, 30, "#12062b", opacity=72, name=title(source))
            kit.graph(source, x, -high / 2 + 24, wide / 2 - 130, 22, accents[1 - i], top, style="Glow")
            at = x + (-1, 1)[i] * (wide / 4 - 36)
            kit.add("Text", at, -high / 2 + 31, 56, 9, ink, text=title(source), name=title(source))
            kit.reading(source, at, -high / 2 + 18, 56, 10.5, color=accents[1 - i])
    return kit.done()


def equalizer(assets, sampler=None):
    kit = Kit(assets, sampler, "Night", (940, 440))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    kit.scene["background"] = "#0b0d10"
    wide, high = kit.wide, kit.high
    cores = kit.sampler.items("cpu.load") if kit.sampler else range(8)
    columns = [source for source in (f"cpu.load:{item}" for item in cores)][:16] or ["cpu.load"]
    room, screen = wide * 0.6, high - 52
    x, y = -wide / 2 + 14 + room / 2, 14

    def draw(p, rect):
        fade(p, rect(0, 0, wide, high), (0, "#2b2e33"), (0.5, "#1c1e22"), (1, "#121316"))
        p.setPen(QPen(QColor(255, 255, 255, 9), 0.4))
        for i in range(int(high / 1.6)):  # brushed metal
            p.drawLine(QPointF(-wide / 2, -high / 2 + 1.6 * i), QPointF(wide / 2, -high / 2 + 1.6 * i))
        for box in ((x, y, room, screen), (wide / 2 - 14 - (wide - 42 - room) / 2, y, wide - 42 - room, screen)):
            p.setPen(QPen(QColor("#4a4f57"), 0.9))
            p.setBrush(QColor("#050607"))
            p.drawRoundedRect(rect(*box), 4, 4)

    kit.backdrop(draw)
    step = (room - 16) / len(columns)
    for i, source in enumerate(columns):
        at = x - room / 2 + 8 + step * (i + 0.5)
        kit.bar(source, at, y + 6, screen - 30, min(22, step * 0.74), ink, rz=90, style="Meter")
        if step > 9:
            number = metrics.split(source)[1] or "0"
            kit.add("Text", at, y - screen / 2 + 11, step - 1, 8.5, muted, text=number, name=tr("CPU {n}").format(n=number))
    side = wide - 42 - room
    right = wide / 2 - 14 - side / 2
    others = kit.percents(3, "memory.used", "disk.used", "battery.charge")
    others = [source for source in others if source != "cpu.load"][:2] or ["cpu.load"]
    size = min(74, side / 2 - 8)
    for i, source in enumerate(others):
        at = right + (i - (len(others) - 1) / 2) * (size + 6)
        kit.gauge(source, at, y + screen / 2 - 8 - size / 2, size, "#ffcf6b", style="Needle")
        kit.add("Text", at, y + screen / 2 - 18 - size, size, 9.5, muted, text=title(source), name=title(source))
    kit.graph("cpu.load", right, y - screen / 2 + 42, side - 18, 66, ink, style="Meter")
    low = -high / 2 + 13
    kit.add("Text", -wide / 2 + 14 + 45, low, 90, 11, ink, text=tr("Processor"), name=tr("Processor"), align="left")
    kit.reading("cpu.load", -wide / 2 + 134, low, 54, 12, color="#46d66b")
    if kit.has("cpu.temp"):
        kit.add("Text", -wide / 2 + 212, low, 80, 11, ink, text=title("cpu.temp"), name=title("cpu.temp"), align="left")
        kit.reading("cpu.temp", -wide / 2 + 276, low, 54, 12, color="#ffd043")
    kit.add("Date", wide / 2 - 122, low, 90, 10.5, muted, align="right")
    kit.add("Clock", wide / 2 - 42, low, 56, 14, accents[0])
    return kit.done()


def liquid(assets, sampler=None):
    kit = Kit(assets, sampler, "Ocean", (980, 330))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    wide, high = kit.wide, kit.high

    def draw(p, rect):
        fade(p, rect(0, 0, wide, high), (0, "#0b2a4f"), (0.6, "#071a33"), (1, "#04101f"))
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(26):  # bubbles
            p.setBrush(QColor(120, 200, 255, 12 + i * 7 % 26))
            size = 2 + i * 5 % 11
            p.drawEllipse(QPointF(-wide / 2 + i * 71.7 % wide, -high / 2 + i * 43.1 % high), size, size)

    kit.backdrop(draw)
    kit.add("Clock", -wide / 2 + 62, 14, 100, 38, ink)
    kit.add("Date", -wide / 2 + 62, -14, 100, 11, muted)
    for source in kit.programs(1):
        kit.reading(source, -wide / 2 + 62, -36, 104, 10, color=muted)
    shown = kit.percents(4)
    room = wide - 134
    step = room / len(shown)
    size = min(96, step - 8)
    for i, source in enumerate(shown):
        x = wide / 2 - 10 - room + step * (i + 0.5)
        kit.gauge(source, x, 12, size, accents[i], style="Liquid")
        kit.add("Text", x, 12 - size / 2 - 12, step - 4, 12, ink, text=title(source), name=title(source))
    return kit.done()


def cockpit(assets, sampler=None):
    kit = Kit(assets, sampler, "Night", (1000, 460))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    wide, high = kit.wide, kit.high
    cyan = "#58e3ff"

    def draw(p, rect):
        fade(p, rect(0, 0, wide, high), (0, "#0a1622"), (1, "#060b12"))
        p.setPen(QPen(QColor(88, 227, 255, 20), 0.4))
        for i in range(-14, 15):
            p.drawLine(QPointF(i * 20, -high / 2), QPointF(i * 20, high / 2))
        for i in range(-7, 8):
            p.drawLine(QPointF(-wide / 2, i * 20), QPointF(wide / 2, i * 20))
        p.setPen(QPen(QColor(cyan), 1.1))
        x, y, arm = wide / 2 - 8, high / 2 - 8, 18
        for a in (-1, 1):
            for b in (-1, 1):
                p.drawLine(QPointF(a * x, b * y), QPointF(a * (x - arm), b * y))
                p.drawLine(QPointF(a * x, b * y), QPointF(a * x, b * (y - arm)))

    kit.backdrop(draw)
    shown = kit.percents(6)
    large = high - 44
    kit.gauge(shown[0], 0, 4, large * 0.72, cyan, style="Needle")
    kit.add("Text", 0, -high / 2 + 13, 110, 11, muted, text=title(shown[0]), name=title(shown[0]))
    if len(shown) > 1:
        kit.gauge(shown[1], 0, 4, large, accents[1], style="Ticks", number=False)
    middle = wide / 2 - (wide - large) / 4 + 4
    for i, source in enumerate(shown[2:4]):
        x = (-1, 1)[i] * middle
        kit.gauge(source, x, 26, 82, accents[(0, 3)[i]], style=("Segments", "Double")[i])
        kit.add("Text", x, 78, 110, 11, muted, text=title(source), name=title(source))
    low = [shown[1], *shown[4:5]] if len(shown) > 1 else []
    for i, source in enumerate(low):
        x = (-1, 1)[i] * middle
        kit.add("Text", x - 26, -34, 70, 10, ink, text=title(source), name=title(source), align="left")
        kit.reading(source, x + 38, -34, 46, 10, "right", accents[1])
        kit.bar(source, x, -47, 122, 9, accents[1], style="Slanted")
    facts = [source for source in ("cpu.temp", "cpu.freq", "net.down", "net.up") if kit.has(source)]
    for i, source in enumerate(facts):
        x, y = (-1, 1)[i % 2] * middle, -68 - 17 * (i // 2)
        kit.add("Text", x - 28, y, 66, 10, muted, text=title(source), name=title(source), align="left")
        kit.reading(source, x + 30, y, 62, 10.5, "right", cyan)
    kit.add("Clock", -middle, high / 2 - 18, 80, 17, ink)
    kit.add("Date", middle, high / 2 - 18, 90, 12, muted)
    return kit.done()


def morning(assets, sampler=None):
    kit = Kit(assets, sampler, "Paper", (940, 400))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    wide, high = kit.wide, kit.high
    size, gap = high - 32, 14
    x, room = -wide / 2 + 32 + size, wide - size - 48
    half, tall = (room - gap) / 2, (high - 32 - gap) / 2
    cells = [(x + half / 2 + i * (half + gap), (1 - 2 * j) * (tall + gap) / 2) for j in (0, 1) for i in (0, 1)]

    def draw(p, rect):
        fade(p, rect(0, 0, wide, high), (0, "#fdf3e3"), (0.55, "#f1f3f4"), (1, "#dfe9f2"))
        p.setPen(Qt.PenStyle.NoPen)
        for cell in cells:
            for grow, alpha in ((3, 10), (1.5, 16)):
                p.setBrush(QColor(40, 60, 80, alpha))
                p.drawRoundedRect(rect(cell[0], cell[1] - 1, half + grow, tall + grow), 9, 9)
            p.setBrush(QColor("#ffffff"))
            p.drawRoundedRect(rect(*cell, half, tall), 8, 8)

    kit.backdrop(draw)
    kit.add("Dial", -wide / 2 + 16 + size / 2, 0, size, size, ink, style="Station", name=tr("Dial"))

    def card(cell, name):
        kit.add("Text", cell[0], cell[1] + tall / 2 - 12, half - 20, 10, muted, text=name, name=name, align="left")

    spare = [s for s in ("cpu.temp", "battery.charge", graphics(kit), "memory.swap") if s and kit.has(s)] or ["cpu.load"]
    (a, b), (c, d) = cells[:2]
    card(cells[0], tr("Date"))
    kit.add("Date", a, b - 4, half - 20, 21, ink, align="left")
    if kit.has("weather.temp"):
        kit.reading("weather.city", c, d + tall / 2 - 12, half - 20, 10, "left", muted)
        kit.reading("weather.icon", c - half / 2 + 26, d - 2, 34, 32, color=accents[1])
        kit.reading("weather.temp", c + 22, d + 2, half - 64, 24, "left")
        kit.reading("weather.sky", c, d - tall / 2 + 12, half - 20, 10.5, "left", muted)
        if kit.has("weather.rain"):
            kit.add("Text", c + half / 4, d - tall / 2 + 24, half / 2 - 20, 9, muted, text=title("weather.rain"), name=title("weather.rain"), align="right")
            kit.reading("weather.rain", c + half / 4, d - tall / 2 + 12, half / 2 - 20, 10.5, "right", accents[2])
    else:
        card(cells[1], title(spare[0]))
        kit.reading(spare[0], c, d - 4, half - 20, 24, "left")
    c, d = cells[2]
    if kit.has("media.title"):
        card(cells[2], tr("Music"))
        kit.reading("media.title", c, d + 5, half - 20, 14, "left", scroll=blocks.TITLE_SPEED)
        kit.reading("media.artist", c, d - 11, half - 20, 10.5, "left", muted)
        kit.bar("media.progress", c - 20, d - tall / 2 + 11, half - 60, 8, accents[2], style="Marker")
        kit.buttons(c + half / 2 - 28, d - tall / 2 + 11, 9, 14)
    else:
        card(cells[2], title(spare[-1]))
        kit.reading(spare[-1], c, d - 4, half - 20, 24, "left")
    c, d = cells[3]
    lines = kit.percents(3)
    step = (tall - 12) / len(lines)
    for i, source in enumerate(lines):
        y = d + tall / 2 - 6 - step * (i + 0.5)
        kit.add("Text", c - half / 4, y + 5, half / 2 - 20, 9.5, muted, text=title(source), name=title(source), align="left")
        kit.reading(source, c + half / 4, y + 5, half / 2 - 20, 9.5, "right")
        kit.bar(source, c, y - 5, half - 20, 4, accents[i], style="Gradient")
    return kit.done()


def floating(assets, sampler=None):
    """No background: the readings stand on the wallpaper of the desktop, and what is quiet fades."""
    kit = Kit(assets, sampler, "Night", (1120, 230), "Thin")
    accents, white, soft = kit.palette.accents, "#ffffff", "#dfe8ee"
    kit.scene["backdrop"] = 0
    wide = kit.wide
    # A soft shade keeps the letters readable on a light picture.
    kit.add("Card", 0, 0, wide, kit.high, "#0a1218", opacity=46, feather=70, name=tr("Shade"), plane="Background", locked=True)
    left = -wide / 2 + 26
    with kit.part(tr("Clock")):
        kit.add("Clock", left + 62, 11, 124, 46, white, align="left", style="Shadow")
        kit.add("Date", left + 62, -22, 124, 13, soft, align="left", style="Shadow")
    shown, side, step = kit.percents(4), 62, 74
    calm = {"cpu.load": "The processor is quiet", "memory.used": "The memory is mostly free", "battery.charge": "The battery is well charged"}
    for i, source in enumerate(shown):
        x = left + 178 + step * i
        with kit.part(title(source)):
            kit.gauge(source, x, 8, side, accents[i % len(accents)], style="Thin")
            kit.add("Text", x, -35, step - 4, 11, soft, text=title(source), name=title(source), style="Shadow")
            if source in calm:
                kit.fade(calm[source], opacity=60)
    if kit.has("media.title"):
        x, room = wide / 2 - 62, 82
        with kit.part(tr("Music")):
            kit.reading("media.title", x, 20, room, 14, "left", white, scroll=blocks.TITLE_SPEED)
            kit.reading("media.artist", x, 4, room, 11, "left", soft)
            kit.bar("media.progress", x, -11, room, 3, accents[1])
            kit.buttons(x, -28, 11, 22)
            kit.fade("Nothing is playing")
    kit.fade("At night, from 22:00 to 7:00", store.SCENE, opacity=60)
    return kit.done()


def helix(assets, sampler=None):
    kit = Kit(assets, sampler, "Violet", (560, 680))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    middle, turns, radius, tall = 22, 2, 34, 168
    strands = [(forms.tube(forms.helix(turns, radius, tall, phase), 3.4), color, name)
               for phase, color, name in ((0, accents[0], "Strand"), (pi, accents[1], "Strand"))]
    steps, points = 20, []
    for i in range(steps):
        turn, y = 2 * pi * turns * (i + 0.5) / steps, tall * ((i + 0.5) / steps - 0.5)
        ends = [(radius * cos(turn + side), y, radius * sin(turn + side)) for side in (0, pi)]
        points += forms.tube(ends, 1.3, 6)
    strands.append((points, "#8f86b8", "Steps"))
    for shape, color, name in strands:
        part = kit.form(shape, "Plastic", color, name=tr(name), y=middle, emission=30)
        kit.drive(part, "cpu.load", "spin y", 8, 140)
    kit.solid("Light", color="#ffb3e6", x=-80, y=90, z=100, power=6)
    kit.solid("Light", color="#8fe9ff", x=90, y=-20, z=80, power=5)
    kit.solid("Particles", color=accents[2], y=middle, s=1.2, opacity=70)
    low = -kit.high / 2 + 38
    kit.reading("cpu.load", 0, low + 30, 120, 26, color=accents[0])
    kit.add("Text", 0, low + 13, 120, 10, muted, text=title("cpu.load"), name=title("cpu.load"))
    shown = [s for s in ("memory.used", "cpu.temp", "disk.used", "battery.charge") if kit.has(s)][:3]
    for i, source in enumerate(shown):
        x = (i - (len(shown) - 1) / 2) * 88
        kit.reading(source, x, low - 8, 80, 14)
        kit.add("Text", x, low - 22, 80, 9, muted, text=title(source), name=title(source))
    kit.add("Clock", 0, kit.high / 2 - 18, 120, 20, ink)
    return kit.done()


def globe(assets, sampler=None):
    kit = Kit(assets, sampler, "Night", (640, 680))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    middle, radius = 16, 74
    kit.solid("Sphere", "Carbon", "#0d3550", name=tr("Globe"), y=middle, s=radius * 2 / 100 * 0.97, emission=16, metal=30, rough=40)
    lines = kit.shine(forms.meridians(radius, 0.45), accents[0], 60, name=tr("Meridians"), y=middle, rz=-18)
    kit.drive(lines, "cpu.load", "spin y", 5, 60)
    kit.solid("Light", color="#9fe8ff", x=-90, y=100, z=110, power=7)
    speeds = rates(kit)[:2] or [("cpu.load", 100), ("memory.used", 100)]
    for i, (source, top) in enumerate(speeds):
        # One circle around the equator, the other one facing the viewer.
        color, away, axis = accents[i + 1], radius + 18 + 14 * i, "yz"[i]
        kit.shine(forms.band(away, 0.7, 0.3), color, 50, name=tr("Orbit"), y=middle, rx=90 if axis == "y" else 0)
        probe = kit.shine("Sphere", color, 90, name=title(source), x=(away, -away)[i], y=middle, s=0.065)
        kit.move(probe, "Orbit", axis=axis, amount=away, speed=(14, -10)[i], cx=(-away, away)[i])
        kit.drive(probe, source, "scale", 90, 260, (0, top))
    low = -kit.high / 2 + 30
    names = [source for source, _ in speeds]
    for i, source in enumerate(names):
        x = (i - (len(names) - 1) / 2) * 120
        kit.reading(source, x, low + 8, 110, 17, color=accents[i + 1])
        kit.add("Text", x, low - 9, 110, 10, muted, text=title(source), name=title(source))
    kit.add("Clock", 0, kit.high / 2 - 20, 120, 20, ink)
    if kit.has("net.address"):
        kit.pair("net.address", kit.high / 2 - 38, 10.5, ink, muted)
    return kit.done(pitch=-10)
