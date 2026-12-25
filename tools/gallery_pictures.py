"""Draw the thumbnails of the gallery with the same sample readings in both languages.

Usage, on a virtual display: PYTHONPATH=atelier python3 tools/gallery_pictures.py [folder [model…]]"""
import sys
import tempfile
from math import sin
from pathlib import Path

import language
import metrics
import scene_store as store
import templates
import templates_pixel
from language import tr
from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from scene_actions import Document
from scene_canvas import Canvas

SAMPLE = {
    "cpu.load": 46, "cpu.temp": 58, "cpu.freq": 2840, "memory.used": 57, "memory.free": 7, "memory.cache": 5.2,
    "memory.swap": 12, "memory.pressure": 3, "disk.used": 63, "disk.free": 186, "battery.charge": 84,
    "battery.power": 11.5, "gpu.load": 38, "gpu.active": 38, "gpu.temp": 51, "net.down": 640, "net.up": 340,
    "disk.read": 62, "disk.write": 33, "wifi.signal": 71, "uptime": 26, "time.hour": 10.15, "time.minute": 9,
    "time.second": 36, "sensor.fan": 1840, "system.host": "atelier", "system.name": "Debian GNU/Linux 13",
    "system.kernel": "6.12.9-amd64", "process.count": 214, "net.address": "192.168.1.20", "weather.temp": 18, "weather.rain": 20,
    "weather.icon": "☀", "weather.city": "Lille", "media.progress": 42,
}
WORDS = {"weather.sky": "Partly cloudy", "media.title": "Track title", "media.artist": "Track artist"}
PROGRAMS = "firefox · 12 %", "python3 · 6 %", "code · 3 %", "nemo · 2 %", "vlc · 1 %", "gimp · 1 %"
SPEEDS = "net.down", "net.up", "disk.read", "disk.write", "cpu.load"
WIDE, HIGH = 376, 282


class Computer:
    """A computer with twelve processors, a battery and every usual sensor."""

    def items(self, source):
        return [str(n) for n in range(12)] if source == "cpu.load" else [] if source == "sensor.fan" else ["one"]

    def available(self, source):
        return True

    def top(self, source):
        return {"memory.free": 16, "memory.cache": 16, "disk.free": 470}.get(source)


def value(source):
    name, item = metrics.split(source)
    if name == "process.cpu":
        return PROGRAMS[int(item or 1) - 1]
    if name == "cpu.load" and item:
        return (int(item) * 37 + 22) % 97
    return tr(WORDS[name]) if name in WORDS else SAMPLE[name]


def draw(name, folder):
    """The scene as on the desktop, with the sample readings and a filled history."""
    assets = store.Assets(folder)
    scene = templates.build(name, assets, Computer())
    canvas = Canvas()
    try:
        canvas.clock.stop()
        canvas.panel.setProperty("stamp", "10:09")
        canvas.panel.setProperty("dateText", "24/12/2026")
        canvas.panel.setProperty("clean", True)
        canvas.request = lambda: None
        scale = min(1000 / side for side in scene["size"])
        canvas.resize(*(round(side * scale) for side in scene["size"]))
        document = Document(scene, assets)
        document.selected = []
        canvas.show()
        canvas.render_scene(document)
        for _ in range(200):
            if canvas.panel.modelsReady():
                break
            QTest.qWait(20)
        else:
            raise RuntimeError(name)
        still = {**scene, "animations": []}
        for second in range(24, -1, -1):
            readings = {link["id"]: value(link["source"]) for link in scene["bindings"]}
            if second:
                readings.update({link["id"]: value(link["source"]) * (0.3 + 0.7 * abs(sin(second * 0.7 + len(link["source"]))))
                                 for link in scene["bindings"] if link["source"] in SPEEDS})
            frames = canvas.motion.step(still, 1, readings)
        canvas.show_frames(frames)
        for _ in range(3):  # the gauges are painted a little after the rest
            QTest.qWait(200)
            picture = canvas.grabFramebuffer()
        return scene, picture
    finally:
        canvas.shutdown()
        canvas.hide()


def thumbnail(scene, frame):
    picture = QImage(WIDE, HIGH, QImage.Format.Format_RGB32)
    picture.fill(QColor(scene["background"]))
    small = frame.scaled(WIDE, HIGH, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    painter = QPainter(picture)
    painter.drawImage(QRect((WIDE - small.width()) // 2, (HIGH - small.height()) // 2, small.width(), small.height()), small)
    painter.end()
    return picture


def main(folder, names):
    folder.mkdir(parents=True, exist_ok=True)
    templates_pixel.logo = lambda: None  # the same picture whatever the distribution
    for language.current in ("en", "fr"):
        for name in names or templates.TEMPLATES:
            with tempfile.TemporaryDirectory() as work:
                scene, frame = draw(name, work)
                path = folder / f"{language.current}-{name}.jpg"
                if not thumbnail(scene, frame).save(str(path), "JPG", 86):
                    raise OSError(path)


if __name__ == "__main__":
    qt = QApplication(sys.argv[:1])
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else store.EXAMPLES / "gallery", sys.argv[2:])
