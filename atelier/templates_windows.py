"""Four desktops of the past with their start menu open. The logos, icons and wallpapers are drawings made for Atelier."""

from desk import Desk, box, flag, glow, icon, meadow, person, petals, pixels, raised, ramp, ribbons, shape, write
from kit import graphics, rates, title
from language import tr
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainterPath, QPen

APPS = "#4a86d8", "#3fa36b", "#d8733f", "#8a63c9", "#c9524f", "#2aa3a8", "#b58a2c", "#5b6f8a"


def close(p, x, y, size, color, width):
    p.setPen(QPen(QColor(color), width))
    p.drawLine(QPointF(x, y), QPointF(x + size, y + size))
    p.drawLine(QPointF(x + size, y), QPointF(x, y + size))


def facts(desk):
    """Short lines about the computer."""
    return [source for source in ("system.name", "system.kernel", "net.address") if desk.has(source)]


def xp(assets, sampler=None):
    desk = Desk(assets, sampler, "Luna", (1000, 640))
    task, menu = 610, (0, 132, 380, 478)
    x, y, wide, high = 408, 36, 572, 536
    side, inside = 176, x + 176 + 20
    meters, lines = desk.percents(2), desk.percents(6)[2:5]
    room = x + wide - 20 - inside
    rows = [y + 334 + 44 * i for i in range(len(lines))]
    places = ("My Documents", "documents"), ("My Pictures", "pictures"), ("My Music", "music"), ("My Computer", "computer")
    tools = ("Control Panel", "panel"), ("Printers", "printer"), ("Help and Support", "help"), ("Search", "lens"), ("Run…", "run")
    programs = desk.programs(5)
    group = (room - 14) / 2

    def window(p):
        head = QRectF(x, y, wide, 30)
        box(p, x, y, wide, high, "#0831d9", radius=7)
        p.save()
        p.setClipRect(QRectF(x, y, wide, 30))
        box(p, x, y, wide, 40, ramp(head, (0, "#0a50d8"), (0.08, "#4b9bff"), (0.2, "#1663e8"), (0.75, "#0e57e0"), (0.92, "#2f7df5"),
                                    (1, "#083ab0")), radius=7)
        p.restore()
        icon(p, "computer", x + 7, y + 6, 19)
        write(p, tr("My Computer"), x + 31, y, 300, 30, 14, "#ffffff", True, shadow="#0a1f6b")
        for i, color in enumerate(("#2a6af0", "#2a6af0", "#e0452a")):
            at = x + wide - 76 + 24 * i
            face = QRectF(at, y + 5, 21, 21)
            box(p, at, y + 5, 21, 21, ramp(face, (0, QColor(color).lighter(150)), (0.5, color), (1, QColor(color).darker(115))),
                "#ffffff", 3)
            if i == 0:
                p.fillRect(QRectF(at + 5, y + 19, 7, 3), QColor("#ffffff"))
            elif i == 1:
                box(p, at + 5.5, y + 10.5, 10, 10, None, "#ffffff", 0, 1.4)
                p.fillRect(QRectF(at + 5, y + 9.5, 11, 2.6), QColor("#ffffff"))
            else:
                close(p, at + 6, y + 11, 9, "#ffffff", 2.4)
        p.fillRect(QRectF(x + 3, y + 30, wide - 6, high - 33), QColor("#ffffff"))
        p.fillRect(QRectF(x + 3, y + 30, wide - 6, 22), QColor("#ece9d8"))
        at = x + 12
        for name in ("File", "Edit", "View", "Tools", "Help"):
            write(p, tr(name), at, y + 30, 70, 22, 11, "#111111")
            at += 24 + 6 * len(tr(name))
        flag(p, x + wide - 28, y + 33, 15)
        pane = QRectF(x + 3, y + 52, side - 3, high - 55)
        p.fillRect(pane, ramp(pane, (0, "#7ba2e7"), (1, "#6375d6")))
        for top, tall, name in ((62, 104, "System"), (176, 84, "Network"), (270, 112, "Details")):
            band = QRectF(x + 14, y + top, side - 25, 23)
            box(p, x + 14, y + top, side - 25, tall, "#d6dff7", "#ffffff", 3)
            box(p, x + 14, y + top, side - 25, 23, ramp(band, (0, "#ffffff"), (1, "#c6d3f7"), across=True), radius=3)
            write(p, tr(name), x + 22, y + top, side - 60, 23, 11, "#215dc6", True)
            box(p, x + side - 32, y + top + 4, 15, 15, "#ffffff", "#b7c7ee", 7)
            p.setPen(QPen(QColor("#215dc6"), 1.3))
            for step in (0, 4):
                p.drawPolyline(shape((x + side - 28, y + top + 11 + step - 1), (x + side - 24.5, y + top + 8 + step - 1),
                                     (x + side - 21, y + top + 11 + step - 1)))
        for top, name in ((62, "Performance"), (300, "Hard disks and readings")):
            write(p, tr(name), inside, y + top, room, 18, 11, "#10203c", True)
            line = QRectF(inside, y + top + 19, room, 1.4)
            p.fillRect(line, ramp(line, (0, "#70bfff"), (1, "#ffffff"), across=True))
        for i in range(len(meters)):
            left = inside + i * (group + 14)
            box(p, left, y + 98, group, 188, None, "#c2beac", 4)
            for at, width in ((left + 10, 44), (left + 62, group - 72)):
                box(p, at, y + 122, width, 154, "#000000", "#8a8776")
        for source, top in zip(lines, rows):
            icon(p, "drive" if source == "disk.used" else "panel", inside, top, 32)
        write(p, tr("{n} readings").format(n=len(meters) + len(lines)), x + wide - 130, y + high - 22, 118, 16, 10, "#7b7763", align="right")

    def start(p):
        left, top, width, tall = menu
        box(p, left, top, width, tall + 6, "#2a62d8", "#1a3f9c", 7)
        head = QRectF(left, top, width, 64)
        box(p, left + 1, top + 1, width - 2, 64, ramp(head, (0, "#5f9cf5"), (0.07, "#2a6be0"), (0.6, "#3a7cec"), (1, "#5a97f3")), radius=7)
        box(p, left + 8, top + 8, 50, 50, "#ffffff", "#c8d8f5", 4)
        person(p, left + 10, top + 10, 46)
        band = QRectF(left + 2, top + 64, width - 4, 2.4)
        p.fillRect(band, ramp(band, (0, "#5a97f3"), (0.5, "#ff9a3c"), (1, "#5a97f3"), across=True))
        body = top + 66
        p.fillRect(QRectF(left + 2, body, 189, tall - 106), QColor("#ffffff"))
        p.fillRect(QRectF(left + 191, body, width - 193, tall - 106), QColor("#d3e5fa"))
        p.fillRect(QRectF(left + 190, body, 1, tall - 106), QColor("#95bdee"))
        for i, (name, more, face) in enumerate((("Internet", "Web browser", "globe"), ("E-mail", "Mail program", "letter"))):
            icon(p, face, left + 8, body + 7 + 40 * i, 32)
            write(p, tr(name), left + 46, body + 8 + 40 * i, 140, 16, 12, "#111111", True)
            write(p, tr(more), left + 46, body + 23 + 40 * i, 140, 14, 11, "#808080")
        for at, start_, width_ in ((body + 92, left + 10, 172), (body + 326, left + 10, 172), (body + 158, left + 200, 170),
                                   (body + 234, left + 200, 170)):
            rule = QRectF(start_, at, width_, 1)
            p.fillRect(rule, ramp(rule, (0, "#00a7b7cf"), (0.5, "#a7b7cf"), (1, "#00a7b7cf"), across=True))
        for i in range(len(programs)):
            icon(p, APPS[i], left + 9, body + 101 + 44 * i, 30)
        write(p, tr("All Programs"), left + 12, body + 333, 142, 32, 12, "#111111", True, "right")
        p.setPen(QPen(QColor("#1f7a1f"), 0.8))
        p.setBrush(ramp(QRectF(0, body + 339, 1, 20), (0, "#8fe07a"), (1, "#2c9a28")))
        p.drawPolygon(shape((left + 162, body + 340), (left + 176, body + 349), (left + 162, body + 358)))
        at = body + 9
        for i, (name, face) in enumerate((*places, *tools)):
            if i in (4, 6):
                at += 8
            icon(p, face, left + 199, at, 25)
            write(p, tr(name), left + 230, at, 144, 25, 12, "#0a246a", i < 4)
            at += 37 if i < 4 else 34
        foot = QRectF(left + 1, top + tall - 40, width - 2, 40)
        p.fillRect(foot, ramp(foot, (0, "#4e8ff0"), (0.08, "#2c6ce0"), (1, "#2a64d8")))
        for at, name, face, room_ in ((left + 72, "Log off", "#e8a51e", 100), (left + 206, "Turn off computer", "#e04a2c", 138)):
            box(p, at, top + tall - 32, 24, 24, ramp(QRectF(at, top + tall - 32, 24, 24), (0, QColor(face).lighter(140)), (1, face)),
                "#ffffff", 3)
            p.setPen(QPen(QColor("#ffffff"), 2.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            if name == "Log off":
                p.drawEllipse(QRectF(at + 5.5, top + tall - 26.5, 7, 7))
                p.drawLine(QPointF(at + 12, top + tall - 20), QPointF(at + 18.5, top + tall - 13.5))
            else:
                p.drawArc(QRectF(at + 6, top + tall - 26, 12, 12), 130 * 16, 280 * 16)
                p.drawLine(QPointF(at + 12, top + tall - 28), QPointF(at + 12, top + tall - 20))
            write(p, tr(name), at + 29, top + tall - 32, room_, 24, 11, "#ffffff", shadow="#1a3f9c")

    def bar(p):
        foot = QRectF(0, task, 1000, 30)
        p.fillRect(foot, ramp(foot, (0, "#3f8cf3"), (0.1, "#2663dd"), (0.85, "#2159d2"), (1, "#173fa0")))
        green = QPainterPath()
        green.addRoundedRect(QRectF(-12, task, 118, 30), 12, 12)
        p.fillPath(green, ramp(foot, (0, "#7cc46f"), (0.15, "#3f9c3a"), (0.8, "#348a30"), (1, "#226a20")))
        flag(p, 10, task + 5, 19)
        write(p, tr("start"), 34, task, 68, 28, 18, "#ffffff", True, italic=True, shadow="#1b4d17")
        for at, name, face in ((118, None, "globe"), (142, None, "folder")):
            icon(p, face, at, task + 5, 20)
        button = QRectF(176, task + 3, 170, 24)
        box(p, 176, task + 3, 170, 24, ramp(button, (0, "#1f4fb8"), (1, "#2f6fe0")), "#17409c", 3)
        icon(p, "computer", 181, task + 6, 18)
        write(p, tr("My Computer"), 204, task + 3, 138, 24, 11, "#ffffff")
        tray = QRectF(858, task, 142, 30)
        p.fillRect(tray, ramp(tray, (0, "#4fc1fb"), (0.12, "#1597ea"), (0.85, "#118ddd"), (1, "#0f6cb0")))
        p.fillRect(QRectF(858, task, 1, 30), QColor("#0c4c8a"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffffff"))  # a speaker
        p.drawPolygon(shape((872, task + 12), (876, task + 12), (881, task + 8), (881, task + 22), (876, task + 18), (872, task + 18)))
        p.setPen(QPen(QColor("#ffffff"), 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(879, task + 9, 9, 12), -60 * 16, 120 * 16)

    def draw(p):
        meadow(p, 1000, 640)
        window(p)
        start(p)
        bar(p)

    desk.paint(draw)
    ink, blue = "#10203c", "#215dc6"
    if desk.has("system.host"):
        desk.show("system.host", 68, 150, 300, 24, "#ffffff")
    for i, source in enumerate(programs):
        desk.show(source, 46, 306 + 44 * i, 142, 16, "#111111")
    top = y + 90
    for source in facts(desk)[:2]:
        desk.show(source, x + 22, top, side - 42, 14, blue)
        top += 21
    if desk.has("uptime"):
        desk.show("uptime", x + 22, top, side - 42, 14, blue)
    for i, (source, _) in enumerate(rates(desk)[:2]):
        desk.words(title(source), x + 22, y + 204 + 24 * i, 74, 14, blue)
        desk.show(source, x + 90, y + 204 + 24 * i, 66, 14, ink, "right")
    spare = [s for s in ("cpu.temp", "cpu.freq", "memory.free", "battery.power", "process.count") if desk.has(s)][:3]
    for i, source in enumerate(spare):
        desk.show(source, x + 22, y + 299 + 25 * i, side - 42, 15, ink)
    for i, source in enumerate(meters):
        left = inside + i * (group + 14)
        desk.words(title(source), left + 10, y + 103, group - 20, 14, blue)
        # The bar turns a quarter to the left to rise.
        cx, cy, wide_, high_ = desk.spot(left + 14, y + 128, 36, 122)
        desk.bar(source, cx, cy, high_, wide_, "#22e03c", rz=90, style="Segments")
        desk.show(source, left + 11, y + 254, 42, 17, "#22e03c", "center")
        desk.graph(source, *desk.spot(left + 64, y + 124, group - 76, 150), "#22e03c", style="Grid")
    for source, top in zip(lines, rows):
        desk.words(title(source), inside + 40, top, 150, 14, ink)
        desk.show(source, inside + room - 60, top, 60, 14, blue, "right")
        desk.bar(source, *desk.spot(inside + 40, top + 17, room - 40, 14), "#35c23a", style="Blocks")
    desk.put("Clock", 926, task + 7, 62, 16, "#ffffff")
    return desk.done()


def seven(assets, sampler=None):
    desk = Desk(assets, sampler, "Aero", (1000, 640))
    task, menu = 600, (0, 158, 410, 442)
    meters, lines = desk.percents(2), desk.percents(5)[2:5]
    programs = desk.programs(6)
    x, y, wide, high = 430, 250, 372, 322
    side = 822

    def glass(p, left, top, width, tall, radius=7):
        box(p, left, top, width, tall, QColor(16, 52, 92, 165), QColor(8, 20, 40, 190), radius)
        box(p, left + 1, top + 1, width - 2, tall - 2, None, QColor(255, 255, 255, 120), radius - 1)
        shine = QRectF(left + 2, top + 2, width - 4, min(60, tall * 0.4))
        box(p, left + 2, top + 2, width - 4, shine.height(), ramp(shine, (0, QColor(255, 255, 255, 95)), (1, QColor(255, 255, 255, 10))),
            radius=radius - 1)

    def window(p):
        glass(p, x, y, wide, high)
        write(p, tr("Computer"), x + 32, y + 4, 200, 22, 12, "#0b1a2a")
        icon(p, "computer", x + 9, y + 5, 19)
        for at, width, color in ((x + wide - 112, 28, None), (x + wide - 84, 26, None), (x + wide - 58, 48, "#c8412c")):
            face = QRectF(at, y + 1, width, 18)
            tint = (0, "#f0a08f"), (0.5, "#d9553c"), (0.51, "#b52a14"), (1, "#e0714f")
            plain = (0, QColor(255, 255, 255, 120)), (0.5, QColor(255, 255, 255, 60)), (0.51, QColor(20, 60, 100, 60)), (1, QColor(255, 255, 255, 70))
            box(p, at, y + 1, width, 18, ramp(face, *(tint if color else plain)), QColor(10, 25, 45, 180), 3)
        p.fillRect(QRectF(x + wide - 103, y + 12, 10, 3), QColor("#ffffff"))
        box(p, x + wide - 76, y + 6, 10, 8, None, "#ffffff", 0, 1.8)
        close(p, x + wide - 38, y + 6, 8, "#ffffff", 2.4)
        p.fillRect(QRectF(x + 8, y + 30, wide - 16, high - 38), QColor("#ffffff"))
        band = QRectF(x + 8, y + 30, wide - 16, 26)
        p.fillRect(band, ramp(band, (0, "#fbfdff"), (0.5, "#e6eff9"), (0.51, "#dbe7f4"), (1, "#e8f1fa")))
        at = x + 20
        for name in ("Organize", "Properties", "Control Panel"):
            write(p, tr(name), at, y + 30, 112, 26, 11, "#1e395b")
            at += 84 if name != "Properties" else 78
        write(p, tr("Hard disks and readings"), x + 22, y + 64, 260, 18, 12, "#1e3287")
        rule = QRectF(x + 200, y + 73, wide - 222, 1)
        p.fillRect(rule, QColor("#d6e0ec"))
        for i, source in enumerate(lines):
            icon(p, "drive" if source == "disk.used" else "panel", x + 22, y + 90 + 48 * i, 38)
        foot = QRectF(x + 8, y + high - 66, wide - 16, 58)
        p.fillRect(foot, ramp(foot, (0, "#f3f8fd"), (1, "#dce8f5")))
        icon(p, "computer", x + 20, y + high - 60, 46)

    def start(p):
        left, top, width, tall = menu
        glass(p, left + 1, top, width, tall, 8)
        box(p, left + 9, top + 9, 252, tall - 18, "#ffffff", QColor(20, 50, 80, 180), 3)
        for i, (name, face) in enumerate((("Getting Started", "help"), ("Calculator", "sums"))):
            icon(p, face, left + 17, top + 17 + 38 * i, 30)
            write(p, tr(name), left + 54, top + 17 + 38 * i, 190, 30, 12, "#111111")
        p.fillRect(QRectF(left + 20, top + 97, 230, 1), QColor("#d6e5f5"))
        for i in range(len(programs)):
            icon(p, APPS[i], left + 17, top + 105 + 37 * i, 30)
        p.fillRect(QRectF(left + 20, top + 336, 230, 1), QColor("#d6e5f5"))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#111111"))
        p.drawPolygon(shape((left + 22, top + 349), (left + 28, top + 354), (left + 22, top + 359)))
        write(p, tr("All Programs"), left + 54, top + 340, 180, 28, 12, "#111111")
        field = QRectF(left + 10, top + 374, 250, 58)
        p.fillRect(field, ramp(field, (0, "#f0f6fc"), (1, "#dfeaf6")))
        box(p, left + 20, top + 389, 230, 26, "#ffffff", "#9db8d2", 2)
        write(p, tr("Search programs and files"), left + 28, top + 389, 190, 26, 12, "#6b7785", italic=True)
        icon(p, "lens", left + 226, top + 392, 20)
        box(p, left + 304, top - 30, 62, 62, QColor(220, 240, 255, 150), "#ffffff", 7, 1.4)
        person(p, left + 311, top - 23, 48)
        names = "Documents", "Pictures", "Music", "Games", "Computer", "Control Panel", "Devices and Printers", "Help and Support"
        at = top + 72
        for i, name in enumerate(names):
            write(p, tr(name), left + 276, at, 126, 28, 12, "#ffffff", shadow="#0a1c30")
            at += 32
            if i in (2, 4):
                p.fillRect(QRectF(left + 274, at + 1, 124, 1), QColor(10, 30, 50, 130))
                p.fillRect(QRectF(left + 274, at + 2, 124, 1), QColor(255, 255, 255, 70))
                at += 5
        off = QRectF(left + 276, top + 389, 88, 26)
        shine = (0, QColor(255, 255, 255, 130)), (0.5, QColor(255, 255, 255, 50)), (0.51, QColor(30, 70, 110, 90)), (1, QColor(255, 255, 255, 60))
        for at, width in ((left + 276, 96), (left + 373, 24)):
            box(p, at, top + 389, width, 26, ramp(off, *shine), QColor(210, 235, 255, 170), 3)
        write(p, tr("Shut down"), left + 276, top + 389, 96, 26, 12, "#ffffff", align="center", shadow="#0a1c30")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawPolygon(shape((left + 382, top + 397), (left + 388, top + 402), (left + 382, top + 407)))

    def bar(p):
        foot = QRectF(0, task, 1000, 40)
        p.fillRect(foot, ramp(foot, (0, QColor(210, 235, 250, 200)), (0.05, QColor(90, 130, 165, 205)), (0.5, QColor(35, 70, 105, 220)),
                              (1, QColor(20, 45, 75, 235))))
        p.setPen(QPen(QColor(210, 240, 255, 200), 1.2))
        p.setBrush(glow(27, task + 30, 26, (0, "#a5f0ff"), (0.45, "#2f86c8"), (1, "#0a2f5e")))
        p.drawEllipse(QRectF(8, task + 1, 38, 38))
        flag(p, 17.5, task + 10.5, 18.5)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(ramp(QRectF(12, task + 3, 30, 18), (0, QColor(255, 255, 255, 170)), (1, QColor(255, 255, 255, 15))))
        p.drawEllipse(QRectF(12, task + 2.5, 30, 18))
        for i, face in enumerate(("globe", "folder", "film", "computer")):
            at = 62 + 58 * i
            if face == "computer":
                box(p, at - 3, task + 2, 54, 36, QColor(255, 255, 255, 70), QColor(255, 255, 255, 130), 3)
            icon(p, face, at + 9, task + 5, 30)
        box(p, 986, task, 14, 40, QColor(255, 255, 255, 45), QColor(255, 255, 255, 110))
        p.setBrush(QColor("#ffffff"))
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(4):  # the network strength
            p.drawRect(QRectF(872 + 4 * i, task + 24 - 3 * i, 3, 3 + 3 * i))

    def draw(p):
        ribbons(p, 1000, 640)
        p.setOpacity(0.96)
        flag(p, 520, 40, 170, ("#f4602a", "#8cc63f", "#1668c4", "#ffcb1f"), 0.12, 0.2, 0.06)
        p.setOpacity(1)
        icon(p, "bin", 16, 12, 44)
        write(p, tr("Recycle Bin"), 0, 58, 76, 16, 11, "#ffffff", align="center", shadow="#000000")
        window(p)
        start(p)
        for top, tall in ((14, 172), (196, 236), (442, 146)):
            glass(p, side, top, 166, tall)
        bar(p)

    desk.paint(draw)
    white, dark = "#ffffff", "#1e395b"
    if desk.has("system.host"):
        desk.show("system.host", 276, 158 + 42, 126, 17, white)
    for i, source in enumerate(programs):
        desk.show(source, 54, 158 + 112 + 37 * i, 196, 16, "#111111")
    for i, source in enumerate(lines):
        top = y + 90 + 48 * i
        desk.words(title(source), x + 68, top, 160, 14, "#111111")
        desk.show(source, x + wide - 92, top, 70, 14, dark, "right")
        desk.bar(source, *desk.spot(x + 68, top + 17, wide - 90, 17), "#e8a317" if source == "battery.charge" else "#2aa7d8", style="Gloss")
    top = y + high - 56
    for source in facts(desk)[:2]:
        desk.show(source, x + 78, top, 276, 15, dark)
        top += 21
    desk.put("Dial", side + 13, 26, 140, 140, white, style="Glass", name=tr("Dial"))
    desk.put("Date", side + 12, 167, 142, 15, white)
    for i, source in enumerate(meters):
        size = (98, 82)[i]
        left, at = side + (10, 72)[i], (204, 298)[i]
        desk.gauge(source, *desk.spot(left, at, size, size)[:3], white, style="Needle")
        desk.words(title(source), side + (100, 8)[i], at + (62, 44)[i], 62, 13, "#cfe6f7", "center")
    if desk.has("cpu.temp"):
        desk.show("cpu.temp", side + 12, 406, 142, 17, "#ffcf4d", "center")
    for i, (source, limit) in enumerate(rates(desk)[:2]):
        at = 452 + 66 * i
        desk.words(title(source), side + 10, at, 80, 13, "#cfe6f7")
        desk.show(source, side + 80, at, 76, 13, white, "right")
        desk.graph(source, *desk.spot(side + 10, at + 17, 146, 42), ("#6fdc6a", "#5cc0f8")[i], limit, style="Area")
    desk.put("Clock", 900, task + 3, 78, 17, white)
    desk.put("Date", 896, task + 21, 86, 15, white)
    return desk.done()


HOURGLASS = "KKKKKKK", "KWWWWWK", ".KWWWK.", "..KWK..", ".KWWWK.", "KWWWWWK", "KKKKKKK"


def ninety_five(assets, sampler=None):
    desk = Desk(assets, sampler, "Luna", (900, 600))
    desk.scene["background"] = "#008080"
    ink, task, high = "#000000", 572, 292
    top = task - high - 2
    programs, lines = desk.programs(5), desk.percents(5)
    entries = (("Programs", "folder", True), ("Documents", "documents", True), ("Settings", "gear", True), ("Find", "lens", True),
               ("Help", "help", False), ("Run…", "run", False), ("Shut down…", "computer", False))
    x, y, wide = 420, 24, 456
    tall = 94 + 34 * len(lines) + 166
    chart = y + 66 + 34 * len(lines) + 24
    menu = task - 5 - 30 * 7 - 80
    second = (222, menu + 4, 190, 8 + 30 * max(1, len(programs)))

    def button(p, left, up, mark):
        raised(p, left, up, 18, 16)
        if mark == "close":
            close(p, left + 5, up + 4, 7, ink, 1.8)
        elif mark == "large":
            box(p, left + 4, up + 3.5, 9, 8, None, ink)
            p.fillRect(QRectF(left + 3.5, up + 3, 10, 2), QColor(ink))
        else:
            p.fillRect(QRectF(left + 4, up + 10.5, 7, 2), QColor(ink))

    def logo(p, left, up, size):
        flag(p, left + size * 0.22, up, size * 0.86, ("#ff3a1f", "#25b135", "#2a4bff", "#ffd400"), 0.1, 0.06, 0.12, ink)
        for j in range(5):  # the trail of the flag
            for i in range(3):
                p.fillRect(QRectF(left + i * size * 0.09, up + size * (0.1 + 0.18 * j + 0.03 * i), size * 0.055, size * 0.07),
                           QColor(("#ff3a1f", "#2a4bff")[j // 3] if i else ink))

    def draw(p):
        p.fillRect(QRectF(0, 0, 900, 600), QColor("#008080"))
        p.setRenderHint(p.RenderHint.Antialiasing, True)
        for i, (name, face) in enumerate((("My Computer", "computer"), ("Network", "globe"), ("Recycle Bin", "bin"))):
            icon(p, face, 34, 14 + 78 * i, 36)
            write(p, tr(name), 2, 52 + 78 * i, 100, 16, 11, "#ffffff", align="center")
        raised(p, x, y, wide, tall, "#dfdfdf")
        head = QRectF(x + 4, y + 4, wide - 8, 20)
        p.fillRect(head, ramp(head, (0, "#000080"), (1, "#1084d0"), across=True))
        logo(p, x + 7, y + 6, 15)
        write(p, tr("System monitor"), x + 28, y + 4, 280, 20, 12, "#ffffff", True)
        for i, mark in enumerate(("small", "large", "close")):
            button(p, x + wide - 62 + 18 * i + (2 if i == 2 else 0), y + 6, mark)
        at = x + 12
        for name in ("File", "Edit", "View", "Help"):
            write(p, tr(name), at, y + 27, 70, 20, 12, ink)
            at += 60
        for i in range(len(lines)):
            raised(p, x + 118, y + 58 + 34 * i, wide - 190, 22, "#808080", "#ffffff", "#ffffff", "#000000")
        for left, width, name in ((x + 14, 206, "Processor"), (x + 236, 206, "Network")):
            box(p, left + 0.5, chart - 5.5, width, 162, None, "#808080")
            box(p, left + 1.5, chart - 4.5, width, 162, None, "#ffffff")
            p.fillRect(QRectF(left + 8, chart - 12, 74, 14), QColor("#c0c0c0"))
            write(p, tr(name), left + 11, chart - 14, 70, 16, 12, ink)
            raised(p, left + 10, chart + 10, width - 20, 118, "#808080", "#ffffff", "#000000", "#000000")
        # The menu, its gray banner and the list of the programs.
        raised(p, 2, menu, 222, task - menu - 3, "#dfdfdf")
        p.fillRect(QRectF(6, menu + 4, 26, task - menu - 11), QColor("#808080"))
        p.save()
        p.translate(6, task - 7)
        p.rotate(-90)
        write(p, "Windows", 6, 0, 92, 26, 19, "#c0c0c0", True)
        write(p, "95", 100, 0, 40, 26, 19, "#ffffff")
        p.restore()
        up = menu + 5
        for i, (name, face, more) in enumerate(entries):
            if i == 6:
                p.fillRect(QRectF(34, up + 3, 184, 1), QColor("#808080"))
                p.fillRect(QRectF(34, up + 4, 184, 1), QColor("#ffffff"))
                up += 8
            if i == 0:
                p.fillRect(QRectF(33, up, 187, 38), QColor("#000080"))
            color = "#ffffff" if i == 0 else ink
            icon(p, face, 39, up + 4, 30)
            write(p, tr(name), 78, up, 124, 38, 13, color)
            if more:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(color))
                p.drawPolygon(shape((208, up + 14), (213, up + 19), (208, up + 24)))
            up += 39
        raised(p, *second, "#dfdfdf")
        for i in range(len(programs)):
            icon(p, APPS[i], second[0] + 8, second[1] + 8 + 30 * i, 22)
        raised(p, -2, task, 904, 30, "#ffffff")
        raised(p, 3, task + 4, 82, 22, ink, "#ffffff", "#c0c0c0", "#808080")
        logo(p, 8, task + 7, 16)
        write(p, tr("Start"), 29, task + 4, 54, 22, 13, ink, True)
        raised(p, 92, task + 4, 176, 22, ink, "#ffffff", "#dcdcdc", "#808080")
        write(p, tr("System monitor"), 116, task + 4, 148, 22, 12, ink, True)
        pixels(p, HOURGLASS, {"K": "#000080", "W": "#ffffff"}, 99, task + 8, 2)
        raised(p, 726, task + 4, 170, 22, "#808080", "#ffffff", "#c0c0c0", "#c0c0c0")

    desk.paint(draw)
    for i, source in enumerate(lines):
        up = y + 58 + 34 * i
        desk.words(title(source), x + 16, up + 3, 98, 17, ink)
        desk.bar(source, *desk.spot(x + 121, up + 3, wide - 196, 16), "#000080", style="Segments")
        desk.show(source, x + wide - 66, up + 3, 52, 17, ink, "right")
    desk.graph("cpu.load", *desk.spot(x + 27, chart + 13, 180, 112), "#00ff00", style="Grid")
    desk.show("cpu.load", x + 26, chart + 133, 86, 16, ink)
    if desk.has("cpu.temp"):
        desk.show("cpu.temp", x + 122, chart + 133, 86, 16, ink, "right")
    speeds = rates(desk)[:1] or [("memory.used", 100)]
    desk.graph(speeds[0][0], *desk.spot(x + 249, chart + 13, 180, 112), "#ffff00", speeds[0][1], style="Steps")
    desk.show(speeds[0][0], x + 248, chart + 133, 182, 16, ink)
    for i, source in enumerate(programs):
        desk.show(source, second[0] + 38, second[1] + 11 + 30 * i, second[2] - 48, 17, ink)
    desk.put("Date", 732, task + 7, 88, 16, ink)
    desk.put("Clock", 832, task + 7, 58, 16, ink)
    return desk.done()


def eleven(assets, sampler=None):
    desk = Desk(assets, sampler, "Paper", (1120, 680))
    ink, muted = "#1b1b1f", "#5d6370"
    task, colors = 632, ("#0a66d6", "#8a4fd3", "#0f8f7a", "#d0680c")
    left, top, wide, high = 314, 72, 492, 546
    rings, programs = desk.percents(4), desk.programs(4)
    right = 826
    pinned = (("Browser", "globe"), ("Files", "folder"), ("Mail", "letter"), ("Photos", "picture"), ("Settings", "gear"), ("Store", "bag"),
              ("Notes", "sheet"), ("Calculator", "sums"), ("Videos", "film"), ("Music", "music"), ("Printer", "printer"), ("Search", "lens"))

    def mica(p, at, up, width, tall, radius=9, alpha=232):
        for grow, dark in ((5, 10), (2.5, 16)):
            box(p, at - grow, up - grow + 3, width + 2 * grow, tall + 2 * grow, QColor(10, 30, 70, dark), radius=radius + grow)
        box(p, at, up, width, tall, QColor(243, 246, 252, alpha), QColor(255, 255, 255, 210), radius)

    def card(p, at, up, width, tall):
        box(p, at, up, width, tall, QColor(255, 255, 255, 215), "#dfe4ee", 7)

    def draw(p):
        petals(p, 1120, 680)
        mica(p, 14, 72, 284, 546)
        for up, tall in ((86, 92), (188, 292), (490, 114)):
            card(p, 28, up, 256, tall)
        mica(p, left, top, wide, high)
        box(p, left + 24, top + 22, wide - 48, 34, "#ffffff", "#d5dbe6", 17)
        icon(p, "lens", left + 34, top + 29, 20)
        write(p, tr("Search for apps, settings and documents"), left + 64, top + 22, wide - 110, 34, 13, muted)
        write(p, tr("Pinned"), left + 38, top + 74, 200, 24, 14, ink, True)
        box(p, left + wide - 104, top + 75, 66, 23, "#ffffff", "#d5dbe6", 5)
        write(p, tr("All") + "  ›", left + wide - 104, top + 75, 66, 23, 12, ink, align="center")
        step = (wide - 48) / 6
        for i, (name, face) in enumerate(pinned):
            at, up = left + 24 + step * (i % 6), top + 112 + 82 * (i // 6)
            icon(p, face, at + step / 2 - 17, up, 34)
            write(p, tr(name), at, up + 38, step, 20, 12, ink, align="center")
        write(p, tr("Most active"), left + 38, top + 290, 300, 24, 14, ink, True)
        for i in range(len(programs)):
            icon(p, APPS[i], left + 40 + (i % 2) * (wide / 2 - 24), top + 328 + 58 * (i // 2), 34)
        foot = QPainterPath()
        foot.addRoundedRect(QRectF(left + 1, top + high - 92, wide - 2, 91), 8, 8)
        p.save()
        p.setClipRect(QRectF(left, top + high - 62, wide, 62))
        p.fillPath(foot, QColor(222, 230, 243, 235))
        p.restore()
        p.fillRect(QRectF(left + 1, top + high - 62, wide - 2, 1), QColor("#cfd8e6"))
        p.save()
        round_ = QPainterPath()
        round_.addEllipse(QRectF(left + 40, top + high - 48, 34, 34))
        p.setClipPath(round_)
        p.translate(left + 40, top + high - 48)
        p.scale(34 / 48, 34 / 48)
        person(p, 0, 0, 48)
        p.restore()
        p.setPen(QPen(QColor(ink), 1.8))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(left + wide - 58, top + high - 38, 15, 15), 125 * 16, 290 * 16)
        p.drawLine(QPointF(left + wide - 50.5, top + high - 40.5), QPointF(left + wide - 50.5, top + high - 31))
        mica(p, right, 250, 280, 368)
        for up in (264, 380):
            card(p, right + 14, up, 252, 106)
        card(p, right + 14, 496, 252, 108)
        p.fillRect(QRectF(0, task, 1120, 48), QColor(238, 243, 251, 235))
        p.fillRect(QRectF(0, task, 1120, 1), QColor("#ffffff"))
        at = 560 - 3.5 * 46
        for i, face in enumerate(("flag", "lens", "folder", "globe", "letter", "bag", "gear")):
            if i == 0:
                box(p, at + 2, task + 4, 40, 40, QColor(255, 255, 255, 200), "#dfe4ee", 5)
                flag(p, at + 10, task + 12, 24, ("#0a7be0", "#1191f2", "#0a86ea", "#2aa5ff"), 0, 0, 0.07)
            else:
                icon(p, face, at + 8, task + 10, 28)
            if face in ("folder", "globe"):
                box(p, at + 19, task + 43, 7, 3, "#0a66d6", radius=1.5)
            at += 46
        p.setPen(QPen(QColor(ink), 1.7))
        for i in range(3):  # Wi-Fi
            p.drawArc(QRectF(966 - 4 * i, task + 26 - 4 * i, 8 + 8 * i, 8 + 8 * i), 48 * 16, 84 * 16)
        box(p, 988, task + 18, 20, 11, None, ink, 3, 1.4)
        box(p, 990.5, task + 20.5, 12, 6, ink, radius=1)

    desk.paint(draw)
    desk.put("Clock", 42, 92, 150, 48, ink, align="left")
    desk.put("Date", 42, 146, 150, 18, muted, align="left")
    if desk.has("weather.temp"):
        desk.show("weather.icon", 196, 98, 36, 34, colors[3], "center")
        desk.show("weather.temp", 226, 104, 52, 22, ink, "right")
        desk.show("weather.city", 176, 146, 98, 15, muted, "right")
    for i, source in enumerate(rings):
        at, up = 40 + 118 * (i % 2), 198 + 138 * (i // 2)
        desk.gauge(source, *desk.spot(at + 10, up + 2, 96, 96)[:3], colors[i], style="Ring")
        desk.words(title(source), at, up + 106, 116, 17, ink, "center")
    if desk.has("media.title"):
        desk.words(tr("Music"), 42, 500, 200, 15, muted)
        desk.show("media.title", 42, 521, 228, 20, ink, scroll=18)
        desk.show("media.artist", 42, 545, 228, 16, muted)
        desk.bar("media.progress", *desk.spot(42, 574, 228, 12), colors[1], style="Marker")
    else:
        desk.words(tr("Computer"), 42, 500, 200, 15, muted)
        for i, source in enumerate(facts(desk)[:3]):
            desk.show(source, 42, 522 + 24 * i, 228, 16, ink)
    for i, source in enumerate(programs):
        desk.show(source, left + 82 + (i % 2) * (wide / 2 - 24), top + 337 + 58 * (i // 2), 160, 17, ink)
    if desk.has("system.host"):
        desk.show("system.host", left + 86, top + high - 40, 260, 18, ink)
    speeds = rates(desk)[:2] or [("cpu.load", 100), ("memory.used", 100)]
    for i, (source, limit) in enumerate(speeds):
        up = 272 + 116 * i
        desk.words(title(source), right + 28, up, 130, 16, muted)
        desk.show(source, right + 150, up, 104, 16, ink, "right")
        desk.graph(source, *desk.spot(right + 26, up + 24, 228, 64), colors[i], limit, style="Area")
    spare = [s for s in ("cpu.temp", graphics(desk), "memory.free", "disk.free", "uptime", "process.count") if s and desk.has(s)]
    for i, source in enumerate(spare[:3] or ["cpu.load"]):
        up = 506 + 32 * i
        name = {"memory.free": "Memory", "disk.free": "Disk", "uptime": "Uptime", "process.count": "Processes"}.get(source)
        desk.words(tr(name) if name else title(source), right + 28, up, 130, 17, muted)
        desk.show(source, right + 150, up, 104, 17, ink, "right")
    desk.put("Clock", 1022, task + 6, 86, 17, ink, align="right")
    desk.put("Date", 1016, task + 25, 92, 15, ink, align="right")
    return desk.done()
