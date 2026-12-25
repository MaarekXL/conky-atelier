"""Models drawn pixel by pixel: a few colors, dithered skies and small characters. Everything is drawn here."""

from contextlib import contextmanager
from pathlib import Path

import forms
import pictures
from desk import Desk, grain, noise
from kit import rates, title
from language import tr
from PyQt6.QtCore import QPointF, QRect, Qt
from PyQt6.QtGui import QColor, QImage, QPainter

CELL = 4  # pixels of the window for one square of the drawing
ORDER = (0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5)

HERO = """
....KKKKKK......
...KHHHHHHK.....
..KHHHHHHHhK....
..KHHKKKKKhK....
..KHKFFFFKhK....
..KHKFKFKFK..S..
...KKFFFFFK..S..
..KRKKFFFKK..S..
.KRRKBBBBBK..S..
.KRRBBBGBBBK.S..
.KRRBBBBBBFKKSK.
.KrRbBBBBbKGGGK.
.KrrKGGGGK..LK..
..KrKbBBbK..K...
...KKbKKbK......
....KLKKLK......
....KLLKLLK.....
....KKKKKKK.....
"""
SLIME = """
................
.....KKKKKK.....
...KKPPPPPPKK...
..KPPWPPPPPPPK..
..KPWPPPPPPPPK..
.KPPPKPPPPKPPPK.
.KPPPKPPPPKPPPK.
.KPPPPPKKPPPPpK.
.KpPPPPPPPPPppK.
..KKpppppppppK..
....KKKKKKKKK...
"""
CAT = """
..K...K.....
..KK.KK.....
..KKKKK.....
..KYKYK.....
..KKKKK.....
...KKK......
..KKKKKK....
..KKKKKKK...
..KKKKKKKK..
..KKKKKKKK..
..KKKKKKKK..
"""
TAILS = ("..........K.", ".........KK.", "..........KK", "..........K.", ".........KK."), \
        ("...........K", "...........K", "..........KK", "..........K.", ".........KK.")
PAINTS = {"K": "#1a1423", "H": "#dbe3f0", "h": "#8f9bb5", "F": "#f6c99c", "R": "#e0404b", "r": "#9c2440", "B": "#4a7ff0", "b": "#2b4aa8",
          "S": "#f4f8ff", "G": "#ffcd4a", "L": "#8a5a34", "P": "#b678f2", "p": "#7a42b8", "W": "#ffffff", "Y": "#ffe066"}


class Arcade(Desk):
    """A model whose drawing has large pixels. Its texts use the pixel font."""

    def __init__(self, assets, sampler, palette, size):
        super().__init__(assets, sampler, palette, size, "Pixel")
        self.columns, self.rows = size[0] // CELL, size[1] // CELL

    def board(self, transparent=False):
        image = QImage(self.columns, self.rows, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent if transparent else QColor(self.palette.background))
        return image

    @contextmanager
    def cel(self, name, **values):
        """One part of the drawing. The picture keeps only the squares that it paints."""
        board = self.board(True)
        yield board
        x, y, width, height = area = forms.bounds(board)
        self.lay(board.copy(*area), x, y, name, **values)

    def window(self, name, *area):
        with self.cel(name) as board:
            frame(board, *area)

    def lay(self, image, x=0, y=0, name=None, **values):
        """Show a drawing at its place, counted in squares."""
        large = image.scaled(image.width() * CELL, image.height() * CELL)
        texture = forms.picture(self.assets, large.width(), large.height(), lambda p: p.drawImage(QPointF(0, 0), large))
        return self.place(texture, x, y, image.width(), image.height(), name or tr("Wallpaper"), **{"locked": name is None, **values})

    def place(self, texture, x, y, width, height, name, **values):
        return self.put("Image", x * CELL, y * CELL, width * CELL, height * CELL, "#ffffff", texture=texture, name=name, **values)

    def sprite(self, frames, x, y, rate, name):
        """A small character that moves. The frames share one picture, as in pictures.py."""
        columns, rows = pictures.grid(len(frames))
        wide, high = frames[0].width() * CELL, frames[0].height() * CELL

        def paint(p):
            for i, frame in enumerate(frames):
                p.drawImage(QPointF(i % columns * wide, i // columns * high), frame.scaled(wide, high))

        texture = forms.picture(self.assets, columns * wide, rows * high, paint)
        return self.place(texture, x, y, frames[0].width(), frames[0].height(), name, frames=len(frames), rate=rate)

    def say(self, text, x, y, width, color, squares=2, align="left"):
        """A text whose own pixels take this number of pixels."""
        return self.words(text, x, y, width, squares * 10 / 0.88, color, align)

    def tell(self, source, x, y, width, color, squares=2, align="left", **values):
        self.show(source, x, y, width, squares * 10 / 0.88, color, align, **values)


def fill(image, x, y, width, height, color):
    p = QPainter(image)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
    p.fillRect(QRect(round(x), round(y), round(width), round(height)), QColor(color))
    p.end()


def dither(image, top, bottom, *colors):
    """Colors from the top to the bottom, mixed in a pattern between two of them."""
    paints = [QColor(color).rgb() for color in colors]
    for y in range(max(0, top), min(bottom, image.height())):
        level = (y - top) / max(1, bottom - top - 1) * (len(paints) - 1)
        base = min(int(level), len(paints) - 2)
        for x in range(image.width()):
            image.setPixel(x, y, paints[base + (level - base > (ORDER[y % 4][x % 4] + 0.5) / 16)])


def ridge(image, base, height, stretch, seed, color, light=None):
    """Hills or mountains. light marks the tops."""
    paint, shine = QColor(color).rgb(), QColor(light or color).rgb()
    for x in range(image.width()):
        up = noise(x / stretch + 40, seed * 9.1, seed) * 0.75 + noise(x / stretch * 3 + 9, seed * 3.7, seed) * 0.25
        top = round(base - height * up)
        for y in range(max(0, top), image.height()):
            image.setPixel(x, y, shine if y < top + 2 or (y < top + 7 and (x + y) % 3 == 0) else paint)


def stamp(image, rows, x, y, paints=PAINTS):
    lines = rows.split() if isinstance(rows, str) else rows
    for j, line in enumerate(lines):
        for i, letter in enumerate(line):
            if letter in paints and image.valid(x + i, y + j):
                image.setPixelColor(x + i, y + j, QColor(paints[letter]))


def disc(image, x, y, radius, color):
    paint = QColor(color)
    for j in range(-radius, radius + 1):
        for i in range(-radius, radius + 1):
            if i * i + j * j <= radius * radius + radius * 0.6 and image.valid(x + i, y + j):
                image.setPixelColor(x + i, y + j, paint)


def pine(image, x, base, high, color, light):
    for j in range(high):
        reach = 1 + (j * 5 // high % 2 + j) * high // (3 * high + 6)
        fill(image, x - reach, base - high + j, 2 * reach + 1, 1, color)
        fill(image, x - reach, base - high + j, max(1, reach // 2), 1, light)
    fill(image, x - 1, base, 3, 3, "#3a2433")


def frame(image, x, y, width, height, face="#242850", edge="#f4e6c1", dark="#120f24"):
    """The window of a role-playing game, with cut corners."""
    fill(image, x + 1, y, width - 2, height, dark)
    fill(image, x, y + 1, width, height - 2, dark)
    fill(image, x + 1, y + 1, width - 2, height - 2, edge)
    fill(image, x + 2, y + 2, width - 4, height - 4, face)
    for i in (x + 1, x + width - 2):
        for j in (y + 1, y + height - 2):
            fill(image, i, j, 1, 1, dark)


def actor(rows, legs):
    """Two frames of a character that breathes. legs rows do not move."""
    lines = rows.split()
    found = []
    for low in (0, 1):
        image = QImage(len(lines[0]), len(lines), QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        body = lines[:-legs]
        stamp(image, (["." * len(lines[0])] + body[:-1] if low else body) + lines[-legs:], 0, 0)
        found.append(image)
    return found


def quest(assets, sampler=None):
    kit = Arcade(assets, sampler, "Sunset", (960, 600))
    kit.scene["background"] = "#1d1536"
    board = kit.board()
    dither(board, 0, 104, "#2a1b5c", "#5a2a86", "#b0407f", "#f06a5e", "#ffb35c", "#ffe39a")
    for i in range(46):
        board.setPixelColor(int(239 * grain(i, 1, 5)), int(44 * grain(i, 2, 5)), QColor("#fff3c4" if i % 3 else "#d9a6ff"))
    kit.lay(board)
    with kit.cel(tr("Sun")) as board:
        disc(board, 176, 70, 15, "#fff0a8")
        disc(board, 176, 70, 12, "#fff9dc")
    with kit.cel(tr("Clouds")) as board:
        for x, y, long in ((20, 50, 34), (30, 47, 18), (126, 46, 40), (138, 43, 20), (196, 42, 30), (60, 56, 26), (205, 58, 24)):
            fill(board, x, y, long, 2, "#ffc9a0" if y > 45 else "#d983b0")
            fill(board, x + 4, y + 2, long - 8, 1, "#c7628f")
    with kit.cel(tr("Mountains")) as board:
        ridge(board, 100, 44, 30, 2, "#6b3a86", "#a35aa0")
    with kit.cel(tr("Castle")) as board:
        for x, up, wide in ((96, 62, 30), (92, 50, 8), (122, 50, 8), (105, 42, 12)):
            fill(board, x, up, wide, 112 - up, "#3a2160")
            for i in range(0, wide, 4):
                fill(board, x + i, up - 2, 2, 2, "#3a2160")
        for x, up in ((95, 56), (125, 56), (110, 48), (104, 70), (115, 70)):
            fill(board, x, up, 2, 3, "#ffd76a")
        fill(board, 111, 32, 1, 9, "#3a2160")
        fill(board, 112, 32, 5, 3, "#ff5a6a")
    with kit.cel(tr("Trees")) as board:
        ridge(board, 112, 22, 44, 5, "#3f2a63", "#6a3f80")
        for i in range(15):
            pine(board, 4 + i * 17, 108 + i * 7 % 5, 16 + i * 5 % 9, "#22324a", "#3d5a63")
    with kit.cel(tr("Meadow")) as board:
        fill(board, 0, 108, 240, 42, "#2f8f4e")
        for x in range(240):
            fill(board, x, 107 - (x * 7 % 5 == 0), 1, 3, "#7ad15a")
            for y in range(112, 150):
                if (x * 31 + y * 17) % 41 == 0:
                    board.setPixelColor(x, y, QColor("#57b84f"))
                elif (x * 13 + y * 29) % 97 == 0:
                    board.setPixelColor(x, y, QColor("#1f6b45"))
    with kit.cel(tr("Flowers")) as board:
        for i in range(9):
            x, y = i * 47 % 236 + 2, 112 + i * 5 % 8
            fill(board, x - 1, y, 3, 1, ("#ff8fb0", "#fff07a", "#ffffff")[i % 3])
            fill(board, x, y - 1, 1, 3, ("#ff8fb0", "#fff07a", "#ffffff")[i % 3])
    shown = kit.percents(4, "battery.charge", "memory.used", "disk.used")
    life, magic, wealth = (shown + shown * 3)[:3]
    ink, gold = "#fff7e0", "#ffcd4a"
    with kit.part(tr("Hero")):
        kit.window(tr("Frame"), 4, 4, 118, 33)
        kit.window(tr("Frame"), 7, 7, 25, 25, "#4a3f86", "#ffcd4a")
        with kit.cel(tr("Portrait")) as board:
            stamp(board, HERO.split()[:12], 11, 11)
        kit.tell("system.host", 140, 27, 130, gold) if kit.has("system.host") else kit.say(tr("Hero"), 140, 27, 130, gold)
        if kit.has("cpu.temp"):
            kit.say(title("cpu.temp"), 270, 27, 130, "#c9b8ff", align="right")
            kit.tell("cpu.temp", 404, 27, 72, ink, align="right")
        for i, (source, color, style) in enumerate(((life, "#ff4d5e", "Hearts"), (magic, "#4aa3ff", "Pixel"))):
            y = 58 + 42 * i
            kit.say(title(source), 140, y, 94, "#c9b8ff")
            kit.bar(source, *kit.spot(236, y - 3, 172, 30 - 6 * i), color, style=style)
            kit.tell(source, 412, y, 64, ink, align="right")
    with kit.part(tr("Clock")):
        kit.window(tr("Frame"), 148, 4, 88, 33)
        kit.put("Clock", 604, 26, 200, 52, ink, align="left")
        kit.put("Date", 604, 90, 150, 24, gold, align="left")
        kit.say("★", 832, 28, 30, gold, 3)
        kit.tell(wealth, 856, 32, 76, ink, 2.4, "right")
        kit.say(title(wealth), 760, 91, 172, "#c9b8ff", align="right")
    kit.sprite(actor(HERO, 4), 62, 92, 2, tr("Hero"))
    with kit.part(tr("Monster")):
        kit.sprite(actor(SLIME, 3), 164, 101, 2.6, tr("Monster"))
        kit.bar("cpu.load", *kit.spot(622, 366, 160, 20), "#b678f2", style="Pixel")
        kit.say(title("cpu.load"), 622, 340, 110, ink)
        kit.tell("cpu.load", 722, 340, 60, gold, align="right")
    with kit.part(tr("Messages")):
        kit.window(tr("Frame"), 4, 126, 232, 21)
        kit.say("▶", 32, 522, 24, gold)
        programs = kit.programs(3)
        for i, source in enumerate(programs):
            kit.tell(source, 60 + 290 * i, 522, 280, ink if i else gold)
        for i, (source, _) in enumerate(rates(kit)[:3]):
            kit.say(title(source), 60 + 290 * i, 552, 130, "#c9b8ff")
            kit.tell(source, 194 + 290 * i, 552, 140, "#c9b8ff")
    return kit.done()


def night(assets, sampler=None):
    kit = Arcade(assets, sampler, "Synthwave", (960, 600))
    kit.scene["background"] = "#0b0a22"
    board = kit.board()
    dither(board, 0, 118, "#0b0a22", "#1c1547", "#43206b", "#8a2f7e", "#d9527a")
    kit.lay(board)
    with kit.cel(tr("Moon")) as board:
        disc(board, 58, 34, 15, "#a5497f")
        disc(board, 58, 34, 13, "#fff0d8")
        for x, y, r in ((62, 40, 2), (56, 44, 1), (66, 32, 1)):
            disc(board, x, y, r, "#e9c9b0")
    board = kit.board(True)
    lights = "#ffd76a", "#ff8fc0", "#7ff0ff", "#ffb35c"
    for layer, (color, edge, low, tall, step) in enumerate((("#2c1b57", "#3b2670", 118, 62, 17), ("#1a1240", "#2a1d5e", 130, 58, 23))):
        x = -6
        while x < 240:
            seed = (x * 73 + layer * 191) & 1023
            wide, high = step - 6 + seed % 11, tall // 2 + seed * 7 % (tall // 2 + 14)
            fill(board, x, low - high, wide, 150, color)
            fill(board, x, low - high, 1, 150, edge)
            if seed % 3 == 0:
                fill(board, x + wide // 2, low - high - 8, 1, 8, color)
                fill(board, x + wide // 2, low - high - 9, 1, 1, "#ff4d6a")
            for j in range(low - high + 4, low + 4, 5):
                for i in range(x + 3, x + wide - 2, 4):
                    lit = (i * 37 + j * 91 + seed) % 11
                    fill(board, i, j, 2, 2, lights[lit] if lit < (3 if layer else 2) else edge)
            x += wide + (2 if layer else -1)
    fill(board, 0, 128, 240, 22, "#120d2b")
    for x in range(240):  # wet street
        for y in range(131, 150):
            if (x * 7 + y * 3) % 23 < 3 and (x // 9 + y // 2) % 3 == 0:
                board.setPixelColor(x, y, QColor(("#8a2f7e", "#2f7f9c", "#b0703a")[x // 30 % 3]))
    fill(board, 0, 128, 240, 1, "#4a357e")
    kit.lay(board, name=tr("Buildings"))
    kit.put("Shader", 0, 0, 960, 600, "#7fb8ff", style="Rain", pixels=150, value=45, opacity=70, name=tr("Rain"))
    shown = kit.percents(4)
    accents = "#ff5cb1", "#2de2f5", "#ffd84a", "#8dff7a"
    boards = [(118 + 60 * (i % 2), 10 + 58 * (i // 2)) for i in range(len(shown))]
    with kit.cel(tr("Poles")) as board:
        for x, y in boards:
            fill(board, x + 8, y + 50, 2, 90, "#0a0820")
            fill(board, x + 42, y + 50, 2, 90, "#0a0820")
    with kit.cel(tr("Roof")) as board:  # where the cat sits
        fill(board, 0, 112, 104, 38, "#0a0820")
        fill(board, 0, 112, 104, 2, "#3b2670")
        for x in range(4, 100, 12):
            fill(board, x, 118, 7, 1, "#1c1547")
    cats = []
    for tail in TAILS:
        image = QImage(12, 11, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        stamp(image, CAT, 0, 0, {"K": "#050412", "Y": "#ffe066"})
        stamp(image, tail, 0, 5, {"K": "#050412"})
        cats.append(image)
    kit.sprite(cats, 82, 101, 1.2, tr("Cat"))
    with kit.part(tr("Clock")):
        kit.window(tr("Neon sign"), 6, 60, 104, 34, "#140d33", "#ff5cb1", "#0a0820")
        kit.put("Clock", 44, 254, 380, 74, "#ffe9ff")
        kit.put("Date", 44, 332, 380, 30, "#2de2f5")
    for (x, y), source, color in zip(boards, shown, accents):
        with kit.part(title(source)):
            kit.window(tr("Neon sign"), x, y, 53, 54, "#140d33", color, "#0a0820")
            kit.gauge(source, *kit.spot(x * CELL + 32, y * CELL + 18, 148, 148)[:3], color, style="Pixel")
            kit.say(title(source), x * CELL + 14, y * CELL + 178, 184, color, align="center")
    y = 482
    for i, source in enumerate(kit.programs(3)):
        kit.tell(source, 24, y + 32 * i, 300, ("#ffd84a", "#d9c8ff", "#a992e0")[i])
    return kit.done()


def logo():
    """The logo of this distribution, from the files that it installs. None when it has none."""
    names = {}
    try:
        for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            names[key] = value.strip("\"'")
    except OSError:
        return None
    found = [name for key in ("LOGO", "ID", "ID_LIKE") for name in names.get(key, "").split()]
    for name in found:
        for path in (f"/usr/share/pixmaps/{name}.png", f"/usr/share/pixmaps/{name}-logo.png",
                     f"/usr/share/icons/hicolor/256x256/apps/{name}.png", f"/usr/share/icons/hicolor/128x128/apps/{name}.png",
                     f"/usr/share/icons/hicolor/256x256/emblems/emblem-{name}.png", f"/usr/share/icons/hicolor/64x64/emblems/emblem-{name}.png",
                     f"/usr/share/pixmaps/{name}-logo-icon.png"):
            image = QImage(path)
            if not image.isNull():
                return image
    return None


PENGUIN = """
......KKKKKK......
.....KKKKKKKK.....
....KKKKKKKKKK....
....KKWWKKWWKK....
....KWKWKWKWKK....
....KWWGGGGWKK....
....KKGGGGGGKK....
....KKWGGGGWKK....
...KKWWWWWWWWKK...
..KKWWWWWWWWWWKK..
..KKWWWWWWWWWWKK..
.KKWWWWWWWWWWWWKK.
.KKWWWWWWWWWWWWKK.
.KKWWWWWWWWWWWWKK.
.KKKWWWWWWWWWWKKK.
..GGGWWWWWWWWGGG..
.GGGGGKKKKKKGGGGG.
.GGGGGG....GGGGGG.
"""


def badge(side):
    """The logo of the distribution in large pixels, or a penguin."""
    image = QImage(side, side, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    source = logo()
    if source is None:
        small = QImage(18, 18, QImage.Format.Format_ARGB32)
        small.fill(Qt.GlobalColor.transparent)
        stamp(small, PENGUIN, 0, 0, {**PAINTS, "K": "#2a3350"})
        source, mode = small.scaled(36, 36), Qt.TransformationMode.FastTransformation
    else:
        mode = Qt.TransformationMode.SmoothTransformation
    part = source.convertToFormat(QImage.Format.Format_ARGB32).scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio, mode)
    left, top = (side - part.width()) // 2, (side - part.height()) // 2
    for y in range(part.height()):
        for x in range(part.width()):
            color = part.pixelColor(x, y)
            if color.alpha() > 110:
                image.setPixelColor(left + x, top + y, QColor(*(min(255, round(v / 36) * 36) for v in color.getRgb()[:3])))
    return image


def card(assets, sampler=None):
    kit = Arcade(assets, sampler, "Violet", (900, 520))
    kit.scene["background"] = "#1b1f3b"
    board = kit.board()
    dither(board, 0, 130, "#1b1f3b", "#2b2f63", "#4a3f8c")
    for i in range(60):
        board.setPixelColor(int(224 * grain(i, 1, 6)), int(128 * grain(i, 2, 6)), QColor("#8f86d8"))
    kit.lay(board)
    kit.window(tr("Window"), 5, 5, 215, 120, "#10132b", "#7df9ff", "#070817")
    with kit.cel(tr("Strip")) as board:
        fill(board, 7, 7, 211, 9, "#2a6f9e")
    with kit.cel(tr("Window buttons")) as board:
        for i, color in enumerate(("#ff5a6a", "#ffcd4a", "#5fe08a")):
            fill(board, 208 - 8 * i, 9, 5, 5, color)
    kit.window(tr("Frame"), 11, 21, 66, 66, "#1d2350", "#4a55a8", "#070817")
    with kit.cel(tr("Colors")) as board:
        for i, color in enumerate(("#ff5a6a", "#ff9f4a", "#ffe066", "#5fe08a", "#4aa3ff", "#b678f2", "#ff8fc0", "#f4f8ff")):
            fill(board, 12 + 8 * i, 109, 7, 7, color)
    kit.lay(badge(56), 16, 26, tr("System"))
    ink, cyan, pink, gold = "#f4f8ff", "#7df9ff", "#ff8fc0", "#ffcd4a"
    kit.say(tr("System card"), 40, 29, 400, "#ffffff")
    kit.put("Clock", 44, 356, 264, 50, ink)
    kit.put("Date", 44, 408, 264, 24, cyan)
    y = 88
    if kit.has("system.host"):
        kit.tell("system.host", 330, y, 520, pink, 3)
        y += 42
    names = {"system.name": "System", "system.kernel": "Kernel", "uptime": "On for", "process.count": "Processes", "cpu.temp": "Temperature"}
    for source, name in names.items():
        if kit.has(source) and y < 270:
            kit.say(tr(name), 330, y, 170, cyan)
            kit.tell(source, 500, y, 350, ink)
            y += 29
    y = 290
    colors = "#ff5a6a", "#4aa3ff", "#5fe08a", gold
    for source, color in zip(kit.percents(4), colors):
        with kit.part(title(source)):
            kit.say(title(source), 330, y, 170, ink)
            kit.bar(source, *kit.spot(500, y - 2, 270, 26), color, style="Pixel")
            kit.tell(source, 780, y, 70, color, align="right")
        y += 36
    for i, source in enumerate(kit.programs(2)):
        kit.tell(source, 330 + 262 * i, 446, 256, (pink, "#a9b0e8")[i])
    return kit.done()


def camp(assets, sampler=None):
    kit = Arcade(assets, sampler, "Forest", (820, 600))
    kit.scene["background"] = "#0a1026"
    board = kit.board()
    dither(board, 0, 112, "#0a1026", "#101b3d", "#1b2f57", "#2c4a6e")
    for i in range(80):
        board.setPixelColor(int(204 * grain(i, 1, 7)), int(80 * grain(i, 2, 7)), QColor("#ffffff" if i % 5 == 0 else "#8ea6d8"))
    disc(board, 88, 24, 9, "#f4f1d8")
    disc(board, 92, 21, 8, "#101b3d")
    kit.lay(board)
    with kit.cel(tr("Mountains")) as board:
        ridge(board, 100, 34, 36, 4, "#1a2c4d", "#33507a")
    with kit.cel(tr("Trees")) as board:
        for i in range(17):
            pine(board, 2 + i * 13, 112 + i * 3 % 4, 30 + i * 11 % 22, "#0e2230", "#1c3b42")
    board = kit.board(True)
    fill(board, 0, 112, 205, 38, "#13241f")
    for x in range(205):
        for y in range(110, 150):
            far = ((x - 102) / 74) ** 2 + ((y - 128) / 15) ** 2
            if far < 1 and far < 0.35 + (ORDER[y % 4][x % 4]) / 16 * 0.65:
                board.setPixelColor(x, y, QColor("#6b4a2a" if far < 0.42 else "#3c3a26"))
            elif (x * 31 + y * 17) % 29 == 0:
                board.setPixelColor(x, y, QColor("#28473a"))
    kit.lay(board.copy(0, 110, 205, 40), 0, 110, tr("Ground"))
    with kit.cel(tr("Tent")) as board:
        for x in range(30):
            fill(board, 24 + x, 122 - min(x, 29 - x) * 1.5, 1, 2 + min(x, 29 - x) * 1.5, "#c8743a" if x < 15 else "#8f4a2a")
        for x in range(8):
            fill(board, 35 + x, 122 - min(x, 7 - x) * 3, 1, 2 + min(x, 7 - x) * 3, "#2a1620")
    with kit.part(tr("Fire")):
        kit.put("Shader", 304, 268, 212, 240, "#ff7a1c", style="Fire", pixels=60, name=tr("Fire"))
        kit.link(kit.objects[-1], "cpu.load")
        kit.bindings[-1].update(out_low=22, out_high=95)
        with kit.cel(tr("Logs")) as board:
            for i in range(3):
                fill(board, 80 + 5 * i, 126 + 2 * i, 44 - 10 * i, 3, ("#5a3520", "#7a4a2b", "#4a2a1a")[i])
                fill(board, 80 + 5 * i, 126 + 2 * i, 3, 3, "#c98f5a")
        with kit.cel(tr("Stones")) as board:
            for i in range(9):
                disc(board, 76 + 6 * i + i % 2, 132 + (4 - abs(4 - i)) // 2, 3, ("#4d5568", "#667089")[i % 2])
    kit.sprite(actor(HERO, 4), 142, 109, 1.6, tr("Hero"))
    ink, warm, cool = "#fff3d6", "#ffb35c", "#9fb7e0"
    with kit.part(tr("Clock")):
        kit.put("Clock", 30, 28, 250, 78, ink, align="left")
        kit.put("Date", 32, 110, 240, 26, cool, align="left")
    shown = [source for source in kit.percents(4) if source != "cpu.load"][:3]
    for i, source in enumerate(shown):
        y = 34 + 40 * i
        with kit.part(title(source)):
            kit.say(title(source), 420, y, 140, ink)
            kit.bar(source, *kit.spot(560, y - 1, 150, 24), ("#5fe08a", "#4aa3ff", warm)[i], style="Pixel")
            kit.tell(source, 716, y, 74, ink, align="right")
    with kit.part(title("cpu.load")):
        kit.say(title("cpu.load"), 290, 550, 120, cool, align="right")
        kit.tell("cpu.load", 422, 543, 100, warm, 3)
    for i, source in enumerate(kit.programs(2)):
        kit.tell(source, (30, 560)[i], 550, 230, cool, align=("left", "right")[i])
    return kit.done()
