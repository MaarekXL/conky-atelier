"""Development commands for Conky Atelier. Keep this launcher independent of Qt."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
PYTHON = "/usr/bin/python3"
INSTALLED = Path("/usr/share/conky-atelier")
PLAN = ROOT / "docs/plan-1.3.md"
# What a package must prove before a release. A missing suite is a failed check.
DOMAINS = {"Import": ("test_models", "test_regressions", "test_community"),
           "Rendu": ("test_reactor", "test_performance", "test_desktop_scene", "test_wayland"),
           "Sauvegarde": ("test_portable", "test_visual_editor", "test_motion"),
           "Compatibilité": ("test_upgrade", "test_transfer")}
XVFB = ["xvfb-run", "-a", "-s", "-screen 0 1280x1024x24 -nolisten tcp"]
ALL = "test_*.py"


def version():
    return re.search(r"^Version: (\S+)", (ROOT / "packaging/control").read_text(), re.M)[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.PIPE).decode(
        "utf-8", "surrogateescape").rstrip("\n")


def changes(base):
    if not (ROOT / ".git").exists() or not shutil.which("git"):
        if base:
            raise ValueError("--base nécessite un dépôt Git.")
        return "hors Git", None
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    start = "HEAD"
    if base:
        ref = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}")
        start = git("merge-base", "HEAD", ref)
    tracked = git("diff", "--no-renames", "--name-only", "-z", start, "--")
    others = git("ls-files", "-z", "--others", "--exclude-standard")
    return branch, sorted(set((tracked + others).split("\0")) - {""})


def select(files):
    """Use a narrow suite only for changes with a known test boundary."""
    patterns = set()
    for path in files or []:
        if path in {"atelier/Reactor.qml", "atelier/plasma.vert", "atelier/plasma.frag",
                    "atelier/reactor.py"}:
            patterns.update(("test_performance.py", "test_reactor.py", "test_screens.py", "test_wayland.py"))
        elif path in {"atelier/wayland.py", "atelier/Layer.qml"}:
            patterns.add("test_wayland.py")
        elif path in {"atelier/Studio.qml", "atelier/Veil.qml", "atelier/veil.frag", "atelier/Widgets.js", "atelier/effect.vert", "atelier/glass.frag",
                      "atelier/hologram.frag", "atelier/energy.frag", "atelier/lava.frag",
                      "atelier/shader.vert", "atelier/shader.frag"}:
            patterns.update(("test_dashboard.py", "test_effects.py", "test_fading.py", "test_moving.py", "test_performance.py", "test_shaders.py",
                             "test_studio_2d.py", "test_styles.py", "test_visual_editor.py"))
        elif path in {"atelier/scene_player.py", "atelier/clicks.py", "atelier/actions.py", "atelier/click_dialog.py"}:
            patterns.update(("test_clicks.py", "test_desktop_scene.py", "test_screens.py", "test_wayland.py"))
        elif path in {"atelier/screens.py", "atelier/placement.py"}:
            patterns.update(("test_desktop_scene.py", "test_reactor.py", "test_screens.py", "test_wayland.py"))
        elif path == "atelier/performance.py":
            patterns.update(("test_desktop_scene.py", "test_performance.py", "test_reactor.py"))
        elif path in {"atelier/scene_actions.py", "atelier/visual_editor.py", "atelier/scene_canvas.py", "atelier/scene_store.py",
                      "atelier/motion.py", "atelier/motion_panel.py", "atelier/metrics.py",
                      "atelier/metric_picker.py", "atelier/nvidia.py", "atelier/blocks.py", "atelier/assistant.py",
                      "atelier/templates.py", "atelier/templates_retro.py", "atelier/templates_styles.py",
                      "atelier/templates_windows.py", "atelier/templates_pixel.py", "atelier/templates_anime.py",
                      "atelier/kit.py", "atelier/desk.py", "atelier/layers.py", "atelier/fading.py", "atelier/fold.py",
                      "atelier/rules.py", "atelier/elements.py",
                      "atelier/weather.py", "atelier/weather_dialog.py", "atelier/media.py", "atelier/online.py", "atelier/background.py",
                      "atelier/drivers.py", "atelier/drm.py", "atelier/google_fonts.py", "atelier/font_dialog.py",
                      "atelier/gallery.py", "atelier/forms.py", "atelier/community.py", "atelier/pictures.py", "atelier/wallpaper.py"}:
            patterns.update(("test_clicks.py", "test_community.py", "test_dashboard.py", "test_desktop_scene.py", "test_effects.py", "test_fading.py",
                             "test_fonts.py", "test_gallery.py", "test_keyframes.py", "test_motion.py", "test_moving.py", "test_performance.py",
                             "test_shaders.py", "test_studio_2d.py", "test_styles.py", "test_visual_editor.py", "test_wallpaper.py",
                             "test_weather.py"))
        elif path in {"atelier/Pixel.ttf", "tools/pixel_font.py"}:
            patterns.add("test_shaders.py")
        elif path in {"atelier/ModelView.qml", "atelier/model_import.py", "atelier/model_viewer.py"}:
            patterns.update(("test_models.py", "test_portable.py", "test_visual_editor.py"))
        elif path in {"atelier/project_dialog.py", "atelier/portable.py"}:
            patterns.update(("test_portable.py", "test_visual_editor.py"))
        elif path in {"conky.conf", "dashboard.lua", "materiel.lua"}:
            patterns.add("test_studio.py")
        elif re.fullmatch(r"tests/test_\w+\.py", path) and (ROOT / path).is_file():
            patterns.add(Path(path).name)
        elif path.startswith("docs/") and path.endswith(".md"):
            patterns.add("test_language.py")
        elif not path.endswith(".md"):
            return [ALL]
        if path.startswith("atelier/") and path.endswith(".py"):
            patterns.add("test_language.py")  # every window text needs its translation
    return sorted(patterns) or [ALL]


def coverage(suites):
    missing = [name for names in DOMAINS.values() for name in names if not suites.get(name)]
    if missing:
        raise ValueError("Contrôle incomplet · suites absentes · " + ", ".join(missing))
    return {domain: sum(suites[name] for name in names) for domain, names in DOMAINS.items()}


def fingerprint():
    digest = hashlib.sha256()
    for folder in ("atelier", "tests", "packaging", "tools", ".github", "."):
        paths = ROOT.iterdir() if folder == "." else (ROOT / folder).rglob("*")
        for path in sorted(paths):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                digest.update(os.fsencode(path.relative_to(ROOT)) + b"\0")
                digest.update(bytes([bool(path.stat().st_mode & 0o111)]))
                digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def bench(args):
    """Real display and GPU, private folders. Nothing is activated on the desktop."""
    if not os.environ.get("DISPLAY"):
        raise ValueError("bench nécessite une session X11.")
    app = INSTALLED if args.installed else ROOT / "atelier"
    out = args.out.resolve() / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ") + "-bench")
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="atelier-") as work:
        env = environment(Path(work), app)
        scene = args.scene.resolve() if args.scene else Path(work) / "Ventilateur.atelier"
        if not args.scene:
            log = out / "scene.log"
            code = execute([*XVFB, PYTHON, "tools/capture.py", "--scene", str(scene)], env, log, 60)
            if code:
                raise ValueError(f"Scène de mesure en échec · {log}")
        del env["LIBGL_ALWAYS_SOFTWARE"]
        env["DISPLAY"] = os.environ["DISPLAY"]
        env["XAUTHORITY"] = os.environ.get("XAUTHORITY", str(Path.home() / ".Xauthority"))
        print("Des fenêtres vont s’afficher en haut à gauche. Laissez la session au repos pendant la mesure.", flush=True)
        subprocess.run([PYTHON, str(ROOT / "tools/benchmark.py"), str(out), str(scene), str(args.seconds)],
                       env=env, check=True, stderr=None)
    print("Rapport ·", out / "benchmark.json")


def context(args):
    branch, files = changes(args.base)
    print(f"Conky Atelier {version()} · {branch}")
    if files is not None:
        print("Changements" if files else "Arbre propre", *files, sep="\n  ")
    print("Sélection pour test --changed ·", ", ".join(select(files)))
    tasks = re.findall(r"^- \[([ xX])\] (.+)$", PLAN.read_text(), re.M)
    todo = [task for flag, task in tasks if flag == " "]
    print(f"Plan 1.3 · {len(tasks)-len(todo)}/{len(tasks)} cases cochées · docs/plan-1.3.md")
    for item in todo[:3]:
        print("  ☐", item)
    current = fingerprint()
    for command in ("check", "test", "render"):
        report = max(args.out.glob(f"*-{command}/report.json"), default=None)
        if report:
            data = json.loads(report.read_text())
            stale = " · sources modifiées depuis" if data["fingerprint"] != current else ""
            tests = data.get("tests", {})
            count = f" · {tests['count']} tests" if tests else ""
            print(f"{command} · {data['status']}{count}{stale} · {report}")
            for item in tests.get("problems", [])[:3]:
                print("  ↳", item)


def environment(home, app):
    env = dict(PATH="/usr/bin:/bin", LANG="C.UTF-8", HOME=str(home), PYTHONPATH=str(app),
               PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", ATELIER_HARNESS="1", QT_QPA_PLATFORM="xcb",
               LIBGL_ALWAYS_SOFTWARE="1", DBUS_SESSION_BUS_ADDRESS=f"unix:path={home}/no-bus")
    for name in ("XDG_RUNTIME_DIR", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME",
                 "XDG_STATE_HOME", "TMPDIR"):
        folder = home / name
        folder.mkdir(mode=0o700)
        env[name] = str(folder)
    if os.environ.get("ATELIER_WAYLAND"):
        env["ATELIER_WAYLAND"] = "1"  # the Wayland desktops must be tested
    return env


def doctor():
    missing = []
    for name in ("xvfb-run", "Xvfb", "xauth", "conky", "dpkg-deb"):
        if not shutil.which(name, path="/usr/bin:/bin"):
            missing.append(name)
    with tempfile.TemporaryDirectory() as home:
        result = subprocess.run([PYTHON, "-c", "from PyQt6 import QtWidgets, QtQuick3D, QtTest"],
                                env=environment(Path(home), ROOT / "atelier"))
        if result.returncode:
            missing.append("PyQt6 / QtQuick3D / QtTest")
        else:
            from PyQt6.QtCore import QLibraryInfo
            paths = QLibraryInfo.LibraryPath
            qml = Path(QLibraryInfo.path(paths.QmlImportsPath))
            plugins = Path(QLibraryInfo.path(paths.PluginsPath))
            if not (qml / "QtQuick3D/AssetUtils/qmldir").is_file():
                missing.append("qml6-module-qtquick3d-assetutils")
            if not (plugins / "assetimporters/libassimp.so").is_file():
                missing.append("qt6-quick3d-assetimporters-plugin")
    print("Docker (facultatif pour les tests locaux) ·", shutil.which("docker") or "absent")
    if missing:
        raise ValueError("Dépendances manquantes · " + ", ".join(missing))
    print("Outils locaux et imports Qt disponibles. Lancez ./harness check pour tester le rendu.")


def execute(argv, env, log, timeout):
    with log.open("wb") as stream:
        process = subprocess.Popen(argv, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        try:
            return process.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            raise


def run(args):
    branch, files = changes(getattr(args, "base", None))
    command = args.command
    patterns = select(files) if getattr(args, "changed", False) else [ALL]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    out = args.out.resolve() / f"{stamp}-{command}"
    out.mkdir(parents=True)
    data = dict(command=command, branch=branch, version=version(), fingerprint=fingerprint(),
                changes=files, status="running", steps=[])
    report = out / "report.json"

    def save():
        tmp = report.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n")
        tmp.replace(report)

    def step(name, argv, env):
        print(f"→ {name}", flush=True)
        log = out / (name + ".log")
        start = time.monotonic()
        entry = dict(name=name, log=log.name, status="failed")
        data["steps"].append(entry)
        try:
            code = execute(argv, env, log, args.timeout)
            entry["exit"] = code
        finally:
            entry["seconds"] = round(time.monotonic() - start, 2)
            if log.exists():
                lines = log.read_text(errors="replace").splitlines()
                if lines:
                    print("\n".join(lines[-4:] if name == "tests" and entry.get("exit") == 0 else lines[-50:]))
        if code:
            raise ValueError(f"{name} en échec · {log}")
        entry["status"] = "passed"

    save()
    try:
        with tempfile.TemporaryDirectory(prefix="atelier-") as work:
            home = Path(work)
            app = ROOT / "atelier"
            if command == "check":
                app = home / "deb/usr/share/conky-atelier"
            elif command == "installed":
                app = INSTALLED
            env = environment(home, app)
            if command == "check":
                packages = home / "packages"
                step("build", ["./packaging/build-deb.sh", str(packages)], env)
                deb = packages / f"conky-atelier_{version()}_all.deb"
                step("extract", ["dpkg-deb", "-x", str(deb), str(home / "deb")], env)
                data["deb_sha256"] = hashlib.sha256(deb.read_bytes()).hexdigest()
            if not (app / "app.py").is_file():
                raise ValueError(f"Application absente · {app}")
            if command != "render":
                data.update(patterns=patterns, filter=getattr(args, "filter", ""))
                print("Tests ·", *patterns, data["filter"])
                step("tests", [*XVFB, PYTHON, "tools/run_tests.py", str(out),
                               data["filter"], *patterns], env)
                if not (out / "tests.json").exists():
                    raise ValueError("Résultats de tests absents.")
                if command != "test":
                    data["domains"] = coverage(json.loads((out / "tests.json").read_text())["suites"])
            if command != "test":
                step("render", [*XVFB, PYTHON, "tools/capture.py", str(out)], env)
                data["images"] = sorted(p.name for p in out.glob("*.png"))
                data["projects"] = sorted(p.name for p in out.glob("*.atelier"))
                required = {"Éditeur.png", "Bibliothèque.png", "Modèles 3D.png",
                            "Export Atelier.png", "Import Atelier.png", "Projet Atelier.png",
                            "Studio 3D.png", "Studio Turbine.png", "Test bureau.png",
                            "Studio Animation.png", "Studio Exemple.png", "Studio Qualité.png", "Qualité.png",
                            "Mesures.png", "Assistant Tiles.png", "Assistant Column.png",
                            "Assistant Banner.png", "Assistant Minimal.png", "Galerie.png"}
                projects = {"Turbine.atelier", "Orbite.atelier", "Turbine-Studio.atelier",
                            "Ventilateur.atelier", "Exemple.atelier"}
                if not required.issubset(data["images"]) or not projects.issubset(data["projects"]):
                    raise ValueError("Captures incomplètes.")
        if data["fingerprint"] != fingerprint():
            raise ValueError("Fichiers modifiés pendant le contrôle, relancez-le.")
        data["status"] = "passed"
    except BaseException as exc:
        data.update(status="failed", error=str(exc) or type(exc).__name__)
        raise
    finally:
        if (out / "tests.json").exists():
            data["tests"] = json.loads((out / "tests.json").read_text())
        save()
        print("Rapport ·", report, flush=True)


def main():
    parser = argparse.ArgumentParser(prog="./harness", description="Développement et validation de Conky Atelier")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("doctor", help="vérifier les outils locaux")
    models = commands.add_parser("fixtures", help="générer des exemples GLB et glTF")
    models.add_argument("--out", type=Path, default=ROOT / ".harness")
    bench_cmd = commands.add_parser("bench", help="mesurer les moteurs sur l'écran et le GPU réels")
    bench_cmd.add_argument("--out", type=Path, default=ROOT / ".harness")
    bench_cmd.add_argument("--scene", type=Path, help="projet .atelier à mesurer, le ventilateur par défaut")
    bench_cmd.add_argument("--seconds", type=float, default=6, help="durée de mesure par moteur")
    bench_cmd.add_argument("--installed", action="store_true", help="mesurer le paquet installé")
    for name, help_text in (("context", "reprendre le travail"), ("test", "tester les sources"),
                            ("render", "capturer les thèmes et l'éditeur"),
                            ("check", "construire, extraire, tester et capturer le paquet"),
                            ("installed", "tester le paquet installé dans le conteneur CI")):
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("--out", type=Path, default=ROOT / ".harness")
        if name in ("context", "test"):
            cmd.add_argument("--base", help="inclure les commits depuis la divergence avec cette ref")
        if name != "context":
            cmd.add_argument("--timeout", type=int, default=300, help="secondes par étape")
        if name == "test":
            scope = cmd.add_mutually_exclusive_group()
            scope.add_argument("--changed", action="store_true", help="cibler les modifications")
            scope.add_argument("-k", dest="filter", default="", help="fragment du nom de test")
    args = parser.parse_args(sys.argv[1:] or ["context"])
    if args.command == "context":
        context(args)
    elif args.command == "fixtures":
        sys.path.insert(0, str(ROOT / "tools"))
        from model_fixtures import fixtures
        print(fixtures(args.out.resolve()))
    elif args.command == "doctor":
        doctor()
    elif args.command == "bench":
        bench(args)
    else:
        if args.timeout <= 0:
            parser.error("--timeout doit être positif")
        run(args)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as err:
        sys.exit(err.stderr.decode(errors="replace") if err.stderr else str(err))
    except (OSError, ValueError, subprocess.TimeoutExpired) as err:
        sys.exit(str(err))
