"""Models that recall older desktops. Everything is drawn here: no logo, icon or picture of another product."""

from kit import Kit, rates, title
from language import tr
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainterPath, QPen, QRadialGradient


def down(rect, *stops):
    """A gradient from the top to the bottom of a rectangle."""
    light = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    for at, color in stops:
        light.setColorAt(at, QColor(color))
    return light


def panel(p, rect, brush, edge=None, radius=0, width=0.6):
    p.setBrush(brush if isinstance(brush, (QLinearGradient, QRadialGradient)) else QColor(brush))
    p.setPen(QPen(QColor(edge), width) if edge else Qt.PenStyle.NoPen)
    p.drawRoundedRect(rect, radius, radius)


def bevel(p, rect, face, light, dark, width=1):
    """A raised edge. Swap light and dark for a sunken one."""
    p.fillRect(rect, QColor(face))
    p.fillRect(QRectF(rect.left(), rect.top(), rect.width(), width), QColor(light))
    p.fillRect(QRectF(rect.left(), rect.top(), width, rect.height()), QColor(light))
    p.fillRect(QRectF(rect.left(), rect.bottom() - width, rect.width(), width), QColor(dark))
    p.fillRect(QRectF(rect.right() - width, rect.top(), width, rect.height()), QColor(dark))


def cross(p, rect, color, width):
    p.setPen(QPen(QColor(color), width))
    box = rect.adjusted(*(side * rect.width() * 0.3 for side in (1, 1, -1, -1)))
    p.drawLine(box.topLeft(), box.bottomRight())
    p.drawLine(box.topRight(), box.bottomLeft())


def xp(assets, sampler=None):
    kit = Kit(assets, sampler, "Luna", (780, 508))
    ink, muted = kit.palette.ink, kit.palette.muted
    wide, high = kit.wide, kit.high
    bar, task = 22, 22
    left, half = -wide / 2 + 9, wide / 2 - 13
    columns = (left + half / 2, -left - half / 2)
    top = high / 2 - bar - 12
    meters = kit.percents(2)
    lines = kit.percents(6)[2:6] or meters
    boxes = [(x, top - 48, half, 92) for x in columns[:len(meters)]]
    low = top - 104
    boxes += [(columns[0], low - 50, half, 96), (columns[1], low - 50, half, 96)]

    def draw(p, rect):
        frame = rect(0, 0, wide, high)
        p.fillRect(frame, QColor("#ece9d8"))
        head = rect(0, high / 2 - bar / 2, wide, bar)
        p.fillRect(head, down(head, (0, "#0a50d8"), (0.08, "#4b9bff"), (0.2, "#1663e8"), (0.75, "#0e57e0"), (0.92, "#2f7df5"),
                              (1, "#083ab0")))
        for i, color in enumerate(("#e0452a", "#2a6af0", "#2a6af0")):
            button = rect(wide / 2 - 12 - 17 * i, high / 2 - bar / 2, 14, 14)
            panel(p, button, down(button, (0, QColor(color).lighter(150)), (0.5, color), (1, QColor(color).darker(115))), "#ffffff", 2.5)
            if i == 0:
                cross(p, button, "#ffffff", 1.7)
            elif i == 1:
                panel(p, button.adjusted(4, 4, -4, -4), "#00000000", "#ffffff", 0, 1.2)
            else:
                p.fillRect(QRectF(button.left() + 3.5, button.bottom() - 4.6, 5, 1.7), QColor("#ffffff"))
        for box in boxes:
            panel(p, rect(*box), "#f6f4ea", "#c2beac", 3)
        for x in columns[:len(meters)]:  # the black screens of the graphs
            for middle, width in ((x - half / 2 + 23, 28), (x + 22, half - 62)):
                panel(p, rect(middle, top - 54, width, 66), "#000000", "#8a8776", 0)
        foot = rect(0, -high / 2 + task / 2, wide, task)
        p.fillRect(foot, down(foot, (0, "#3f8cf3"), (0.12, "#2663dd"), (0.85, "#2159d2"), (1, "#173fa0")))
        start = QPainterPath()
        start.addRoundedRect(rect(-wide / 2 + 27, -high / 2 + task / 2, 74, task), 7, 7)
        p.fillPath(start, down(foot, (0, "#7cc46f"), (0.15, "#3f9c3a"), (0.8, "#348a30"), (1, "#226a20")))
        tray = rect(wide / 2 - 30, -high / 2 + task / 2, 60, task)
        p.fillRect(tray, down(tray, (0, "#4fc1fb"), (0.12, "#1597ea"), (0.85, "#118ddd"), (1, "#0f6cb0")))

    kit.backdrop(draw)
    kit.add("Text", -wide / 4 + 8, high / 2 - bar / 2, wide / 2 - 4, 11.5, "#ffffff", text=tr("Dashboard"), name=tr("Dashboard"),
            align="left")
    for x, source in zip(columns, meters):
        kit.add("Text", x, top - 11, half - 12, 10, "#1c49b8", text=title(source), name=title(source), align="left")
        # The bar turns a quarter to the left to rise.
        kit.bar(source, x - half / 2 + 23, top - 49, 50, 17, "#22e03c", rz=90, style="Segments")
        kit.reading(source, x - half / 2 + 23, top - 81, 27, 8.5, color="#22e03c")
        kit.graph(source, x + 22, top - 54, half - 64, 64, "#22e03c", style="Grid")
    x, y = columns[0], low - 13
    for source in lines[:4]:
        kit.add("Text", x - half / 2 + 34, y, 56, 9.5, ink, text=title(source), name=title(source), align="left")
        kit.bar(source, x + 18, y, half - 98, 10, "#35c23a", style="Blocks")
        kit.reading(source, x + half / 2 - 16, y, 26, 9.5, "right")
        y -= 21
    x, y = columns[1], low - 13
    for source, _ in rates(kit)[:2]:
        kit.add("Text", x - half / 4 + 4, y, half / 2 - 10, 9.5, ink, text=title(source), name=title(source), align="left")
        kit.reading(source, x + half / 4 - 4, y, half / 2 - 10, 9.5, "right", "#245edb")
        y -= 17
    for source in kit.programs(3):
        kit.reading(source, x, y, half - 14, 9.5, "left", muted)
        y -= 16
    kit.add("Text", -wide / 2 + 32, -high / 2 + task / 2, 54, 12.5, "#ffffff", text="Atelier", name="Atelier")
    kit.add("Date", 40, -high / 2 + task / 2, 90, 9.5, "#ffffff")
    kit.add("Clock", wide / 2 - 30, -high / 2 + task / 2, 50, 11, "#ffffff")
    return kit.done()


def seven(assets, sampler=None):
    kit = Kit(assets, sampler, "Aero", (900, 560))
    ink, muted, accents = kit.palette.ink, kit.palette.muted, kit.palette.accents
    wide, high, task = kit.wide, kit.high, 24
    left, side = -wide / 2 + 14, 118
    middle = task / 2 + 2
    room = wide - 28 - side - 10
    x = wide / 2 - 14 - room / 2
    tall = high - task - 24
    meters, lines = kit.percents(2), kit.percents(6)[2:5]
    upper, lower = (x, middle + tall / 4 + 3, room, tall / 2 - 5), (x, middle - tall / 4 - 3, room, tall / 2 - 5)
    boxes = [(left + side / 2, middle, side, tall), upper, lower]

    def draw(p, rect):
        frame = rect(0, 0, wide, high)
        sky = QRadialGradient(QPointF(-wide * 0.1, high * 0.15), wide * 0.75)
        for at, color in ((0, "#6fd0f2"), (0.35, "#2383c4"), (0.75, "#0d4a86"), (1, "#062a54")):
            sky.setColorAt(at, QColor(color))
        p.fillRect(frame, sky)
        p.setClipRect(frame)
        for start, bend, alpha in ((-0.2, -0.5, 34), (0.05, 0.1, 26), (0.3, -0.2, 22)):  # soft streaks of light
            wave = QPainterPath(QPointF(-wide / 2, high * start + 40))
            wave.cubicTo(QPointF(-wide * 0.1, high * (start + bend)), QPointF(wide * 0.1, high * (start - bend)),
                         QPointF(wide / 2, high * start - 60))
            wave.cubicTo(QPointF(wide * 0.15, high * (start - bend) + 34), QPointF(-wide * 0.1, high * (start + bend) + 40),
                         QPointF(-wide / 2, high * start + 74))
            p.fillPath(wave, QColor(255, 255, 255, alpha))
        for box in boxes:
            pane = rect(*box)
            panel(p, pane, QColor(6, 26, 46, 150), QColor(255, 255, 255, 150), 5, 0.8)
            shine = QRectF(pane.left() + 1, pane.top() + 1, pane.width() - 2, pane.height() * 0.32)
            panel(p, shine, down(shine, (0, QColor(255, 255, 255, 80)), (1, QColor(255, 255, 255, 14))), radius=4)
        foot = rect(0, -high / 2 + task / 2, wide, task)
        p.fillRect(foot, down(foot, (0, QColor(190, 225, 245, 170)), (0.08, QColor(70, 110, 140, 190)), (0.5, QColor(20, 45, 70, 215)),
                              (1, QColor(8, 22, 40, 230))))
        center = QPointF(-wide / 2 + 18, high / 2 - task / 2)
        orb = QRadialGradient(center + QPointF(0, 4), 11)
        for at, color in ((0, "#9ff0ff"), (0.5, "#2b8fd0"), (1, "#0a3668")):
            orb.setColorAt(at, QColor(color))
        p.setPen(QPen(QColor("#cfeeff"), 0.7))
        p.setBrush(orb)
        p.drawEllipse(center, 10, 10)

    kit.backdrop(draw)
    face = side - 24
    kit.add("Dial", left + side / 2, middle + tall / 2 - 12 - face / 2, face, face, ink, style="Glass", name=tr("Dial"))
    kit.add("Date", left + side / 2, middle + tall / 2 - 26 - face, side - 12, 12, ink)
    y = middle + tall / 2 - 48 - face
    for source in kit.programs(3):
        kit.reading(source, left + side / 2, y, side - 14, 9.5, color=muted)
        y -= 15
    size = tall / 2 - 34
    for i, source in enumerate(meters):
        at = x - room / 2 + 18 + size / 2 + i * (size + 26)
        kit.gauge(source, at, upper[1] + 7, size, accents[1 - i], style="Needle")
        kit.add("Text", at, upper[1] - tall / 4 + 12, size + 20, 10, ink, text=title(source), name=title(source))
    speeds = rates(kit)[:2]
    at = x + room / 2 - 44
    for i, (source, _) in enumerate(speeds):
        kit.add("Text", at, upper[1] + 33 - 42 * i, 76, 9.5, muted, text=title(source), name=title(source))
        kit.reading(source, at, upper[1] + 19 - 42 * i, 76, 13)
    step = (tall / 2 - 8) / max(1, len(lines))
    for i, source in enumerate(lines):
        y = lower[1] + tall / 4 - 6 - step * (i + 0.5)
        kit.add("Text", x - room / 4 + 2, y + 9, room / 2 - 16, 10.5, ink, text=title(source), name=title(source), align="left")
        kit.reading(source, x + room / 4 - 2, y + 9, room / 2 - 16, 10.5, "right")
        kit.bar(source, x, y - 5, room - 24, 11, ("#22b14c", "#22b14c", "#e8a317")[i], style="Gloss")
    kit.add("Text", -wide / 2 + 62, -high / 2 + task / 2, 56, 12, ink, text="Atelier", name="Atelier", align="left")
    kit.add("Clock", wide / 2 - 32, -high / 2 + task / 2, 50, 13, ink)
    return kit.done()


def ninety_five(assets, sampler=None):
    kit = Kit(assets, sampler, "Luna", (700, 560))
    ink = "#000000"
    kit.scene["background"] = "#c0c0c0"
    wide, high, task = kit.wide, kit.high, 20
    box, tall = wide - 28, high - task - 24
    middle = task / 2
    top, left = middle + tall / 2, -box / 2 + 12
    lines = kit.percents(5)
    first = top - 34
    chart = first - 21 * len(lines) - 26
    column = box / 2 - 16

    def draw(p, rect):
        p.fillRect(rect(0, 0, wide, high), QColor("#008080"))
        gray, light, dark = "#c0c0c0", "#ffffff", "#606060"
        bevel(p, rect(0, middle, box, tall), gray, light, dark, 1.2)
        head = rect(0, top - 11, box - 6, 16)
        shade = QLinearGradient(head.topLeft(), head.topRight())
        shade.setColorAt(0, QColor("#000080"))
        shade.setColorAt(1, QColor("#1084d0"))
        p.fillRect(head, shade)
        for i in range(3):
            button = rect(box / 2 - 11 - 13 * i, top - 11, 11.5, 11)
            bevel(p, button, gray, light, dark, 0.8)
            if i == 0:
                cross(p, button, ink, 1.3)
            elif i == 1:
                panel(p, button.adjusted(2.6, 2.6, -2.8, -2.8), "#00000000", ink, 0, 0.9)
            else:
                p.fillRect(QRectF(button.left() + 2.6, button.bottom() - 3.6, 4.6, 1.3), QColor(ink))
        for i in range(len(lines)):
            bevel(p, rect(34, first - 21 * i, box - 164, 14), light, dark, light, 0.9)
        for x in (-column / 2 - 4, column / 2 + 4):
            bevel(p, rect(x, chart - 20, column, 62), "#000000" if x < 0 else light, dark, light, 0.9)
        bevel(p, rect(0, -high / 2 + task / 2, wide, task), gray, light, dark, 1)
        bevel(p, rect(-wide / 2 + 28, -high / 2 + task / 2 - 0.5, 48, task - 5), gray, light, dark, 0.9)
        bevel(p, rect(wide / 2 - 28, -high / 2 + task / 2 - 0.5, 48, task - 5), gray, dark, light, 0.8)

    kit.backdrop(draw)
    kit.add("Text", -box / 4 + 6, top - 11, box / 2 - 12, 10.5, "#ffffff", text=tr("Dashboard"), name=tr("Dashboard"), align="left")
    for i, source in enumerate(lines):
        y = first - 21 * i
        kit.add("Text", left + 34, y, 72, 10.5, ink, text=title(source), name=title(source), align="left")
        kit.bar(source, 34, y, box - 168, 10, "#000080", style="Segments")
        kit.reading(source, box / 2 - 24, y, 34, 10.5, "right", ink)
    kit.graph("cpu.load", -column / 2 - 4, chart - 20, column - 4, 58, "#00ff00", style="Grid")
    y = chart + 2
    for source in [s for s, _ in rates(kit)[:1]] + kit.programs(3):
        kit.reading(source, column / 2 + 4, y, column - 12, 10, "left", ink)
        y -= 15
    kit.add("Text", -wide / 2 + 28, -high / 2 + task / 2 - 0.5, 42, 10.5, ink, text="Atelier", name="Atelier")
    kit.add("Date", wide / 2 - 100, -high / 2 + task / 2 - 0.5, 80, 9.5, ink, align="right")
    kit.add("Clock", wide / 2 - 28, -high / 2 + task / 2 - 0.5, 42, 10.5, ink)
    return kit.done()


def gel(assets, sampler=None):
    kit = Kit(assets, sampler, "Paper", (760, 480))
    ink, muted = kit.palette.ink, kit.palette.muted
    wide, high, bar = kit.wide, kit.high, 22
    colors = "#2f7fe6", "#3aa655", "#e58a1f", "#8a5bd0", "#d8484f"
    lines = kit.percents(5)

    def draw(p, rect):
        frame = rect(0, 0, wide, high)
        p.fillRect(frame, QColor("#f4f5f7"))
        for i in range(int(high / 2.4)):
            p.fillRect(QRectF(frame.left(), frame.top() + bar + i * 2.4, wide, 1.1), QColor("#e6e9ee"))
        head = rect(0, high / 2 - bar / 2, wide, bar)
        p.fillRect(head, down(head, (0, "#fdfdfd"), (0.5, "#dfe2e6"), (1, "#c3c8ce")))
        for i, color in enumerate(("#ff6159", "#ffbf2f", "#2aca44")):
            center = QPointF(-wide / 2 + 14 + 15 * i, -high / 2 + bar / 2)
            drop = QRadialGradient(center + QPointF(0, 3), 7)
            drop.setColorAt(0, QColor(color).lighter(150))
            drop.setColorAt(1, QColor(color).darker(115))
            p.setBrush(drop)
            p.setPen(QPen(QColor(color).darker(150), 0.5))
            p.drawEllipse(center, 5, 5)
        panel(p, rect(-wide / 2 + 66, -bar / 2, 112, high - bar - 20), "#ffffff", "#c9ced5", 8)

    kit.backdrop(draw)
    kit.add("Text", 0, high / 2 - bar / 2, 160, 11, "#39434d", text=tr("Dashboard"), name=tr("Dashboard"))
    side = -wide / 2 + 66
    kit.add("Dial", side, 34, 88, 88, ink, style="Numbers", name=tr("Dial"))
    kit.add("Clock", side, -28, 92, 22, ink)
    kit.add("Date", side, -47, 92, 10.5, muted)
    if kit.has("uptime"):
        kit.reading("uptime", side, -68, 92, 10.5, color=muted)
    left, right = -wide / 2 + 138, wide / 2 - 16
    room, step = right - left, (high - bar - 24) / len(lines)
    for i, source in enumerate(lines):
        y = high / 2 - bar - 12 - step * (i + 0.5)
        kit.add("Text", left + room / 4, y + 10, room / 2 - 6, 11.5, ink, text=title(source), name=title(source), align="left")
        kit.reading(source, right - room / 4, y + 10, room / 2 - 6, 11.5, "right", muted)
        kit.bar(source, (left + right) / 2, y - 5, room, 13, colors[i], style="Gel")
    return kit.done()


def pocket(assets, sampler=None):
    kit = Kit(assets, sampler, "Crystal display", (480, 560), "Monospace")
    ink, accents = kit.palette.ink, kit.palette.accents
    wide, high = kit.wide, kit.high
    inside, room = wide - 34, wide - 52
    lines = kit.percents(4)
    looks = "Segments", "Stairs", "Outline", "Dots"

    def draw(p, rect):
        shell = rect(0, 0, wide, high)
        p.fillRect(shell, down(shell, (0, "#d9d6cf"), (1, "#a9a59c")))
        panel(p, rect(0, 0, wide - 14, high - 14), "#4b4d57", "#33343c", 9, 1)
        screen = rect(0, 0, inside, high - 34)
        panel(p, screen, "#a3b48e", "#2a2f25", 3, 1.2)
        p.setPen(QPen(QColor(40, 60, 25, 16), 0.35))  # the cells of the screen
        for i in range(1, int(inside / 2.4)):
            p.drawLine(QPointF(screen.left() + 2.4 * i, screen.top()), QPointF(screen.left() + 2.4 * i, screen.bottom()))
        for i in range(1, int(screen.height() / 2.4)):
            p.drawLine(QPointF(screen.left(), screen.top() + 2.4 * i), QPointF(screen.right(), screen.top() + 2.4 * i))

    kit.backdrop(draw)
    kit.scene["background"] = kit.palette.background
    y = high / 2 - 48
    kit.add("Clock", 0, y, room, 44, ink)
    kit.add("Date", 0, y - 31, room, 12, ink)
    y -= 48
    step = (y + high / 2 - 48) / len(lines)
    for i, source in enumerate(lines):
        at = y - step * (i + 0.5)
        kit.add("Text", -room / 4, at + 9, room / 2 - 4, 11, ink, text=title(source).upper(), name=title(source), align="left")
        kit.reading(source, room / 4, at + 9, room / 2 - 4, 11, "right")
        kit.bar(source, 0, at - 6, room, 10, accents[0], style=looks[i])
    for source in kit.programs(1):
        kit.reading(source, 0, -high / 2 + 30, room, 10.5)
    return kit.done()
