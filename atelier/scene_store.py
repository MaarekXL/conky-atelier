"""Portable multi-object scenes. Only validated data reaches the packaged QML."""

import hashlib
import os
import re
import tempfile
import uuid
import zipfile
import zlib
from copy import deepcopy
from math import cos, radians, sin
from pathlib import Path

import actions
import google_fonts
import metrics
import model_import
import motion
import portable
import rules
from language import tr
from motion import within
from portable import check
from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QUrl
from PyQt6.QtGui import QImage, QRawFont

SHAPES = ("Cube", "Sphere", "Cylinder", "Ring", "Cone", "Plane")
WIDGETS = motion.WIDGETS
KINDS = SHAPES + WIDGETS + ("Model", "Light", "Particles")
# Base color, metalness, roughness, specular reflection, emission.
FINISHES = {
    "Brushed metal": ("#9eb6c4", 75, 38, 65, 0),
    "Chrome": ("#e0ebf4", 82, 9, 100, 0),
    "Plastic": ("#32ccb2", 5, 32, 45, 0),
    "Carbon": ("#263c4b", 48, 65, 27, 0),
    "Neon": ("#44f5d1", 10, 25, 30, 75),
    # Drawn by a shader, since 1.7.0.
    "Glass": ("#cfeeff", 0, 0, 80, 0),
    "Crystal": ("#b7a4ff", 0, 0, 90, 10),
    "Hologram": ("#46d9ff", 0, 0, 0, 60),
    "Energy": ("#7d5cff", 0, 0, 0, 70),
    "Lava": ("#ff5a14", 0, 0, 0, 70),
}
# Material settings that each effect uses.
EFFECTS = {
    "Glass": ("rough", "reflection", "emission"),
    "Crystal": ("rough", "reflection", "emission"),
    "Hologram": ("emission",),
    "Energy": ("emission",),
    "Lava": ("emission",),
}
FLOWING = ("Hologram", "Energy", "Lava")  # these move on their own
RANGES = {
    **{k: (-2000, 2000) for k in ("x", "y", "z")},
    **{k: (-360, 360) for k in ("rx", "ry", "rz")},
    **{k: (0.01, 20) for k in ("sx", "sy", "sz")},
    **{k: (0, 100) for k in ("value", "rough", "metal", "reflection", "emission", "opacity", "blur", "feather")},
    "power": (0, 20),
    "scroll": (0, 200),  # scene units per second, for a text wider than its frame
    "rate": (0.1, 60),  # frames per second of an animated picture
    "pixels": (0, 400),  # height of a shader drawn as pixel art, or 0
}
# Space taken on screen at scale 1, in scene units. Same values in Studio.qml.
EXTENTS = {"Image": (50, 50), "Gauge": (50, 50), "Dial": (50, 50), "Chart": (86, 24), "Bar": (86, 6), "Card": (86, 48), "Shader": (86, 48)}
FONTS = ("Sans", "Thin", "Serif", "Monospace", "Pixel")
ALIGNS = ("left", "center", "right")
# Drawings of Widgets.js, after the usual one. Any of them needs Atelier 1.6.0.
STYLES = {
    "Bar": ("", "Flat", "Segments", "Meter", "Blocks", "Gloss", "Gel", "Gradient", "Dots", "Stairs", "Slanted", "Outline",
            "Marker", "Glow", "Pixel", "Hearts"),
    "Gauge": ("", "Ring", "Thin", "Thick", "Segments", "Dots", "Ticks", "Rays", "Pie", "Half", "Needle", "Spiral", "Liquid",
              "Double", "Glow", "Pixel"),
    "Chart": ("", "Line", "Area", "Grid", "Glow", "Steps", "Dots", "Mirror", "Meter", "Pixel"),
    "Dial": ("", "Numbers", "Station", "Glass", "Minimal", "Pixel"),
    # Order of the pictures of shader.frag.
    "Shader": ("", "Clouds", "Stars", "Rain", "Snow", "Petals", "Waves", "Fire", "Plasma"),
    # The drawings below need Atelier 1.9.0.
    "Card": ("", "Square", "Round", "Outline", "Glass", "Raised", "Sunken"),
    "Image": ("", "Stretch"),
    **dict.fromkeys(("Text", "Counter", "Clock", "Date"), ("", "Thin", "Regular", "Bold", "Italic", "Shadow")),
}
LATEST = ("Pixel", "Hearts")  # since 1.8.0, like the shaders
SHEETS = ("Card", "Image", "Text", "Counter", "Clock", "Date")  # kinds with styles since 1.9.0
# Name of the first style.
USUAL = {"Bar": "Rounded", "Gauge": "Arc", "Chart": "Columns", "Dial": "Ticks", "Shader": "Aurora", "Card": "Soft corners",
         "Image": "Keep proportions", **dict.fromkeys(SHEETS[2:], "Semi-bold")}
# Window on the desktop, in pixels. The first size is fixed, the others follow the height of the screen.
SIZE = (460, 524)
SIZES = {"Standard": SIZE, "Column": (320, 900), "Banner": (1400, 220), "Square": (520, 520), "Large": (900, 640)}
SIDES = (120, 3840)
PIXELS = SIZE[0] / 241  # pixels of a scene unit
MAX_ITEMS = 200
FORMER_ITEMS, FORMER_ASSETS = 64, 24  # limits before 1.9.0
MAX_SHADERS = 4
MAX_FRAMES = 240  # of an animated picture, see pictures.py
MAX_ASSETS = 96
MAX_SIZE = 128 << 20
BASE = {k: v for k, v in portable.LIMITS.items() if k != portable.MODEL}
BASE["scene.json"] = 256 << 10
BASE["animations.json"] = BASE["bindings.json"] = 64 << 10
MOTION = ("animations", "bindings")
# From the back to the front. An object is drawn after those of the planes behind it.
PLANES = ("Background", "Middle", "Foreground")
PLANE_LABELS = {"Background": "Back plane", "Middle": "Middle plane", "Foreground": "Front plane"}
SCENE = "Scene"  # the whole theme, where a group or a plane is expected
OPEN = {"visible": True, "locked": False}
VEIL = {"opacity": 100, "blur": 0, "feather": 0, "sides": "All"}
EDGES = ("All", "Left", "Right", "Top", "Bottom", "Left and right", "Top and bottom")
ASSET = re.compile(r"assets/[a-f0-9]{64}\.(glb|png|ttf)")
EXAMPLES = Path(__file__).with_name("examples")
# Written only when they differ, so that earlier versions still read the other scenes.
EXTRAS = {
    "font": "Sans",
    "typeface": {},  # a font that comes with the scene, in place of the previous one (since 1.12.1)
    "size": list(SIZE),
    "groups": {},  # names of the groups, by identifier
    # Since 1.11.0. The last three only hold what differs from the usual.
    "backdrop": 100,  # opacity of the background
    "planes": {},  # hidden and locked planes
    "veils": {},  # fading of a group, a plane or the whole theme
    "rules": [],
}
FADING = {"plane": "Middle", "blur": 0, "feather": 0, "sides": "All"}  # since 1.11.0
MOVING = {"scroll": 0, "frames": 1, "rate": 12}  # since 1.7.0
OBJECT_EXTRAS = {"align": "center", "style": "", "number": True, "pixels": 0, "locked": False, "action": "", **MOVING, **FADING}
DEFAULT_CAMERA = {"yaw": 0, "pitch": 0, "zoom": 1, "panX": 0, "panY": 0}


def finish(item, name):
    color, metal, rough, reflection, emission = FINISHES[name]
    item.update(
        finish=name,
        color=color,
        metal=metal,
        rough=rough,
        reflection=reflection,
        emission=emission,
        original=False,
    )


def item(kind, **values):
    obj = {
        "id": uuid.uuid4().hex,
        "kind": kind,
        "name": tr(kind),
        "group": "",
        "visible": True,
        "x": 0,
        "y": 0,
        "z": 0,
        "rx": 0,
        "ry": 0,
        "rz": 0,
        "sx": 1,
        "sy": 1,
        "sz": 1,
        "power": 2,
        "value": 68,
        "opacity": 100,
        "shadow": True,
        "text": tr("Text") if kind == "Text" else "",
        "texture": "",
        "model": "",
        "original": False,
        **OBJECT_EXTRAS,
    }
    finish(obj, "Plastic")
    if kind in WIDGETS:
        obj.update(color="#e4f9fa", z=65)
    if kind == "Shader":
        obj.update(color="#3ddc97", value=50)
    if kind == "Light":
        obj.update(x=-85, y=70, z=100, color="#fff4dd", power=5)
    if kind == "Model":
        obj["original"] = True
    obj.update(values)
    return obj


def empty():
    return {
        "objects": [],
        "camera": DEFAULT_CAMERA.copy(),
        "background": "#0f1b24",
        "light": 1.2,
        "azimuth": -38,
        "elevation": -35,
        "shadows": False,
        "animations": [],
        "bindings": [],
        **deepcopy(EXTRAS),
    }


def extent(kind):
    return EXTENTS.get(kind, (86, 16) if kind in WIDGETS else (100, 100))


def box(obj):
    """Left, bottom, right and top of an object seen from the front."""
    wide, high = (side * obj[key] / 2 for side, key in zip(extent(obj["kind"]), ("sx", "sy")))
    if obj["rz"]:
        c, s = abs(cos(radians(obj["rz"]))), abs(sin(radians(obj["rz"])))
        wide, high = wide * c + high * s, wide * s + high * c
    return obj["x"] - wide, obj["y"] - high, obj["x"] + wide, obj["y"] + high


def boxes(objects):
    """One box for each group and each visible object without a group."""
    found = {}
    for obj in objects:
        if obj["visible"]:
            found.setdefault(obj["group"] or obj["id"], []).append(box(obj))
    return [(min(b[0] for b in group), min(b[1] for b in group), max(b[2] for b in group), max(b[3] for b in group))
            for group in found.values()]


def seen(scene, obj):
    """Whether an object and its plane are shown."""
    return obj["visible"] and scene["planes"].get(obj["plane"], OPEN)["visible"]


def held(scene, obj):
    return obj["locked"] or scene["planes"].get(obj["plane"], OPEN)["locked"]


def targets(scene):
    """What a rule can fade, besides the objects."""
    return {obj["group"] for obj in scene["objects"]} - {""} | {*PLANES, SCENE}


def sheer(scene):
    """Whether the desktop is seen through the window."""
    veil = scene["veils"].get(SCENE, VEIL)
    return scene["backdrop"] < 100 or veil["opacity"] < 100 or veil["feather"] > 0 or any(
        entry["target"] == SCENE for entry in scene["rules"])


def tidy(scene):
    """Forget what the usual settings say already, and what has lost its target."""
    found = targets(scene)
    scene["planes"] = {key: value for key, value in scene["planes"].items() if value != OPEN}
    scene["veils"] = {key: value for key, value in scene["veils"].items() if key in found and value != VEIL}
    found |= {obj["id"] for obj in scene["objects"]}
    scene["rules"] = [entry for entry in scene["rules"] if entry["target"] in found]


def view(scene):
    """Width and height of the desktop window, in scene units."""
    return tuple(side / PIXELS for side in scene["size"])


def window(size, wide, high):
    """Pixels of the desktop window on a screen with this free space."""
    if tuple(size) == SIZE:
        return min(size[0], wide), min(size[1], high)
    # Sizes are drawn for a 1920 × 1080 screen with a panel.
    ratio = min(max(0.5, min(3, wide / 1920, high / 1040)), wide / size[0], high / size[1])
    return max(1, round(size[0] * ratio)), max(1, round(size[1] * ratio))


def starter():
    scene = empty()
    core = item("Sphere", y=12, sx=1.14, sy=1.14, sz=1.14)
    finish(core, "Carbon")
    core.update(color="#216780", rough=25, metal=42, emission=9)
    ring = item("Ring", y=12, rx=69, rz=26, sx=1.95, sy=1.95, sz=0.36)
    finish(ring, "Neon")
    halo = item("Ring", y=12, rx=69, rz=26, sx=2.14, sy=2.14, sz=0.23)
    finish(halo, "Neon")
    halo.update(color="#ffb356", emission=55)
    load = item("Bar", color="#58e3cf", value=68, y=-88, z=0, sx=1.25, sy=0.8)
    scene["animations"] = [motion.animation("Glow", ring["id"])]
    scene["bindings"] = [motion.binding("cpu.load", load["id"], "value")]
    scene["objects"] = [
        core,
        ring,
        halo,
        item("Particles", color="#6eeedd", y=12, sx=1.2, sy=1.2),
        item("Text", text="O R B I T   /   0 1", color="#87e9d8", y=88, z=0, sx=0.75, sy=0.75),
        item("Clock", y=-67, z=0, sx=1.28, sy=1.28),
        load,
    ]
    return scene


def fan(assets):
    """The fan of docs/tutoriel-ventilateur.md. It follows the processor load."""
    scene = empty()
    model = assets.import_model(EXAMPLES / "Ventilateur.glb", standalone=True)
    blades = item("Model", name=tr("Fan"), model=model, sx=0.8, sy=0.8, sz=0.8)
    load = item("Gauge", text="%", sx=0.6, sy=0.6, color="#ffc666")
    halo = item("Ring", sx=1.45, sy=1.45, sz=0.3)
    finish(halo, "Neon")
    scene["animations"] = [motion.animation("Glow", halo["id"])]
    scene["bindings"] = [
        motion.binding("cpu.load", blades["id"], "spin z"),
        motion.binding("cpu.load", load["id"], "value"),
    ]
    scene["objects"] = [
        blades,
        load,
        halo,
        item("Text", text=tr("Processor"), y=80),
        item("Clock", y=-80),
    ]
    return scene


def color(value):
    check(isinstance(value, str) and re.fullmatch("#[0-9a-fA-F]{6}", value))


def validate(scene):
    check(isinstance(scene, dict) and scene.keys() == empty().keys())
    portable.validate_camera(scene["camera"])
    color(scene["background"])
    within(scene["light"], 0, 10)
    within(scene["azimuth"], -180, 180)
    within(scene["elevation"], -90, 90)
    check(type(scene["shadows"]) is bool)
    check(scene["font"] in FONTS)
    assets_of_font = validate_typeface(scene["typeface"])
    check(isinstance(scene["size"], list) and len(scene["size"]) == 2)
    check(all(type(side) is int and SIDES[0] <= side <= SIDES[1] for side in scene["size"]))
    objects = scene["objects"]
    check(isinstance(objects, list) and len(objects) <= MAX_ITEMS)
    fields = item("Cube").keys()
    ids, assets = set(), assets_of_font
    for obj in objects:
        check(isinstance(obj, dict) and obj.keys() == fields and obj["kind"] in KINDS)
        portable.valid_id(obj["id"])
        check(obj["id"] not in ids)
        ids.add(obj["id"])
        if obj["group"] != "":
            portable.valid_id(obj["group"])
        for k in ("name", "text"):
            check(isinstance(obj[k], str) and len(obj[k]) <= 120 and "\0" not in obj[k])
            obj[k].encode()
        check(obj["name"].strip() and obj["finish"] in FINISHES and obj["align"] in ALIGNS)
        check(obj["finish"] not in EFFECTS or obj["kind"] in motion.SHAPES)
        check(obj["style"] in STYLES.get(obj["kind"], ("",)))
        check(actions.valid(obj["action"]))
        check(obj["plane"] in PLANES and obj["sides"] in EDGES)
        check(obj["kind"] in WIDGETS or not (obj["blur"] or obj["feather"]))
        for k in ("visible", "shadow", "original", "number", "locked"):
            check(type(obj[k]) is bool)
        for k, limits in RANGES.items():
            within(obj[k], *limits)
        check(type(obj["frames"]) is int and 1 <= obj["frames"] <= (MAX_FRAMES if obj["kind"] == "Image" else 1))
        check(obj["kind"] == "Text" or not obj["scroll"])
        check(type(obj["pixels"]) is int and (obj["kind"] == "Shader" or not obj["pixels"]))
        color(obj["color"])
        for key, suffix in (("model", ".glb"), ("texture", ".png")):
            path = obj[key]
            if path != "":
                check(isinstance(path, str) and ASSET.fullmatch(path) and path.endswith(suffix))
                assets.add(path)
        check(bool(obj["model"]) == (obj["kind"] == "Model"))
        check(obj["kind"] != "Image" or obj["texture"])
    ranks = [PLANES.index(obj["plane"]) for obj in objects]
    check(ranks == sorted(ranks) and len({(obj["group"], obj["plane"]) for obj in objects if obj["group"]}) == len(
        {obj["group"] for obj in objects} - {""}))
    validate_fading(scene, ids)
    groups = scene["groups"]
    check(isinstance(groups, dict) and groups.keys() <= {obj["group"] for obj in objects} - {""})
    for name in groups.values():
        check(isinstance(name, str) and name.strip() and len(name) <= 120 and "\0" not in name)
        name.encode()
    check(len(assets) <= MAX_ASSETS)
    check(sum(o["kind"] == "Light" for o in objects) <= 6)
    check(sum(o["kind"] == "Shader" for o in objects) <= MAX_SHADERS)
    motion.validate(scene["animations"], scene["bindings"], objects)
    return assets


def validate_typeface(face):
    """Return the files of the font."""
    check(isinstance(face, dict))
    if not face:
        return set()
    check(face.keys() == {"family", "license", "author", "files"} and face["license"] in google_fonts.LICENSES)
    for key in ("family", "author"):
        check(isinstance(face[key], str) and len(face[key]) <= 120 and face[key].isprintable())
    check(face["family"].strip() and isinstance(face["files"], list) and 1 <= len(face["files"]) <= 2)
    check(all(isinstance(path, str) and ASSET.fullmatch(path) and path.endswith(".ttf") for path in face["files"]))
    check(len(set(face["files"])) == len(face["files"]))
    return set(face["files"])


def validate_fading(scene, ids):
    """The planes, what they and the groups fade to, and the rules."""
    within(scene["backdrop"], 0, 100)
    check(isinstance(scene["planes"], dict) and scene["planes"].keys() <= set(PLANES))
    for entry in scene["planes"].values():
        check(isinstance(entry, dict) and entry.keys() == OPEN.keys() and all(type(value) is bool for value in entry.values()))
    found = targets(scene)
    check(isinstance(scene["veils"], dict) and scene["veils"].keys() <= found)
    for entry in scene["veils"].values():
        check(isinstance(entry, dict) and entry.keys() == VEIL.keys() and entry["sides"] in EDGES)
        for key in ("opacity", "blur", "feather"):
            within(entry[key], *RANGES[key])
    rules.validate(scene["rules"], ids | found)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def asset_name(data, ext):
    return "assets/" + digest(data) + ext


def png(path):
    data = model_import.read_file(path, 32 << 20)
    check(data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")))
    image = QImage.fromData(data)
    check(not image.isNull() and image.width() * image.height() <= 16_000_000)
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    check(image.save(buf, "PNG"))
    return bytes(buf.data())


class Assets:
    """Immutable assets live in a private folder for the lifetime of the undo stack."""

    def __init__(self, base):
        self.base = Path(base)
        self.paths = {}
        self.stats = {}
        self.pixels = {}

    def add(self, data, ext, stats=None):
        key = asset_name(data, ext)
        if key not in self.paths:
            if sum(p.stat().st_size for p in self.paths.values()) + len(data) > MAX_SIZE:
                raise ValueError(tr("Model and resources exceed 128 MiB."))
            if ext == ".png":
                check(data.startswith(b"\x89PNG\r\n\x1a\n"))
                image = QImage.fromData(data, b"PNG")
                check(not image.isNull() and image.width() * image.height() <= 16_000_000)
                self.pixels[key] = image.width() * image.height()
            elif ext == ".ttf":
                check(len(data) <= google_fonts.MAX_FONT and data.startswith((b"\0\1\0\0", b"OTTO", b"true")))
                font = QRawFont(QByteArray(data), 20)
                check(font.isValid() and font.supportsCharacter("0"))
            dest = self.base / Path(key).name
            dest.write_bytes(data)
            self.paths[key] = dest
            if stats:
                self.stats[key] = stats
        return key

    def address(self, key):
        """Where Qt Quick reads an asset."""
        return QUrl.fromLocalFile(str(self.paths[key].absolute())).toString()

    def add_font(self, font):
        """The value of typeface for a downloaded font."""
        files = list(dict.fromkeys(self.add(data, ".ttf") for data in font.files))
        return {"family": font.family, "license": font.license, "author": font.author, "files": files}

    def import_model(self, path, replacements=None, standalone=False):
        with tempfile.TemporaryDirectory(dir=self.base) as tmp:
            glb = Path(tmp) / "preview.glb"
            stats = model_import.prepare(path, glb, replacements, standalone)
            raw = glb.read_bytes()
            portable.check_model(raw)
            return self.add(raw, ".glb", stats)

    def verify(self, scene):
        items = scene["objects"]
        names = {o[k] for o in items for k in ("texture", "model") if o[k]} | {*scene["typeface"].get("files", ())}
        if len(items) > MAX_ITEMS or len(names) > MAX_ASSETS or sum(o["kind"] == "Light" for o in items) > 6:
            raise ValueError(tr("A scene supports up to 200 objects, 96 assets and 6 point lights."))
        if sum(o["kind"] == "Shader" for o in items) > MAX_SHADERS:
            raise ValueError(tr("A scene supports up to 4 shaders."))
        if max(len(scene[key]) for key in MOTION) > motion.MAX_ENTRIES:
            raise ValueError(tr("A scene supports up to 64 animations and 64 system links."))
        if len(scene["rules"]) > rules.MAX_RULES:
            raise ValueError(tr("A scene supports up to 64 fading rules."))
        names = validate(scene)
        check(names <= self.paths.keys())
        if len(portable.encode(list(map(motion.pack, scene["animations"])))) > BASE["animations.json"]:
            raise ValueError(tr("These animations have too many keyframes for one scene."))
        if sum(self.pixels.get(key, 0) for key in names) > model_import.MAX_PIXELS:
            raise ValueError(tr("Textures exceed 32 megapixels in total."))
        total = sum(self.stats[o["model"]].triangles for o in scene["objects"] if o["model"])
        if total > model_import.MAX_TRIANGLES:
            raise ValueError(tr("Model exceeds two million triangles."))
        return names


def is_scene(path):
    try:
        with portable.open_archive(path, max_entries=len(BASE) + MAX_ASSETS) as z:
            check(0 < z.getinfo("theme.json").file_size <= BASE["theme.json"])
            return portable.decode(z.read("theme.json")).get("formatVersion") == 2
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        AttributeError,
        RecursionError,
        zipfile.BadZipFile,
        RuntimeError,
        EOFError,
        zlib.error,
    ):
        return False


def members(z):
    """Check the archive layout. Return its assets, size limits and manifest."""
    names = set(z.namelist()) - BASE.keys()
    check(all(ASSET.fullmatch(key) for key in names))
    limits = dict(BASE, **{key: MAX_SIZE for key in names})
    portable.check_entries(z, limits)
    check(sum(z.getinfo(n).file_size for n in names) <= MAX_SIZE)
    return names, portable.manifest(z, 2, limits)


def summary(path):
    """Identity and thumbnail for the theme library. The player validates the whole scene."""
    if not is_scene(path):
        raise ValueError(tr("Unsupported .atelier version."))
    with portable.open_archive(path, max_entries=len(BASE) + MAX_ASSETS) as z:
        _, info = members(z)
        preview = z.read("preview.png")
    check(digest(preview) == info["sha256"]["preview.png"])
    portable.check_preview(preview)
    return info["id"], info["name"], preview


def minimum(scene):
    """Oldest Atelier that reads this scene."""
    later = [metrics.LATER[link["source"]] for link in scene["bindings"] if link["source"] in metrics.LATER]
    if any(obj["kind"] == "Dial" or obj["style"] or not obj["number"] for obj in scene["objects"]):
        later.append("1.6.0")
    if any(obj[key] != value for obj in scene["objects"] for key, value in MOVING.items()):
        later.append("1.7.0")
    if any(obj["finish"] in EFFECTS for obj in scene["objects"]):
        later.append("1.7.0")
    if any(entry[key] != value for entry in scene["animations"] for key, value in motion.EXTRAS.items()):
        later.append("1.7.0")
    if scene["font"] == "Pixel" or any(obj["kind"] == "Shader" or obj["style"] in LATEST for obj in scene["objects"]):
        later.append("1.8.0")
    images = {obj[key] for obj in scene["objects"] for key in ("texture", "model") if obj[key]}
    if len(scene["objects"]) > FORMER_ITEMS or len(images) > FORMER_ASSETS or scene["groups"] or any(
        obj["locked"] or (obj["style"] and obj["kind"] in SHEETS) for obj in scene["objects"]
    ):
        later.append("1.9.0")
    if any(obj["action"] for obj in scene["objects"]):
        later.append("1.10.0")
    if any(scene[key] != EXTRAS[key] for key in ("backdrop", "planes", "veils", "rules")) or any(
        obj[key] != value for obj in scene["objects"] for key, value in FADING.items()
    ):
        later.append("1.11.0")
    if scene["typeface"]:
        later.append("1.12.1")
    if later:
        return max(later, key=portable.version)
    if any(scene[key] != value for key, value in EXTRAS.items()) or any(
        obj["kind"] == "Card" or obj["align"] != "center" for obj in scene["objects"]
    ):
        return "1.3.2"
    if any(link["source"] not in metrics.FIRST for link in scene["bindings"]):
        return "1.3.1"
    return "1.2.9" if any(scene[key] for key in MOTION) else "1.2.8"


def pack(scene):
    """scene.json without the settings that keep their usual value."""
    data = {k: v for k, v in scene.items() if k not in MOTION and (k not in EXTRAS or v != EXTRAS[k])}
    data["objects"] = [{k: v for k, v in obj.items() if k not in OBJECT_EXTRAS or v != OBJECT_EXTRAS[k]}
                       for obj in scene["objects"]]
    return data


def unpack(scene):
    check(isinstance(scene, dict) and not scene.keys() & set(MOTION) and isinstance(scene["objects"], list))
    for obj in scene["objects"]:
        check(isinstance(obj, dict))
        for key, value in OBJECT_EXTRAS.items():
            obj.setdefault(key, value)
    return {**empty(), **scene} if empty().keys() - EXTRAS.keys() - set(MOTION) <= scene.keys() else scene


def write(path, scene, assets, project, overwrite=False):
    names = assets.verify(scene)
    project.validate()
    data = {
        "scene.json": portable.encode(pack(scene)),
        "preview.png": project.preview,
        "animations.json": portable.encode(list(map(motion.pack, scene["animations"]))),
        "bindings.json": portable.encode(scene["bindings"]),
        "LICENSE": project.license.encode(),
    }
    hashes = {k: digest(v) for k, v in data.items()}
    for name in sorted(names):
        hashes[name] = Path(name).stem
    data["theme.json"] = portable.encode(
        dict(
            project.meta,
            id=project.uid,
            formatVersion=2,
            # Still scenes stay readable by the first Studio.
            minAtelier=minimum(scene),
            resolution=project.resolution,
            parameters={},
            license="LICENSE",
            sha256=hashes,
        )
    )
    check(all(0 < len(value) <= BASE[name] for name, value in data.items()))
    check(path.suffix.lower() == ".atelier")
    with portable.staged(path) as stage:
        with zipfile.ZipFile(stage, "x", zipfile.ZIP_STORED) as z:
            for name, value in data.items():
                z.writestr(name, value)
            for name in sorted(names):
                data = assets.paths[name].read_bytes()
                check(digest(data) == hashes[name])
                z.writestr(name, data)
        if overwrite:
            os.replace(stage, path)
        else:
            os.link(stage, path)


def load(path, assets):
    """Populate fresh assets only. Caller switches documents after successful validation."""
    if not is_scene(path):
        with tempfile.TemporaryDirectory(dir=assets.base) as tmp:
            glb = Path(tmp) / "model.glb"
            project, stats = portable.load(path, glb)
            key = assets.add(glb.read_bytes(), ".glb", stats)
        scene = empty()
        scene.update(
            camera=project.camera.copy(),
            objects=[item("Model", id=project.object_id, name=project.meta["name"], model=key)],
        )
        return scene, project, True
    try:
        with portable.open_archive(path, max_entries=len(BASE) + MAX_ASSETS) as z:
            names, info = members(z)

            def read(name):
                raw = z.read(name)
                check(digest(raw) == info["sha256"][name])
                return raw

            scene = unpack(portable.decode(read("scene.json")))
            scene["animations"] = motion.unpack(portable.decode(read("animations.json")))
            scene["bindings"] = portable.decode(read("bindings.json"))
            check(validate(scene) == names)
            project = portable.Project(
                info["id"],
                info["id"],
                {k: info[k] for k in portable.META},
                scene["camera"],
                tuple(info["resolution"]),
                read("LICENSE").decode(),
                read("preview.png"),
            )
            project.validate()
            for name in names:
                raw = read(name)
                check(digest(raw) == Path(name).stem)
                if name.endswith(".glb"):
                    portable.check_model(raw)
                    with tempfile.TemporaryDirectory(dir=assets.base) as tmp:
                        model = Path(tmp) / "object.glb"
                        model.write_bytes(raw)
                        stats = model_import.prepare(model, Path(tmp) / "checked.glb", standalone=True)
                    assets.add(raw, ".glb", stats)
                else:
                    assets.add(raw, Path(name).suffix)
            assets.verify(scene)
            return scene, project, False
    except (
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
        UnicodeError,
        RecursionError,
        zipfile.BadZipFile,
        RuntimeError,
        EOFError,
        zlib.error,
    ) as exc:
        raise ValueError(tr("Invalid or incomplete .atelier archive.")) from exc
