"""Four desktops of the past with their start menu open. The sign, the icons and the wallpapers are drawings made for
Atelier: no logo of another product."""

from desk import Desk, box, glow, meadow, person, petals, pixels, raised, ramp, ribbons, shape, sign, write
from kit import graphics, rates, title
from language import tr
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainterPath, QPen

APPS = "#4a86d8", "#3fa36b", "#d8733f", "#8a63c9", "#c9524f", "#2aa3a8", "#b58a2c", "#5b6f8a"
# What a click on an entry of the menus and on an icon of the taskbars opens. The other entries are only drawn.
CLICKS = {
    "My Documents": "folder:documents", "Documents": "folder:documents", "My Pictures": "folder:pictures", "Pictures": "folder:pictures",
    "Photos": "folder:pictures", "My Music": "folder:music", "Music": "folder:music", "Videos": "folder:videos",
    "My Computer": "folder:computer", "Computer": "folder:computer", "Recycle Bin": "folder:trash", "Files": "program:files",
    "Internet": "program:browser", "Browser": "program:browser", "Mail": "program:mail", "Notes": "program:editor",
    "Calculator": "program:calculator", "Control Panel": "program:settings", "Settings": "program:settings", "Run…": "program:terminal",
    "Printers": "program:printers", "Printer": "program:printers", "Devices and Printers": "program:printers",
    "Log off": "session:logout", "Turn off computer": "session:shutdown", "Shut down…": "session:shutdown",
}
FACES = {"globe": "program:browser", "folder": "program:files", "film": "program:player", "computer": "folder:computer",
         "letter": "program:mail", "gear": "program:settings"}


def close(p, x, y, size, color, width):
    p.setPen(QPen(QColor(color), width))
    p.drawLine(QPointF(x, y), QPointF(x + size, y + size))
    p.drawLine(QPointF(x + size, y), QPointF(x, y + size))


def facts(desk):
    """What identifies the computer. Each one is shown with its name and its icon."""
    return [source for source in ("system.name", "system.kernel", "net.address") if desk.has(source)]


def spare(desk, count, *more):
    return [s for s in ("cpu.temp", "cpu.freq", "memory.free", *more, "process.count", "battery.power") if desk.has(s)][:count]


def xp(assets, sampler=None):
    desk = Desk(assets, sampler, "Luna", (1000, 640))
    task, menu = 610, (0, 132, 380, 478)
    x, y, wide, high = 408, 36, 572, 536
    side, inside = 176, x + 176 + 20
    meters, lines = desk.percents(2), desk.percents(6)[2:5]
    room = x + wide - 20 - inside
    ink, blue, soft = "#10203c", "#215dc6", "#5a6b8c"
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
        p.fillRect(QRectF(x + 3, y + 30, wide - 6, high - 33), QColor("#ffffff"))
        p.fillRect(QRectF(x + 3, y + 30, wide - 6, 22), QColor("#ece9d8"))
        pane = QRectF(x + 3, y + 52, side - 3, high - 55)
        p.fillRect(pane, ramp(pane, (0, "#7ba2e7"), (1, "#6375d6")))

    def buttons(p):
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

    def pane(top, tall):
        def draw(p):
            band = QRectF(x + 14, y + top, side - 25, 23)
            box(p, x + 14, y + top, side - 25, tall, "#d6dff7", "#ffffff", 3)
            box(p, x + 14, y + top, side - 25, 23, ramp(band, (0, "#ffffff"), (1, "#c6d3f7"), across=True), radius=3)
            box(p, x + side - 32, y + top + 4, 15, 15, "#ffffff", "#b7c7ee", 7)
            p.setPen(QPen(QColor(blue), 1.3))
            for step in (0, 4):
                p.drawPolyline(shape((x + side - 28, y + top + 11 + step - 1), (x + side - 24.5, y + top + 8 + step - 1),
                                     (x + side - 21, y + top + 11 + step - 1)))
        return draw

    def rule(at, top, width, *stops):
        def draw(p):
            line = QRectF(at, top, width, 1.4)
            p.fillRect(line, ramp(line, *stops, across=True))
        desk.piece(draw, at, top, width, 1.4, tr("Line"), style="Stretch")

    def start(p):
        left, top, width, tall = menu
        box(p, left, top, width, tall + 6, "#2a62d8", "#1a3f9c", 7)
        head = QRectF(left, top, width, 64)
        box(p, left + 1, top + 1, width - 2, 64, ramp(head, (0, "#5f9cf5"), (0.07, "#2a6be0"), (0.6, "#3a7cec"), (1, "#5a97f3")), radius=7)
        band = QRectF(left + 2, top + 64, width - 4, 2.4)
        p.fillRect(band, ramp(band, (0, "#5a97f3"), (0.5, "#ff9a3c"), (1, "#5a97f3"), across=True))
        body = top + 66
        p.fillRect(QRectF(left + 2, body, 189, tall - 106), QColor("#ffffff"))
        p.fillRect(QRectF(left + 191, body, width - 193, tall - 106), QColor("#d3e5fa"))
        p.fillRect(QRectF(left + 190, body, 1, tall - 106), QColor("#95bdee"))
        foot = QRectF(left + 1, top + tall - 40, width - 2, 40)
        p.fillRect(foot, ramp(foot, (0, "#4e8ff0"), (0.08, "#2c6ce0"), (1, "#2a64d8")))

    def arrow(p):
        at = menu[1] + 66 + 339
        p.setPen(QPen(QColor("#1f7a1f"), 0.8))
        p.setBrush(ramp(QRectF(0, at, 1, 20), (0, "#8fe07a"), (1, "#2c9a28")))
        p.drawPolygon(shape((162, at + 1), (176, at + 10), (162, at + 19)))

    def strip(p):
        foot = QRectF(0, task, 1000, 30)
        p.fillRect(foot, ramp(foot, (0, "#3f8cf3"), (0.1, "#2663dd"), (0.85, "#2159d2"), (1, "#173fa0")))

    def green(p):
        path = QPainterPath()
        path.addRoundedRect(QRectF(-12, task, 118, 30), 12, 12)
        p.fillPath(path, ramp(QRectF(0, task, 1, 30), (0, "#7cc46f"), (0.15, "#3f9c3a"), (0.8, "#348a30"), (1, "#226a20")))

    def pressed(p):
        face = QRectF(176, task + 3, 170, 24)
        box(p, 176, task + 3, 170, 24, ramp(face, (0, "#1f4fb8"), (1, "#2f6fe0")), "#17409c", 3)

    def tray(p):
        face = QRectF(858, task, 142, 30)
        p.fillRect(face, ramp(face, (0, "#4fc1fb"), (0.12, "#1597ea"), (0.85, "#118ddd"), (1, "#0f6cb0")))
        p.fillRect(QRectF(858, task, 1, 30), QColor("#0c4c8a"))

    desk.paint(lambda p: meadow(p, 1000, 640))
    with desk.part(tr("Window")):
        desk.piece(window, x, y, wide, high, tr("Frame"), 1.6, style="Stretch")
        desk.mark("computer", x + 7, y + 6, 19)
        desk.say(tr("My Computer"), x + 31, y, 300, 30, 14, "#ffffff", style="Shadow")
        desk.piece(buttons, x + wide - 78, y + 4, 74, 24, tr("Window buttons"))
        at = x + 12
        for name in ("File", "Edit", "View", "Tools", "Help"):
            desk.say(tr(name), at, y + 30, 14 + 7 * len(tr(name)), 22, 11, "#111111")
            at += 22 + 7 * len(tr(name))
        desk.mark("sign", x + wide - 28, y + 32, 19)
    known = facts(desk)[:2] + (["uptime"] if desk.has("uptime") else [])
    speeds, more = [source for source, _ in rates(desk)[:2]], spare(desk, 3)
    top = 62
    for name, sources, step in (("System", known, 31), ("Network", speeds, 24), ("Details", more, 24)):
        tall = 32 + step * len(sources)
        with desk.part(tr(name)):
            desk.piece(pane(top, tall), x + 13, y + top - 1, side - 23, tall + 2, tr("Card"), style="Stretch")
            desk.say(tr(name), x + 22, y + top, side - 60, 23, 11, blue, True)
            for i, source in enumerate(sources):
                line = y + top + 28 + step * i
                if step > 24:
                    desk.entry(source, x + 20, line, side - 38, ink, soft)
                else:
                    desk.field(source, x + 20, line, side - 38, ink, soft, 11)
        top += tall + 12
    for i, source in enumerate(meters):
        left = inside + i * (group + 14)
        with desk.part(title(source)):
            if i == 0:
                desk.say(tr("Performance"), inside, y + 62, room, 18, 11, ink, True)
                rule(inside, y + 81, room, (0, "#70bfff"), (1, "#ffffff"))
            desk.put("Card", left, y + 98, group, 188, "#c2beac", style="Outline", name=tr("Frame"))
            desk.sign(source, left + 9, y + 102, 17)
            desk.say(title(source), left + 31, y + 102, group - 40, 17, 12, blue, True)
            for at, width in ((left + 10, 44), (left + 62, group - 72)):
                desk.put("Card", at, y + 122, width, 154, "#000000", style="Square", name=tr("Screen"))
            # The bar turns a quarter to the left to rise.
            cx, cy, wide_, high_ = desk.spot(left + 14, y + 128, 36, 122)
            desk.bar(source, cx, cy, high_, wide_, "#22e03c", rz=90, style="Segments")
            desk.show(source, left + 11, y + 254, 42, 17, "#22e03c", "center")
            desk.graph(source, *desk.spot(left + 64, y + 124, group - 76, 150), "#22e03c", style="Grid")
    with desk.part(tr("Hard disks and readings")):
        desk.say(tr("Hard disks and readings"), inside, y + 300, room, 18, 11, ink, True)
        rule(inside, y + 319, room, (0, "#70bfff"), (1, "#ffffff"))
        for i, source in enumerate(lines):
            row = y + 334 + 44 * i
            desk.sign(source, inside, row, 32)
            desk.words(title(source), inside + 40, row, 150, 14, ink)
            desk.show(source, inside + room - 60, row, 60, 14, blue, "right")
            desk.bar(source, *desk.spot(inside + 40, row + 17, room - 40, 14), "#35c23a", style="Blocks")
        desk.say(tr("{n} readings").format(n=len(meters) + len(lines)), x + wide - 130, y + high - 22, 118, 16, 10, "#7b7763", align="right")
    left, top, width, tall = menu
    body = top + 66
    with desk.part(tr("Start menu"), front=True):
        desk.piece(start, left, top, width, tall, tr("Frame"), 1.6, style="Stretch")
        desk.put("Card", left + 8, top + 8, 50, 50, "#ffffff", name=tr("Frame"))
        desk.mark("person", left + 9, top + 9, 48)
        if desk.has("system.host"):
            desk.say(tr("Computer"), 68, top + 9, 300, 14, 11, "#cfe0ff")
            desk.show("system.host", 68, top + 26, 300, 24, "#ffffff", style="Shadow")
        for i, (name, more, face, key) in enumerate((("Internet", "Web browser", "globe", "browser"), ("E-mail", "Mail program", "letter", "mail"))):
            with desk.click("program:" + key):
                desk.mark(face, left + 8, body + 7 + 40 * i, 32)
                desk.say(tr(name), left + 46, body + 8 + 40 * i, 140, 16, 12, "#111111", True)
                desk.say(tr(more), left + 46, body + 23 + 40 * i, 140, 14, 11, "#808080")
        fade = (0, "#00a7b7cf"), (0.5, "#a7b7cf"), (1, "#00a7b7cf")
        for at, first, long in ((body + 90, left + 10, 172), (body + 328, left + 10, 172), (body + 158, left + 200, 170),
                                (body + 234, left + 200, 170)):
            rule(first, at, long, *fade)
        desk.say(tr("Most active"), left + 10, body + 94, 172, 14, 10, "#808080")
        for i, source in enumerate(programs):
            desk.mark(APPS[i], left + 9, body + 111 + 43 * i, 30)
            desk.show(source, left + 46, body + 118 + 43 * i, 142, 16, "#111111", style="Regular")
        desk.say(tr("All Programs"), left + 12, body + 333, 142, 32, 12, "#111111", True, "right")
        desk.piece(arrow, left + 160, body + 338, 18, 22, tr("Arrow"))
        at = body + 9
        places = ("My Documents", "documents"), ("My Pictures", "pictures"), ("My Music", "music"), ("My Computer", "computer")
        tools = ("Control Panel", "panel"), ("Printers", "printer"), ("Help and Support", "help"), ("Search", "lens"), ("Run…", "run")
        for i, (name, face) in enumerate((*places, *tools)):
            if i in (4, 6):
                at += 8
            with desk.click(CLICKS.get(name, "")):
                desk.mark(face, left + 199, at, 25)
                desk.say(tr(name), left + 230, at, 144, 25, 12, "#0a246a", i < 4)
            at += 37 if i < 4 else 34
        for at, name, face, long in ((left + 72, "Log off", "key", 100), (left + 206, "Turn off computer", "power", 138)):
            with desk.click(CLICKS[name]):
                desk.mark(face, at - 3, top + tall - 35, 30)
                desk.say(tr(name), at + 30, top + tall - 32, long, 24, 11, "#ffffff")
    with desk.part(tr("Taskbar"), front=True):
        desk.piece(strip, 0, task, 1000, 30, tr("Strip"), 1.6, style="Stretch")
        desk.piece(green, 0, task, 107, 30, tr("Button"))
        desk.mark("white sign", 9, task + 4, 22)
        desk.say(tr("start"), 34, task, 68, 28, 18, "#ffffff", style="Italic")
        for at, face in ((118, "globe"), (142, "folder")):
            with desk.click(FACES[face]):
                desk.mark(face, at, task + 5, 20)
        with desk.click("folder:computer"):
            desk.piece(pressed, 176, task + 3, 170, 24, tr("Button"), style="Stretch")
            desk.mark("computer", 181, task + 6, 18)
            desk.say(tr("My Computer"), 204, task + 3, 138, 24, 11, "#ffffff")
        desk.piece(tray, 858, task, 142, 30, tr("Notification area"), style="Stretch")
        with desk.click("volume:mute"):
            desk.mark("white speaker", 868, task + 6, 18)
        desk.mark("watch", 902, task + 6, 18)
        desk.put("Clock", 926, task + 7, 62, 16, "#ffffff")
    return desk.done()


def seven(assets, sampler=None):
    desk = Desk(assets, sampler, "Aero", (1000, 640))
    task, menu = 600, (0, 158, 410, 442)
    meters, lines = desk.percents(2), desk.percents(5)[2:5]
    programs = desk.programs(6)
    x, y, wide, high = 430, 250, 372, 322
    side = 822
    white, dark, soft, pale = "#ffffff", "#1e395b", "#5f7690", "#cfe6f7"

    def glass(p, left, top, width, tall, radius=7):
        box(p, left, top, width, tall, QColor(16, 52, 92, 165), QColor(8, 20, 40, 190), radius)
        box(p, left + 1, top + 1, width - 2, tall - 2, None, QColor(255, 255, 255, 120), radius - 1)
        shine = QRectF(left + 2, top + 2, width - 4, min(60, tall * 0.4))
        box(p, left + 2, top + 2, width - 4, shine.height(), ramp(shine, (0, QColor(255, 255, 255, 95)), (1, QColor(255, 255, 255, 10))),
            radius=radius - 1)

    def pane(left, top, width, tall, name, radius=7):
        """A sheet of glass."""
        desk.piece(lambda p: glass(p, left, top, width, tall, radius), left - 1, top - 1, width + 2, tall + 2, name, style="Stretch")

    def buttons(p):
        for at, width, color in ((x + wide - 112, 28, None), (x + wide - 84, 26, None), (x + wide - 58, 48, "#c8412c")):
            face = QRectF(at, y + 1, width, 18)
            tint = (0, "#f0a08f"), (0.5, "#d9553c"), (0.51, "#b52a14"), (1, "#e0714f")
            plain = (0, QColor(255, 255, 255, 120)), (0.5, QColor(255, 255, 255, 60)), (0.51, QColor(20, 60, 100, 60)), (1, QColor(255, 255, 255, 70))
            box(p, at, y + 1, width, 18, ramp(face, *(tint if color else plain)), QColor(10, 25, 45, 180), 3)
        p.fillRect(QRectF(x + wide - 103, y + 12, 10, 3), QColor("#ffffff"))
        box(p, x + wide - 76, y + 6, 10, 8, None, "#ffffff", 0, 1.8)
        close(p, x + wide - 38, y + 6, 8, "#ffffff", 2.4)

    def tools(p):
        band = QRectF(x + 8, y + 30, wide - 16, 26)
        p.fillRect(band, ramp(band, (0, "#fbfdff"), (0.5, "#e6eff9"), (0.51, "#dbe7f4"), (1, "#e8f1fa")))

    def foot(p):
        band = QRectF(x + 8, y + high - 66, wide - 16, 58)
        p.fillRect(band, ramp(band, (0, "#f3f8fd"), (1, "#dce8f5")))

    left, top, width, tall = menu

    def field(p):
        band = QRectF(left + 10, top + 374, 250, 58)
        p.fillRect(band, ramp(band, (0, "#f0f6fc"), (1, "#dfeaf6")))
        box(p, left + 20, top + 389, 230, 26, "#ffffff", "#9db8d2", 2)

    def off(p):
        face = QRectF(left + 276, top + 389, 88, 26)
        shine = (0, QColor(255, 255, 255, 130)), (0.5, QColor(255, 255, 255, 50)), (0.51, QColor(30, 70, 110, 90)), (1, QColor(255, 255, 255, 60))
        for at, long in ((left + 276, 96), (left + 373, 24)):
            box(p, at, top + 389, long, 26, ramp(face, *shine), QColor(210, 235, 255, 170), 3)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawPolygon(shape((left + 382, top + 397), (left + 388, top + 402), (left + 382, top + 407)))

    def strip(p):
        band = QRectF(0, task, 1000, 40)
        p.fillRect(band, ramp(band, (0, QColor(210, 235, 250, 200)), (0.05, QColor(90, 130, 165, 205)), (0.5, QColor(35, 70, 105, 220)),
                              (1, QColor(20, 45, 75, 235))))

    def orb(p):
        p.setPen(QPen(QColor(210, 240, 255, 200), 1.2))
        p.setBrush(glow(27, task + 30, 26, (0, "#a5f0ff"), (0.45, "#2f86c8"), (1, "#0a2f5e")))
        p.drawEllipse(QRectF(8, task + 1, 38, 38))
        sign(p, 15, task + 8, 24, "#ffffff")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(ramp(QRectF(12, task + 3, 30, 18), (0, QColor(255, 255, 255, 170)), (1, QColor(255, 255, 255, 15))))
        p.drawEllipse(QRectF(12, task + 2.5, 30, 18))

    def held(p):
        box(p, 233, task + 2, 54, 36, QColor(255, 255, 255, 70), QColor(255, 255, 255, 130), 3)

    def strength(p):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffffff"))
        for i in range(4):
            p.drawRect(QRectF(872 + 4 * i, task + 24 - 3 * i, 3, 3 + 3 * i))

    desk.paint(lambda p: ribbons(p, 1000, 640))
    light = ramp(QRectF(520, 34, 180, 180), (0, QColor(255, 255, 255, 120)), (0.5, QColor(150, 225, 255, 60)), (1, QColor(20, 70, 150, 70)))
    desk.piece(lambda p: sign(p, 520, 34, 180, "#d9f7c2", light, QColor(235, 250, 255, 210)), 510, 24, 200, 200, tr("Atelier sign"), 1.6)["group"] = ""
    with desk.part(tr("Recycle Bin")):
        with desk.click("folder:trash"):
            desk.mark("bin", 16, 12, 44)
            desk.say(tr("Recycle Bin"), 0, 58, 76, 16, 11, "#ffffff", align="center", style="Shadow")
    with desk.part(tr("Window")):
        pane(x, y, wide, high, tr("Frame"))
        desk.put("Card", x + 8, y + 30, wide - 16, high - 38, "#ffffff", style="Square", name=tr("Sheet"))
        desk.mark("computer", x + 9, y + 5, 19)
        desk.say(tr("Computer"), x + 32, y + 4, 200, 22, 12, "#0b1a2a")
        desk.piece(buttons, x + wide - 113, y, 104, 20, tr("Window buttons"))
        desk.piece(tools, x + 8, y + 30, wide - 16, 26, tr("Strip"), style="Stretch")
        at = x + 20
        for name in ("Organize", "Properties", "Control Panel"):
            desk.say(tr(name), at, y + 30, 14 + 7 * len(tr(name)), 26, 11, dark)
            at += 18 + 7 * len(tr(name))
        desk.say(tr("Hard disks and readings"), x + 22, y + 64, 180, 18, 12, "#1e3287")
        desk.put("Card", x + 206, y + 73, wide - 228, 1, "#d6e0ec", style="Square", name=tr("Line"))
        for i, source in enumerate(lines):
            row = y + 90 + 48 * i
            desk.sign(source, x + 22, row, 38)
            desk.words(title(source), x + 68, row, 160, 14, "#111111", style="Regular")
            desk.show(source, x + wide - 92, row, 70, 14, dark, "right")
            desk.bar(source, *desk.spot(x + 68, row + 17, wide - 90, 17), "#e8a317" if source == "battery.charge" else "#2aa7d8", style="Gloss")
        desk.piece(foot, x + 8, y + high - 66, wide - 16, 58, tr("Strip"), style="Stretch")
        for i, source in enumerate(facts(desk)[:2]):
            desk.entry(source, x + 20 + 172 * i, y + high - 53, 166, dark, soft, 12, 28)
    with desk.part(tr("Start menu"), front=True):
        pane(left + 1, top, width, tall, tr("Frame"), 8)
        desk.put("Card", left + 9, top + 9, 252, tall - 18, "#ffffff", style="Square", name=tr("Sheet"))
        desk.piece(field, left + 10, top + 374, 250, 58, tr("Search"), style="Stretch")
        for i, (name, face) in enumerate((("Getting Started", "help"), ("Calculator", "sums"))):
            with desk.click(CLICKS.get(name, "")):
                desk.mark(face, left + 17, top + 17 + 38 * i, 30)
                desk.say(tr(name), left + 54, top + 17 + 38 * i, 190, 30, 12, "#111111")
        for at in (97, 336):
            desk.put("Card", left + 20, top + at, 230, 1, "#d6e5f5", style="Square", name=tr("Line"))
        desk.say(tr("Most active"), left + 20, top + 100, 220, 13, 10, "#808b98")
        for i, source in enumerate(programs):
            desk.mark(APPS[i], left + 17, top + 116 + 36 * i, 28)
            desk.show(source, left + 54, top + 122 + 36 * i, 196, 16, "#111111", style="Regular")
        desk.say("▸  " + tr("All Programs"), left + 20, top + 340, 214, 28, 12, "#111111")
        desk.say(tr("Search programs and files"), left + 28, top + 389, 190, 26, 12, "#6b7785", style="Italic")
        desk.mark("lens", left + 226, top + 392, 20)
        desk.put("Card", left + 304, top - 30, 62, 62, "#dcf0ff", style="Glass", name=tr("Frame"))
        desk.mark("person", left + 310, top - 24, 50)
        if desk.has("system.host"):
            desk.show("system.host", left + 276, top + 42, 126, 17, white)
        names = "Documents", "Pictures", "Music", "Games", "Computer", "Control Panel", "Devices and Printers", "Help and Support"
        at = top + 72
        for i, name in enumerate(names):
            with desk.click(CLICKS.get(name, "")):
                desk.say(tr(name), left + 276, at, 126, 28, 12, "#ffffff")
            at += 32
            if i in (2, 4):
                desk.put("Card", left + 274, at + 1, 124, 1, "#7f9cb4", style="Square", name=tr("Line"))
                at += 5
        with desk.click("session:shutdown"):
            desk.piece(off, left + 275, top + 388, 123, 28, tr("Buttons"))
            desk.say(tr("Shut down"), left + 276, top + 389, 96, 26, 12, "#ffffff", align="center")
    with desk.part(tr("Clock")):
        pane(side, 14, 166, 172, tr("Glass"))
        desk.put("Dial", side + 13, 26, 140, 140, white, style="Glass", name=tr("Dial"))
        desk.put("Date", side + 12, 167, 142, 15, white)
    speeds = rates(desk)[:2]
    with desk.part(tr("Processor and memory")):
        pane(side, 196, 166, 236, tr("Glass"))
        for i, source in enumerate(meters):
            size = (98, 82)[i]
            at, up = side + (10, 72)[i], (204, 298)[i]
            desk.gauge(source, *desk.spot(at, up, size, size)[:3], white, style="Needle")
            left_ = side + (112, 20)[i]
            desk.sign(source, left_ + 8, up + (34, 18)[i], 24)
            desk.words(title(source), left_ - 12, up + (62, 46)[i], 64, 13, pale, "center")
        more = spare(desk, 1)
        for source in more:
            desk.field(source, side + 12, 404, 142, "#ffcf4d", pale, 12, 0.62, 18)
    if speeds:
        with desk.part(tr("Network")):
            pane(side, 442, 166, 146, tr("Glass"))
            for i, (source, limit) in enumerate(speeds):
                at = 450 + 67 * i
                desk.field(source, side + 10, at, 146, white, pale, 11, 0.48, 16)
                desk.graph(source, *desk.spot(side + 10, at + 18, 146, 42), ("#6fdc6a", "#5cc0f8")[i], limit, style="Area")
    with desk.part(tr("Taskbar"), front=True):
        desk.piece(strip, 0, task, 1000, 40, tr("Strip"), 1.6, style="Stretch")
        desk.piece(orb, 6, task, 42, 40, tr("Button"))
        desk.piece(held, 232, task + 1, 56, 38, tr("Button"), style="Stretch")
        for i, face in enumerate(("globe", "folder", "film", "computer")):
            with desk.click(FACES[face]):
                desk.mark(face, 71 + 58 * i, task + 5, 30)
        desk.piece(strength, 870, task + 12, 20, 18, tr("Network"))
        desk.put("Clock", 900, task + 3, 78, 17, white)
        desk.put("Date", 896, task + 21, 86, 15, white)
        desk.put("Card", 986, task, 14, 40, "#9fc0d6", style="Glass", name=tr("Button"))
    return desk.done()


HOURGLASS = "KKKKKKK", "KWWWWWK", ".KWWWK.", "..KWK..", ".KWWWK.", "KWWWWWK", "KKKKKKK"


def ninety_five(assets, sampler=None):
    desk = Desk(assets, sampler, "Luna", (900, 600))
    desk.scene["background"] = "#008080"
    ink, face, task = "#000000", "#c0c0c0", 572
    programs, lines = desk.programs(5), desk.percents(5)
    entries = (("Programs", "folder", True), ("Documents", "documents", True), ("Settings", "gear", True), ("Find", "lens", True),
               ("Help", "help", False), ("Run…", "run", False), ("Shut down…", "computer", False))
    x, y, wide = 420, 24, 456
    tall = 94 + 34 * len(lines) + 166
    chart = y + 66 + 34 * len(lines) + 24
    menu = task - 5 - 30 * 7 - 80
    second = (222, menu + 4, 190, 28 + 30 * max(1, len(programs)))

    def plate(left, up, width, high, color=face, name="Frame", up_=True):
        return desk.put("Card", left, up, width, high, color, style="Raised" if up_ else "Sunken", name=tr(name))

    def flat(left, up, width, high, color, name="Line"):
        return desk.put("Card", left, up, width, high, color, style="Square", name=tr(name))

    def buttons(p):
        for i, mark in enumerate(("small", "large", "close")):
            left, up = x + wide - 62 + 18 * i + (2 if i == 2 else 0), y + 6
            raised(p, left, up, 18, 16)
            if mark == "close":
                close(p, left + 5, up + 4, 7, ink, 1.8)
            elif mark == "large":
                box(p, left + 4, up + 3.5, 9, 8, None, ink)
                p.fillRect(QRectF(left + 3.5, up + 3, 10, 2), QColor(ink))
            else:
                p.fillRect(QRectF(left + 4, up + 10.5, 7, 2), QColor(ink))

    def banner(p):
        p.fillRect(QRectF(6, menu + 4, 26, task - menu - 11), QColor("#808080"))
        p.translate(6, task - 7)
        p.rotate(-90)
        write(p, "Atelier", 6, 0, 92, 26, 19, face, True)
        write(p, "95", 100, 0, 40, 26, 19, "#ffffff")

    def head(p):
        band = QRectF(x + 4, y + 4, wide - 8, 20)
        p.fillRect(band, ramp(band, (0, "#000080"), (1, "#1084d0"), across=True))

    flat(0, 0, 900, 600, "#008080", "Wallpaper").update(group="", locked=True)
    for i, (name, mark) in enumerate((("My Computer", "computer"), ("Internet", "globe"), ("Recycle Bin", "bin"))):
        with desk.part(tr(name)), desk.click(CLICKS[name]):
            desk.mark(mark, 34, 14 + 78 * i, 36)
            desk.say(tr(name), 2, 52 + 78 * i, 100, 16, 11, "#ffffff", align="center")
    with desk.part(tr("Window")):
        plate(x, y, wide, tall)
        desk.piece(head, x + 4, y + 4, wide - 8, 20, tr("Strip"), style="Stretch")
        desk.mark("old sign", x + 7, y + 6, 17)
        desk.say(tr("System monitor"), x + 28, y + 4, 280, 20, 12, "#ffffff", True)
        desk.piece(buttons, x + wide - 62, y + 6, 56, 16, tr("Window buttons"))
        at = x + 12
        for name in ("File", "Edit", "View", "Help"):
            desk.say(tr(name), at, y + 27, 14 + 8 * len(tr(name)), 20, 12, ink)
            at += 20 + 8 * len(tr(name))
        for i, source in enumerate(lines):
            up = y + 58 + 34 * i
            desk.sign(source, x + 14, up + 1, 20)
            desk.words(title(source), x + 40, up + 3, 84, 17, ink, style="Regular")
            plate(x + 128, up, wide - 200, 22, "#ffffff", "Frame", False)
            desk.bar(source, *desk.spot(x + 131, up + 3, wide - 206, 16), "#000080", style="Segments")
            desk.show(source, x + wide - 66, up + 3, 52, 17, ink, "right")
    speeds = rates(desk)[:1] or [("memory.used", 100)]
    for left, source, limit, color, look, name in ((x + 14, "cpu.load", None, "#00ff00", "Grid", "Processor"),
                                                   (x + 236, speeds[0][0], speeds[0][1], "#ffff00", "Steps", "Network" if rates(desk) else "Memory")):
        with desk.part(tr(name)):
            desk.put("Card", left, chart - 6, 208, 164, "#808080", style="Outline", name=tr("Frame"))
            flat(left + 8, chart - 13, 92, 15, face, "Card")
            desk.sign(source, left + 11, chart - 15, 17)
            desk.say(tr(name), left + 32, chart - 15, 68, 17, 12, ink)
            plate(left + 10, chart + 8, 188, 102, "#000000", "Screen", False)
            desk.graph(source, *desk.spot(left + 13, chart + 11, 182, 96), color, limit, style=look)
            desk.field(source, left + 10, chart + 114, 188, ink, ink, 12, 0.5, 16)
            if source == "cpu.load":
                for more in spare(desk, 1):
                    desk.field(more, left + 10, chart + 134, 188, ink, ink, 12, 0.5, 16)
            else:
                for more, _ in rates(desk)[1:2]:
                    desk.field(more, left + 10, chart + 134, 188, ink, ink, 12, 0.5, 16)
    with desk.part(tr("Start menu"), front=True):
        plate(2, menu, 222, task - menu - 3)
        desk.piece(banner, 6, menu + 4, 26, task - menu - 11, tr("Banner"))
        up = menu + 5
        for i, (name, mark, more) in enumerate(entries):
            if i == 6:
                flat(34, up + 3, 184, 1, "#808080")
                flat(34, up + 4, 184, 1, "#ffffff")
                up += 8
            if i == 0:
                flat(33, up, 187, 38, "#000080", "Highlight")
            color = "#ffffff" if i == 0 else ink
            with desk.click(CLICKS.get(name, "")):
                desk.mark(mark, 39, up + 4, 30)
                desk.say(tr(name), 78, up, 124, 38, 13, color)
            if more:
                desk.say("▶", 200, up, 18, 38, 9, color, align="center")
            up += 39
    with desk.part(tr("Programs"), front=True):
        plate(*second)
        desk.say(tr("Most active"), second[0] + 10, second[1] + 5, second[2] - 20, 16, 11, "#505050")
        for i, source in enumerate(programs):
            desk.mark(APPS[i], second[0] + 8, second[1] + 24 + 30 * i, 22)
            desk.show(source, second[0] + 38, second[1] + 27 + 30 * i, second[2] - 48, 17, ink, style="Regular")
    with desk.part(tr("Taskbar"), front=True):
        plate(0, task, 900, 28, face, "Strip")
        plate(3, task + 4, 82, 22, face, "Button")
        desk.mark("old sign", 8, task + 6, 18)
        desk.say(tr("Start"), 29, task + 4, 54, 22, 13, ink, True)
        plate(92, task + 4, 176, 22, "#dcdcdc", "Button", False)
        desk.piece(lambda p: pixels(p, HOURGLASS, {"K": "#000080", "W": "#ffffff"}, 99, task + 8, 2), 99, task + 8, 14, 14, tr("Hourglass"), 4)
        desk.say(tr("System monitor"), 116, task + 4, 148, 22, 12, ink, True)
        plate(706, task + 4, 190, 22, face, "Notification area", False)
        with desk.click("volume:mute"):
            desk.mark("speaker", 711, task + 7, 16)
        desk.put("Date", 732, task + 7, 88, 16, ink, style="Regular")
        desk.put("Clock", 836, task + 7, 54, 16, ink, style="Regular")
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

    def mica(at, up, width, tall, radius=9):
        def draw(p):
            for grow, dark in ((5, 10), (2.5, 16)):
                box(p, at - grow, up - grow + 3, width + 2 * grow, tall + 2 * grow, QColor(10, 30, 70, dark), radius=radius + grow)
            box(p, at, up, width, tall, QColor(243, 246, 252, 232), QColor(255, 255, 255, 210), radius)
        desk.piece(draw, at - 6, up - 4, width + 12, tall + 14, tr("Panel"), 1.6, style="Stretch")

    def card(at, up, width, tall, name="Card", color="#ffffff"):
        desk.put("Card", at, up, width, tall, "#dfe4ee", name=tr("Edge"))
        desk.put("Card", at + 1, up + 1, width - 2, tall - 2, color, name=tr(name))

    def foot(p):
        path = QPainterPath()
        path.addRoundedRect(QRectF(left + 1, top + high - 92, wide - 2, 91), 8, 8)
        p.setClipRect(QRectF(left, top + high - 62, wide, 62))
        p.fillPath(path, QColor(222, 230, 243, 235))
        p.fillRect(QRectF(left + 1, top + high - 62, wide - 2, 1), QColor("#cfd8e6"))

    def portrait(p):
        path = QPainterPath()
        path.addEllipse(QRectF(left + 40, top + high - 48, 34, 34))
        p.setClipPath(path)
        person(p, left + 40, top + high - 48, 34)

    def off(p):
        p.setPen(QPen(QColor(ink), 1.8))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(left + wide - 58, top + high - 38, 15, 15), 125 * 16, 290 * 16)
        p.drawLine(QPointF(left + wide - 50.5, top + high - 40.5), QPointF(left + wide - 50.5, top + high - 31))

    def signs(p):
        p.setPen(QPen(QColor(ink), 1.7))
        for i in range(3):  # Wi-Fi
            p.drawArc(QRectF(966 - 4 * i, task + 26 - 4 * i, 8 + 8 * i, 8 + 8 * i), 48 * 16, 84 * 16)
        box(p, 988, task + 18, 20, 11, None, ink, 3, 1.4)
        box(p, 990.5, task + 20.5, 12, 6, ink, radius=1)

    desk.paint(lambda p: petals(p, 1120, 680))
    with desk.part(tr("Widgets")):
        mica(14, 72, 284, 546)
    with desk.part(tr("Clock and weather")):
        card(28, 86, 256, 92)
        desk.put("Clock", 42, 92, 150, 48, ink, align="left")
        desk.put("Date", 42, 146, 150, 18, muted, align="left")
        if desk.has("weather.temp"):
            desk.show("weather.icon", 196, 98, 36, 34, colors[3], "center")
            desk.show("weather.temp", 226, 104, 52, 22, ink, "right")
            desk.show("weather.city", 176, 146, 98, 15, muted, "right")
    with desk.part(tr("Gauges")):
        card(28, 188, 256, 292)
        for i, source in enumerate(rings):
            at, up = 40 + 118 * (i % 2), 198 + 138 * (i // 2)
            desk.gauge(source, *desk.spot(at + 10, up + 2, 96, 96)[:3], colors[i], style="Ring")
            desk.sign(source, at + 8, up + 106, 18)
            desk.words(title(source), at + 30, up + 106, 84, 17, ink, "left")
    if desk.has("media.title"):
        with desk.part(tr("Music")):
            card(28, 490, 256, 114)
            desk.mark("note", 40, 498, 18)
            desk.words(tr("Music"), 63, 499, 180, 15, muted)
            desk.show("media.title", 42, 521, 228, 20, ink, scroll=18)
            desk.show("media.artist", 42, 545, 228, 16, muted)
            desk.bar("media.progress", *desk.spot(42, 574, 142, 12), colors[1], style="Marker")
            desk.player(194, 569, 22, 27)
    else:
        with desk.part(tr("Computer")):
            card(28, 490, 256, 114)
            for i, source in enumerate(facts(desk)[:3]):
                desk.entry(source, 42, 497 + 34 * i, 228, ink, muted, 13)
    with desk.part(tr("Start menu"), front=True):
        mica(left, top, wide, high)
        desk.put("Card", left + 24, top + 22, wide - 48, 34, "#d5dbe6", style="Round", name=tr("Edge"))
        desk.put("Card", left + 25, top + 23, wide - 50, 32, "#ffffff", style="Round", name=tr("Search"))
        desk.mark("lens", left + 34, top + 29, 20)
        desk.say(tr("Search for apps, settings and documents"), left + 64, top + 22, wide - 110, 34, 13, muted)
        desk.say(tr("Pinned"), left + 38, top + 74, 200, 24, 14, ink, True)
        card(left + wide - 104, top + 75, 66, 23, "Button")
        desk.say(tr("All") + "  ›", left + wide - 104, top + 75, 66, 23, 12, ink, align="center")
        step = (wide - 48) / 6
        for i, (name, face) in enumerate(pinned):
            at, up = left + 24 + step * (i % 6), top + 112 + 82 * (i // 6)
            with desk.click(CLICKS.get(name, "")):
                desk.mark(face, at + step / 2 - 17, up, 34)
                desk.say(tr(name), at, up + 38, step, 20, 12, ink, align="center")
        desk.say(tr("Most active"), left + 38, top + 290, 300, 24, 14, ink, True)
        for i, source in enumerate(programs):
            desk.mark(APPS[i], left + 40 + (i % 2) * (wide / 2 - 24), top + 328 + 58 * (i // 2), 34)
            desk.show(source, left + 82 + (i % 2) * (wide / 2 - 24), top + 337 + 58 * (i // 2), 160, 17, ink, style="Regular")
        desk.piece(foot, left, top + high - 63, wide, 63, tr("Strip"), style="Stretch")
        desk.piece(portrait, left + 40, top + high - 48, 34, 34, tr("Account"))
        if desk.has("system.host"):
            desk.show("system.host", left + 86, top + high - 40, 260, 18, ink)
        desk.piece(off, left + wide - 61, top + high - 43, 21, 23, tr("Shut down"), action="session:shutdown")
    with desk.part(tr("Side panel"), front=True):
        mica(right, 250, 280, 368)
    for i, (source, limit) in enumerate(rates(desk)[:2] or [("cpu.load", 100), ("memory.used", 100)]):
        with desk.part(title(source), front=True):
            up = 264 + 116 * i
            card(right + 14, up, 252, 106)
            desk.sign(source, right + 26, up + 7, 18)
            desk.words(title(source), right + 50, up + 8, 100, 16, muted)
            desk.show(source, right + 150, up + 8, 104, 16, ink, "right")
            desk.graph(source, *desk.spot(right + 26, up + 32, 228, 64), colors[i], limit, style="Area")
    more = [s for s in ("cpu.temp", graphics(desk), "memory.free", "disk.free", "uptime", "process.count")
            if s and s not in rings and desk.has(s)][:3] or ["cpu.load"]
    with desk.part(tr("Details"), front=True):
        card(right + 14, 496, 252, 108)
        for i, source in enumerate(more):
            desk.field(source, right + 26, 505 + 32 * i, 228, ink, muted, 14, 0.55, 20)
    with desk.part(tr("Taskbar"), front=True):
        desk.put("Card", 0, task, 1120, 48, "#eef3fb", style="Square", name=tr("Strip"), opacity=92)
        desk.put("Card", 0, task, 1120, 1, "#ffffff", style="Square", name=tr("Line"))
        at = 560 - 3.5 * 46
        for i, face in enumerate(("flat sign", "lens", "folder", "globe", "letter", "bag", "gear")):
            if i == 0:
                card(at + 2, task + 4, 40, 40, "Button")
            desk.mark(face, at + 8, task + 10, 28)["action"] = FACES.get(face, "")
            if face in ("folder", "globe"):
                desk.put("Card", at + 19, task + 43, 7, 3, colors[0], style="Round", name=tr("Line"))
            at += 46
        desk.piece(signs, 954, task + 10, 58, 28, tr("Network and battery"))
        desk.put("Clock", 1022, task + 6, 86, 17, ink, align="right", style="Regular")
        desk.put("Date", 1016, task + 25, 92, 15, ink, align="right", style="Regular")
    return desk.done()
