"""Original shapes and pictures of the gallery, drawn by code. Nothing is downloaded."""

import json
import struct
import tempfile
from math import cos, pi, sin, tau
from pathlib import Path

from PyQt6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF, QRadialGradient, QVector3D


def glb(points):
    """A binary glTF with one mesh. points holds three corners for each triangle."""
    binary = b"".join(struct.pack("<3f", *p) for p in points)
    doc = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "material": 0}]}],
        "materials": [{"doubleSided": True}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(binary), "target": 34962}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(points), "type": "VEC3",
                       "min": list(map(min, zip(*points))), "max": list(map(max, zip(*points)))}],
    }
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(text) + len(binary), len(text), b"JSON") + text
            + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


def model(assets, points):
    """Asset name, and the scale that gives one scene unit for each unit of the drawing."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "form.glb"
        path.write_bytes(glb(points))
        name = assets.import_model(path, standalone=True)
    # The viewer centers a model and gives it a half diagonal of 100 units.
    sides = [max(axis) - min(axis) for axis in zip(*points)]
    return name, sum(side * side for side in sides) ** 0.5 / 200


def quad(points, a, b, c, d):
    points += a, b, c, a, c, d


def plate(outer, inner, depth):
    """A flat part between two outlines with as many points."""
    points, half = [], depth / 2
    for i in range(len(outer)):
        (a, b), (c, d) = (outer[i], outer[i - 1]), (inner[i], inner[i - 1])
        for z in (half, -half):
            quad(points, (*a, z), (*b, z), (*d, z), (*c, z))
        for p, q in ((a, b), (c, d)):
            quad(points, (*p, half), (*q, half), (*q, -half), (*p, -half))
    return points


def band(radius, width, depth=1, steps=120):
    """A thin ring facing the viewer."""
    outer, inner = ([(r * cos(tau * i / steps), r * sin(tau * i / steps)) for i in range(steps)]
                    for r in (radius, radius - width))
    return plate(outer, inner, depth)


def gear(teeth, radius, depth=8, spokes=5):
    """A gear whose teeth reach radius + 3 and leave radius - 3 for those of its neighbor."""
    outer, steps = [], ((0, -3), (0.2, -3), (0.32, 3), (0.62, 3), (0.74, -3), (0.99, -3))
    for tooth in range(teeth):
        for part, height in steps:
            a = tau * (tooth + part - 0.47) / teeth
            outer.append(((radius + height) * cos(a), (radius + height) * sin(a)))

    def circle(r):
        return [(r * cos(tau * i / len(outer) - 0.47 * tau / teeth), r * sin(tau * i / len(outer) - 0.47 * tau / teeth))
                for i in range(len(outer))]

    points = plate(outer, circle(radius * 0.78), depth) + plate(circle(radius * 0.26), circle(radius * 0.1), depth * 1.3)
    for i in range(spokes):
        a, wide = tau * i / spokes, radius * 0.06
        ends = [(r * cos(a) + side * wide * -sin(a), r * sin(a) + side * wide * cos(a))
                for r, side in ((radius * 0.24, 1), (radius * 0.8, 1), (radius * 0.8, -1), (radius * 0.24, -1))]
        block = depth * 0.35
        for z in (block, -block):
            quad(points, *((*p, z) for p in ends))
        for p, q in zip(ends, ends[1:] + ends[:1]):
            quad(points, (*p, block), (*q, block), (*q, -block), (*p, -block))
    return points


def hand(length, width, depth=3):
    """A clock hand that points up and turns around the center of the model."""
    tail = length * 0.2
    outline = [(-width / 2, -tail), (width / 2, -tail), (width / 2, length * 0.75), (0, length), (-width / 2, length * 0.75)]
    points, half = [], depth / 2
    for z in (half, -half):
        for i in range(1, len(outline) - 1):
            points += (*outline[0], z), (*outline[i], z), (*outline[i + 1], z)
    for p, q in zip(outline, outline[1:] + outline[:1]):
        quad(points, (*p, half), (*q, half), (*q, -half), (*p, -half))
    # A speck at the opposite end keeps the pivot in the middle of the model.
    points += (0, -length, 0), (0.02, -length + 0.02, 0), (-0.02, -length + 0.02, 0)
    return points


def crystal():
    """A large faceted crystal with smaller ones around its base."""
    points = []

    def spike(x, z, lean_x, lean_z, radius, low, high, sides=6):
        def at(r, i, y):
            a = tau * i / sides + x
            return x + r * cos(a) + lean_x * y, y, z + r * sin(a) + lean_z * y
        shoulder = low + (high - low) * 0.72
        top, foot = (x + lean_x * high, high, z + lean_z * high), (x + lean_x * low, low, z + lean_z * low)
        for i in range(sides):
            quad(points, at(radius * 0.72, i, low), at(radius * 0.72, i + 1, low), at(radius, i + 1, shoulder),
                 at(radius, i, shoulder))
            points.extend((at(radius, i, shoulder), at(radius, i + 1, shoulder), top))
            points.extend((at(radius * 0.72, i, low), at(radius * 0.72, i + 1, low), foot))

    spike(0, 0, 0, 0, 21, -48, 70)
    for i in range(6):
        a = tau * i / 6 + 0.4
        size = (0.62, 0.42, 0.54, 0.36, 0.58, 0.46)[i]
        spike(17 * cos(a), 17 * sin(a), 0.38 * cos(a), 0.38 * sin(a), 17 * size, -48, -48 + 118 * size)
    return points


def tube(path, radius, sides=8):
    """A round tube along points in space."""
    points, rows = [], []
    for i, (x, y, z) in enumerate(path):
        (a, b, c), (d, e, f) = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        ahead = QVector3D(d - a, e - b, f - c).normalized()
        side = QVector3D.crossProduct(ahead, QVector3D(0, 0, 1) if abs(ahead.z()) < 0.9 else QVector3D(0, 1, 0)).normalized()
        up = QVector3D.crossProduct(side, ahead)
        rows.append([(x + radius * v.x(), y + radius * v.y(), z + radius * v.z())
                     for v in (side * cos(tau * k / sides) + up * sin(tau * k / sides) for k in range(sides))])
    for low, high in zip(rows, rows[1:]):
        for k in range(sides):
            quad(points, low[k - 1], low[k], high[k], high[k - 1])
    return points


def helix(turns, radius, height, phase=0, steps=36):
    """The path of a strand around the vertical axis."""
    count = round(turns * steps)
    return [(radius * cos(tau * i / steps + phase), height * (i / count - 0.5), radius * sin(tau * i / steps + phase))
            for i in range(count + 1)]


def meridians(radius, width):
    """The lines of a globe."""
    points = []
    for k in range(6):
        a = pi * k / 6
        points += tube([(radius * cos(tau * i / 48) * cos(a), radius * sin(tau * i / 48), radius * cos(tau * i / 48) * sin(a))
                        for i in range(49)], width, 4)
    for k in range(-2, 3):
        up, around = radius * sin(pi * k / 6), radius * cos(pi * k / 6)
        points += tube([(around * cos(tau * i / 48), up, around * sin(tau * i / 48)) for i in range(49)], width, 4)
    return points


def fan(assets):
    from scene_store import EXAMPLES

    return assets.import_model(EXAMPLES / "Ventilateur.glb", standalone=True)


def drawing(width, height, paint):
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint(painter)
    painter.end()
    return image


def bounds(image):
    """The part of a drawing that is not empty: left, top, width and height."""
    alpha = image.convertToFormat(QImage.Format.Format_Alpha8)
    data, step, width = bytes(alpha.constBits().asarray(alpha.sizeInBytes())), alpha.bytesPerLine(), image.width()
    left, right, rows = width, 0, []
    for y in range(image.height()):
        line = data[y * step:y * step + width]
        bare = line.lstrip(b"\0")
        if bare:
            left, right = min(left, width - len(bare)), max(right, len(line.rstrip(b"\0")))
            rows.append(y)
    return (left, rows[0], right - left, rows[-1] - rows[0] + 1) if rows else (0, 0, width, image.height())


def picture(assets, width, height, paint):
    return keep(assets, drawing(width, height, paint))


def keep(assets, image):
    data = QBuffer()
    data.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(data, "PNG", 70):  # quicker to write, hardly larger
        raise ValueError("PNG")
    return assets.add(bytes(data.data()), ".png")


def polar(center, radius, turn):
    """turn goes from 0 to 1 along a dial of 270 degrees, from the bottom left to the bottom right."""
    a = pi * (0.75 + 1.5 * turn)
    return QPointF(center + radius * cos(a), center + radius * sin(a))


def dial(assets, face, ink, accent, side=512, low=False):
    """Graduations from 0 to 100. Another color marks the last fifth, or the first one with low."""
    def paint(p):
        c = side / 2
        shine = QRadialGradient(QPointF(c, c * 0.8), c)
        shine.setColorAt(0, QColor(face).lighter(135))
        shine.setColorAt(1, QColor(face))
        p.setBrush(shine)
        p.setPen(QPen(QColor(ink), side * 0.012))
        p.drawEllipse(QRectF(side * 0.02, side * 0.02, side * 0.96, side * 0.96))
        for i in range(51):
            major = i % 5 == 0
            alert = i <= 10 if low else i >= 40
            p.setPen(QPen(QColor(accent if alert else ink), side * (0.013 if major else 0.006)))
            p.drawLine(polar(c, side * 0.44, i / 50), polar(c, side * (0.38 if major else 0.41), i / 50))
    return picture(assets, side, side, paint)


def needle(assets, color, side=512):
    """A needle that points to 50 and turns around the center of the picture."""
    def paint(p):
        c = side / 2
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        w = side * 0.017
        p.drawPolygon(QPolygonF([QPointF(c - w, c + side * 0.09), QPointF(c + w, c + side * 0.09),
                                 QPointF(c + w * 0.3, side * 0.09), QPointF(c - w * 0.3, side * 0.09)]))
        p.drawEllipse(QPointF(c, c), side * 0.045, side * 0.045)
        p.setBrush(QColor("#10151a"))
        p.drawEllipse(QPointF(c, c), side * 0.02, side * 0.02)
    return picture(assets, side, side, paint)


def glow(assets, width, height, base, spots):
    """A soft background. spots holds x, y, radius (parts of the width) and color."""
    def paint(p):
        p.fillRect(0, 0, width, height, QColor(base))
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, radius, color in spots:
            center = QPointF(x * width, y * height)
            light = QRadialGradient(center, radius * width)
            inner, edge = QColor(color), QColor(color)
            inner.setAlpha(215)
            edge.setAlpha(0)
            light.setColorAt(0, inner)
            light.setColorAt(1, edge)
            p.setBrush(light)
            p.drawEllipse(center, radius * width, radius * width)
    return picture(assets, width, height, paint)
