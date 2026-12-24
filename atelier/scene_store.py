"""Portable multi-object scenes. Only validated data reaches the packaged QML."""

import hashlib
import os
import re
import tempfile
import uuid
import zipfile
import zlib
from pathlib import Path

import metrics
import model_import
import motion
import portable
from language import tr
from portable import check
from PyQt6.QtCore import QBuffer, QIODevice
from PyQt6.QtGui import QImage

SHAPES = ("Cube", "Sphere", "Cylinder", "Ring", "Cone", "Plane")
WIDGETS = ("Text", "Clock", "Date", "Counter", "Bar", "Gauge", "Chart", "Image")
KINDS = SHAPES + WIDGETS + ("Model", "Light", "Particles")
# Base color, metalness, roughness, specular reflection, emission.
FINISHES = {
    "Brushed metal": ("#9eb6c4", 75, 38, 65, 0),
    "Chrome": ("#e0ebf4", 82, 9, 100, 0),
    "Plastic": ("#32ccb2", 5, 32, 45, 0),
    "Carbon": ("#263c4b", 48, 65, 27, 0),
    "Neon": ("#44f5d1", 10, 25, 30, 75),
}
RANGES = {
    **{k: (-2000, 2000) for k in ("x", "y", "z")},
    **{k: (-360, 360) for k in ("rx", "ry", "rz")},
    **{k: (0.01, 20) for k in ("sx", "sy", "sz")},
    **{k: (0, 100) for k in ("value", "rough", "metal", "reflection", "emission", "opacity")},
    "power": (0, 20),
}
MAX_ITEMS = 64
MAX_ASSETS = 24
MAX_SIZE = 128 << 20
BASE = {k: v for k, v in portable.LIMITS.items() if k != portable.MODEL}
BASE["scene.json"] = 256 << 10
BASE["animations.json"] = BASE["bindings.json"] = 64 << 10
MOTION = ("animations", "bindings")
ASSET = re.compile(r"assets/[a-f0-9]{64}\.(glb|png)")
EXAMPLES = Path(__file__).with_name("examples")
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
    }
    finish(obj, "Plastic")
    if kind in WIDGETS:
        obj.update(color="#e4f9fa", z=65)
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
    }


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


def number(value, low, high):
    check(type(value) in (float, int) and low <= value <= high)


def color(value):
    check(isinstance(value, str) and re.fullmatch("#[0-9a-fA-F]{6}", value))


def validate(scene):
    check(isinstance(scene, dict) and scene.keys() == empty().keys())
    portable.validate_camera(scene["camera"])
    color(scene["background"])
    number(scene["light"], 0, 10)
    number(scene["azimuth"], -180, 180)
    number(scene["elevation"], -90, 90)
    check(type(scene["shadows"]) is bool)
    objects = scene["objects"]
    check(isinstance(objects, list) and len(objects) <= MAX_ITEMS)
    fields = item("Cube").keys()
    ids, assets = set(), set()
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
        check(obj["name"].strip() and obj["finish"] in FINISHES)
        for k in ("visible", "shadow", "original"):
            check(type(obj[k]) is bool)
        for k, limits in RANGES.items():
            number(obj[k], *limits)
        color(obj["color"])
        for key, suffix in (("model", ".glb"), ("texture", ".png")):
            path = obj[key]
            if path != "":
                check(isinstance(path, str) and ASSET.fullmatch(path) and path.endswith(suffix))
                assets.add(path)
        check(bool(obj["model"]) == (obj["kind"] == "Model"))
        check(obj["kind"] != "Image" or obj["texture"])
    check(len(assets) <= MAX_ASSETS)
    check(sum(o["kind"] == "Light" for o in objects) <= 6)
    motion.validate(scene["animations"], scene["bindings"], objects)
    return assets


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
            dest = self.base / Path(key).name
            dest.write_bytes(data)
            self.paths[key] = dest
            if stats:
                self.stats[key] = stats
        return key

    def import_model(self, path, replacements=None, standalone=False):
        with tempfile.TemporaryDirectory(dir=self.base) as tmp:
            glb = Path(tmp) / "preview.glb"
            stats = model_import.prepare(path, glb, replacements, standalone)
            raw = glb.read_bytes()
            portable.check_model(raw)
            return self.add(raw, ".glb", stats)

    def verify(self, scene):
        items = scene["objects"]
        names = {o[k] for o in items for k in ("texture", "model") if o[k]}
        if len(items) > MAX_ITEMS or len(names) > MAX_ASSETS or sum(o["kind"] == "Light" for o in items) > 6:
            raise ValueError(tr("A scene supports up to 64 objects, 24 assets and 6 point lights."))
        if max(len(scene[key]) for key in MOTION) > motion.MAX_ENTRIES:
            raise ValueError(tr("A scene supports up to 64 animations and 64 system links."))
        names = validate(scene)
        check(names <= self.paths.keys())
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
    if any(link["source"] not in metrics.FIRST for link in scene["bindings"]):
        return "1.3.1"
    return "1.2.9" if any(scene[key] for key in MOTION) else "1.2.8"


def write(path, scene, assets, project, overwrite=False):
    names = assets.verify(scene)
    project.validate()
    data = {
        "scene.json": portable.encode({k: v for k, v in scene.items() if k not in MOTION}),
        "preview.png": project.preview,
        **{key + ".json": portable.encode(scene[key]) for key in MOTION},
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
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / "scene.atelier"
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

            scene = portable.decode(read("scene.json"))
            check(isinstance(scene, dict) and not scene.keys() & set(MOTION))
            scene.update({key: portable.decode(read(key + ".json")) for key in MOTION})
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
                    assets.add(raw, ".png")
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
