"""Read local glTF 2.0 and consolidate its resources into a portable GLB."""
import base64
import binascii
from dataclasses import dataclass
import json
import os
from pathlib import Path
import struct
from urllib.parse import unquote, urlsplit

from PyQt6.QtGui import QImage

from language import tr

MAX_BYTES = 128 * 1024 * 1024
MAX_TRIANGLES = 2_000_000
MAX_PIXELS = 32_000_000
SUPPORTED = {"KHR_materials_unlit", "KHR_texture_transform", "KHR_materials_emissive_strength"}


class MissingFile(Exception):
    """Ask the user to select a replacement for this particular local resource."""


@dataclass(frozen=True)
class Model:
    size: int
    triangles: int
    animations: tuple
    warnings: tuple
    unsupported: tuple = ()


def require(condition):
    if not condition:
        raise ValueError(tr("Invalid or incomplete glTF 2.0 model."))


def index(items, i):
    require(type(i) is int and 0 <= i < len(items))
    return items[i]


def read_file(path, remaining):
    if not path.is_file() or path.is_symlink():
        raise ValueError(tr("Select a regular local file."))
    if path.stat().st_size > remaining:
        raise ValueError(tr("Model and resources exceed 128 MiB."))
    with path.open("rb") as stream:
        data = stream.read(remaining + 1)
    if len(data) > remaining:
        raise ValueError(tr("Model and resources exceed 128 MiB."))
    return data


def decode(raw, binary):
    payload = None
    if binary:
        require(len(raw) >= 20)
        magic, version, total, length, kind = struct.unpack_from("<4sIII4s", raw)
        require(magic == b"glTF" and version == 2 and total == len(raw) and kind == b"JSON")
        pos = 20 + length
        require(pos <= total and pos % 4 == 0)
        if pos < total:
            require(pos + 8 <= total)
            size, kind = struct.unpack_from("<I4s", raw, pos)
            require(kind == b"BIN\0" and size % 4 == 0 and pos + 8 + size == total)
            payload = memoryview(raw)[pos+8:]
        raw = raw[20:pos]
    require(len(raw) <= 16 * 1024 * 1024)
    doc = json.loads(raw.decode("utf-8-sig"))
    require(doc["asset"]["version"] == "2.0")
    return doc, payload


class Resources:
    def __init__(self, path, size, replacements, standalone):
        self.base = path.parent.resolve()
        self.size = size
        self.replacements = replacements
        self.standalone = standalone
        self.cache = {}

    def fetch(self, uri):
        require(isinstance(uri, str) and uri)
        if uri.startswith("data:"):
            header, _, data = uri.partition(",")
            require(header.endswith(";base64"))
            return base64.b64decode(data, validate=True)
        parts = urlsplit(uri)
        name = unquote(parts.path, errors="strict")
        if (self.standalone or parts.scheme or parts.netloc or parts.query or parts.fragment
                or not name or Path(name).is_absolute() or ".." in Path(name).parts
                or any(c in name for c in ("\\", ":", "\0"))):
            raise ValueError(tr("Only relative resources inside the model folder are allowed."))
        if name in self.cache:
            return self.cache[name]
        path = self.base / name
        if not path.resolve().is_relative_to(self.base) or path.is_symlink():
            raise ValueError(tr("Only relative resources inside the model folder are allowed."))
        if not path.exists():
            if name not in self.replacements:
                raise MissingFile(name)
            path = Path(self.replacements[name])
        data = read_file(path, MAX_BYTES - self.size)
        self.size += len(data)
        self.cache[name] = data
        return data


def append(blob, data):
    blob.extend(b"\0" * (-len(blob) % 4))
    if len(blob) + len(data) > MAX_BYTES:
        raise ValueError(tr("Model and resources exceed 128 MiB."))
    start = len(blob)
    blob.extend(data)
    return start


def consolidate(doc, payload, resources):
    blob = bytearray()
    buffers = doc["buffers"]
    views = doc["bufferViews"]
    require(0 < len(buffers) <= 256 and len(views) <= 100_000)
    offsets = []
    for i, buf in enumerate(buffers):
        if "uri" in buf:
            data = resources.fetch(buf["uri"])
        else:
            require(i == 0 and payload is not None)
            data = payload
        size = buf["byteLength"]
        require(type(size) is int and 0 < size <= len(data))
        offsets.append(append(blob, data[:size]))
    for view in views:
        i = view["buffer"]
        buf = index(buffers, i)
        pos, size = view.get("byteOffset", 0), view["byteLength"]
        require(type(pos) is int and type(size) is int and 0 <= pos and 0 < size <= buf["byteLength"] - pos)
        view.update(buffer=0, byteOffset=pos + offsets[i])
    pixels = 0
    images = doc.get("images", [])
    require(len(images) <= 256)
    for image in images:
        if "uri" in image:
            require("bufferView" not in image)
            data = resources.fetch(image.pop("uri"))
            image["bufferView"] = len(views)
            views.append(dict(buffer=0, byteOffset=append(blob, data), byteLength=len(data)))
        else:
            view = index(views, image["bufferView"])
            pos = view["byteOffset"]
            data = bytes(blob[pos:pos+view["byteLength"]])
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            mime = "image/png"
        elif data.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        else:
            raise ValueError(tr("Choose a valid PNG or JPEG texture."))
        decoded = QImage.fromData(data)
        if decoded.isNull():
            raise ValueError(tr("Choose a valid PNG or JPEG texture."))
        pixels += decoded.width() * decoded.height()
        if pixels > MAX_PIXELS:
            raise ValueError(tr("Textures exceed 32 megapixels in total."))
        image["mimeType"] = mime
    doc["buffers"] = [{"byteLength": len(blob)}]
    return blob


def validate_scene(doc):
    # Reject cycles and multiple parents before passing a scene to the native loader.
    nodes = doc["nodes"]
    require(isinstance(nodes, list) and 0 < len(nodes) <= 50000)
    children = set()
    for node in nodes:
        if "mesh" in node:
            index(doc["meshes"], node["mesh"])
        for kid in node.get("children", []):
            index(nodes, kid)
            require(kid not in children)
            children.add(kid)
    roots = set(range(len(nodes))) - children
    stack = [(i, 1) for i in roots]
    visited = 0
    while stack:
        i, depth = stack.pop()
        require(depth <= 256)
        visited += 1
        stack.extend((child, depth + 1) for child in nodes[i].get("children", []))
    require(visited == len(nodes))
    if "scenes" in doc:
        scene = index(doc["scenes"], doc.get("scene", 0))
        require(scene.get("nodes") and all(i in roots for i in scene["nodes"]))
    for texture in doc.get("textures", []):
        index(doc["images"], texture["source"])
    for animation in doc.get("animations", []):
        require(animation["channels"] and animation["samplers"])
        for channel in animation["channels"]:
            sampler = index(animation["samplers"], channel["sampler"])
            index(doc["accessors"], sampler["input"])
            index(doc["accessors"], sampler["output"])
            index(nodes, channel["target"]["node"])


def describe(doc, resources):
    triangles = 0
    accessors = doc["accessors"]
    for accessor in accessors:
        count = accessor["count"]
        require(type(count) is int and 0 < count <= 10_000_000)
        if "bufferView" in accessor:
            view = index(doc["bufferViews"], accessor["bufferView"])
            width = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}[accessor["componentType"]]
            width *= {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4,
                      "MAT2": 4, "MAT3": 9, "MAT4": 16}[accessor["type"]]
            stride = view.get("byteStride", width)
            start = accessor.get("byteOffset", 0)
            require(0 <= start and width <= stride <= 252 and
                    start + stride * (count - 1) + width <= view["byteLength"])
        else:
            require("sparse" in accessor)
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            pos = primitive["attributes"]["POSITION"]
            require(index(accessors, pos)["type"] == "VEC3")
            count = index(accessors, primitive.get("indices", pos))["count"]
            mode = primitive.get("mode", 4)
            if mode not in (4, 5, 6):
                raise ValueError(tr("Only triangle meshes are supported."))
            require(count >= 3 and (mode != 4 or count % 3 == 0))
            triangles += count // 3 if mode == 4 else count - 2
    require(triangles > 0)
    if triangles > MAX_TRIANGLES:
        raise ValueError(tr("Model exceeds two million triangles."))
    names = tuple(a.get("name") or f"#{i}" for i, a in enumerate(doc.get("animations", []), 1))
    require(all(isinstance(name, str) for name in names))
    notes = []
    if triangles > 250_000 or resources.size > 32 * 1024 * 1024:
        notes.append(tr("Heavy model. Preview may be slow."))
    optional = set(doc.get("extensionsUsed", [])) - SUPPORTED
    if optional:
        notes.append(tr("Some effects may differ.") + " " + ", ".join(sorted(optional)))
    return Model(resources.size, triangles, names, tuple(notes), tuple(sorted(optional)))


def pack(doc, blob):
    encoded = json.dumps(doc, allow_nan=False, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    blob = bytes(blob) + b"\0" * (-len(blob) % 4)
    total = 28 + len(encoded) + len(blob)
    require(total <= MAX_BYTES and len(encoded) <= 16 * 1024 * 1024)
    return b"".join((struct.pack("<4sIII4s", b"glTF", 2, total, len(encoded), b"JSON"), encoded,
                     struct.pack("<I4s", len(blob), b"BIN\0"), blob))


def prepare(source, target, replacements=None, standalone=False):
    """Write a private preview copy. Never write into the selected source."""
    source = Path(source)
    binary = source.suffix.lower() == ".glb"
    if not binary and source.suffix.lower() != ".gltf":
        raise ValueError(tr("Choose a .glb or .gltf file."))
    raw = read_file(source, MAX_BYTES)
    resources = Resources(source, len(raw), replacements or {}, standalone)
    try:
        doc, payload = decode(raw, binary)
        unknown = set(doc.get("extensionsRequired", [])) - SUPPORTED
        if unknown:
            raise ValueError(tr("Unsupported required extensions.") + " " + ", ".join(sorted(unknown)))
        validate_scene(doc)
        blob = consolidate(doc, payload, resources)
        model = describe(doc, resources)
        data = pack(doc, blob)
    except (KeyError, IndexError, TypeError, AttributeError, RecursionError, OverflowError,
            json.JSONDecodeError, UnicodeError, binascii.Error, struct.error) as exc:
        raise ValueError(tr("Invalid or incomplete glTF 2.0 model.")) from exc
    with target.open("xb") as out:
        out.write(data)
    return model


def save(preview, folder, name):
    """Publish a complete file atomically without overwriting an earlier import."""
    stem = Path(name).stem[:60].strip().lstrip(".") or "Model"
    for n in range(1, 10001):
        dest = folder / (stem + (f" ({n})" if n > 1 else "") + ".glb")
        try:
            os.link(preview, dest)
            return dest
        except FileExistsError:
            continue
    raise FileExistsError(stem)
