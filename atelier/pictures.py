"""Read a still or animated picture. An animation becomes one PNG sheet of equal cells, checked like any texture."""

import struct
import zlib
from math import ceil, sqrt

import model_import
import scene_store as store
from language import tr
from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, QSize, Qt
from PyQt6.QtGui import QImage, QImageReader, QPainter

SIGNATURE = b"\x89PNG\r\n\x1a\n"
FILES = "*.png *.apng *.gif *.jpg *.jpeg"
MAX_BYTES = 32 << 20
MAX_READ = 600_000_000  # pixels of all the frames of a file
MAX_SHEET = 8_000_000  # pixels of the sheet, a quarter of what a scene may hold
MAX_CELL = 1024
EDGE = 1  # clear pixels around a frame, so that its neighbors never show
SHOWN, SOURCE, OVER = 0.1, QPainter.CompositionMode.CompositionMode_Source, QPainter.CompositionMode.CompositionMode_SourceOver


def refuse(broken):
    if broken:
        raise ValueError(tr("This picture is damaged or too large."))


def read(path):
    """PNG data, number of frames and frames per second. A still picture has one frame."""
    data = model_import.read_file(path, MAX_BYTES)
    if data.startswith((b"GIF87a", b"GIF89a")):
        size, count, frames = gif(data)
    elif data.startswith(SIGNATURE) and b"acTL" in data[:data.find(b"IDAT")]:
        size, count, frames = apng(data)
    else:
        return store.png(path), 1, store.OBJECT_EXTRAS["rate"]
    wide, high = size
    refuse(min(wide, high, count) < 1 or wide * high > 16_000_000 or wide * high * count > MAX_READ)
    return sheet(size, count, frames)


def sheet(size, count, frames):
    """Draw the frames, from left to right then downward. A long animation keeps one frame out of a few."""
    step = ceil(count / store.MAX_FRAMES)
    kept = ceil(count / step)
    columns, rows = grid(kept)
    scale = min(1, MAX_CELL / max(size), sqrt(MAX_SHEET / (kept * size[0] * size[1])))
    wide, high = (max(1, int(side * scale)) for side in size)
    cell = wide + 2 * EDGE, high + 2 * EDGE
    picture = QImage(cell[0] * columns, cell[1] * rows, QImage.Format.Format_ARGB32_Premultiplied)
    refuse(picture.isNull())
    picture.fill(0)
    painter, seconds, found = QPainter(picture), 0, 0
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    try:
        for i, (frame, delay) in enumerate(frames):
            seconds += delay if delay >= 0.02 else SHOWN  # as browsers do
            found += 1
            if i % step == 0:
                row, column = divmod(i // step, columns)
                if scale < 1:
                    frame = frame.scaled(wide, high, Qt.AspectRatioMode.IgnoreAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation)
                painter.drawImage(column * cell[0] + EDGE, row * cell[1] + EDGE, frame)
    finally:
        painter.end()
    refuse(found != count)
    out = QBuffer()
    out.open(QIODevice.OpenModeFlag.WriteOnly)
    refuse(not picture.save(out, "PNG"))
    low, high = store.RANGES["rate"]
    return bytes(out.data()), kept, round(min(high, max(low, kept / seconds)), 2)


def grid(count):
    """Columns and rows of a sheet. Same rule in Studio.qml."""
    columns = ceil(sqrt(count))
    return columns, ceil(count / columns)


def gif(data):
    buffer = QBuffer()
    buffer.setData(QByteArray(data))
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer, b"gif")
    size, count = reader.size(), reader.imageCount()

    def frames(_device=buffer):  # the reader does not keep its device
        for _ in range(count):
            frame = reader.read()
            refuse(frame.isNull())
            yield frame, reader.nextImageDelay() / 1000

    return (size.width(), size.height()), count, frames()


def chunks(data):
    at = len(SIGNATURE)
    while at < len(data):
        refuse(at + 12 > len(data))
        length, kind = struct.unpack_from(">I4s", data, at)
        body = data[at + 8:at + 8 + length]
        refuse(at + 12 + length > len(data) or zlib.crc32(kind + body) != struct.unpack_from(">I", data, at + 8 + length)[0])
        yield kind, body
        if kind == b"IEND":
            return
        at += 12 + length
    refuse(True)


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def apng(data):
    """Qt only reads the first frame of an animated PNG. Each one is a small PNG placed on a canvas."""
    header, shared, parts, count = b"", b"", [], 0
    for kind, body in chunks(data):
        if kind == b"IHDR":
            refuse(len(body) != 13 or header)
            header = body
        elif kind == b"acTL":
            refuse(len(body) != 8)
            count = struct.unpack(">I", body[:4])[0]
        elif kind == b"fcTL":
            refuse(len(body) != 26)
            parts.append((struct.unpack(">5I2H2B", body)[1:], []))
        elif kind == b"IDAT" and parts:  # without its own fcTL, the usual picture is not in the animation
            parts[-1][1].append(body)
        elif kind == b"fdAT":
            refuse(len(body) < 4 or not parts)
            parts[-1][1].append(body[4:])
        elif kind in (b"PLTE", b"tRNS", b"gAMA", b"sRGB", b"cHRM", b"iCCP") and not parts:
            shared += chunk(kind, body)
    refuse(not header or count != len(parts) or not count)
    size = struct.unpack(">2I", header[:8])

    def frames():
        canvas = QImage(QSize(*size), QImage.Format.Format_ARGB32_Premultiplied)
        refuse(canvas.isNull())
        canvas.fill(0)
        for (wide, high, x, y, top, bottom, dispose, blend), body in parts:
            refuse(not wide or not high or x + wide > size[0] or y + high > size[1] or dispose > 2 or blend > 1)
            part = QImage.fromData(SIGNATURE + chunk(b"IHDR", struct.pack(">2I", wide, high) + header[8:]) + shared
                                   + chunk(b"IDAT", b"".join(body)) + chunk(b"IEND", b""), "PNG")
            refuse(part.isNull())
            before = canvas.copy() if dispose == 2 else None
            draw(canvas, x, y, part, OVER if blend else SOURCE)
            yield canvas.copy(), top / (bottom or 100)
            if dispose == 2:
                canvas = before
            elif dispose == 1:
                clear(canvas, QRectF(x, y, wide, high))

    return size, count, frames()


def draw(canvas, x, y, part, mode):
    painter = QPainter(canvas)
    painter.setCompositionMode(mode)
    painter.drawImage(x, y, part)
    painter.end()


def clear(canvas, area):
    painter = QPainter(canvas)
    painter.setCompositionMode(SOURCE)
    painter.fillRect(area, Qt.GlobalColor.transparent)
    painter.end()
