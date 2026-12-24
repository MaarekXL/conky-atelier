"""Models received from other people. Only complete, licensed scenes enter the gallery.

Check a file before sharing it: python3 community.py model.atelier"""

import os
import shutil
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

import blocks
import library
import portable
import scene_store as store
from language import FRENCH, tr

FOLDER = library.BASE / "gallery"
PRIVATE = "Private project. Check rights before sharing."
BROKEN = (KeyError, TypeError, IndexError, AttributeError, RecursionError, RuntimeError, EOFError, zipfile.BadZipFile)


@dataclass(frozen=True)
class Shared:
    uid: str
    name: str
    kind: str
    about: str
    author: str
    version: str
    license: str
    preview: bytes


def read(path):
    """What the gallery shows about a file. The scene itself is checked when it is opened."""
    if not store.is_scene(path):
        raise ValueError(tr("This file is not a Studio scene. Open it in the Studio, then export it."))
    try:
        with portable.open_archive(path, max_entries=len(store.BASE) + store.MAX_ASSETS) as archive:
            _, info = store.members(archive)
            files = {name: archive.read(name) for name in ("scene.json", "LICENSE", "preview.png")}
        for name, data in files.items():
            portable.check(store.digest(data) == info["sha256"][name])
        portable.check_preview(files["preview.png"])
        terms = files["LICENSE"].decode().strip()
        flat = blocks.is_flat(store.unpack(portable.decode(files["scene.json"])))
    except BROKEN as exc:
        raise ValueError(tr("Invalid or incomplete .atelier archive.")) from exc
    if terms in ("", PRIVATE, FRENCH[PRIVATE]):
        raise ValueError(tr("This model has no license for sharing. Ask its author to add one."))
    return Shared(info["id"], info["name"], "2D" if flat else "3D", info["description"], info["author"],
                  info["version"], terms, files["preview.png"])


def file(uid):
    portable.valid_id(uid)
    return FOLDER / (uid + ".atelier")


def add(path, replace=False):
    """Copy a file, check every part of the copy, then show it in the gallery."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=FOLDER) as work:
        copy = Path(work) / "model.atelier"
        portable.check(Path(path).is_file() and Path(path).stat().st_size <= 132 << 20)
        shutil.copyfile(path, copy)
        entry = read(copy)
        (Path(work) / "assets").mkdir()
        store.load(copy, store.Assets(Path(work) / "assets"))
        target = file(entry.uid)
        if target.exists() and not replace:
            raise FileExistsError(entry.name)
        os.replace(copy, target)
    return entry


def entries():
    """The added models by name. A damaged file is left out."""
    found = []
    for path in FOLDER.glob("*.atelier"):
        try:
            entry = read(path)
            portable.check(path.stem == entry.uid)
            found.append(entry)
        except (OSError, ValueError):
            continue
    return sorted(found, key=lambda entry: entry.name.casefold())


def remove(uid):
    file(uid).unlink(missing_ok=True)


def main(paths):
    failed = False
    for path in map(Path, paths):
        try:
            entry = read(path)
            with tempfile.TemporaryDirectory() as folder:
                scene = store.load(path, store.Assets(folder))[0]
        except (OSError, ValueError) as exc:
            failed = True
            print(f"{path}: {exc}")
            continue
        print(f"{path}: OK\n  {entry.name} {entry.version} · {entry.kind} · {entry.author}\n"
              f"  {len(scene['objects'])} objects · {len(scene['bindings'])} readings\n"
              f"  {entry.license.splitlines()[0]}")
    return failed or not paths


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
