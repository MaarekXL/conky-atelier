"""Colors that suit the wallpaper: where each desktop keeps its picture, and a readable palette made from it."""

import ast
import configparser
import os
import re
import subprocess
from collections import Counter
from math import atan2, cos, degrees, hypot, radians, sin
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import sandbox
from blocks import Palette, contrast, linear
from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QImageReader

SIDE = 96  # pixels of the reduced picture: enough for its colors
MAX_FILE = 100 << 20
PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".svg", ".svgz", ".bmp", ".avif", ".jxl", ".heif", ".tif", ".tiff")


# Where the picture is. Every function returns a path, a color or None.

def setting(schema, key):
    """A setting of the desktop. Reading it changes nothing."""
    answer = subprocess.run(("gsettings", "get", schema, key), capture_output=True, text=True, timeout=3, check=True)
    text = answer.stdout.strip()
    return ast.literal_eval(text) if text.startswith(("'", '"')) else text


def place(address):
    """file:///a%20b.png or /a b.png"""
    text = unquote(urlsplit(address).path) if address.startswith("file:") else address
    return Path(text) if text.startswith("/") else None


def shared(schema, key, options="picture-options"):
    """Cinnamon, GNOME and MATE only differ by the names. Without a picture, there is a color."""
    address = setting(schema, key)
    if not address or setting(schema, options) == "none":
        return QColor(setting(schema, "primary-color"))
    return place(address.replace("${prefix}", "/usr"))  # as the package of MATE writes its own choice


def gnome():
    dark = setting("org.gnome.desktop.interface", "color-scheme") == "prefer-dark"
    return shared("org.gnome.desktop.background", "picture-uri-dark" if dark else "picture-uri")


def config():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def tree(path):
    """Xfce announces XML 1.1, that Python refuses, for a content that is also valid in 1.0."""
    if path.stat().st_size > 1 << 20:
        raise ValueError("Settings too large")
    return ElementTree.fromstring(re.sub(rb"^\s*<\?xml[^>]*\?>", b"", path.read_bytes()))


def data_folders():
    return [Path(folder) for folder in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")]


def xfce():
    """The main screen, on the first workspace. Without a choice of the user, the picture of the system."""
    screen = QGuiApplication.primaryScreen()
    folders = [config(), *map(Path, (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":"))]
    for file in (folder / "xfce4/xfconf/xfce-perchannel-xml/xfce4-desktop.xml" for folder in folders):
        if not file.exists():
            continue
        monitors = [entry for entry in tree(file).iter("property") if entry.get("name", "").startswith("monitor")]
        monitors.sort(key=lambda entry: not screen or entry.get("name") != "monitor" + screen.name())
        for monitor in monitors:
            for space in monitor.findall("property[@name='workspace0']"):
                values = {entry.get("name"): entry for entry in space.findall("property")}
                if "image-style" in values and values["image-style"].get("value") == "0" and "rgba1" in values:
                    return QColor.fromRgbF(*(min(1.0, max(0.0, float(v.get("value")))) for v in values["rgba1"].findall("value")[:3]))
                if "last-image" in values:
                    return place(values["last-image"].get("value", ""))
    return next(filter(Path.exists, (folder / "backgrounds/xfce" / name for folder in data_folders()
                                     for name in ("xfce-x.svg", "xfce-shapes.svg", "xfce-verticals.png"))), None)


def plasma():
    """The picture of the global theme. Plasma does not write it down until the user chooses another one."""
    package = config() / "kdedefaults/package"
    name = package.read_text(encoding="utf-8").strip() if package.exists() else "org.kde.breeze.desktop"
    for folder in data_folders():
        settings = configparser.RawConfigParser(strict=False, interpolation=None)
        settings.optionxform = str
        if settings.read(folder / "plasma/look-and-feel" / name / "contents/defaults", encoding="utf-8"):
            return settings.get("Wallpaper", "Image", fallback="Next")
    return "Next"


def kde():
    """Plasma keeps a picture, or the folder of a package that holds several sizes."""
    settings = configparser.RawConfigParser(strict=False, interpolation=None)
    settings.optionxform = str
    settings.read(config() / "plasma-org.kde.plasma.desktop-appletsrc", encoding="utf-8")
    spaces = [name for name in settings.sections() if re.fullmatch(r"Containments\]\[\d+", name) and "wallpaperplugin" in settings[name]]
    spaces.sort(key=lambda name: settings[name].get("lastScreen") != "0")
    found = plasma()
    if spaces:
        plugin = settings[spaces[0]]["wallpaperplugin"]
        chosen = f"{spaces[0]}][Wallpaper][{plugin}][General"
        values = settings[chosen] if chosen in settings else {}
        if plugin == "org.kde.color" and "Color" in values:
            return QColor(*map(int, values["Color"].split(",")[:3]))
        found = values.get("Image", found)
    if not found.startswith(("/", "file:")):
        found = str(next(filter(Path.exists, (folder / "wallpapers" / found for folder in data_folders())), ""))
    return place(found)


DESKTOPS = {
    "X-CINNAMON": lambda: shared("org.cinnamon.desktop.background", "picture-uri"),
    "GNOME": gnome, "UNITY": gnome, "BUDGIE": gnome, "PANTHEON": gnome,
    "MATE": lambda: shared("org.mate.background", "picture-filename"),
    "XFCE": xfce, "KDE": kde,
}


def picture(path):
    """The file to read: the first one of a slideshow, or the widest one of a Plasma package."""
    if path.is_dir():
        files = [file for file in (path / "contents/images").glob("*") if file.suffix.lower() in PICTURES]
        return max(files, key=lambda file: int((re.match(r"\d+", file.stem) or ["0"])[0]), default=None)
    if path.resolve().suffix.lower() == ".xml":
        for entry in tree(path).iter("file"):
            text = (entry.text or "").strip() or next((size.text or "" for size in entry.iter("size")), "").strip()
            if text:
                return place(text)
        return None
    return path


def patterns():
    """Pictures that Qt reads on this computer, for a file window."""
    known = {"." + bytes(name).decode() for name in QImageReader.supportedImageFormats()}
    return " ".join("*" + ending for ending in PICTURES if ending in known)


def find():
    """The picture or the color behind the windows, or None when the desktop does not tell."""
    if sandbox.ACTIVE:  # Flatpak hides the settings of the desktop
        return None
    for name in os.environ.get("XDG_CURRENT_DESKTOP", "").upper().split(":"):
        if name in DESKTOPS:
            try:
                found = DESKTOPS[name]()
                found = picture(found) if isinstance(found, Path) else found
                valid = found.isValid() if isinstance(found, QColor) else found and found.is_file()
                return found if valid else None
            except (OSError, ValueError, SyntaxError, KeyError, TypeError, subprocess.SubprocessError, configparser.Error,
                    ElementTree.ParseError):
                return None
    return None


# The colors, in OKLCH: lightness, chroma and hue as the eye sees them.

def oklch(red, green, blue):
    r, g, b = linear(red / 255), linear(green / 255), linear(blue / 255)
    x = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    y = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    z = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    a, b = 1.9779984951 * x - 2.4285922050 * y + 0.4505937099 * z, 0.0259040371 * x + 0.7827717662 * y - 0.8086757660 * z
    return 0.2104542553 * x + 0.7936177850 * y - 0.0040720468 * z, hypot(a, b), degrees(atan2(b, a)) % 360


def rgb(lightness, chroma, hue):
    """Linear parts, outside 0 to 1 when a screen cannot show the color."""
    a, b = chroma * cos(radians(hue)), chroma * sin(radians(hue))
    x = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    y = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    z = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z, -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z,
            -0.0041960863 * x - 0.7034186147 * y + 1.7076147010 * z)


def tone(lightness, chroma, hue):
    """The closest color of a screen, as #rrggbb."""
    while chroma > 0 and not all(-0.0005 <= part <= 1.0005 for part in rgb(lightness, chroma, hue)):
        chroma -= 0.004
    parts = (min(1, max(0, part)) for part in rgb(lightness, max(0, chroma), hue))
    return "#" + "".join(f"{round(255 * (12.92 * p if p <= 0.0031308 else 1.055 * p ** (1 / 2.4) - 0.055)):02x}" for p in parts)


def apart(a, b):
    """Angle between two hues."""
    return abs((a - b + 180) % 360 - 180)


def load(found):
    """A small picture of a file or a color. ValueError when Qt cannot read it."""
    if isinstance(found, QColor):
        image = QImage(1, 1, QImage.Format.Format_RGB32)
        image.fill(found)
        return image
    if found.stat().st_size > MAX_FILE:
        raise ValueError("Picture too large")
    reader = QImageReader(str(found))
    reader.setDecideFormatFromContent(True)
    size = reader.size()
    if size.isValid():
        reader.setScaledSize(size.scaled(QSize(SIDE, SIDE), Qt.AspectRatioMode.KeepAspectRatio).expandedTo(QSize(1, 1)))
    image = reader.read()
    if image.isNull():
        raise ValueError(reader.errorString())
    return image.scaled(SIDE, SIDE, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


def hues(pixels):
    """The main hues of a picture with their chroma, the most present first."""
    weight, bins = Counter(), 24
    for _, chroma, hue in pixels:
        if chroma > 0.025:  # a gray has no hue
            weight[int(hue * bins / 360) % bins] += min(chroma, 0.15)
    total, found = sum(weight.values()), []
    if total < 0.004 * len(pixels):
        return []
    around = {i: weight[i - 1 if i else bins - 1] + 2 * weight[i] + weight[(i + 1) % bins] for i in range(bins)}
    for i, value in sorted(around.items(), key=lambda entry: -entry[1]):
        near = [(chroma, hue) for _, chroma, hue in pixels if chroma > 0.025 and apart(hue, (i + 0.5) * 360 / bins) < 540 / bins]
        if value < 0.06 * total or not near:
            break
        x, y = (sum(chroma * turn(radians(hue)) for chroma, hue in near) for turn in (cos, sin))
        hue = degrees(atan2(y, x)) % 360
        if all(apart(hue, other) >= 40 for other, _ in found):
            found.append((hue, sum(chroma for chroma, _ in near) / len(near)))
    return found


def palette(image):
    """A readable palette with the mood of a picture. The last accent stays warm, for temperatures."""
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    data = bytes(image.constBits().asarray(image.sizeInBytes()))
    pixels = [oklch(*data[i:i + 3]) for i in range(0, len(data), 4) if data[i + 3] > 127]
    if not pixels:
        raise ValueError("Empty picture")
    bright = sum(lightness for lightness, *_ in pixels) / len(pixels) > 0.74
    found = hues(pixels)
    base, strength = found[0] if found else (250, 0)
    mood = min(strength, 0.13)
    levels = (0.955, 0.99, 0.27, 0.47) if bright else (0.2, 0.28, 0.97, 0.76)
    shares = (0.14, 0.06, 0.25, 0.25) if bright else (0.3, 0.36, 0.12, 0.28)
    background, surface, ink, _ = (tone(level, mood * share, base) for level, share in zip(levels, shares))
    accents = found[:3] or [(195, 0.11), (75, 0.13), (255, 0.11)]
    for step in (150, 60, 300, 210, 105, 255):  # hues that go with the main one
        if len(accents) < 3 and all(apart(base + step, hue) >= 40 for hue, _ in accents):
            accents.append(((base + step) % 360, strength))
    warm = max((30, 5, 55, 340, 80), key=lambda hue: min(25, *(apart(hue, other) for other, _ in accents)))

    def readable(hue, chroma, level):
        step = -0.01 if bright else 0.01
        while 0.05 < level < 0.98:
            color = tone(level, chroma, hue)
            if min(contrast(color, background), contrast(color, surface)) >= 4.6:
                break
            level += step
        return color

    level = 0.52 if bright else 0.78
    colors = [readable(hue, min(0.17, max(0.1, chroma * 1.3)), level) for hue, chroma in accents]
    return Palette(background, surface, ink, readable(base, mood * shares[3], levels[3]), (*colors, readable(warm, 0.15, level)))
