"""Tools for the models that draw a whole desktop: places in pixels, letters, icons and wallpapers. Everything is drawn here."""

from functools import lru_cache
from math import cos, pi, sin

import forms
import scene_store as store
from kit import Kit
from language import tr
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainterPath, QPen, QPolygonF, QRadialGradient

LETTERS = ["Segoe UI", "Tahoma", "Noto Sans", "DejaVu Sans"]


class Desk(Kit):
    """A model placed in pixels from the top left, like the desktop it recalls."""

    def spot(self, x, y, width, height):
        """Center and size in scene units."""
        return ((x + width / 2) / store.PIXELS - self.wide / 2, self.high / 2 - (y + height / 2) / store.PIXELS,
                width / store.PIXELS, height / store.PIXELS)

    def put(self, kind, x, y, width, height, color, **values):
        return self.add(kind, *self.spot(x, y, width, height), color, **values)

    def words(self, text, x, y, width, height, color, align="left"):
        return self.put("Text", x, y, width, height, color, text=text[:120], name=text[:120], align=align)

    def show(self, source, x, y, width, height, color, align="left", **values):
        self.reading(source, *self.spot(x, y, width, height), align, color, **values)

    def paint(self, draw, scale=1.6):
        """Paint the wallpaper and everything that does not change, in pixels."""
        wide, high = self.scene["size"]

        def scaled(p):
            p.scale(scale, scale)
            draw(p)

        self.picture(forms.picture(self.assets, round(wide * scale), round(high * scale), scaled), 0, 0, self.wide, self.high,
                     name=tr("Background"))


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


ICONS = {
    "folder": folder, "documents": lambda p: folder(p, mark=lines), "pictures": lambda p: folder(p, mark=view),
    "music": lambda p: folder(p, mark=tune), "computer": computer, "drive": drive, "globe": globe, "letter": letter,
    "gear": gear, "panel": panel, "lens": lens, "help": question, "run": run, "printer": printer, "film": film, "bin": bin,
    "picture": picture, "bag": bag, "sheet": sheet, "sums": sums,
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
