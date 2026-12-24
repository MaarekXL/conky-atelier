"""Keep themes running inside Flatpak, where the systemd user services are out of reach.

A small keeper process starts each theme, holds its log and answers on a socket. Two launches
of the application get separate sandboxes that share this folder, but not their processes."""

import ctypes
import os
import selectors
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ACTIVE = Path("/.flatpak-info").is_file()
CONKY = "/app/bin/conky" if ACTIVE else "/usr/bin/conky"
PREFIX, SUFFIX = "conky-atelier-", ".service"
START_SECONDS, STOP_SECONDS = 12, 5
# A theme shows no dialog. The desktop portal may be slow while the session opens.
THEME = {"QT_QPA_PLATFORMTHEME": "generic"}
LOG_HEAD, LOG_TAIL = 16384, 49152  # the first lines hold the window number


def runtime():
    """The folder shared by every launch of the application in this session."""
    folder = Path(os.environ["XDG_RUNTIME_DIR"])
    return folder / "app" / os.environ["FLATPAK_ID"] if ACTIVE else folder


def address(name):
    # A socket path is limited to 107 bytes.
    return runtime() / (name.removeprefix(PREFIX).removesuffix(SUFFIX) + ".unit")


def ask(path, request, seconds=STOP_SECONDS + 3):
    """The answer of a keeper, or None when the theme is not running."""
    with socket.socket(socket.AF_UNIX) as link:
        link.settimeout(seconds)
        try:
            link.connect(str(path))
        except (FileNotFoundError, ConnectionRefusedError):
            return None
        try:
            link.sendall(request.encode())
            return b"".join(iter(lambda: link.recv(65536), b"")).decode(errors="replace")
        except (BrokenPipeError, ConnectionResetError):
            return None  # it has just ended


def active():
    return {PREFIX + path.stem + SUFFIX for path in runtime().glob("*.unit") if ask(path, "status") is not None}


def stop(name):
    ask(address(name), "stop")


def status(name):
    return ask(address(name), "status") or ""


def log(name):
    path = address(name)
    text = ask(path, "log")
    if text is None:
        try:
            text = path.with_suffix(".log").read_text(errors="replace")
        except OSError:
            text = ""
    return text


def start(name, folder, env, command, notify):
    """Start a theme. With notify, wait for its first frame."""
    keeper = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), str(address(name)), str(int(notify)), *command],
                              cwd=folder, env={**os.environ, **THEME, **env}, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, start_new_session=True)
    with keeper.stdout:
        answer = keeper.stdout.read()
    if answer != b"ready":
        keeper.wait(STOP_SECONDS)
        raise RuntimeError(answer.decode(errors="replace").strip() or "The theme ended during startup")


class Keeper:
    def __init__(self, path, notify, command):
        self.path, self.head, self.tail = Path(path), b"", b""
        self.state, self.waiting, self.ending, self.deadline = "", [], False, None
        self.failed = False
        # Processes that a theme detaches come back here instead of being lost.
        ctypes.CDLL(None).prctl(36, 1, 0, 0, 0)
        self.wait = selectors.DefaultSelector()
        self.path.with_suffix(".log").unlink(missing_ok=True)
        self.path.unlink(missing_ok=True)
        self.server = socket.socket(socket.AF_UNIX)
        self.server.bind(str(path))
        self.server.listen()
        self.wait.register(self.server, selectors.EVENT_READ, self.answer)
        wake, self.waker = os.pipe()
        for end in (wake, self.waker):
            os.set_blocking(end, False)
        signal.set_wakeup_fd(self.waker)
        signal.signal(signal.SIGCHLD, lambda *_: None)
        signal.signal(signal.SIGTERM, lambda *_: self.end())
        self.wait.register(wake, selectors.EVENT_READ, lambda: os.read(wake, 512))
        env = dict(os.environ)
        self.ready = None
        if notify:
            self.ready = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            place = f"\0{self.path}.{os.getpid()}"
            self.ready.bind(place)
            env["NOTIFY_SOCKET"] = "@" + place[1:]
            self.wait.register(self.ready, selectors.EVENT_READ, self.notified)
            self.deadline = time.monotonic() + START_SECONDS
        self.output, side = os.pipe()
        self.wait.register(self.output, selectors.EVENT_READ, self.record)
        try:
            subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=side, stderr=side)
        except OSError as err:
            os.write(side, str(err).encode())
            self.deadline = time.monotonic()  # reported as a failed start
        else:
            if not notify:
                self.report("ready")
        os.close(side)

    @staticmethod
    def report(text):
        """One answer to the application that started the theme."""
        try:
            os.write(1, text.encode())
        except OSError:
            pass
        with open(os.devnull, "wb") as nothing:
            os.dup2(nothing.fileno(), 1)

    def record(self):
        data = os.read(self.output, 65536)
        if not data:
            self.wait.unregister(self.output)
        room = LOG_HEAD - len(self.head)
        self.head += data[:room]
        self.tail = (self.tail + data[room:])[-LOG_TAIL:]

    def text(self):
        return self.head + self.tail

    def notified(self):
        state = dict(line.partition("=")[::2] for line in self.ready.recv(512).decode().splitlines())
        self.state = state.get("STATUS", self.state)
        if state.get("READY") == "1" and self.ready_pending():
            self.deadline = None
            self.report("ready")

    def ready_pending(self):
        return self.deadline is not None and not self.ending

    def answer(self):
        link, _ = self.server.accept()
        link.settimeout(2)
        try:
            request = link.recv(16)
            if request == b"stop":
                self.waiting.append(link)  # closed once everything has ended
                self.end()
                return
            link.sendall(self.text() if request == b"log" else self.state.encode())
        except OSError:
            pass
        link.close()

    def descendants(self):
        parents = {}
        for folder in Path("/proc").glob("[0-9]*"):
            try:
                parents[int(folder.name)] = int((folder / "stat").read_text(errors="replace").rpartition(")")[2].split()[1])
            except (OSError, IndexError):
                continue
        family = {os.getpid()}
        while True:
            more = {pid for pid, parent in parents.items() if parent in family} - family
            if not more:
                return family - {os.getpid()}
            family |= more

    def kill(self, number):
        for pid in self.descendants():
            try:
                os.kill(pid, number)
            except ProcessLookupError:
                pass

    def end(self):
        if not self.ending:
            self.failed = self.deadline is not None
            self.ending, self.deadline = True, time.monotonic() + STOP_SECONDS
            self.kill(signal.SIGTERM)

    def run(self):
        while True:
            try:
                while os.waitpid(-1, os.WNOHANG)[0]:
                    pass
            except ChildProcessError:
                break
            left = None if self.deadline is None else self.deadline - time.monotonic()
            if left is not None and left <= 0:
                if self.ending:
                    self.kill(signal.SIGKILL)
                    self.deadline = time.monotonic() + 1
                else:
                    self.end()
                continue
            for key, _ in self.wait.select(left):
                key.data()
        os.set_blocking(self.output, False)
        try:
            while self.output in self.wait.get_map() and self.wait.get_map():
                self.record()
        except (BlockingIOError, KeyError):
            pass
        if not self.ending:  # nobody asked for this end, keep the reason
            self.path.with_suffix(".log").write_bytes(self.text())
        if self.failed or self.ready_pending():
            self.report(self.text()[-2000:].decode(errors="replace") or "The theme ended before its first frame")
        self.path.unlink(missing_ok=True)
        for link in self.waiting:
            link.close()


if __name__ == "__main__":
    Keeper(sys.argv[1], sys.argv[2] == "1", sys.argv[3:]).run()
