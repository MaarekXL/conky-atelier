"""Conky Atelier v1. One declarative scene, one self-contained GLB, no extracted paths."""
from contextlib import contextmanager
from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import tempfile
import uuid
import zipfile
import zlib

from PyQt6.QtCore import QBuffer, QIODevice, Qt
from PyQt6.QtGui import QImage

from language import tr
import model_import

VERSION = "1.12.1"
MODEL = "models/object.glb"
LIMITS = {"theme.json": 16384, "scene.json": 16384, "animations.json": 4096,
          "bindings.json": 4096, "LICENSE": 65536, "preview.png": 2 << 20,
          MODEL: model_import.MAX_BYTES}
CAMERA = {"yaw": (-360, 360), "pitch": (-89.5, 89.5), "panX": (-100000, 100000),
          "panY": (-100000, 100000), "zoom": (0.2, 12)}
META = {"name": 100, "author": 100, "version": 32, "category": 60, "description": 1000}


def check(condition):
    if not condition:
        raise ValueError(tr("Invalid or incomplete .atelier archive."))


def version(text):
    check(isinstance(text, str) and re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,6}){2}", text))
    return tuple(map(int, text.split(".")))


def valid_id(value):
    check(isinstance(value, str) and re.fullmatch("[0-9a-f]{32}", value))


def validate_meta(meta):
    check(isinstance(meta, dict) and meta.keys() == META.keys())
    for key, limit in META.items():
        value = meta[key]
        check(isinstance(value, str) and len(value) <= limit and
              (value.strip() or key == "description") and not any(ord(c) < 32 for c in value))
        value.encode("utf-8")
    version(meta["version"])


def validate_camera(camera):
    check(isinstance(camera, dict) and camera.keys() == CAMERA.keys())
    for key, (low, high) in CAMERA.items():
        value = camera[key]
        check(type(value) in (float, int) and low <= value <= high)


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")


def decode(data):
    def unique(pairs):
        obj = dict(pairs)
        check(len(obj) == len(pairs))
        return obj
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def thumbnail(image):
    check(not image.isNull())
    small = image.scaled(640, 480, Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    buffer = QBuffer()
    check(buffer.open(QIODevice.OpenModeFlag.WriteOnly) and small.save(buffer, "PNG"))
    return bytes(buffer.data())


def check_preview(data):
    check(len(data) > 24 and data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"))
    w, h = struct.unpack_from(">II", data, 16)
    check(0 < w <= 640 and 0 < h <= 480)
    image = QImage.fromData(data, b"PNG")
    check(not image.isNull() and (image.width(), image.height()) == (w, h))


def check_model(raw):
    # A portable scene has no external URIs or custom rendering extensions.
    doc, payload = model_import.decode(raw, True)
    check(payload is not None)
    stack = [doc]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            check("uri" not in item)
            extensions = item.get("extensions", {})
            check(isinstance(extensions, dict) and extensions.keys() <= model_import.SUPPORTED)
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


@dataclass(frozen=True)
class Project:
    uid: str
    object_id: str
    meta: dict
    camera: dict
    resolution: tuple
    license: str
    preview: bytes

    @classmethod
    def create(cls, meta, camera, license, frame, previous=None):
        return cls(previous.uid if previous else uuid.uuid4().hex,
                   previous.object_id if previous else uuid.uuid4().hex,
                   meta, camera, (frame.width(), frame.height()), license, thumbnail(frame))

    def validate(self):
        valid_id(self.uid)
        valid_id(self.object_id)
        validate_meta(self.meta)
        validate_camera(self.camera)
        check(len(self.resolution) == 2 and all(type(n) is int and 1 <= n <= 16384 for n in self.resolution))
        check(self.license.strip() and "\0" not in self.license)
        check_preview(self.preview)

    def members(self, glb):
        self.validate()
        scene = {"objects": [{"id": self.object_id, "model": MODEL}], "camera": self.camera}
        files = {"scene.json": encode(scene), "preview.png": self.preview,
                 "animations.json": b"[]", "bindings.json": b"[]",
                 "LICENSE": self.license.encode(), MODEL: model_import.read_file(glb, LIMITS[MODEL])}
        check_model(files[MODEL])
        hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
        files["theme.json"] = encode(dict(self.meta, id=self.uid, formatVersion=1,
                                          minAtelier="1.2.7", resolution=self.resolution,
                                          parameters={}, license="LICENSE", sha256=hashes))
        check(all(0 < len(data) <= LIMITS[key] for key, data in files.items()))
        return files

    def write(self, path, glb, *, overwrite=False):
        """Use only the viewer's validated preview GLB. Publish after the ZIP closes."""
        path = Path(path)
        check(path.suffix.lower() == ".atelier")
        files = self.members(glb)
        with staged(path) as stage:
            with zipfile.ZipFile(stage, "x", zipfile.ZIP_STORED) as archive:
                for key, data in files.items():
                    archive.writestr(key, data)
            if overwrite:
                os.replace(stage, path)
            else:
                os.link(stage, path)

    def install(self, folder, glb, action="add"):
        check(action in ("add", "update", "copy"))
        project = self
        if action == "copy":
            project = replace(self, uid=uuid.uuid4().hex,
                              meta=dict(self.meta, name=self.meta["name"][:87] + tr(" (copy)")))
        valid_id(project.uid)
        target = folder / (project.uid + ".atelier")
        project.write(target, glb, overwrite=action == "update")
        return project, target


@contextmanager
def staged(path):
    """A hidden file next to its destination: the Flatpak file portal refuses a folder there."""
    stage = path.with_name(f".{uuid.uuid4().hex}.tmp")
    try:
        yield stage
    finally:
        stage.unlink(missing_ok=True)


def check_entries(archive, limits=LIMITS):
    items = archive.infolist()
    check(len(items) == len(limits) and set(archive.namelist()) == limits.keys())
    for item in items:
        check(item.filename == item.orig_filename and not item.flag_bits & 1)
        check(item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED))
        check(stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG))
        check(0 < item.file_size <= limits[item.filename])


def manifest(archive, fmt=1, limits=LIMITS):
    data = decode(archive.read("theme.json"))
    check(isinstance(data, dict))
    if (type(data.get("formatVersion")) is not int or data["formatVersion"] != fmt
            or version(data["minAtelier"]) > version(VERSION)):
        raise ValueError(tr("Unsupported .atelier version."))
    check(data.keys() == META.keys() | {"formatVersion", "minAtelier", "id", "resolution",
                                        "parameters", "license", "sha256"})
    check(data["parameters"] == {} and data["license"] == "LICENSE")
    check(isinstance(data["sha256"], dict) and data["sha256"].keys() == limits.keys() - {"theme.json"})
    valid_id(data["id"])
    validate_meta({key: data[key] for key in META})
    return data


def open_archive(path, max_entries=None):
    check(path.is_file() and not path.is_symlink() and path.stat().st_size <= 132 << 20)
    # Bound the central directory before zipfile builds its in-memory list.
    # Format v1 uses a single ordinary ZIP volume without an archive comment.
    with path.open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
        check(size >= 22)
        stream.seek(-22, os.SEEK_END)
        end = stream.read(22)
        check(len(end) == 22)
        magic, disk, first, count, total, length, offset, comment = struct.unpack("<4s4H2IH", end)
        check(magic == b"PK\x05\x06" and disk == first == comment == 0
              and count == total and (count == len(LIMITS) if max_entries is None else count <= max_entries)
              and length <= 8192
              and offset + length + 22 == size)
    return zipfile.ZipFile(path)


def refuse_newer(path):
    """Say that a later format needs an update, whatever members it has."""
    with open_archive(path, max_entries=65535) as archive:
        check(archive.getinfo("theme.json").file_size <= LIMITS["theme.json"])
        found = decode(archive.read("theme.json")).get("formatVersion")
        if type(found) is int and found > 2:
            raise ValueError(tr("Unsupported .atelier version."))


def project_name(path):
    """Read only the small manifest when listing local projects."""
    with open_archive(path) as archive:
        check_entries(archive)
        info = manifest(archive)
        check(info["id"] == path.stem)
        return info["name"]


def load(path, preview):
    """Read only fixed members. The GLB is normalized again before Qt sees it."""
    try:
        refuse_newer(path)
        with open_archive(path) as archive:
            check_entries(archive)
            info = manifest(archive)
            files = {}
            for name, digest in info["sha256"].items():
                data = archive.read(name)
                if hashlib.sha256(data).hexdigest() != digest:
                    raise ValueError(tr("The .atelier contents failed verification."))
                files[name] = data
        check(decode(files["bindings.json"]) == [] and decode(files["animations.json"]) == [])
        scene = decode(files["scene.json"])
        check(scene.keys() == {"objects", "camera"} and isinstance(scene["objects"], list)
              and len(scene["objects"]) == 1)
        obj = scene["objects"][0]
        check(obj.keys() == {"id", "model"} and obj["model"] == MODEL)
        project = Project(info["id"], obj["id"], {k: info[k] for k in META}, scene["camera"],
                          tuple(info["resolution"]), files["LICENSE"].decode(), files["preview.png"])
        project.validate()
        with tempfile.TemporaryDirectory(dir=preview.parent) as work:
            source = Path(work) / "object.glb"
            check_model(files[MODEL])
            source.write_bytes(files.pop(MODEL))
            model = model_import.prepare(source, preview, standalone=True)
        return project, model
    except (KeyError, TypeError, AttributeError, IndexError, UnicodeError, json.JSONDecodeError,
            RecursionError, zipfile.BadZipFile, NotImplementedError, EOFError, struct.error, zlib.error) as exc:
        raise ValueError(tr("Invalid or incomplete .atelier archive.")) from exc
