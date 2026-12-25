"""Save or open an .atelier project with the code of an earlier Atelier.

Usage: PYTHONPATH=<earlier version> earlier_project.py scene|model|open <project> [GLB] [PNG]
The scene it saved or read is printed as JSON."""
import json
import sys
import tempfile
from pathlib import Path

import model_import
import portable
from PyQt6.QtGui import QImage

META = dict(name="Ancien projet", author="Atelier", version="1.0.0", category="3D", description="Déjà enregistré")
CAMERA = {"yaw": 30, "pitch": -12.5, "zoom": 1.4, "panX": 5, "panY": -8}


def frame():
    image = QImage(640, 480, QImage.Format.Format_RGB32)
    image.fill(0x216780)
    return image


def main(action, path, glb=None, png=None):
    path = Path(path)
    project = portable.Project.create(META, CAMERA, "CC0", frame())
    with tempfile.TemporaryDirectory() as work:
        if action == "model":
            ready = Path(work) / "ready.glb"
            model_import.prepare(Path(glb), ready)
            project.write(path, ready)
            return {"object": project.object_id, "camera": CAMERA}
        import scene_store as store

        assets = store.Assets(work)
        if action == "open":
            return store.load(path, assets)[0]
        scene = store.empty()
        scene.update(camera=CAMERA, background="#102030", shadows=True)
        model = store.item("Model", model=assets.import_model(Path(glb)), x=-36, sx=0.74, sy=0.74, sz=0.74)
        picture = store.item("Image", texture=assets.add(store.png(Path(png)), ".png"), y=70, z=0)
        scene["objects"] = [model, picture] + [store.item(kind) for kind in store.KINDS if kind not in ("Model", "Image", "Card", "Dial", "Shader")]
        store.finish(scene["objects"][2], "Chrome")
        store.write(path, scene, assets, project)
        return scene


if __name__ == "__main__":
    try:
        print(json.dumps(main(*sys.argv[1:])))
    except ValueError as error:
        sys.exit(str(error))
