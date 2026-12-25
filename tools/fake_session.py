#!/usr/bin/python3
"""Stand-in for systemd-run, systemctl and journalctl on the virtual desktop.

Services are real processes, so tests can count the windows left on screen."""
import hashlib
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

UNITS = Path(os.environ["ATELIER_FAKE_UNITS"])
COMMANDS = ("systemd-run", "systemctl", "journalctl")


def install(folder):
    for name in COMMANDS:
        (folder / name).symlink_to(Path(__file__).resolve())


def alive(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return False


def running():
    return {path.stem: int(path.read_text()) for path in UNITS.glob("*.pid") if alive(path.read_text())}


def start(args):
    split = args.index("--")
    options, command = args[:split], args[split + 1:]
    name = options[options.index("--unit") + 1]
    env = dict(os.environ)
    env.update(o.removeprefix("--setenv=").split("=", 1) for o in options if o.startswith("--setenv="))
    ready = None
    if "--property=Type=notify" in options:
        address = UNITS / (name + ".sock")
        address.unlink(missing_ok=True)
        ready = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        ready.bind(str(address))
        ready.settimeout(0.1)
        env["NOTIFY_SOCKET"] = str(address)
    with (UNITS / (name + ".log")).open("wb") as log:
        process = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                   cwd=options[options.index("--working-directory") + 1], start_new_session=True)
    (UNITS / (name + ".pid")).write_text(str(process.pid))
    deadline = time.monotonic() + 12
    while ready:
        try:
            state = dict(line.split("=", 1) for line in ready.recv(256).decode().splitlines())
            if state.get("READY") == "1":
                (UNITS / (name + ".status")).write_text(state.get("STATUS", ""))
                return 0
        except TimeoutError:
            if process.poll() is not None or time.monotonic() > deadline:
                process.kill()
                print("Job failed for " + name, file=sys.stderr)
                return 1
    return 0


def stop(name):
    pid = running().get(name.removesuffix(".service"))
    if pid:
        os.kill(pid, signal.SIGTERM)
        deadline = time.monotonic() + 5
        while alive(pid):
            if time.monotonic() > deadline:
                os.kill(pid, signal.SIGKILL)
                sys.exit("Service killed after its stop timeout")
            time.sleep(0.02)


def main(command, args):
    if command == "systemd-run" and "--unit" not in args:
        with (UNITS / "clicks.log").open("a") as log:  # an application opened by a click is only written down
            print(*args[args.index("--") + 1:], file=log)
    elif command == "systemd-run":
        name = args.index("--unit") + 1
        args[name] = args[name].removesuffix(".service")
        return start(args)
    elif command == "systemctl":
        if "list-units" in args:
            print("\n".join(name + ".service loaded active running" for name in running()))
        elif "stop" in args:
            stop(args[-1])
        elif "StatusText" in args:
            status = UNITS / (args[-1].removesuffix(".service") + ".status")
            print(status.read_text() if status.exists() else "")
        elif "show" in args:
            print(hashlib.md5(args[-1].removesuffix(".service").encode()).hexdigest())
    else:
        for path in UNITS.glob("*.log"):
            if any(hashlib.md5(path.stem.encode()).hexdigest() in arg or path.stem in arg for arg in args):
                print(path.read_text(errors="replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[0]).name, sys.argv[1:]))
