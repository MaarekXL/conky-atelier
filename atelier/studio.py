"""Built-in designs, desktop snapshots and Conky's rendering parameters."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import re
import uuid

import language
from language import tr

DASHBOARD = Path(__file__).resolve().parent / "dashboard"
if not DASHBOARD.is_dir():
    DASHBOARD = DASHBOARD.parent.parent  # source checkout

REACTOR = "Reactor 3D"
RENDERER = Path(__file__).resolve().with_name("reactor.py")
FRAME_RATES = (0, 10, 15, 24, 30, 60)

# Clock face, background, accent, text, clock height.
DESIGNS = {
    "Canopée": ("dial", "111711", "C8FB73", "F2F5EB", 258),
    "Boréal": ("hands", "0C1C30", "69DFFF", "EDF7FF", 258),
    "Solaire": ("day", "FFF4DD", "AD4116", "392419", 167),
    "Nébuleuse": ("orbit", "211634", "E7A6FF", "FCF3FF", 258),
    "Carbone": ("terminal", "121416", "FFBE58", "F6F5ED", 110),
}
BLOCKS = {"Clock": 258, "Battery": 83, "Processor": 155, "Memory and disks": 114, "Network": 90}
FONTS = ("Cantarell", "DejaVu Sans", "DejaVu Sans Mono", "Liberation Sans")
RANGES = {"scale": (50, 160), "opacity": (10, 100), "ac": (1, 60), "battery": (1, 60)}
ORIGINAL = {
    "conky.conf": "6000992cd1ffd5fb7453c6878c7ff41b42a69f492445c826e4b436967bbe429e",
    "dashboard.lua": "da2aa9b4a9a9d59ed72ca3639db487261520283f1436829d175fd56233ee4b52",
    "materiel.lua": "5bc79bb92939a6d014b060d32cc9181620482994aa0cb14fd0f3a372f3cbb055",
}


def defaults(design):
    if design == REACTOR:
        return dict(background="071218", accent="48EFDC", paper="ECF6F7", font=FONTS[0],
                    scale=100, opacity=98, ac=1, battery=3, fps=24, particles=True)
    face, background, accent, paper, _ = DESIGNS[design]
    return dict(background=background, accent=accent, paper=paper,
                font="DejaVu Sans Mono" if face == "terminal" else FONTS[0],
                scale=100, opacity=98, ac=1, battery=1, blocks=list(BLOCKS))


def environment(theme):
    design = theme["design"]
    style = {**defaults(design), **theme.get("style", {})}
    env = {"LANGUAGE": language.current}
    for key in ("background", "accent", "paper"):
        if not re.fullmatch("[0-9A-Fa-f]{6}", style[key]):
            raise ValueError(tr("Invalid color."))
        env[key.upper()] = style[key]
    if style["font"] not in FONTS:
        raise ValueError(tr("Invalid font."))
    env["FONT"] = style["font"]
    for key, (low, high) in RANGES.items():
        env[key.upper()] = str(max(low, min(high, int(style[key]))))
    if design == REACTOR:
        settings = dict(accent="#" + env["ACCENT"], background="#" + env["BACKGROUND"],
                        paper="#" + env["PAPER"], typeface=env["FONT"], french=language.current == "fr",
                        panelOpacity=int(env["OPACITY"])/100, acInterval=int(env["AC"]),
                        batteryInterval=int(env["BATTERY"]), particles=bool(style["particles"]),
                        fps=style["fps"] if style["fps"] in FRAME_RATES else 24)
        return {"CONKY_ATELIER_FACE": "reactor", "CONKY_ATELIER_HEIGHT": "566",
                "CONKY_ATELIER_SCALE": env["SCALE"], "CONKY_ATELIER_REACTOR": json.dumps(settings)}
    face, *_, clock_height = DESIGNS[design]
    env["FACE"] = face
    # Each block is drawn at its original coordinates with a vertical translation.
    y = 0
    offsets = []
    for block, height in BLOCKS.items():
        if block in style["blocks"]:
            offsets.append(str(y))
            y += clock_height if block == "Clock" else height
        else:
            offsets.append("-1")
    if not y:
        raise ValueError(tr("Select at least one section."))
    env.update(HEIGHT=str(y), OFFSETS=",".join(offsets))
    return {"CONKY_ATELIER_" + key: value for key, value in env.items()}


def snapshot(state):
    return {uid: {key: deepcopy(state["themes"][uid][key])
                  for key in ("placements", "style") if key in state["themes"][uid]}
            for uid in state["active"]}


def with_profile(state, name):
    result = deepcopy(state)
    profile = result["profiles"][name]
    for uid, options in profile.items():
        result["themes"][uid].update(deepcopy(options))
    result.update(active=list(profile), profile=name)
    return result


def migrate(state, skins, fresh=False):
    """Register packaged designs once. Never modify a user's local theme files."""
    if state.get("version", 1) < 2:
        migrate_classic(state, skins, fresh)
    if state.get("version", 1) < 3:
        if not any(t.get("design") == REACTOR for t in state["themes"].values()):
            state["themes"][uuid.uuid4().hex] = dict(
                name=REACTOR, configs=["Reactor.qml"], preview="", placements={},
                design=REACTOR, bundled=True, style=defaults(REACTOR))
        state["version"] = 3


def migrate_classic(state, skins, fresh):
    themes = state["themes"]
    ids = {}
    for uid, theme in themes.items():
        if not theme.get("bundled"):
            continue
        try:
            pristine = all(sha256((skins / uid / f).read_bytes()).hexdigest() == digest
                           for f, digest in ORIGINAL.items())
        except OSError:
            pristine = False
        if pristine:
            ids["Canopée"] = uid
            theme["restart"] = True
            if theme["name"] == "Conky Dashboard":
                theme["name"] = "Canopée"
            break
    for design in DESIGNS:
        uid = ids.setdefault(design, uuid.uuid4().hex)
        theme = themes.setdefault(uid, dict(name=design, configs=["conky.conf"], placements={}))
        theme.update(bundled=True, preview="", design=design, style=defaults(design))
    if fresh:
        state.update(active=[ids["Canopée"]], fixed=[ids["Canopée"]])
    desk = tr("Desk")
    mobile = defaults("Carbone")
    mobile.update(blocks=["Clock", "Battery"], battery=5, scale=90)
    profiles = {desk: snapshot(state),
                tr("Mobile"): {ids["Carbone"]: dict(style=mobile, placements={"conky.conf": ["bottom_left", 24, 24]})},
                tr("Presentation"): {}}
    state.update(version=2, profiles=profiles, profile=desk)


def power_source(root=Path("/sys/class/power_supply")):
    """Ignore peripheral batteries and unknown states on desktops."""
    online = []
    for supply in root.glob("*"):
        try:
            if (supply / "type").read_text().strip() in {"Mains", "USB", "USB_C", "USB_PD"}:
                online.append(int((supply / "online").read_text()))
        except (OSError, ValueError):
            continue
    return ("ac" if any(online) else "battery") if online else None
