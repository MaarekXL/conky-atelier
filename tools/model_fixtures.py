"""Small glTF 2.0 inputs for the planned importer, generated without a 3D tool."""
import json
from pathlib import Path
import struct
import tempfile
from fan_fixture import fan


def chunk(kind, raw, pad):
    aligned = raw + pad * (-len(raw) % 4)
    return struct.pack("<I4s", len(aligned), kind) + aligned


def fixtures(out):
    out.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="models-", dir=out))
    texture = (Path(__file__).resolve().parents[1] / "atelier/conky-atelier.png").read_bytes()
    # Two triangles, counterclockwise, sharing one square texture.
    points = struct.pack("<18f", -1, -1, 0, 1, -1, 0, 1, 1, 0,
                         -1, -1, 0, 1, 1, 0, -1, 1, 0)
    uv = struct.pack("<12f", 0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0)
    mesh = points + uv
    model = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "Atelier"}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1},
                                    "material": 0}]}],
        "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0},
                                                "metallicFactor": 0}, "doubleSided": True}],
        "textures": [{"source": 0}], "images": [{"uri": "textures/logo.png"}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 6, "type": "VEC3",
                       "min": [-1, -1, 0], "max": [1, 1, 0]},
                      {"bufferView": 1, "componentType": 5126, "count": 6, "type": "VEC2"}],
        "bufferViews": [{"buffer": 0, "byteLength": len(points), "target": 34962},
                        {"buffer": 0, "byteOffset": len(points), "byteLength": len(uv), "target": 34962}],
        "buffers": [{"uri": "mesh.bin", "byteLength": len(mesh)}],
    }
    for case in ("external", "missing-texture"):
        folder = root / case
        folder.mkdir()
        (folder / "logo.gltf").write_text(json.dumps(model, indent=2) + "\n")
        (folder / "mesh.bin").write_bytes(mesh)
    (root / "external/textures").mkdir()
    (root / "external/textures/logo.png").write_bytes(texture)

    model["buffers"] = [{"byteLength": len(mesh) + len(texture)}]
    model["bufferViews"].append({"buffer": 0, "byteOffset": len(mesh), "byteLength": len(texture)})
    model["images"] = [{"bufferView": 2, "mimeType": "image/png"}]
    body = chunk(b"JSON", json.dumps(model).encode(), b" ") + chunk(b"BIN\0", mesh + texture, b"\0")
    (root / "logo.glb").write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    fan(root / "Turbine.glb")
    return root
