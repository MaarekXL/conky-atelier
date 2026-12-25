"""Models in the manner of animated films, and skies computed by a shader. The places and the character are original drawings."""

from math import cos, pi, sin

import forms
import pictures
from desk import Desk, box, glow, grain, noise, ramp, shape
from kit import rates, title
from language import tr
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainterPath, QPen


def shader(desk, style, color, value, name, area=None, **values):
    wide, high = desk.scene["size"]
    return desk.put("Shader", *(area or (0, 0, wide, high)), color, style=style, value=value, name=name, **values)


def path(start, *curves):
    """A closed shape. Each curve has two handles and an end, or only an end for a straight line."""
    found = QPainterPath(QPointF(*start))
    for curve in curves:
        points = [QPointF(*point) for point in curve]
        if len(points) == 3:
            found.cubicTo(*points)
        elif len(points) == 2:
            found.quadTo(*points)
        else:
            found.lineTo(points[0])
    return found


def mountain(p, wide, base, height, stretch, seed, brush, foot):
    """Soft hills from noise, down to foot."""
    line = QPainterPath(QPointF(0, foot))
    for i in range(0, wide + 8, 8):
        up = 0.7 * noise(i / stretch + 20, seed * 5.3, seed) + 0.3 * noise(i / stretch * 3.1 + 7, seed * 2.9, seed)
        line.lineTo(i, base - height * up)
    line.lineTo(wide + 8, foot)
    line.closeSubpath()
    p.fillPath(line, brush)
    return line


# --- Summer --------------------------------------------------------------------------------------------------------

def heap(p, x, base, wide, high, seed):
    """A tall summer cloud: round puffs, blue below and white where the sun shines."""
    puffs = []
    for i in range(46):
        up = grain(i, 1, seed)
        reach = wide / 2 * (1 - 0.72 * up ** 1.3)
        puffs.append((x + reach * (2 * grain(i, 2, seed) - 1), base - high * up, (0.10 + 0.13 * grain(i, 3, seed)) * wide * (1 - 0.45 * up)))
    puffs.sort(key=lambda puff: puff[1])
    p.setPen(Qt.PenStyle.NoPen)
    for dx, dy, grow, colors in ((0, 0, 1.0, ("#9cc4ec", "#7fb0e4")), (6, -7, 0.93, ("#dcecfb", "#b9d6f4")), (13, -14, 0.80, ("#ffffff", "#f3f9ff"))):
        for left, top, radius in puffs:
            r = radius * grow
            low = min(1.0, max(0.0, (base - top) / high))
            p.setBrush(ramp(QRectF(left - r, top - r, 2 * r, 2 * r), (0, colors[0]), (1, colors[1] if low < 0.55 else colors[0])))
            p.drawEllipse(QPointF(left + dx, top + dy), r, r)


def summer(assets, sampler=None):
    desk = Desk(assets, sampler, "Paper", (1000, 600))
    desk.scene["background"] = "#2f7fd6"
    wide, high = 1000, 600
    shader(desk, "Clouds", "#2478dc", 8, tr("Clouds"))

    def light(p):
        p.fillRect(QRectF(0, 0, wide, high), glow(820, 60, 620, (0, QColor(255, 255, 255, 190)), (0.12, QColor(255, 252, 230, 90)),
                                                  (1, QColor(255, 255, 255, 0))))

    def clouds(p):
        p.setPen(Qt.PenStyle.NoPen)
        heap(p, 660, 470, 520, 330, 11)
        heap(p, 960, 480, 330, 210, 23)
        heap(p, 300, 490, 300, 120, 31)

    def mountains(p):
        p.setPen(Qt.PenStyle.NoPen)
        mountain(p, wide, 500, 70, 170, 4, ramp(QRectF(0, 430, 1, 90), (0, "#5b93c9"), (1, "#8fc0df")), high)
        mountain(p, wide, 530, 60, 120, 9, ramp(QRectF(0, 470, 1, 80), (0, "#3f8f7d"), (1, "#5fb088")), high)

    def poles(p):
        for x, tall, lean in ((92, 420, -2), (318, 300, 1), (470, 220, 1)):  # poles that go away
            p.setPen(QPen(QColor("#26364d"), tall / 42))
            p.drawLine(QPointF(x, 560), QPointF(x + lean, 560 - tall))
            for k, reach in ((0.06, 0.13), (0.14, 0.10)):
                p.setPen(QPen(QColor("#26364d"), tall / 75))
                p.drawLine(QPointF(x - tall * reach, 560 - tall * (1 - k)), QPointF(x + tall * reach, 560 - tall * (1 - k)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        for a, b, share, reach in ((92, 318, 0.94, 0.13), (92, 318, 0.86, 0.10), (92, 318, 0.94, -0.13), (318, 470, 0.94, 0.13),
                                   (318, 470, 0.86, 0.10), (318, 470, 0.94, -0.13)):
            tall, small = (420, 300) if a == 92 else (300, 220)
            one, two = QPointF(a + tall * reach, 560 - tall * share), QPointF(b + small * reach, 560 - small * share)
            p.setPen(QPen(QColor(30, 45, 66, 210), 1.5 if a == 92 else 1.1))
            p.drawPath(path((one.x(), one.y()), (((one.x() + two.x()) / 2, (one.y() + two.y()) / 2 + 46), (two.x(), two.y()))))
        for x, y in ((92, 166), (92, 560 - 420 * 0.94)):
            p.setPen(QPen(QColor(30, 45, 66, 210), 1.6))
            p.drawLine(QPointF(x - 55, y), QPointF(-10, y - 34))

    def meadow(p):
        hill = path((0, 520), ((240, 470), (430, 545), (640, 548)), ((800, 550), (900, 520), (1000, 498)), ((1000, 600),), ((0, 600),))
        p.fillPath(hill, ramp(QRectF(0, 490, 1, 110), (0, "#a7dd55"), (0.35, "#5cb548"), (1, "#256b3f")))
        p.setClipPath(hill)
        for i in range(700):
            x, y = grain(i, 1, 2) * wide, 495 + 110 * grain(i, 2, 2)
            tall = 5 + (y - 495) * 0.16
            p.setPen(QPen(QColor(220, 250, 130, 120) if i % 3 == 0 else QColor(20, 90, 50, 90), 1.4))
            p.drawPath(path((x, y), ((x + 2, y - tall * 0.6), (x + 5 + 4 * grain(i, 3, 2), y - tall))))

    def blades(p):
        for i in range(70):  # tall grass in front
            x, tall = i * 15 + 9 * grain(i, 1, 8), 26 + 46 * grain(i, 2, 8)
            p.setPen(QPen(QColor("#1d5a3a" if i % 3 else "#3c8f47"), 2.6))
            p.drawPath(path((x, 604), ((x + 3, 604 - tall * 0.6), (x + 10 + 14 * grain(i, 3, 8), 604 - tall))))

    for draw, name in ((light, "Sun"), (clouds, "Clouds"), (mountains, "Mountains"), (poles, "Poles"), (meadow, "Meadow"),
                       (lambda p: walker(p, 742, 556, 1.02), "Walker"), (blades, "Tall grass")):
        desk.cel(draw, tr(name))
    desk.objects[1]["locked"] = True  # the light covers the whole sky
    white, soft = "#ffffff", "#e6f3ff"
    with desk.part(tr("Clock and weather")):
        desk.cel(lambda p: box(p, 118, 30, 392, 296, QColor(16, 62, 128, 150), QColor(255, 255, 255, 130), 18), tr("Card"))
        desk.put("Clock", 138, 40, 250, 86, white, align="left")
        desk.put("Date", 142, 132, 200, 28, soft, align="left")
        if desk.has("weather.temp"):
            desk.show("weather.icon", 412, 46, 78, 52, "#ffe28a", "right")
            desk.show("weather.temp", 390, 100, 100, 28, white, "right")
            desk.show("weather.sky", 340, 134, 150, 22, soft, "right")
        for i, source in enumerate(desk.percents(3)):
            x = 150 + 118 * i
            desk.gauge(source, *desk.spot(x, 184, 92, 92)[:3], white, style="Thin")
            desk.words(title(source), x - 12, 288, 116, 20, white, "center")
    for i, source in enumerate(desk.programs(1)):
        desk.show(source, 28, 566, 320, 22, white)
    return desk.done()


def walker(p, x, y, size):
    """Someone with a straw hat who looks at the sky, seen from behind."""
    p.save()
    p.translate(x, y)
    p.scale(size, size)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#f3c9a5"))
    for left in (-9, 3):
        p.drawRoundedRect(QRectF(left, -36, 6, 38), 2, 2)
    p.setBrush(QColor("#7b4a2e"))
    for left in (-11, 2):
        p.drawRoundedRect(QRectF(left, -2, 9, 6), 3, 3)
    p.fillPath(path((20, -92), ((34, -80), (40, -62)), ((36, -58),), ((28, -74), (15, -82))), QColor("#f3c9a5"))
    dress = path((-14, -94), ((-6, -98), (6, -98), (14, -94)), ((16, -70), (24, -50), (34, -28)), ((16, -20), (-6, -18), (-26, -26)),
                 ((-20, -50), (-15, -72), (-14, -94)))
    p.fillPath(dress, ramp(QRectF(-26, -98, 60, 80), (0, "#ffffff"), (0.5, "#e6f0fb"), (1, "#b9d0ea")))
    p.strokePath(path((-6, -60), ((-8, -44), (-12, -26))), QPen(QColor("#a9c3e2"), 1.6))
    p.strokePath(path((8, -62), ((12, -44), (20, -26))), QPen(QColor("#a9c3e2"), 1.6))
    p.fillPath(path((-15, -122), ((-22, -104), (-20, -84), (-15, -66)), ((-6, -60), (6, -62), (14, -66)), ((26, -72), (38, -70), (50, -78)),
                    ((36, -86), (22, -100), (15, -122))), ramp(QRectF(-20, -122, 60, 60), (0, "#3a2b46"), (1, "#6a4a63")))
    p.setBrush(QColor("#f3d68a"))
    p.drawEllipse(QRectF(-34, -130, 68, 17))
    p.setBrush(ramp(QRectF(-18, -148, 36, 26), (0, "#ffeeb4"), (1, "#e5bd63")))
    p.drawPath(path((-18, -123), ((-18, -152), (18, -152), (18, -123)), ((8, -118), (-8, -118), (-18, -123))))
    p.fillPath(path((-18, -127), ((-8, -121), (8, -121), (18, -127)), ((18, -122),), ((8, -116), (-8, -116), (-18, -122))), QColor("#e2524f"))
    p.fillPath(path((14, -124), ((30, -122), (36, -108), (52, -112)), ((40, -102), (26, -106), (13, -119))), QColor("#e2524f"))
    p.restore()


# --- Cherry trees ----------------------------------------------------------------------------------------------------

def blossom(p, x, y, size, turn, color):
    p.save()
    p.translate(x, y)
    p.rotate(turn)
    p.setBrush(QColor(color))
    for _ in range(5):
        p.drawPath(path((0, 0), ((-size * 0.62, -size * 0.45), (-size * 0.42, -size * 1.05), (0, -size * 0.84)),
                        ((size * 0.42, -size * 1.05), (size * 0.62, -size * 0.45), (0, 0))))
        p.rotate(72)
    p.setBrush(QColor("#e0457c"))
    p.drawEllipse(QPointF(0, 0), size * 0.17, size * 0.17)
    p.restore()


def sakura(assets, sampler=None):
    desk = Desk(assets, sampler, "Paper", (1000, 580))
    desk.scene["background"] = "#f7c6d9"
    wide, water = 1000, 440

    def sky(p):
        p.setPen(Qt.PenStyle.NoPen)
        p.fillRect(QRectF(0, 0, wide, water), ramp(QRectF(0, 0, wide, water), (0, "#6d5fb0"), (0.35, "#c17fbd"), (0.7, "#f9b0b8"), (1, "#ffe3c4")))
        p.fillRect(QRectF(0, water, wide, 140), ramp(QRectF(0, water, wide, 140), (0, "#f7bfc4"), (0.4, "#b988b8"), (1, "#5d4a8c")))

    def sun(p):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow(610, 250, 190, (0, "#fff8e8"), (0.52, "#fff1da"), (0.55, QColor(255, 235, 215, 120)), (1, QColor(255, 220, 210, 0))))
        p.drawEllipse(QPointF(610, 250), 190, 190)

    def mist(p):
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, long in ((330, 150, 240), (420, 172, 150), (690, 120, 260), (560, 330, 300), (80, 250, 220)):
            p.setBrush(QColor(255, 240, 240, 95))
            p.drawRoundedRect(QRectF(x, y, long, 9), 4.5, 4.5)

    def peak(p):
        p.setPen(Qt.PenStyle.NoPen)
        peak = path((250, water), ((400, 380), (500, 250), (560, 236)), ((585, 230), (610, 230), (630, 236)), ((700, 262), (800, 390), (960, water)))
        p.fillPath(peak, ramp(QRectF(0, 230, 1, 210), (0, "#8d79bd"), (1, "#c9a0cc")))
        p.setClipPath(peak)
        snow = QPainterPath(QPointF(480, 220))
        for i in range(12):
            snow.lineTo(480 + 20 * i, 292 + (22 if i % 2 else -10) + 6 * grain(i, 1, 1))
        snow.lineTo(720, 220)
        p.fillPath(snow, QColor("#fff6f6"))

    def mountains(p):
        p.setPen(Qt.PenStyle.NoPen)
        mountain(p, wide, 430, 66, 130, 6, QColor("#a878b0"), water)
        mountain(p, wide, 448, 50, 90, 3, QColor("#7d5a99"), water)

    def glints(p):
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(60):  # light on the water
            y = water + 4 + 130 * grain(i, 1, 4) ** 1.4
            long = 14 + (y - water) * 0.9 * grain(i, 2, 4)
            p.setBrush(QColor(255, 244, 230, 150 - round((y - water) * 0.7)))
            p.drawRoundedRect(QRectF(610 + (grain(i, 3, 4) - 0.5) * (170 + (y - water)) - long / 2, y, long, 2.4), 1.2, 1.2)

    def gate(p):
        p.setPen(Qt.PenStyle.NoPen)
        for red, dark, at, flip in (("#d9363e", "#8f1f35", water + 16, 1), (QColor(190, 60, 90, 90), QColor(120, 40, 80, 90), water + 16, -1)):
            p.save()
            p.translate(790, at)
            p.scale(1, flip * (1 if flip > 0 else 0.62))
            for left in (-62, 50):
                p.setBrush(QColor(red))
                p.drawPolygon(shape((left, 0), (left + 3, -152), (left + 11, -152), (left + 14, 0)))
                p.setBrush(QColor(dark))
                p.drawRect(QRectF(left - 2, -10, 18, 10))
            p.setBrush(QColor(red))
            p.drawRect(QRectF(-78, -122, 158, 10))
            p.drawRect(QRectF(-5, -146, 12, 26))
            p.drawPath(path((-92, -170), ((-40, -154), (42, -154), (94, -170)), ((90, -148),), ((42, -140), (-40, -140), (-88, -148))))
            p.setBrush(QColor(dark))
            p.drawPath(path((-98, -180), ((-40, -162), (42, -162), (100, -180)), ((96, -168),), ((42, -152), (-40, -152), (-94, -168))))
            p.restore()

    def branches(p):
        for start, handles, width in (((1010, 40), ((860, 20), (760, 90), (600, 60)), 13), ((900, 42), ((850, 90), (820, 120), (740, 150)), 7),
                                      ((780, 66), ((740, 40), (700, 20), (650, 6)), 6), ((1010, 150), ((950, 130), (930, 190), (870, 210)), 9)):
            pen = QPen(QColor("#4a2c43"), width, cap=Qt.PenCapStyle.RoundCap)
            p.strokePath(path(start, handles), pen)
        p.setPen(Qt.PenStyle.NoPen)
        anchors = [(600, 60), (650, 30), (690, 66), (740, 70), (780, 60), (830, 40), (880, 34), (930, 30), (980, 40), (740, 150), (790, 122),
                   (840, 92), (660, 8), (720, 26), (870, 208), (915, 170), (960, 145), (995, 152)]
        for i in range(230):
            x, y = anchors[i % len(anchors)]
            spread = 34
            blossom(p, x + spread * (2 * grain(i, 1, 6) - 1), y + spread * 0.8 * (2 * grain(i, 2, 6) - 1), 9 + 7 * grain(i, 3, 6),
                    360 * grain(i, 4, 6), ("#ffd3e3", "#ffb7d2", "#fff0f5", "#ff9dc2")[i % 4])

    desk.paint(sky)
    for draw, name in ((sun, "Sun"), (peak, "Peak"), (mist, "Mist"), (mountains, "Mountains"), (glints, "Reflections"), (gate, "Torii"),
                       (branches, "Branches")):
        desk.cel(draw, tr(name))
    shader(desk, "Petals", "#ff9ec4", 34, tr("Petals"))
    with desk.part(tr("Card")):
        desk.cel(lambda p: box(p, 26, 28, 330, 392, QColor(60, 32, 86, 150), QColor(255, 230, 240, 120), 16), tr("Card"))
        ink, pink, soft = "#fff7fb", "#ffb3d1", "#ffe0ec"
        desk.put("Clock", 46, 44, 290, 88, ink)
        desk.put("Date", 46, 134, 290, 24, soft)
        shown = desk.percents(3)
        for i, source in enumerate(shown):
            x = 191 + (i - (len(shown) - 1) / 2) * 100
            desk.gauge(source, *desk.spot(x - 42, 178, 84, 84)[:3], (pink, "#ffd6a5", "#c9b6ff")[i], style="Dots")
            desk.words(title(source), x - 50, 266, 100, 18, ink, "center")
        y = 304
        if desk.has("media.title"):
            desk.show("media.title", 46, y, 290, 22, ink, "center", scroll=18)
            desk.show("media.artist", 46, y + 24, 290, 17, soft, "center")
            desk.bar("media.progress", *desk.spot(46, y + 48, 200, 12), pink, style="Marker")
            desk.player(262, y + 43, 22, 27)
            y += 70
        for i, source in enumerate(desk.programs(2)):
            if y < 400:
                desk.show(source, 46, y, 290, 17, soft, "center")
                y += 21
    return desk.done()


# --- The pilot -------------------------------------------------------------------------------------------------------

HAIR = "#3f7fe6", "#27509f", "#9fd0ff"
SKIN = "#ffe3d1", "#f2b9a4"


def closed(p, side):
    """An eye closed for a moment."""
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(SKIN[0]))
    p.drawEllipse(QRectF(side * 38 - 25, 2, 50, 58))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#2a1f3d"), 5, cap=Qt.PenCapStyle.RoundCap))
    p.drawPath(path((side * 38 - 22, 34), ((side * 38 - 10, 47), (side * 38 + 10, 47), (side * 38 + 22, 34))))


def eye(p, side):
    x = side * 38
    white = path((x - 22, 22), ((x - 14, 0), (x + 14, 0), (x + 22, 22)), ((x + 20, 46), (x + 12, 58), (x, 58)), ((x - 12, 58), (x - 20, 46), (x - 22, 22)))
    p.setPen(Qt.PenStyle.NoPen)
    p.fillPath(white, QColor("#ffffff"))
    p.setClipPath(white, Qt.ClipOperation.IntersectClip)
    p.fillRect(QRectF(x - 24, 0, 48, 16), QColor("#cfd6ee"))
    p.setBrush(ramp(QRectF(x - 17, 6, 34, 50), (0, "#3a1d6e"), (0.45, "#7a3fd0"), (1, "#ff9ae0")))
    p.drawEllipse(QRectF(x - 17, 5, 34, 51))
    p.setBrush(QColor("#1c0f38"))
    p.drawEllipse(QRectF(x - 8, 17, 16, 24))
    p.setBrush(QColor("#ffffff"))
    p.drawEllipse(QRectF(x - 13, 10, 13, 15))
    p.drawEllipse(QRectF(x + 5, 38, 7, 8))
    p.setClipping(False)
    p.setPen(QPen(QColor("#2a1f3d"), 6, cap=Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path((x - 23, 21), ((x - 14, 0), (x + 14, 0), (x + 23, 21))))
    p.setPen(QPen(QColor("#2a1f3d"), 3.4, cap=Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(x + side * 22, 19), QPointF(x + side * 29, 12))
    p.drawLine(QPointF(x + side * 23, 25), QPointF(x + side * 30, 21))
    p.setPen(QPen(QColor("#b98a94"), 2, cap=Qt.PenCapStyle.RoundCap))
    p.drawPath(path((x - 12, 60), ((x, 64), (x + 12, 60))))
    p.setPen(QPen(QColor(HAIR[1]), 4, cap=Qt.PenCapStyle.RoundCap))
    p.drawPath(path((x - 18, -14), ((x, -22 - 2 * side), (x + 18, -14))))


def pilot(p):
    """A pilot with a headset. The middle of the face is at the origin."""
    line = QPen(QColor("#1d2a55"), 3.2, join=Qt.PenJoinStyle.RoundJoin)
    p.setPen(line)
    p.setBrush(ramp(QRectF(-140, -120, 280, 330), (0, HAIR[1]), (1, "#1c3a7c")))
    p.drawPath(path((-92, -60), ((-140, 30), (-120, 130), (-150, 214)), ((-110, 200), (-96, 190), (-84, 168)), ((-60, 210), (60, 210), (84, 168)),
                    ((96, 190), (110, 200), (150, 214)), ((120, 130), (140, 30), (92, -60))))
    p.setBrush(ramp(QRectF(-150, 130, 300, 130), (0, "#f6f9ff"), (1, "#a9bbdf")))
    p.drawPath(path((-168, 262), ((-160, 180), (-110, 158), (-46, 146)), ((-20, 172), (20, 172), (46, 146)), ((110, 158), (160, 180), (168, 262))))
    p.setPen(Qt.PenStyle.NoPen)
    for side in (-1, 1):
        p.fillPath(path((side * 104, 262), ((side * 100, 200), (side * 92, 180), (side * 76, 158)), ((side * 58, 152),),
                        ((side * 74, 190), (side * 80, 220), (side * 82, 262))), QColor("#ff6a4d"))
    p.setPen(line)
    p.setBrush(QColor(SKIN[1]))
    p.drawPath(path((-24, 92), ((-24, 150),), ((0, 176), (24, 150)), ((24, 92),)))
    p.setBrush(QColor("#27304f"))
    p.drawPath(path((-52, 140), ((-30, 178), (30, 178), (52, 140)), ((60, 160),), ((34, 206), (-34, 206), (-60, 160)), ((-52, 140),)))
    p.setBrush(ramp(QRectF(-90, -80, 180, 190), (0, SKIN[1]), (0.35, SKIN[0]), (1, SKIN[0])))
    p.drawPath(path((-84, -40), ((-92, 20), (-84, 62), (-52, 88)), ((-30, 106), (-14, 114), (0, 116)), ((14, 114), (30, 106), (52, 88)),
                    ((84, 62), (92, 20), (84, -40)), ((40, -90), (-40, -90), (-84, -40))))
    for side in (-1, 1):
        eye(p, side)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow(side * 56, 72, 20, (0, QColor(255, 110, 120, 130)), (1, QColor(255, 110, 120, 0))))
        p.drawEllipse(QPointF(side * 56, 72), 20, 12)
    p.setPen(QPen(QColor("#c9826f"), 2.6, cap=Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(QPointF(1, 66), QPointF(-2, 71))
    p.setPen(QPen(QColor("#a3424d"), 2.6, cap=Qt.PenCapStyle.RoundCap))
    p.setBrush(QColor("#e4636c"))
    p.drawPath(path((-13, 86), ((0, 90), (13, 85)), ((9, 101), (-8, 101), (-13, 86))))
    p.setPen(line)
    p.setBrush(ramp(QRectF(-110, -150, 220, 210), (0, HAIR[2]), (0.35, HAIR[0]), (1, HAIR[1])))
    p.drawPath(path((-104, 96), ((-124, 20), (-118, -60), (-88, -100)), ((-50, -146), (50, -146), (88, -100)), ((118, -60), (124, 20), (104, 96)),
                    ((92, 60), (88, 20), (78, -22)), ((70, -4), (62, 2), (54, 6)), ((54, -16), (48, -34), (38, -50)), ((32, -22), (18, -4), (2, 4)),
                    ((4, -18), (0, -36), (-8, -52)), ((-16, -22), (-32, -4), (-50, 6)), ((-50, -14), (-54, -28), (-60, -40)),
                    ((-66, -20), (-74, -6), (-80, 0)), ((-88, 30), (-94, 64), (-104, 96))))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 120))
    p.drawPath(path((-84, -66), ((-50, -104), (40, -104), (82, -64)), ((60, -76), (48, -78), (40, -72)), ((26, -86), (10, -88), (0, -74)),
                    ((-12, -90), (-30, -86), (-42, -72)), ((-56, -80), (-70, -76), (-84, -66))))
    p.setPen(QPen(QColor(HAIR[0]), 7, cap=Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path((4, -132), ((4, -164), (28, -174), (40, -156))))
    p.setPen(QPen(QColor("#20294a"), 13))
    p.drawPath(path((-104, -10), ((-104, -168), (104, -168), (104, -10))))
    p.setPen(QPen(QColor("#e9f0ff"), 5))
    p.drawPath(path((-104, -10), ((-104, -168), (104, -168), (104, -10))))
    for side in (-1, 1):
        p.setPen(line)
        p.setBrush(QColor("#e9f0ff"))
        p.drawRoundedRect(QRectF(side * 106 - 17, -26, 34, 68), 14, 14)
        p.setBrush(QColor("#ff6a4d"))
        p.drawRoundedRect(QRectF(side * 108 - 8, -10, 16, 36), 7, 7)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#20294a"), 5, cap=Qt.PenCapStyle.RoundCap))
    p.drawPath(path((-104, 40), ((-98, 84), (-74, 104), (-40, 104))))
    p.setBrush(QColor("#20294a"))
    p.drawEllipse(QPointF(-36, 104), 7, 5)


def cockpit(assets, sampler=None):
    desk = Desk(assets, sampler, "Night", (1000, 580))
    desk.scene["background"] = "#071226"
    cyan, coral, ink, soft = "#5ff0ff", "#ff7a5c", "#eafcff", "#8fc3d6"
    face = (182, 300, 1.02)

    def plate(p, x, y, wide, high, cut=16):
        """A panel with cut corners."""
        points = (x + cut, y), (x + wide, y), (x + wide, y + high - cut), (x + wide - cut, y + high), (x, y + high), (x, y + cut)
        p.setPen(QPen(QColor(95, 240, 255, 150), 1.4))
        p.setBrush(QColor(12, 38, 66, 190))
        p.drawPolygon(shape(*points))
        p.setPen(QPen(QColor(cyan), 3.4))
        p.drawLine(QPointF(x + cut, y), QPointF(x + cut + 46, y))
        p.drawLine(QPointF(x + wide - cut - 30, y + high), QPointF(x + wide - cut, y + high))

    def draw(p):
        p.fillRect(QRectF(0, 0, 1000, 580), ramp(QRectF(0, 0, 1000, 580), (0, "#0b2347"), (0.6, "#0a1a35"), (1, "#050c1c")))
        p.setPen(QPen(QColor(95, 240, 255, 22), 1))
        for i in range(0, 1000, 40):
            p.drawLine(QPointF(i, 0), QPointF(i, 580))
            p.drawLine(QPointF(0, i), QPointF(1000, i))
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, r, alpha in ((690, 170, 330, 90), (150, 470, 260, 70)):
            p.setBrush(glow(x, y, r, (0, QColor(40, 140, 220, alpha)), (1, QColor(40, 140, 220, 0))))
            p.drawEllipse(QPointF(x, y), r, r)

    def rays(p):
        p.setPen(Qt.PenStyle.NoPen)
        p.setClipRect(QRectF(24, 60, 316, 442))
        for i in range(24):  # speed lines behind the pilot
            turn = 2 * pi * i / 24
            wide = 0.05 + 0.05 * grain(i, 1, 5)
            p.setBrush(QColor(95, 240, 255, 26))
            p.drawPolygon(shape((182, 290), (182 + 420 * cos(turn), 290 + 420 * sin(turn)), (182 + 420 * cos(turn + wide), 290 + 420 * sin(turn + wide))))

    def portrait(p):
        p.setClipRect(QRectF(24, 60, 316, 442))
        p.translate(face[0], face[1])
        p.scale(face[2], face[2])
        pilot(p)

    def corners(p):
        p.setPen(QPen(QColor(cyan), 2))
        for x, y, a, b in ((34, 70, 1, 1), (330, 70, -1, 1), (34, 492, 1, -1), (330, 492, -1, -1)):
            p.drawLine(QPointF(x, y), QPointF(x + 22 * a, y))
            p.drawLine(QPointF(x, y), QPointF(x, y + 22 * b))

    def stripes(p):
        for i in range(22):  # warning stripes
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(coral if i % 2 else "#152842"))
            x = 682 + 13.45 * i
            p.drawPolygon(shape((x, 526), (x + 13.45, 526), (x + 7, 540), (x - 6.45, 540)))

    desk.paint(draw)

    def panel(*area):
        desk.cel(lambda p: plate(p, *area), tr("Panel"))

    desk.cel(stripes, tr("Warning stripes"))
    with desk.part(tr("Pilot")):
        desk.cel(lambda p: plate(p, 22, 58, 320, 446), tr("Panel"))
        for paint, name in ((rays, "Speed lines"), (portrait, "Pilot"), (corners, "Corners")):
            desk.cel(paint, tr(name))
        # The pilot blinks: one picture out of eighteen.
        count, scale = 18, 1.6 * face[2]
        columns, rows = pictures.grid(count)
        wide, high = round(140 * scale), round(66 * scale)

        def blink(p):
            p.translate((count - 1) % columns * wide, (count - 1) // columns * high)
            p.scale(scale, scale)
            p.translate(70, 1)
            closed(p, -1)
            closed(p, 1)

        texture = forms.picture(desk.assets, columns * wide, rows * high, blink)
        desk.put("Image", face[0] - 70 * face[2], face[1] - 1 * face[2], 140 * face[2], 66 * face[2], "#ffffff", texture=texture,
                 name=tr("Eyes"), frames=count, rate=6)
    desk.words(tr("Pilot").upper(), 24, 22, 120, 24, coral)
    if desk.has("system.host"):
        desk.show("system.host", 150, 22, 190, 24, ink, "right")
    desk.put("Clock", 366, 14, 160, 40, ink, align="left")
    desk.put("Date", 530, 24, 128, 24, soft, align="right")
    shown = desk.percents(4)
    with desk.part(tr("Processor")):
        panel(366, 58, 292, 292)
        desk.gauge(shown[0], *desk.spot(396, 74, 232, 232)[:3], cyan, style="Rays")
        desk.words(title(shown[0]).upper(), 412, 304, 200, 18, soft, "center")
        if desk.has("cpu.temp"):
            desk.words(title("cpu.temp").upper(), 390, 326, 134, 16, soft, "right")
            desk.show("cpu.temp", 532, 326, 100, 16, coral)
    for i, (source, limit) in enumerate(rates(desk)[:2]):
        y = 70 + 158 * i
        with desk.part(title(source)):
            panel(682, y - 12, 296, 134)
            desk.words(title(source).upper(), 702, y, 130, 18, soft)
            desk.show(source, 840, y, 122, 18, ink, "right")
            desk.graph(source, *desk.spot(698, y + 26, 264, 84), (cyan, coral)[i], limit, style="Glow")
    with desk.part(tr("Details")):
        panel(366, 374, 612, 130)
        for i, source in enumerate(shown[1:4]):
            y = 390 + 36 * i
            desk.words(title(source).upper(), 386, y, 122, 18, soft)
            desk.bar(source, *desk.spot(510, y + 2, 180, 16), (cyan, "#ffd166", coral)[i], style="Slanted")
            desk.show(source, 700, y, 50, 18, ink, "right")
        for i, source in enumerate(desk.programs(3)):
            desk.show(source, 778, 390 + 36 * i, 186, 18, ink if i == 0 else soft)
    for i, source in enumerate(desk.programs(4)[3:]):
        desk.show(source, 24, 524, 316, 18, soft)
    return desk.done()


# --- Skies -----------------------------------------------------------------------------------------------------------

def aurora(assets, sampler=None):
    desk = Desk(assets, sampler, "Night", (1000, 560), "Thin")
    desk.scene["background"] = "#071028"
    shore = 430

    def night(p):
        p.fillRect(QRectF(0, 0, 1000, 560), ramp(QRectF(0, 0, 1000, 460), (0, "#040817"), (0.6, "#0a1836"), (1, "#1b3a5c")))
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(190):
            p.setBrush(QColor(230, 240, 255, 60 + round(170 * grain(i, 3, 1))))
            size = 0.5 + 1.2 * grain(i, 4, 1) ** 3
            p.drawEllipse(QPointF(1000 * grain(i, 1, 1), 380 * grain(i, 2, 1)), size, size)

    def mountains(p):
        p.setPen(Qt.PenStyle.NoPen)
        for x, tall, wide in ((60, 110, 260), (930, 130, 300), (430, 104, 280), (640, 120, 260), (250, 160, 330), (790, 178, 360)):
            top = shore - tall
            face = shape((x, top), (x - wide / 2, shore), (x + wide / 2, shore))
            p.setBrush(ramp(QRectF(0, top, 1, tall), (0, "#e6f2ff"), (0.45, "#8fb0d6"), (1, "#2a4a78")))
            p.drawPolygon(face)
            ridge = [(x, top)]  # the ridge leaves one side in the shade
            for k in range(1, 9):
                ridge.append((x + wide * 0.5 * (0.05 * k + 0.13 * (grain(k, x, 4) - 0.5) + (0.05 if k % 2 else -0.03)), top + tall * k / 8))
            p.setBrush(ramp(QRectF(0, top, 1, tall), (0, "#5d7fb0"), (0.5, "#33527f"), (1, "#1b3358")))
            p.drawPolygon(shape(*ridge, (x + wide / 2, shore)))
            p.setBrush(QColor(28, 52, 92, 110))
            for k in range(5):  # valleys of the bright side
                left, up = x - wide * 0.5 * (0.22 + 0.15 * k), top + tall * (0.30 + 0.15 * k)
                p.drawPolygon(shape((left, up), (left + 9, up + tall * 0.24), (left - 5, up + tall * 0.17), (left - 20, up + tall * 0.28)))
        mountain(p, 1000, 436, 54, 90, 5, QColor("#0c1d38"), shore)

    def lake(p):
        p.setPen(Qt.PenStyle.NoPen)
        p.fillRect(QRectF(0, shore, 1000, 130), ramp(QRectF(0, shore, 1000, 130), (0, "#1f5a6a"), (0.35, "#123552"), (1, "#060f22")))
        for i in range(90):  # the lights on the lake
            y = shore + 3 + 118 * grain(i, 1, 14) ** 1.3
            long = 20 + 90 * grain(i, 2, 14)
            p.setBrush(QColor(90, 240, 190, 70 - round((y - shore) * 0.45)))
            p.drawRoundedRect(QRectF(1000 * grain(i, 3, 14) - long / 2, y, long, 1.8), 0.9, 0.9)

    def firs(p):
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(34):
            side = grain(i, 1, 21)
            x = 330 * side ** 1.6 if i % 2 else 1000 - 300 * side ** 1.6
            tall = 60 + 130 * grain(i, 2, 21) * (1 - side * 0.5)
            foot = 566 - 34 * side
            p.setBrush(QColor("#040a16" if i % 3 else "#081426"))
            points = [(x, foot - tall)]
            for k in range(1, 8):
                reach = tall * 0.21 * k / 7
                points += [(x + reach, foot - tall + tall * 0.94 * k / 7), (x + reach * 0.55, foot - tall + tall * 0.94 * k / 7 - 2)]
            points += [(2 * x - a, b) for a, b in reversed(points[1:])]
            p.drawPolygon(shape(*points))
            p.drawRect(QRectF(x - 2, foot - 8, 4, 12))

    desk.paint(night)
    shader(desk, "", "#3df2a0", 62, tr("Aurora"), (0, 0, 1000, 440))
    desk.link(desk.objects[-1], "cpu.load")
    desk.bindings[-1].update(out_low=35, out_high=100)
    for draw, name in ((mountains, "Mountains"), (lake, "Lake"), (firs, "Firs")):
        desk.cel(draw, tr(name))
    ink, green, soft = "#f2fbff", "#7dffc4", "#b9d4e6"
    with desk.part(tr("Clock")):
        desk.put("Clock", 330, 40, 340, 112, ink)
        desk.put("Date", 370, 154, 260, 28, soft)
    shown = desk.percents(4)
    for i, source in enumerate(shown):
        x = 500 + (i - (len(shown) - 1) / 2) * 150
        with desk.part(title(source)):
            desk.show(source, x - 60, 462, 120, 34, ink, "center")
            desk.bar(source, *desk.spot(x - 50, 500, 100, 8), green, style="Gradient")
            desk.words(title(source), x - 65, 514, 130, 20, soft, "center")
    return desk.done()


def warp(assets, sampler=None):
    desk = Desk(assets, sampler, "Night", (1000, 580))
    desk.scene["background"] = "#02040c"

    def space(p):
        p.fillRect(QRectF(0, 0, 1000, 580), glow(500, 290, 620, (0, "#1a2f63"), (0.25, "#0d1738"), (0.7, "#050817"), (1, "#02040c")))

    def ship(p):
        dash = path((0, 580), ((0, 440),), ((130, 424), (240, 408), (330, 404)), ((420, 384), (580, 384), (670, 404)), ((760, 408), (870, 424), (1000, 440)),
                    ((1000, 580),))
        for side in (0, 1):
            p.save()
            if side:
                p.translate(1000, 0)
                p.scale(-1, 1)
            strut = path((0, 0), ((150, 0),), ((92, 150), (70, 290), (96, 440)), ((0, 460),))
            p.fillPath(strut, ramp(QRectF(0, 0, 150, 1), (0, "#0a0f1c"), (0.6, "#1b2740"), (1, "#3b5379"), across=True))
            p.strokePath(path((150, 0), ((92, 150), (70, 290), (96, 440))), QPen(QColor("#7fb4ff"), 1.6))
            p.restore()
        p.fillPath(dash, ramp(QRectF(0, 384, 1, 196), (0, "#33486c"), (0.05, "#1a2640"), (1, "#070b15")))
        p.strokePath(path((0, 440), ((130, 424), (240, 408), (330, 404)), ((420, 384), (580, 384), (670, 404)), ((760, 408), (870, 424), (1000, 440))),
                     QPen(QColor("#8fc0ff"), 2))

    def sight(p):
        p.setPen(QPen(QColor(127, 180, 255, 120), 1.4))
        p.setBrush(QColor(5, 10, 26, 205))
        p.drawEllipse(QPointF(500, 232), 74, 74)
        for i in range(4):
            c, s = round(cos(pi * i / 2)), round(sin(pi * i / 2))
            p.drawLine(QPointF(500 + 60 * c, 232 + 60 * s), QPointF(500 + 92 * c, 232 + 92 * s))

    desk.paint(space)
    shader(desk, "Stars", "#7fb4ff", 60, tr("Stars"), (0, 0, 1000, 464))  # the stars leave the middle of the sight
    desk.link(desk.objects[-1], "cpu.load")
    desk.bindings[-1].update(out_low=20, out_high=100)
    desk.cel(ship, tr("Ship"))

    def panel(x, y, wide, high, radius):
        desk.piece(lambda p: box(p, x, y, wide, high, "#060b17", "#35507d", radius, 1.4), x - 1, y - 1, wide + 2, high + 2, tr("Panel"))

    ink, blue, soft, warm = "#eef6ff", "#6fb6ff", "#8ea9cf", "#ffb35c"
    with desk.part(tr("Clock")):
        desk.cel(sight, tr("Sight"))
        desk.put("Clock", 420, 192, 160, 56, ink)
        desk.put("Date", 430, 250, 140, 20, soft)
    shown = desk.percents(3)
    with desk.part(tr("Gauges")):
        panel(322, 416, 356, 150, 14)
        for i, source in enumerate(shown):
            x = 500 + (i - (len(shown) - 1) / 2) * 112
            desk.gauge(source, *desk.spot(x - 48, 426, 96, 96)[:3], (blue, "#7dffc4", warm)[i], style="Double")
            desk.words(title(source), x - 55, 530, 110, 19, soft, "center")
    with desk.part(tr("Network")):
        panel(22, 456, 284, 108, 10)
        for i, (source, limit) in enumerate(rates(desk)[:2]):
            y = 466 + 46 * i
            desk.words(title(source), 38, y, 108, 16, soft)
            desk.show(source, 38, y + 18, 108, 18, ink)
            desk.graph(source, *desk.spot(152, y, 140, 38), (blue, warm)[i], limit, style="Line")
    with desk.part(tr("Programs")):
        panel(694, 456, 284, 108, 10)
        for i, source in enumerate(desk.programs(4)):
            desk.show(source, 712, 466 + 23 * i, 250, 17, ink if i == 0 else soft)
    return desk.done()
