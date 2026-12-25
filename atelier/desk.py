"""Tools for the models that draw a whole desktop: places in pixels, letters, icons and wallpapers. Everything is drawn here."""

from functools import lru_cache
from math import cos, pi, sin

import forms
import metrics
import scene_store as store
from kit import Kit, title
from language import tr
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainterPath, QPen, QPolygonF, QRadialGradient

LETTERS = ["Segoe UI", "Tahoma", "Noto Sans", "DejaVu Sans"]


class Desk(Kit):
    """A model placed in pixels from the top left, like the desktop it recalls. Each of its parts can be changed in the Studio."""

    def __init__(self, *args):
        super().__init__(*args)
        self.faces = {}

    def spot(self, x, y, width, height):
        """Center and size in scene units."""
        return ((x + width / 2) / store.PIXELS - self.wide / 2, self.high / 2 - (y + height / 2) / store.PIXELS,
                width / store.PIXELS, height / store.PIXELS)

    def put(self, kind, x, y, width, height, color, **values):
        return self.add(kind, *self.spot(x, y, width, height), color, **values)

    def words(self, text, x, y, width, height, color, align="left", **values):
        return self.put("Text", x, y, width, height, color, text=text[:120], name=text[:120], align=align, **values)

    def say(self, text, x, y, width, height, size, color, bold=False, align="left", style=None):
        """The same places as write(), for a text that can be changed in the Studio. size is the one of the letters."""
        tall = size / 0.88
        return self.words(text, x, y + (height - tall) / 2, width, tall, color, align, style=style or ("Bold" if bold else "Regular"))

    def show(self, source, x, y, width, height, color, align="left", **values):
        self.reading(source, *self.spot(x, y, width, height), align, color, **values)

    def paint(self, draw, scale=1.6):
        """Paint the wallpaper, in pixels. A click in the Studio passes through it."""
        self.piece(draw, 0, 0, *self.scene["size"], tr("Wallpaper"), scale, locked=True)["group"] = ""

    def piece(self, draw, x, y, width, height, name, scale=2, **values):
        """One part of a drawing made in the pixels of the window, as a picture of its own."""
        def scaled(p):
            p.scale(scale, scale)
            p.translate(-x, -y)
            draw(p)

        texture = forms.picture(self.assets, round(width * scale), round(height * scale), scaled)
        return self.put("Image", x, y, width, height, "#ffffff", texture=texture, name=name, **values)

    def cel(self, draw, name, scale=1.6, **values):
        """One layer of a landscape, as in an animated film. The picture keeps only the painted part."""
        def scaled(p):
            p.scale(scale, scale)
            draw(p)

        image = forms.drawing(*(round(side * scale) for side in self.scene["size"]), scaled)
        x, y, wide, high = area = forms.bounds(image)
        return self.put("Image", x / scale, y / scale, wide / scale, high / scale, "#ffffff", texture=forms.keep(self.assets, image.copy(*area)),
                        name=name, **values)

    def mark(self, face, x, y, size=16):
        """An icon. The same picture serves all its uses."""
        if face not in self.faces:
            self.faces[face] = forms.picture(self.assets, 96, 96, lambda p: icon(p, face, 0, 0, 96))
        return self.put("Image", x, y, size, size, "#ffffff", texture=self.faces[face], name=tr(NAMES.get(face, "Program")))

    def player(self, x, y, size, step):
        """Previous track, play or pause, next track."""
        for i, name in enumerate(("previous", "play", "next")):
            with self.click("media:" + name):
                self.mark(name, x + step * i, y, size)

    def sign(self, source, x, y, size=16):
        """The icon of a reading."""
        return self.mark(MARKS.get(metrics.split(source)[0], "panel"), x, y, size)

    def field(self, source, x, y, width, ink, soft, size=12, share=0.5, face=16):
        """A reading with its icon and its name on one line."""
        self.sign(source, x, y, face)
        room = width - face - 6
        self.say(title(source), x + face + 6, y, room * share, face, size, soft)
        self.show(source, x + face + 6 + room * share, y + (face - size / 0.88) / 2, room * (1 - share), size / 0.88, ink, "right", style="Bold")

    def entry(self, source, x, y, width, ink, soft, size=12, face=24):
        """A long reading under its name, next to its icon."""
        self.sign(source, x, y + 1, face)
        self.say(title(source), x + face + 7, y - 1, width - face - 7, 12, size - 2, soft)
        self.show(source, x + face + 7, y + 11, width - face - 7, size / 0.88, ink, style="Regular")


def ramp(rect, *stops, across=False):
    light = QLinearGradient(rect.topLeft(), rect.topRight() if across else rect.bottomLeft())
    for at, color in stops:
        light.setColorAt(at, QColor(color))
    return light


def glow(x, y, radius, *stops):
    light = QRadialGradient(QPointF(x, y), radius)
    for at, color in stops:
        light.setColorAt(at, QColor(color))
    return light


def box(p, x, y, width, height, brush, edge=None, radius=0, line=1):
    brushes = (QLinearGradient, QRadialGradient)
    p.setBrush(brush if isinstance(brush, brushes) else QColor(brush) if brush else Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(edge), line) if edge else Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(x, y, width, height), radius, radius)


def raised(p, x, y, width, height, light="#ffffff", dark="#000000", face="#c0c0c0", soft="#808080"):
    """The double edge of the windows of 1995. Swap light and dark for a sunken one."""
    p.fillRect(QRectF(x, y, width, height), QColor(dark))
    p.fillRect(QRectF(x, y, width - 1, height - 1), QColor(light))
    p.fillRect(QRectF(x + 1, y + 1, width - 2, height - 2), QColor(soft))
    p.fillRect(QRectF(x + 1, y + 1, width - 3, height - 3), QColor(face))


def write(p, text, x, y, width, height, size, color, bold=False, align="left", italic=False, shadow=None, wrap=False):
    font = QFont()
    font.setFamilies(LETTERS)
    font.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
    font.setItalic(italic)
    font.setPixelSize(size)
    while not wrap and size > 6 and QFontMetricsF(font).horizontalAdvance(text) > width:
        size -= 1
        font.setPixelSize(size)
    side = {"left": Qt.AlignmentFlag.AlignLeft, "center": Qt.AlignmentFlag.AlignHCenter, "right": Qt.AlignmentFlag.AlignRight}[align]
    flags = int(side | Qt.AlignmentFlag.AlignVCenter) | (int(Qt.TextFlag.TextWordWrap) if wrap else 0)
    p.setFont(font)
    if shadow:
        p.setPen(QColor(shadow))
        p.drawText(QRectF(x + 1, y + 1, width, height), flags, text)
    p.setPen(QColor(color))
    p.drawText(QRectF(x, y, width, height), flags, text)


def shape(*points):
    return QPolygonF([QPointF(*point) for point in points])


FLAG = ("#f1592a", "#80bc42", "#2d9fdb", "#fdc413")


def flag(p, x, y, size, colors=FLAG, wave=0.1, lean=0.12, gap=0.05, edge=None):
    """Four panes in the wind, from the top left. Without wave and lean, four flat squares."""
    def bend(u, v):
        return QPointF(x + size * (u + lean * (0.5 - v)), y + size * (v + wave * sin(2 * pi * u) * 0.75 - wave * 0.4 * (u - 0.5)))

    half = (1 - gap) / 2
    for i, color in enumerate(colors):
        left, top = (i % 2) * (half + gap), (i // 2) * (half + gap)
        path = QPainterPath(bend(left, top))
        for k in range(1, 13):
            path.lineTo(bend(left + half * k / 12, top))
        for k in range(12, -1, -1):
            path.lineTo(bend(left + half * k / 12, top + half))
        path.closeSubpath()
        p.setPen(QPen(QColor(edge), size * 0.05) if edge else Qt.PenStyle.NoPen)
        if wave:
            light = QLinearGradient(bend(left, top), bend(left + half, top + half))
            light.setColorAt(0, QColor(color).lighter(128))
            light.setColorAt(1, QColor(color).darker(112))
            p.setBrush(light)
        else:
            p.setBrush(QColor(color))
        p.drawPath(path)


def pixels(p, rows, colors, x, y, size):
    """A small picture made of squares. Each letter of the rows names a color, a space or a dot is empty."""
    for j, row in enumerate(rows):
        for i, letter in enumerate(row):
            if letter in colors:
                p.fillRect(QRectF(x + i * size, y + j * size, size, size), QColor(colors[letter]))


# --- Icons, on a square of 32 --------------------------------------------------------------------------------------

def folder(p, front="#ffd968", mark=None):
    box(p, 3, 6, 13, 8, "#d9a22b", "#a87616", 2)
    box(p, 3, 9, 26, 17, "#e8b23c", "#a87616", 2)
    if mark:
        box(p, 9, 4, 15, 14, "#ffffff", "#9aa7b8", 1, 0.7)
        mark(p)
    page = QRectF(2, 13, 28, 14)
    box(p, 2, 13, 28, 14, ramp(page, (0, QColor(front).lighter(118)), (1, front)), "#a87616", 2)


def tune(p):
    p.setPen(QPen(QColor("#3a67c8"), 1.6))
    p.drawLine(QPointF(15, 6), QPointF(15, 13))
    p.drawLine(QPointF(15, 6), QPointF(20, 5))


def view(p):
    p.fillRect(QRectF(10.5, 5.5, 12, 7), QColor("#7cc0f5"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#4fa546"))
    p.drawPolygon(shape((10.5, 12.5), (15, 8), (19, 12.5)))


def lines(p):
    p.setPen(QPen(QColor("#7d8ca3"), 1))
    for y in (7, 9.5, 12):
        p.drawLine(QPointF(11.5, y), QPointF(21.5, y))


def computer(p):
    box(p, 4, 4, 22, 17, "#dfe5ee", "#5d6c84", 2)
    box(p, 6, 6, 18, 13, ramp(QRectF(6, 6, 18, 13), (0, "#8fd0ff"), (1, "#1f62c4")))
    box(p, 11, 21, 8, 3, "#b5c0d0", "#5d6c84", 0, 0.7)
    box(p, 7, 24, 17, 4, "#dfe5ee", "#5d6c84", 1)


def drive(p):
    box(p, 3, 11, 26, 12, ramp(QRectF(3, 11, 26, 12), (0, "#f4f6f9"), (1, "#a7b2c1")), "#66738a", 2)
    box(p, 5, 18, 22, 3, "#76849b", radius=1)
    box(p, 23, 13.5, 3, 2.5, "#4cd964", "#2a8a3c", 1, 0.5)


def globe(p):
    p.setPen(QPen(QColor("#1d5fae"), 1))
    p.setBrush(glow(13, 11, 18, (0, "#c8ecff"), (0.45, "#4aa7ec"), (1, "#15509c")))
    p.drawEllipse(QRectF(4, 4, 24, 24))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#58b84c"))
    p.drawPolygon(shape((9, 8), (15, 7), (17, 11), (13, 15), (12, 19), (8, 15)))
    p.drawPolygon(shape((19, 14), (25, 13), (25, 19), (20, 24), (17, 19)))


def letter(p):
    box(p, 3, 8, 26, 17, ramp(QRectF(3, 8, 26, 17), (0, "#ffffff"), (1, "#cfe0f5")), "#5b7fae", 2)
    p.setPen(QPen(QColor("#5b7fae"), 1.2))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPolyline(shape((4, 9.5), (16, 19), (28, 9.5)))


def gear(p, color="#6d7f97"):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    for i in range(8):
        p.save()
        p.translate(16, 16)
        p.rotate(45 * i)
        p.drawRoundedRect(QRectF(-2.6, -12.5, 5.2, 7), 1, 1)
        p.restore()
    p.drawEllipse(QRectF(7, 7, 18, 18))
    p.setBrush(QColor("#f4f7fb"))
    p.drawEllipse(QRectF(12, 12, 8, 8))


def panel(p):
    box(p, 3, 5, 26, 22, "#f3f6fb", "#4f6c9c", 2)
    box(p, 3, 5, 26, 5, "#3f7fd8", radius=1)
    for i, color in enumerate(("#e2574c", "#4caf50", "#ff9f1a")):
        p.setPen(QPen(QColor("#a3b1c6"), 1.4))
        p.drawLine(QPointF(6, 14 + 4 * i), QPointF(26, 14 + 4 * i))
        box(p, 9 + 5 * i, 12.4 + 4 * i, 3.6, 3.4, color, radius=1)


def lens(p):
    p.setPen(QPen(QColor("#c98a2b"), 4, cap=Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(19, 19), QPointF(27, 27))
    p.setPen(QPen(QColor("#5d6c84"), 2))
    p.setBrush(QColor("#d6efff"))
    p.drawEllipse(QRectF(5, 5, 16, 16))


def question(p):
    p.setPen(QPen(QColor("#1c4fae"), 1))
    p.setBrush(glow(12, 10, 18, (0, "#9fc6ff"), (1, "#1f5fd0")))
    p.drawEllipse(QRectF(4, 4, 24, 24))
    write(p, "?", 4, 4, 24, 24, 19, "#ffffff", True, "center")


def run(p):
    box(p, 3, 7, 26, 18, "#ffffff", "#4f6c9c", 2)
    box(p, 3, 7, 26, 5, "#3f7fd8", radius=1)
    box(p, 7, 16, 18, 5, "#ffffff", "#8a9ab4", 0, 0.8)


def printer(p):
    box(p, 9, 4, 14, 10, "#ffffff", "#8a9ab4", 0, 0.8)
    box(p, 4, 12, 24, 11, ramp(QRectF(4, 12, 24, 11), (0, "#eef1f5"), (1, "#aab4c2")), "#66738a", 2)
    box(p, 8, 19, 16, 8, "#ffffff", "#8a9ab4", 0, 0.8)


def film(p):
    p.setPen(QPen(QColor("#c45a12"), 1))
    p.setBrush(glow(12, 10, 20, (0, "#ffd9a0"), (1, "#f07a1c")))
    p.drawEllipse(QRectF(4, 4, 24, 24))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#ffffff"))
    p.drawPolygon(shape((13, 10), (22, 16), (13, 22)))


def bin(p):  # noqa: A001 - the name of the icon
    p.setPen(QPen(QColor("#7f95ab"), 1))
    p.setBrush(ramp(QRectF(8, 8, 16, 20), (0, "#f3f9ff"), (1, "#b3cbe0"), across=True))
    p.drawPolygon(shape((7, 8), (25, 8), (22.5, 28), (9.5, 28)))
    p.drawEllipse(QRectF(7, 5, 18, 6))


def picture(p):
    box(p, 4, 5, 24, 22, "#1f6fd6", radius=4)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#ffffff"))
    p.drawEllipse(QRectF(18, 9, 5, 5))
    p.setBrush(QColor("#bfe0ff"))
    p.drawPolygon(shape((6, 25), (13, 14), (18, 21), (21, 18), (26, 25)))


def bag(p):
    box(p, 5, 10, 22, 18, "#1b74d8", radius=4)
    p.setPen(QPen(QColor("#1b74d8"), 2.2))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(11, 4, 10, 12), 0, 180 * 16)
    flag(p, 11.5, 14.5, 9, ("#ffffff",) * 4, 0, 0, 0.12)


def sheet(p):
    box(p, 7, 4, 19, 24, "#ffffff", "#7d9cc4", 2)
    box(p, 7, 4, 19, 5, "#53b1ee", radius=2)
    p.setPen(QPen(QColor("#9db0c8"), 1.2))
    for y in (13, 17, 21, 25):
        p.drawLine(QPointF(10, y), QPointF(23, y))


def sums(p):
    box(p, 6, 4, 20, 24, "#4a5b72", radius=3)
    box(p, 9, 7, 14, 5, "#bfe6c8", radius=1)
    for i in range(9):
        box(p, 9 + 5 * (i % 3), 14.5 + 4.2 * (i // 3), 4, 3.2, "#ff9f1a" if i == 8 else "#e9eef5", radius=0.8)


def tile(p, color):
    """The icon of a program that has none of its own."""
    box(p, 4, 4, 24, 24, ramp(QRectF(4, 4, 24, 24), (0, QColor(color).lighter(135)), (1, QColor(color).darker(115))),
        QColor(color).darker(150), 5)
    box(p, 8, 9, 16, 13, "#ffffff", radius=1.5)
    box(p, 8, 9, 16, 3.4, QColor(color).darker(130), radius=1)
    p.setPen(QPen(QColor(color).darker(120), 1.4))
    p.drawPolyline(shape((11, 15), (13.5, 17), (11, 19)))


def chip(p):
    p.setPen(QPen(QColor("#8a6a1c"), 1.6))
    for i in range(4):
        at = 10 + 4 * i
        p.drawLine(QPointF(at, 3), QPointF(at, 29))
        p.drawLine(QPointF(3, at), QPointF(29, at))
    box(p, 6, 6, 20, 20, ramp(QRectF(6, 6, 20, 20), (0, "#5c6b80"), (1, "#2c3646")), "#1b222d", 2)
    box(p, 11, 11, 10, 10, ramp(QRectF(11, 11, 10, 10), (0, "#c9d6e8"), (1, "#8d9db5")), "#5f6f87", 1)


def stick(p):
    box(p, 2, 9, 28, 13, ramp(QRectF(2, 9, 28, 13), (0, "#4cb35c"), (1, "#1f7a34")), "#14552a", 1)
    for i in range(4):
        box(p, 5 + 6 * i, 11.5, 4.4, 6.5, "#26303c", radius=0.6)
    for i in range(11):
        box(p, 4 + 2.3 * i, 20, 1.4, 4, "#f2c94c")


def thermo(p):
    box(p, 12, 2, 8, 20, "#ffffff", "#66738a", 4, 1.4)
    p.setPen(QPen(QColor("#66738a"), 1.4))
    p.setBrush(QColor("#ffffff"))
    p.drawEllipse(QRectF(9, 17, 14, 13))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#e2403a"))
    p.drawEllipse(QRectF(11.4, 19.2, 9.2, 8.8))
    p.drawRect(QRectF(14.3, 9, 3.4, 14))


def watch(p):
    p.setPen(QPen(QColor("#3a67c8"), 2))
    p.setBrush(glow(13, 11, 20, (0, "#ffffff"), (1, "#cfe0f5")))
    p.drawEllipse(QRectF(4, 4, 24, 24))
    p.setPen(QPen(QColor("#1f3f86"), 2.2, cap=Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(16, 16), QPointF(16, 8.5))
    p.drawLine(QPointF(16, 16), QPointF(21.5, 18.5))


def arrow(p, color, down=True):
    p.setPen(QPen(QColor(color).darker(150), 1.2, join=Qt.PenJoinStyle.RoundJoin))
    p.setBrush(ramp(QRectF(4, 4, 24, 24), (0, QColor(color).lighter(140)), (1, color)))
    points = (11, 4), (21, 4), (21, 15), (28, 15), (16, 28), (4, 15), (11, 15)
    p.drawPolygon(shape(*((x, y if down else 32 - y) for x, y in points)))


def cell(p):
    box(p, 27, 12, 3, 8, "#66738a", radius=1)
    box(p, 3, 8, 24, 16, "#ffffff", "#66738a", 3, 1.6)
    box(p, 5.5, 10.5, 14, 11, ramp(QRectF(5, 10, 14, 11), (0, "#8fe07a"), (1, "#2c9a28")), radius=1)


def adapter(p):
    box(p, 2, 9, 28, 15, ramp(QRectF(2, 9, 28, 15), (0, "#4a90d9"), (1, "#1d4f8c")), "#143a69", 2)
    p.setPen(QPen(QColor("#d9e6f5"), 1.4))
    p.setBrush(QColor("#2c3646"))
    p.drawEllipse(QRectF(13, 10.5, 12, 12))
    p.drawLine(QPointF(19, 11), QPointF(19, 22))
    p.drawLine(QPointF(13.5, 16.5), QPointF(24.5, 16.5))
    box(p, 7, 24, 13, 3, "#f2c94c")


def wave(p):
    box(p, 3, 5, 26, 22, "#12202b", "#5d6c84", 3)
    p.setPen(QPen(QColor("#3df06a"), 2, join=Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline(shape((6, 17), (10, 17), (13, 9), (17, 23), (20, 14), (22, 17), (26, 17)))


def antenna(p):
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i, color in enumerate(("#2f7de1", "#4a94ee", "#7db4f7")):
        p.setPen(QPen(QColor(color), 3, cap=Qt.PenCapStyle.RoundCap))
        r = 5 + 5 * i
        p.drawArc(QRectF(16 - r, 24 - r, 2 * r, 2 * r), 48 * 16, 84 * 16)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#2f7de1"))
    p.drawEllipse(QRectF(13.6, 21.8, 4.8, 4.8))


def steps(p):
    box(p, 3, 4, 26, 24, "#ffffff", "#4f6c9c", 2)
    box(p, 3, 4, 26, 5, "#3f7fd8", radius=1)
    for i, long in enumerate((17, 11, 14)):
        box(p, 6, 12 + 5 * i, long, 3, ("#4caf50", "#ff9f1a", "#e2574c")[i], radius=1)


def seed(p):
    """The heart of the system: a small hexagon that lights up."""
    p.setPen(QPen(QColor("#8a4b12"), 1.4))
    p.setBrush(glow(14, 12, 18, (0, "#ffe9a8"), (0.6, "#f5a623"), (1, "#c96a10")))
    p.drawPolygon(shape(*((16 + 12 * sin(pi * i / 3), 16 - 12 * cos(pi * i / 3)) for i in range(6))))
    box(p, 12, 12, 8, 8, "#7a3f0c", radius=2)


def power(p, color="#e04a2c"):
    box(p, 4, 4, 24, 24, ramp(QRectF(4, 4, 24, 24), (0, QColor(color).lighter(140)), (1, color)), "#ffffff", 4, 1.4)
    p.setPen(QPen(QColor("#ffffff"), 2.6, cap=Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(10, 10.5, 12, 12), 130 * 16, 280 * 16)
    p.drawLine(QPointF(16, 8.5), QPointF(16, 15.5))


def key(p):
    box(p, 4, 4, 24, 24, ramp(QRectF(4, 4, 24, 24), (0, "#ffd97a"), (1, "#e8a51e")), "#ffffff", 4, 1.4)
    p.setPen(QPen(QColor("#ffffff"), 2.6, cap=Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QRectF(9, 9, 7.5, 7.5))
    p.drawLine(QPointF(15.5, 15.5), QPointF(22.5, 22.5))
    p.drawLine(QPointF(20, 20), QPointF(22.3, 17.7))


def speaker(p, color="#4a6fb0"):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawPolygon(shape((5, 12), (10, 12), (17, 5.5), (17, 26.5), (10, 20), (5, 20)))
    p.setPen(QPen(QColor(color), 2.2, cap=Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(13, 10, 9, 12), -60 * 16, 120 * 16)
    p.drawArc(QRectF(12, 6, 16, 20), -58 * 16, 116 * 16)


def button(p, *shapes, color="#3f7fd8"):
    """A round button of a music player."""
    p.setPen(QPen(QColor("#ffffff"), 1.4))
    p.setBrush(ramp(QRectF(3, 3, 26, 26), (0, QColor(color).lighter(140)), (1, color)))
    p.drawEllipse(QRectF(3, 3, 26, 26))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#ffffff"))
    for points in shapes:
        p.drawPolygon(shape(*points))


def play(p):
    button(p, ((10, 10), (17, 16), (10, 22)), ((19, 10), (21, 10), (21, 22), (19, 22)), ((22.5, 10), (24.5, 10), (24.5, 22), (22.5, 22)))


def skip(p, way=1):
    def turned(*points):
        return tuple((16 + way * (x - 16), y) for x, y in points)
    button(p, turned((8, 10.5), (15, 16), (8, 21.5)), turned((14.5, 10.5), (21.5, 16), (14.5, 21.5)),
           turned((21.5, 10.5), (23.5, 10.5), (23.5, 21.5), (21.5, 21.5)))


def sound(p, sign):
    """A loudspeaker with a plus, a minus or a cross."""
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#4a6fb0"))
    p.drawPolygon(shape((3, 12), (8, 12), (15, 5.5), (15, 26.5), (8, 20), (3, 20)))
    p.setPen(QPen(QColor("#d2492f" if sign == "×" else "#4a6fb0"), 2.8, cap=Qt.PenCapStyle.RoundCap))
    if sign == "×":
        p.drawLine(QPointF(20, 12), QPointF(28, 20))
        p.drawLine(QPointF(28, 12), QPointF(20, 20))
    else:
        p.drawLine(QPointF(19.5, 16), QPointF(28.5, 16))
        if sign == "+":
            p.drawLine(QPointF(24, 11.5), QPointF(24, 20.5))


def terminal(p):
    box(p, 3, 5, 26, 22, ramp(QRectF(3, 5, 26, 22), (0, "#3c464f"), (1, "#1c2329")), "#aab6bf", 3, 1.4)
    p.setPen(QPen(QColor("#8ff0a4"), 2.2, cap=Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPolyline(shape((8, 11), (12.5, 15), (8, 19)))
    p.drawLine(QPointF(15, 20.5), QPointF(22, 20.5))


def note(p):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#8a4fd3"))
    p.drawEllipse(QRectF(5, 20, 9, 7))
    p.drawEllipse(QRectF(18, 17, 9, 7))
    p.drawPolygon(shape((11.5, 8), (27, 4), (27, 20), (24.5, 20), (24.5, 10), (14, 12.6), (14, 23), (11.5, 23)))


def trail(p):
    """The flag of 1995 and the squares that follow it."""
    flag(p, 8, 2, 23, ("#ff3a1f", "#25b135", "#2a4bff", "#ffd400"), 0.1, 0.06, 0.12, "#000000")
    for j in range(5):
        for i in range(3):
            p.fillRect(QRectF(1 + i * 2.5, 5 + 5 * j + 0.9 * i, 1.6, 2), QColor(("#ff3a1f", "#2a4bff")[j // 3] if i else "#000000"))


ICONS = {
    "trail": trail,
    "chip": chip, "stick": stick, "thermo": thermo, "watch": watch, "down": lambda p: arrow(p, "#3fa34d"),
    "up": lambda p: arrow(p, "#3f7fd8", False), "cell": cell, "adapter": adapter, "wave": wave, "antenna": antenna, "steps": steps,
    "seed": seed, "power": power, "key": key, "speaker": speaker, "white speaker": lambda p: speaker(p, "#ffffff"), "note": note,
    "person": lambda p: person(p, 1, 1, 30),
    "flag": lambda p: flag(p, 3, 4, 24), "panes": lambda p: flag(p, 4, 4, 24, ("#0a7be0", "#1191f2", "#0a86ea", "#2aa5ff"), 0, 0, 0.07),
    "folder": folder, "documents": lambda p: folder(p, mark=lines), "pictures": lambda p: folder(p, mark=view),
    "music": lambda p: folder(p, mark=tune), "computer": computer, "drive": drive, "globe": globe, "letter": letter,
    "gear": gear, "panel": panel, "lens": lens, "help": question, "run": run, "printer": printer, "film": film, "bin": bin,
    "picture": picture, "bag": bag, "sheet": sheet, "sums": sums, "terminal": terminal,
    "play": play, "next": skip, "previous": lambda p: skip(p, -1),
    "louder": lambda p: sound(p, "+"), "quieter": lambda p: sound(p, "−"), "mute": lambda p: sound(p, "×"),
}


# What each icon shows, for the elements of the Studio.
NAMES = {
    "flag": "Flag in the wind", "trail": "Flag of 1995", "panes": "Four panes", "person": "Account", "computer": "Computer",
    "chip": "Processor", "stick": "Memory",
    "drive": "Disk", "adapter": "Graphics", "thermo": "Temperature", "wave": "Frequency", "cell": "Battery", "down": "Download", "up": "Upload",
    "antenna": "Wi-Fi", "globe": "Network", "watch": "Time", "steps": "Processes", "seed": "Kernel", "note": "Song", "speaker": "Sound",
    "folder": "Folder", "documents": "Documents", "pictures": "Pictures", "music": "Music", "letter": "Mail", "gear": "Settings",
    "panel": "Control Panel", "lens": "Search", "help": "Help", "run": "Run…", "printer": "Printer", "film": "Videos", "bin": "Recycle Bin",
    "picture": "Photos", "bag": "Store", "sheet": "Notes", "sums": "Calculator", "key": "Log off", "power": "Shut down", "terminal": "Terminal",
    "previous": "Previous track", "play": "Play or pause", "next": "Next track", "louder": "Louder", "quieter": "Quieter", "mute": "Mute or unmute",
    "#4a86d8": "Program", "#3fa36b": "Green program", "#d8733f": "Orange program", "#8a63c9": "Violet program", "#c9524f": "Red program",
}
# The icon of each reading.
MARKS = {
    "cpu.load": "chip", "cpu.average": "chip", "cpu.freq": "wave", "cpu.temp": "thermo", "memory.used": "stick", "memory.free": "stick",
    "memory.swap": "stick", "disk.used": "drive", "disk.free": "drive", "disk.read": "drive", "disk.write": "drive", "net.down": "down",
    "net.up": "up", "net.address": "globe", "wifi.signal": "antenna", "gpu.load": "adapter", "gpu.active": "adapter", "gpu.temp": "thermo",
    "net.public": "globe", "cpu.power": "chip", "gpu.fan": "adapter",
    "battery.charge": "cell", "battery.power": "cell", "uptime": "watch", "process.count": "steps", "system.name": "person",
    "system.kernel": "seed", "system.host": "computer",
}


def icon(p, name, x, y, size=32):
    p.save()
    p.translate(x, y)
    p.scale(size / 32, size / 32)
    if name in ICONS:
        ICONS[name](p)
    else:
        tile(p, name)
    p.restore()


def person(p, x, y, size):
    """The picture of the account: a penguin on a lawn."""
    p.save()
    p.translate(x, y)
    p.scale(size / 48, size / 48)
    p.setClipRect(QRectF(0, 0, 48, 48), Qt.ClipOperation.IntersectClip)
    p.fillRect(QRectF(0, 0, 48, 48), ramp(QRectF(0, 0, 48, 48), (0, "#8fd3ff"), (0.68, "#dff4ff"), (0.69, "#6cc04a"), (1, "#3b8f2c")))
    p.setPen(Qt.PenStyle.NoPen)
    for color, place in (("#20262e", (12, 7, 24, 36)), ("#ffffff", (16, 17, 16, 24)), ("#20262e", (15, 6, 18, 17)),
                         ("#ffffff", (18, 11, 6, 7)), ("#ffffff", (24, 11, 6, 7)), ("#20262e", (20.5, 13, 2.6, 3.4)),
                         ("#20262e", (25, 13, 2.6, 3.4)), ("#f5a623", (13, 38, 10, 6)), ("#f5a623", (25, 38, 10, 6))):
        p.setBrush(QColor(color))
        p.drawEllipse(QRectF(*place))
    p.setBrush(QColor("#f5a623"))
    p.drawPolygon(shape((20, 18), (28, 18), (24, 23)))
    p.restore()


# --- Wallpapers ------------------------------------------------------------------------------------------------------

def grain(x, y, seed):
    value = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    value = (value ^ value >> 13) * 1274126177 & 0xFFFFFFFF
    return ((value ^ value >> 16) & 0xFFFF) / 0xFFFF


def noise(x, y, seed):
    """Soft noise between 0 and 1."""
    i, j = int(x), int(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    top = grain(i, j, seed) * (1 - u) + grain(i + 1, j, seed) * u
    return top * (1 - v) + (grain(i, j + 1, seed) * (1 - u) + grain(i + 1, j + 1, seed) * u) * v


def cloudy(x, y, seed, parts=5):
    total, share = 0.0, 0.5
    for _ in range(parts):
        total += share * noise(x, y, seed)
        x, y, share = x * 2.03 + 11, y * 2.03 + 5, share / 2
    return total


@lru_cache(maxsize=8)
def clouds(columns, rows, seed, wide=5.0, high=4.0, cover=0.5, soft=0.22):
    """White clouds with a gray underside, thinner toward the bottom. Drawn small, enlarged by the wallpaper."""
    image = QImage(columns, rows, QImage.Format.Format_ARGB32)
    for j in range(rows):
        for i in range(columns):
            x, y = i / columns * wide, j / rows * high
            thick = cloudy(x, y, seed) - 0.10 * (j / rows)
            alpha = max(0.0, min(1.0, (thick - cover) / soft))
            light = max(0.0, min(1.0, 0.75 + 2.2 * (thick - cloudy(x - 0.05, y - 0.13, seed, 3))))
            color = round(205 + 50 * light)
            image.setPixelColor(i, j, QColor(color, min(255, color + 4), 255, round(255 * alpha * alpha * (3 - 2 * alpha))))
    return image


def meadow(p, wide, high):
    """A green hill under a blue sky."""
    p.fillRect(QRectF(0, 0, wide, high), ramp(QRectF(0, 0, wide, high * 0.75), (0, "#2f6fd6"), (0.55, "#7fb2f0"), (1, "#d8ebfb")))
    p.setRenderHint(p.RenderHint.SmoothPixmapTransform)
    p.drawImage(QRectF(0, 0, wide, high * 0.72), clouds(260, 130, 7))
    far = QPainterPath(QPointF(wide * 0.42, high))
    far.lineTo(wide * 0.42, high * 0.74)
    far.cubicTo(QPointF(wide * 0.6, high * 0.62), QPointF(wide * 0.82, high * 0.60), QPointF(wide, high * 0.70))
    far.lineTo(wide, high)
    p.fillPath(far, ramp(QRectF(0, high * 0.6, wide, high * 0.4), (0, "#8fc957"), (0.5, "#4f9a35"), (1, "#2f6f22")))
    near = QPainterPath(QPointF(0, high))
    near.lineTo(0, high * 0.60)
    near.cubicTo(QPointF(wide * 0.25, high * 0.55), QPointF(wide * 0.5, high * 0.68), QPointF(wide * 0.68, high * 0.78))
    near.cubicTo(QPointF(wide * 0.82, high * 0.85), QPointF(wide * 0.92, high * 0.86), QPointF(wide, high * 0.86))
    near.lineTo(wide, high)
    p.fillPath(near, ramp(QRectF(0, high * 0.55, wide, high * 0.45), (0, "#a4d65c"), (0.3, "#6fb53e"), (1, "#357a24")))
    p.setClipPath(near.united(far))
    for i in range(900):  # blades of grass and small flowers
        x, y = grain(i, 1, 3) * wide, high * (0.58 + 0.42 * grain(i, 2, 3))
        size = 1 + 3 * (y / high - 0.55)
        p.setPen(QPen(QColor(255, 236, 120, 150) if i % 19 == 0 else QColor(190, 230, 110, 60) if i % 2 else QColor(20, 70, 20, 50), 1))
        p.drawLine(QPointF(x, y), QPointF(x + size * (grain(i, 4, 3) - 0.5), y - 2 * size))
    p.setClipping(False)


def ribbons(p, wide, high):
    """The blue light of 2009, with the flag in the middle."""
    light = glow(wide * 0.46, high * 0.56, wide * 0.72, (0, "#59c9f5"), (0.3, "#2191d8"), (0.62, "#1557a8"), (1, "#0a2a66"))
    p.fillRect(QRectF(0, 0, wide, high), light)
    for i in range(5):
        path = QPainterPath(QPointF(-20, high * (1.02 - 0.06 * i)))
        path.cubicTo(QPointF(wide * 0.3, high * (1.0 - 0.12 * i)), QPointF(wide * (0.55 + 0.05 * i), high * (0.8 - 0.14 * i)),
                     QPointF(wide * (0.72 + 0.09 * i), -20))
        for width, alpha in ((26, 10), (9, 20), (1.6, 90 - 12 * i)):
            p.strokePath(path, QPen(QColor(190, 240, 255, alpha), width))


def petals(p, wide, high):
    """Folded blue ribbons on a pale sky."""
    p.fillRect(QRectF(0, 0, wide, high), ramp(QRectF(0, 0, wide, high), (0, "#dcebf9"), (1, "#a9cdf0")))
    middle, low = wide / 2, high * 0.98
    for i in range(13):
        turn = -1.32 + 2.64 * i / 12
        far = high * (0.98 + 0.10 * sin(i * 2.3))
        tip = QPointF(middle + far * sin(turn) * 1.15, low - far * cos(turn))
        side = QPointF(cos(turn), sin(turn)) * (high * 0.20)
        root = QPointF(middle, low)
        path = QPainterPath(root)
        path.cubicTo(root + (tip - root) * 0.35 - side, tip - side * 1.25, tip)
        path.cubicTo(tip + side * 0.85, root + (tip - root) * 0.45 + side * 0.9, root)
        fold = QLinearGradient(tip - side, tip + side)
        for at, color in ((0, "#0a3fb8"), (0.45, "#2f86f0"), (0.62, "#8fc8ff"), (1, "#1459d6")):
            fold.setColorAt(at, QColor(color))
        p.setOpacity(0.93)
        p.fillPath(path, fold)
        p.strokePath(path, QPen(QColor(255, 255, 255, 60), 1))
    p.setOpacity(1)
