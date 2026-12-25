"""Bibliothèque locale de thèmes et processus Conky de la session."""
import hashlib
import language
import performance
import sandbox
import screens
import studio
from language import tr
import json
import os
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile
import time
import urllib.request
import uuid
import zipfile
from pathlib import Path, PurePosixPath

BASE = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "conky-atelier"
SKINS = BASE / "themes"
PENDING = BASE / "pending"  # scenes handed over by the Studio
PLAYER = Path(__file__).resolve().with_name("scene_player.py")
SCENE = "scene.atelier"
STATE = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "conky-atelier" / "library.json"
LIMIT = 512 * 1024 * 1024
MAX_FILES = 12000


def load():
    fresh = not STATE.exists()
    state = dict(themes={}, active=[], fixed=[], mode="last") if fresh else json.loads(STATE.read_text())
    if state.get("version", 1) < 3:
        language.select(state.get("language", "system"))
        studio.migrate(state, SKINS, fresh)
        if fresh:
            state["welcome"] = True  # until the window of the first launch is closed
        save(state)
    return state


def save(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=STATE.parent, delete=False) as out:
        json.dump(state, out, ensure_ascii=False, indent=2)
    os.replace(out.name, STATE)


def unpack(archive, dest):
    count = total = 0

    def target(name, size):
        nonlocal count, total
        rel = PurePosixPath(name)
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError(tr("Invalid path in archive."))
        count += 1
        total += size
        if count > MAX_FILES or total > LIMIT:
            raise ValueError(tr("Archive exceeds 512 MiB or 12,000 entries."))
        return dest.joinpath(*rel.parts)

    def write(path, src, mode):
        path.parent.mkdir(parents=True, exist_ok=True)
        with src, path.open("xb") as out:
            shutil.copyfileobj(src, out)
        path.chmod(0o755 if mode & 0o111 else 0o644)

    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as z:
            for item in z.infolist():
                path = target(item.filename, item.file_size)
                mode = item.external_attr >> 16
                if stat.S_ISLNK(mode):
                    raise ValueError(tr("The archive contains a symbolic link."))
                if item.is_dir():
                    path.mkdir(parents=True, exist_ok=True)
                else:
                    write(path, z.open(item), mode)
    else:
        with tarfile.open(archive, "r:*") as t:
            for item in t:
                path = target(item.name, item.size)
                if item.isdir():
                    path.mkdir(parents=True, exist_ok=True)
                elif item.isfile():
                    write(path, t.extractfile(item), item.mode)
                else:
                    raise ValueError(tr("The archive contains a link or a special file."))


def github_archive(url, dest):
    match = re.fullmatch(r"https://github\.com/([\w.-]+)/([\w.-]+)/?", url.strip())
    if not match:
        raise ValueError(tr("Enter the HTTPS URL of a public repository on github.com."))
    owner, repo = match.groups()
    repo = repo.removesuffix(".git")
    if owner in (".", "..") or repo in ("", ".", ".."):
        raise ValueError(tr("Invalid GitHub URL."))
    request = urllib.request.Request(f"https://codeload.github.com/{owner}/{repo}/tar.gz/HEAD",
                                     headers={"User-Agent": "Conky-Atelier"})
    with urllib.request.urlopen(request, timeout=30) as response, dest.open("wb") as out:
        while chunk := response.read(256 * 1024):
            if out.tell() + len(chunk) > LIMIT:
                raise ValueError(tr("Download exceeds 512 MiB."))
            out.write(chunk)
    return repo


def discover(root):
    configs, images = [], []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        rel = str(path.relative_to(root))
        name = path.name.lower()
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
            if re.search(r"preview|screenshot|apercu|aperçu|thumbnail|^cover[.]", name):
                images.append(rel)
            continue
        if path.stat().st_size > 2 * 1024 * 1024:
            continue
        if path.suffix.lower() not in {"", ".lua", ".conf", ".cfg", ".conkyrc"} and "conky" not in name:
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue
        if re.search(rb"(?m)^\s*conky\s*\.\s*config\s*=", data) or re.search(rb"(?m)^TEXT\s*$", data):
            configs.append(rel)
    if not configs:
        raise ValueError(tr("No Conky configuration found."))
    return configs, min(images, key=lambda x: (x.count("/"), x), default="")


def prepare_conkyforge(root, configs):
    """Make Forge's generated paths relative to its exported theme folder."""
    pairs = []
    detected = False
    for rel in configs:
        config = root / rel
        if config.name not in {"conky_anim.conf", "conky.conf"}:
            continue
        source = config.read_text(encoding="utf-8", errors="surrogateescape")
        if not re.search(r"""(?m)^\s*lua_draw_hook_pre\s*=\s*['"]conky_main_visuals['"]""", source):
            continue
        detected = True
        visuals = config.with_name("visuals.lua")
        if not visuals.is_file() or not visuals.stat().st_size:
            raise ValueError(tr("The ConkyForge export is missing visuals.lua. Export the theme again."))
        source, count = re.subn(
            r"""(?m)^([ \t]*lua_load[ \t]*=[ \t]*)['"][^\r\n]+['"](?=[ \t]*,?[ \t]*$)""",
            r"\g<1>'./visuals.lua'",
            source,
            count=1,
        )
        if count != 1:
            raise ValueError(tr("The ConkyForge export has an invalid Lua path."))
        config.write_text(source, encoding="utf-8", errors="surrogateescape")
        data = config.with_name("conky_datos.conf")
        data_rel = str(data.relative_to(root))
        if config.name == "conky_anim.conf":
            if data_rel not in configs:
                raise ValueError(tr("The ConkyForge export is missing conky_datos.conf. Export the theme again."))
            pairs.append([rel, data_rel])
        for conf in (config, data) if config.name == "conky_anim.conf" else (config,):
            if conf.with_name("weather.sh").is_file() or conf.with_name("mail.py").is_file():
                text = conf.read_text(encoding="utf-8", errors="surrogateescape")
                if conf.with_name("weather.sh").is_file():
                    text = text.replace("~/.config/conky/weather.sh ", "bash ./weather.sh ")
                if conf.with_name("mail.py").is_file():
                    text = text.replace("python3 ~/.config/conky/mail.py", "python3 ./mail.py")
                conf.write_text(text, encoding="utf-8", errors="surrogateescape")
    return detected, pairs


def import_theme(kind, source):
    SKINS.mkdir(parents=True, exist_ok=True)
    uid = uuid.uuid4().hex
    with tempfile.TemporaryDirectory(dir=SKINS) as temp:
        staging = Path(temp)
        root = staging / "content"
        if kind == "folder":
            folder = Path(source).resolve(strict=True)
            if folder == SKINS or folder in SKINS.parents:
                raise ValueError(tr("Select a theme folder outside the library’s parent directories."))
            def ignore(directory, names):
                for name in set(names) - {".git"}:
                    if (Path(directory) / name).is_symlink():
                        raise ValueError(tr("The folder contains a symbolic link: ") + name)
                return {".git"}
            shutil.copytree(folder, root, ignore=ignore)
            name = folder.name
        else:
            archive = staging / "download" if kind == "github" else Path(source)
            name = github_archive(source, archive) if kind == "github" else re.sub(
                r"\.(tar\.gz|tgz|zip|tar)$", "", archive.name, flags=re.I)
            root.mkdir()
            unpack(archive, root)
        configs, preview = discover(root)
        is_forge, groups = prepare_conkyforge(root, configs)
        if kind == "forge" and not is_forge:
            raise ValueError(tr("Choose a theme ZIP exported by ConkyForge."))
        theme = dict(name=name, configs=configs, preview=preview, placements={})
        if groups:
            theme["placement_groups"] = groups
        root.rename(SKINS / uid)
    return uid, theme


def import_scene(path, themes):
    """Copy a Studio project next to the version it replaces, which stays available."""
    import scene_store

    path = Path(path)
    uid, title, preview = scene_store.summary(path)
    previous = themes.get(uid)
    if previous and "scene" not in previous:
        raise ValueError(tr("Unsupported .atelier version."))
    folder = SKINS / uid
    folder.mkdir(parents=True, exist_ok=True)
    data = path.read_bytes()
    stem = hashlib.sha256(data).hexdigest()[:16]
    names = dict(scene=stem + ".atelier", preview=stem + ".png")
    for name, content in ((names["scene"], data), (names["preview"], preview)):
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as out:
            out.write(content)
        os.replace(out.name, folder / name)
    # A name chosen in the library wins over the project title.
    renamed = previous and previous["name"] != previous["title"]
    return uid, dict(name=previous["name"] if renamed else title, title=title, configs=[SCENE],
                     placements=dict(previous["placements"]) if previous else {},
                     style=dict(previous.get("style", {})) if previous else {}, **names)


def discard_scene(uid, theme, kept):
    """Remove the files of one version, except those shared with the version kept."""
    for key in ("scene", "preview"):
        if theme and not (kept and kept[key] == theme[key]):
            (SKINS / uid / theme[key]).unlink(missing_ok=True)
    if not kept:
        (SKINS / uid).rmdir()


def unit(uid, index):
    return f"conky-atelier-{uid}-{index}.service"


def run(*args, check=True):
    result = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=15)
    if check and result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip() or tr("The command failed."))
    return result.stdout.strip()


def active_units():
    if sandbox.ACTIVE:
        return sandbox.active()
    lines = run("systemctl", "--user", "list-units", "--type=service", "--state=active,activating",
                "--no-legend", "--plain", "conky-atelier-*.service").splitlines()
    return {line.split()[0] for line in lines if line.strip()}


def stop_unit(name):
    if sandbox.ACTIVE:
        sandbox.stop(name)
    elif name in active_units():
        run("systemctl", "--user", "stop", name)


def start_part(uid, theme, index):
    rel = theme["configs"][index]
    cfg = (studio.DASHBOARD if theme.get("design") else SKINS / uid) / rel
    args = [sandbox.CONKY, "--config", str(cfg)]
    env, notify = {}, False
    place = theme["placements"].get(rel)
    if theme.get("design") == studio.REACTOR or theme.get("scene"):
        if theme.get("scene"):
            cfg = SKINS / uid / theme["scene"]
            args = ["/usr/bin/python3", str(PLAYER), str(cfg)]
            env["CONKY_ATELIER_QUALITY"] = performance.selected(theme)
            if not theme.get("style", {}).get("clicks", True):
                env["CONKY_ATELIER_CLICKS"] = "0"
            env["CONKY_ATELIER_OPACITY"] = str(performance.opacity(theme))
        else:
            cfg = studio.RENDERER
            args = ["/usr/bin/python3", str(cfg)]
        notify = True  # wait for the first frame before the desktop is saved
        if place:
            env["CONKY_ATELIER_PLACEMENT"] = json.dumps(place)
        if screens.chosen(theme):
            env[screens.VARIABLE] = json.dumps(screens.chosen(theme))
    elif place:
        args += ["-a", place[0], "-x", str(place[1]), "-y", str(place[2])]
    session = ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "XDG_CURRENT_DESKTOP", "XDG_SESSION_TYPE")
    env.update((key, os.environ[key]) for key in session if key in os.environ)
    if theme.get("design"):
        env.update(studio.environment(theme))
    elif theme.get("bundled") or theme.get("scene"):
        env["CONKY_ATELIER_LANGUAGE"] = language.current
    performance.wake_x11()
    try:
        if sandbox.ACTIVE:
            sandbox.start(unit(uid, index), cfg.parent, env, args, notify)
        else:
            run("systemd-run", "--user", "--collect", "--quiet", "--expand-environment=no", "--property=ExitType=cgroup",
                "--unit", unit(uid, index), "--working-directory", str(cfg.parent),
                *(["--property=Type=notify", "--property=TimeoutStartSec=12"] if notify else []),
                *(f"--setenv={key}={value}" for key, value in env.items()), "--", *args)
    except RuntimeError as err:
        if notify:
            raise RuntimeError(tr("The 3D theme could not start.") + "\n" + str(err)) from err
        raise


def invocation_log(name):
    if sandbox.ACTIVE:
        return sandbox.log(name)
    invocation = run("systemctl", "--user", "show", "-p", "InvocationID", "--value", name, check=False)
    if not re.fullmatch(r"[a-f0-9]{32}", invocation):
        return ""
    return run("journalctl", "--user", f"_SYSTEMD_INVOCATION_ID={invocation}", "-o", "cat", "--no-pager", check=False)


def ensure_theme(uid, theme):
    existing = active_units()
    started = []
    try:
        for index, _ in enumerate(theme["configs"]):
            name = unit(uid, index)
            if name not in existing:
                start_part(uid, theme, index)
                started.append(name)
        if started:
            time.sleep(0.45)
            live = active_units()
            for name in started:
                if name not in live:
                    log = "\n".join(sandbox.log(name).splitlines()[-8:]) if sandbox.ACTIVE else run(
                        "journalctl", "--user", "-b", "-u", name, "-n", "8", "-o", "cat", "--no-pager", check=False)
                    raise RuntimeError(tr("Conky exited during startup.") + "\n" + log)
                errors = [line for line in invocation_log(name).splitlines()
                          if re.match(r"conky: (?:Syntax error .*while reading config file|llua_load:|"
                                      r"llua_do_call: .*execution failed)", line)]
                if errors:
                    raise RuntimeError(tr("Conky could not load the theme.") + "\n" + "\n".join(dict.fromkeys(errors)))
    except Exception:
        for name in started:
            stop_unit(name)
        raise


def frame_cost(uid):
    """Milliseconds per frame reported by a running scene, or None."""
    name = unit(uid, 0)
    status = sandbox.status(name) if sandbox.ACTIVE else run(
        "systemctl", "--user", "show", "-p", "StatusText", "--value", name, check=False)
    match = re.fullmatch(r"(\d+\.\d) ms per frame", status)
    return float(match[1]) if match else None


def stop_theme(uid, theme):
    for index in range(len(theme["configs"])):
        stop_unit(unit(uid, index))


def window_rect(uid, index):
    log = invocation_log(unit(uid, index))
    ids = re.findall(r"created window \((0x[0-9a-fA-F]+)\)", log)
    if not ids:
        raise ValueError(tr("Drag placement requires a running theme with an X11 window."))
    info = run("env", "LC_ALL=C", "xwininfo", "-id", ids[-1])
    return tuple(int(re.search(k + r":\s*(-?\d+)", info)[1])
                 for k in ("Absolute upper-left X", "Absolute upper-left Y", "Width", "Height"))
