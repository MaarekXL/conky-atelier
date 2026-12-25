"""Models that recall older desktops. Everything is drawn here: no logo, icon or picture of another product."""

from kit import Kit, title
from language import tr
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPen, QRadialGradient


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
        kit.add("Text", side, -72, 92, 9, muted, text=title("uptime"), name=title("uptime"))
        kit.reading("uptime", side, -84, 92, 11.5, color=ink)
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
