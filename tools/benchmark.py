"""Compare the renderers on the current X display. Windows appear for a few seconds each.

Nothing is activated: the theme library, the services and the settings are not used."""
import json
import os
from pathlib import Path
import re
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time

FRAMES = "ATELIER_BENCH_FRAMES"
CASES = (("Référence", None, None, False), ("Boréal", "classic", None, False),
         ("Reactor 24 FPS", "reactor", None, False), ("Studio fixe", "scene", "Still", False),
         ("Studio économique", "scene", "Economy", False), ("Studio équilibré", "scene", "Balanced", False),
         ("Studio fluide", "scene", "Smooth", False), ("Studio ultra", "scene", "Ultra", False),
         ("Studio équilibré, limite batterie", "scene", "Balanced", True))


def child(kind, limited, *args):
    """Run a real renderer and count the frames it draws."""
    import studio
    studio.power_source = lambda root=None: "battery" if limited == "1" else "ac"
    out = os.open(os.environ[FRAMES], os.O_WRONLY | os.O_CREAT)
    count = 0

    def drawn():
        nonlocal count
        count += 1
        os.pwrite(out, count.to_bytes(8, "little"), 0)

    if kind == "reactor":
        import reactor as module
        base, name = module.Reactor, "Reactor"
    else:
        import scene_player as module
        base, name = module.Canvas, "Canvas"

    class Counted(base):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.quickWindow().afterRendering.connect(drawn)

    setattr(module, name, Counted)
    sys.argv = [name, *args]
    return module.main()


def battery():
    for supply in Path("/sys/class/power_supply").glob("*"):
        try:
            if (supply / "type").read_text().strip() == "Battery" and (supply / "present").read_text().strip() == "1":
                return supply
        except OSError:
            continue


def watts(supply):
    try:
        if supply is None or (supply / "status").read_text().strip() != "Discharging":
            return None
        if (supply / "power_now").exists():
            return int((supply / "power_now").read_text()) / 1e6
        return int((supply / "current_now").read_text()) * int((supply / "voltage_now").read_text()) / 1e12
    except (OSError, ValueError):
        return None


def ticks(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return int(fields[11]) + int(fields[12])


def gpu(pid):
    """Nanoseconds spent on the render engine, for drivers that publish them."""
    clients = {}
    for info in Path(f"/proc/{pid}/fdinfo").iterdir():
        try:
            text = info.read_text()
        except OSError:
            continue
        client = re.search(r"^drm-client-id:\s*(\d+)", text, re.M)
        busy = re.search(r"^drm-engine-(?:render|gfx):\s*(\d+)", text, re.M)
        if client and busy:
            clients[client[1]] = int(busy[1])
    return sum(clients.values()) if clients else None


def measure(name, kind, quality, limited, scene, seconds, work):
    import studio
    supply = battery()
    process = ready = None
    row = dict(name=name)
    counter = work / "frames"
    counter.write_bytes(bytes(8))
    env = dict(os.environ, **{FRAMES: str(counter)}, CONKY_ATELIER_PLACEMENT='["top_left", 40, 60]')
    try:
        start = time.monotonic()
        if kind == "classic":
            env.update(studio.environment(dict(design="Boréal", style=studio.defaults("Boréal"))))
            process = subprocess.Popen(["/usr/bin/conky", "--config", str(studio.DASHBOARD / "conky.conf"),
                                        "-a", "top_left", "-x", "40", "-y", "60"], env=env,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            for line in process.stderr:
                if "created window" in line:
                    break
        elif kind:
            address = work / "notify"
            address.unlink(missing_ok=True)
            ready = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            ready.bind(str(address))
            ready.settimeout(12)
            env["NOTIFY_SOCKET"] = str(address)
            if kind == "reactor":
                env.update(studio.environment(dict(design=studio.REACTOR, style=studio.defaults(studio.REACTOR))))
            else:
                env["CONKY_ATELIER_QUALITY"] = quality
            process = subprocess.Popen([sys.executable, __file__, "--child", kind, str(int(limited)),
                                        *([str(scene)] if kind == "scene" else [])], env=env)
            status = ready.recv(256).decode()
            cost = re.search(r"STATUS=([\d.]+)", status)
            if cost:
                row["frame_ms"] = float(cost[1])
        if process:
            row["start_s"] = round(time.monotonic() - start, 2)
        time.sleep(1.5)
        begin, cpu, busy = time.monotonic(), 0, None
        frames = int.from_bytes(counter.read_bytes(), "little")
        if process:
            cpu, busy = ticks(process.pid), gpu(process.pid)
        power = []
        while time.monotonic() - begin < seconds:
            power.append(watts(supply))
            time.sleep(0.5)
        elapsed = time.monotonic() - begin
        if process:
            if process.poll() is not None:
                raise RuntimeError(f"{name} · arrêt inattendu")
            row["cpu"] = round(100 * (ticks(process.pid) - cpu) / os.sysconf("SC_CLK_TCK") / elapsed, 1)
            if busy is not None:
                row["gpu"] = round((gpu(process.pid) - busy) / 1e7 / elapsed, 1)
            pss = re.search(r"^Pss:\s+(\d+)", Path(f"/proc/{process.pid}/smaps_rollup").read_text(), re.M)
            row["memory_mib"] = round(int(pss[1]) / 1024)
        if kind in ("reactor", "scene"):
            row["fps"] = round((int.from_bytes(counter.read_bytes(), "little") - frames) / elapsed, 1)
        power = [value for value in power if value]
        if power:
            row["watts"] = round(statistics.mean(power), 1)
    finally:
        if process:
            process.terminate()
            try:
                process.wait(5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if ready:
            ready.close()
    return row


def main(out, scene, seconds):
    import studio
    from PyQt6.QtCore import QCoreApplication
    app = QCoreApplication([])
    renderer = ""
    if shutil.which("glxinfo"):
        text = subprocess.run(["glxinfo", "-B"], capture_output=True, text=True).stdout
        renderer = next((line.split(":", 1)[1].strip() for line in text.splitlines() if "renderer string" in line), "")
    print("Moteur OpenGL ·", renderer or "inconnu", "· alimentation ·", studio.power_source() or "inconnue")
    rows = []
    with tempfile.TemporaryDirectory(prefix="atelier-bench-") as folder:
        for case in CASES:
            row = measure(*case, scene, seconds, Path(folder))
            rows.append(row)
            texts = [f"{row[key]} {unit}" for key, unit in (
                ("start_s", "s au démarrage"), ("fps", "images/s"), ("frame_ms", "ms par image"), ("cpu", "% CPU"),
                ("gpu", "% GPU"), ("memory_mib", "Mio"), ("watts", "W au total")) if key in row]
            print(f"{row['name']} ·", " · ".join(texts) or "sans mesure", flush=True)
    result = dict(renderer=renderer, power=studio.power_source(), seconds=seconds, rows=rows)
    Path(out, "benchmark.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    del app


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        sys.exit(child(*sys.argv[2:]))
    main(sys.argv[1], Path(sys.argv[2]), float(sys.argv[3]))
