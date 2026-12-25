"""Fonts of fonts.google.com, downloaded one by one when the user chooses them, then kept for later."""

import json
import os
import re
import tempfile
import time
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote

import online

CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "conky-atelier" / "fonts"
CATALOG = "https://fonts.google.com/metadata/fonts"
SHEET = "https://fonts.googleapis.com/css2"
FILES = "https://fonts.gstatic.com/"
FRESH = 30 * 24 * 60 * 60  # seconds before the list is downloaded again
MAX_CATALOG, MAX_SHEET, MAX_FONT = 16 << 20, 256 << 10, 4 << 20
CATEGORIES = ("Sans Serif", "Serif", "Display", "Handwriting", "Monospace")
# All of them allow a font to be used, shared and embedded.
LICENSES = {"ofl": "SIL Open Font License 1.1", "apache2": "Apache License 2.0", "ufl": "Ubuntu Font Licence 1.0"}


class Family(NamedTuple):
    name: str
    category: str
    weights: tuple


class Font(NamedTuple):
    family: str
    license: str
    author: str
    files: tuple  # the regular letters, then the bold ones when they exist


def parse(data):
    """Google puts a few characters before its JSON."""
    return json.loads(data[data.index(b"{"):])


def keep(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("wb", dir=path.parent, delete=False) as out:
        out.write(data)
    os.replace(out.name, path)


def known():
    """The list already on this computer, the most used fonts first."""
    try:
        return [Family(name, category, tuple(weights)) for name, category, weights in json.loads((CACHE / "list.json").read_text())]
    except (OSError, ValueError, TypeError):
        return []


def recent():
    try:
        return time.time() - (CACHE / "list.json").stat().st_mtime < FRESH
    except OSError:
        return False


def catalog():
    """Families with Latin letters. The former list is still good when the service does not answer."""
    try:
        entries = parse(online.download(CATALOG, MAX_CATALOG))["familyMetadataList"]
        found = [Family(entry["family"], entry["category"], tuple(sorted(int(key) for key in entry["fonts"] if key.isdigit())))
                 for entry in sorted(entries, key=lambda entry: entry["popularity"]) if "latin" in entry["subsets"]]
        found = [family for family in found if family.weights]
        keep(CACHE / "list.json", json.dumps(found).encode())
    except (OSError, ValueError, KeyError, TypeError):
        found = known()
        if not found:
            raise
    return found


def pair(weights):
    """The regular weight, and a bold one when the family has it."""
    regular = min(weights, key=lambda weight: abs(weight - 400))
    bold = min(weights, key=lambda weight: abs(weight - 700))
    return (regular, bold) if bold >= max(600, regular + 100) else (regular,)


def folder(family):
    return CACHE / re.sub(r"[^A-Za-z0-9]+", "-", family)


def stored(family):
    """A font downloaded before, or None."""
    place = folder(family)
    try:
        about = json.loads((place / "about.json").read_text())
        files = tuple((place / name).read_bytes() for name in ("regular.ttf", "bold.ttf")[:about["files"]])
        return Font(about["family"], about["license"], about["author"], files) if about["family"] == family else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def obtain(family, weights):
    """The files of a font with its license."""
    font = stored(family)
    if font:
        return font
    about = parse(online.download(CATALOG + "/" + quote(family, safe=""), MAX_CATALOG))
    if about["license"] not in LICENSES:
        raise ValueError("Unknown license")
    wanted = pair(weights)
    sheet = online.download(SHEET, MAX_SHEET, family=f"{family}:wght@{';'.join(map(str, wanted))}").decode()
    found = {}
    for block in re.findall(r"@font-face\s*{(.+?)}", sheet, re.S):
        weight = re.search(r"font-weight:\s*(\d+)", block)
        address = re.search(r"url\((" + re.escape(FILES) + r"[^)\s]+\.(?:ttf|otf))\)", block)
        if weight and address:
            found.setdefault(int(weight[1]), address[1])
    files = tuple(online.download(found[weight], MAX_FONT) for weight in wanted)
    author = ", ".join(person["name"] for person in about.get("designers") or ())[:120]
    font = Font(family, about["license"], author, files)
    for name, data in zip(("regular.ttf", "bold.ttf"), files):
        keep(folder(family) / name, data)
    keep(folder(family) / "about.json", json.dumps(dict(font._asdict(), files=len(files))).encode())
    return font
