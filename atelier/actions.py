"""What a click on an object of the desktop may do.

The list is closed: a project received from someone else can open an installed application or a folder, never run a
command, open an address or close the session without a question. An action is written "family:name"."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import language
import media
import sandbox
from language import tr

FOLDERS = {
    "home": ("Home folder", "HomeLocation"), "desktop": ("Desktop folder", "DesktopLocation"),
    "documents": ("Documents", "DocumentsLocation"), "pictures": ("Pictures", "PicturesLocation"),
    "music": ("Music", "MusicLocation"), "videos": ("Videos", "MoviesLocation"), "downloads": ("Downloads", "DownloadLocation"),
    "computer": ("Computer", "computer:///"), "trash": ("Trash", "trash:///"),
}
# The usual application of this computer: by the kind of file it opens, else the first one installed.
PROGRAMS = {
    "browser": ("Web browser", "x-scheme-handler/https"), "mail": ("Mail program", "x-scheme-handler/mailto"),
    "files": ("File manager", "inode/directory"), "editor": ("Text editor", "text/plain"),
    "player": ("Music player", "audio/mpeg"), "photos": ("Image viewer", "image/png"),
    "terminal": ("Terminal", ("org.gnome.Terminal", "org.gnome.Ptyxis", "org.gnome.Console", "org.kde.konsole", "xfce4-terminal",
                              "mate-terminal", "lxterminal", "tilix", "kitty", "Alacritty", "foot", "debian-xterm")),
    "calculator": ("Calculator", ("org.gnome.Calculator", "org.kde.kcalc", "mate-calc", "galculator", "xcalc")),
    "monitor": ("System monitor", ("org.gnome.SystemMonitor", "gnome-system-monitor", "gnome-system-monitor-kde", "org.kde.plasma-systemmonitor",
                                   "org.kde.ksysguard", "mate-system-monitor", "xfce4-taskmanager", "htop", "btop")),
    "settings": ("System settings", ("cinnamon-settings", "org.gnome.Settings", "systemsettings", "kdesystemsettings", "matecc",
                                     "xfce-settings-manager", "lxqt-config")),
    "printers": ("Printers", ("system-config-printer", "gnome-printers-panel", "kcm_printer_manager")),
}
MEDIA = {"play": ("Play or pause", "PlayPause"), "previous": ("Previous track", "Previous"), "next": ("Next track", "Next")}
VOLUME = {"up": "Louder", "down": "Quieter", "mute": "Mute or unmute"}
SESSION = {"lock": "Lock the screen", "logout": "Log out…", "shutdown": "Shut down…"}
FAMILIES = {"program": ("Usual application", {key: value[0] for key, value in PROGRAMS.items()}),
            "folder": ("Folder", {key: value[0] for key, value in FOLDERS.items()}),
            "media": ("Music", {key: value[0] for key, value in MEDIA.items()}),
            "volume": ("Sound", VOLUME), "session": ("Session", SESSION)}
APP = re.compile(r"app:[A-Za-z0-9_][A-Za-z0-9_.+-]{0,120}\.desktop")
STEP = 5  # percent of the volume
# How each desktop locks its screen, and how it asks before closing the session.
SESSIONS = {
    "lock": {"X-CINNAMON": ("cinnamon-screensaver-command", "--lock"), "MATE": ("mate-screensaver-command", "--lock"), "XFCE": ("xflock4",)},
    "logout": {"X-CINNAMON": ("cinnamon-session-quit", "--logout"), "GNOME": ("gnome-session-quit", "--logout"),
               "MATE": ("mate-session-save", "--logout-dialog"), "XFCE": ("xfce4-session-logout",)},
    "shutdown": {"X-CINNAMON": ("cinnamon-session-quit", "--power-off"), "GNOME": ("gnome-session-quit", "--power-off"),
                 "MATE": ("mate-session-save", "--shutdown-dialog"), "XFCE": ("xfce4-session-logout",)},
}
# Some desktops close after a countdown, or at once when their question is turned off. Atelier asks first, without a countdown.
CONFIRM = {"session:logout": ("Log out of this session?", "Log off"), "session:shutdown": ("Shut down this computer?", "Shut down")}
KDE = {"logout": "promptLogout", "shutdown": "promptShutDown"}


def valid(action):
    if not isinstance(action, str):
        return False
    family, _, name = action.partition(":")
    return not action or bool(APP.fullmatch(action)) or family in FAMILIES and name in FAMILIES[family][1]


def label(action):
    """The action in the language of the interface."""
    if not action:
        return tr("Nothing")
    family, _, name = action.partition(":")
    if family == "app":
        path = applications().get(name)
        title = entry(path).get("Name") if path else None
        return tr("Open {name}").format(name=title) if title else tr("{name} (not installed)").format(name=name.removesuffix(".desktop"))
    text = tr(FAMILIES[family][1][name])
    return tr("Open {name}").format(name=text) if family in ("program", "folder") else text


def folders():
    """Where applications are described, the most personal place first."""
    data = os.getenv("XDG_DATA_HOME") or str(Path.home() / ".local/share")
    system = (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    # The user services do not always receive the folders of Flatpak and Snap.
    more = [data + "/flatpak/exports/share", "/var/lib/flatpak/exports/share", "/var/lib/snapd/desktop"]
    return [Path(folder, "applications") for folder in dict.fromkeys((data, *system, *more)) if folder]


def applications():
    """The files that describe the installed applications, by identifier."""
    found = {}
    for folder in folders():
        for path in sorted(folder.rglob("*.desktop")):
            found.setdefault(str(path.relative_to(folder)).replace("/", "-"), path)
    return found


def entry(path):
    """The main fields of an application, with its name in the language of the interface."""
    values, inside = {}, False
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return {}
    for line in lines:
        if line.startswith("["):
            inside = line.strip() == "[Desktop Entry]"
        elif inside and "=" in line:
            key, _, value = line.partition("=")
            values.setdefault(key.strip(), value.strip())
    return {**values, "Name": values.get(f"Name[{language.current}]") or values.get("Name", "")}


def visible():
    """The applications a menu would show: identifier, name and icon."""
    desktop, found = set(os.getenv("XDG_CURRENT_DESKTOP", "").split(":")), []
    for key, path in applications().items():
        values = entry(path)
        only, never = (set(filter(None, values.get(name, "").split(";"))) for name in ("OnlyShowIn", "NotShowIn"))
        if (values.get("Type") == "Application" and values["Name"] and APP.fullmatch("app:" + key)
                and "true" not in (values.get("NoDisplay"), values.get("Hidden")) and not (only and not only & desktop or never & desktop)):
            found.append((key, values["Name"], values.get("Icon", "")))
    return sorted(found, key=lambda item: item[1].casefold())


def usual(kind):
    """The application this computer opens a kind of file with."""
    try:
        answer = subprocess.run(("gio", "mime", kind), capture_output=True, text=True, timeout=3, env={**os.environ, "LC_ALL": "C.UTF-8"})
    except (OSError, subprocess.TimeoutExpired):
        return None
    return next((word for word in answer.stdout.split() if word.endswith(".desktop")), None)


def program(name):
    choice, known = PROGRAMS[name][1], applications()
    keys = [usual(choice)] if isinstance(choice, str) else [key + ".desktop" for key in choice]
    return next((known[key] for key in keys if key in known), None)


def folder(name):
    place = FOLDERS[name][1]
    if ":" in place:
        return "file:///" if name == "computer" and "KDE" in os.getenv("XDG_CURRENT_DESKTOP", "") else place
    from PyQt6.QtCore import QStandardPaths, QUrl
    path = QStandardPaths.writableLocation(getattr(QStandardPaths.StandardLocation, place))
    return QUrl.fromLocalFile(path if Path(path).is_dir() else str(Path.home())).toString()


# How to ask each sound server whether it runs, then its louder, quieter and mute commands.
SOUND = (
    (("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"),
     dict(up=("wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", f"{STEP}%+"),
          down=("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{STEP}%-"), mute=("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"))),
    (("pactl", "get-default-sink"),
     dict(up=("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"+{STEP}%"), down=("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"-{STEP}%"),
          mute=("pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"))),
    (("amixer", "sget", "Master"),
     dict(up=("amixer", "-q", "-M", "sset", "Master", f"{STEP}%+"), down=("amixer", "-q", "-M", "sset", "Master", f"{STEP}%-"),
          mute=("amixer", "-q", "sset", "Master", "toggle"))),
)


def volume(name):
    """The command of the sound server that answers. An installed program does not prove that its server runs."""
    for question, commands in SOUND:
        try:
            if subprocess.run(question, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2).returncode == 0:
                return commands[name]
        except (OSError, subprocess.TimeoutExpired):
            continue
    return None


def session(name):
    """Lock the screen, or open the window in which the desktop asks for a confirmation."""
    desktops = os.getenv("XDG_CURRENT_DESKTOP", "").upper().split(":")
    if "KDE" in desktops and name in KDE:
        return ("gdbus", "call", "--session", "--dest", "org.kde.LogoutPrompt", "--object-path", "/LogoutPrompt",
                "--method", "org.kde.LogoutPrompt." + KDE[name])
    known = SESSIONS[name]
    found = next((known[desktop] for desktop in desktops if desktop in known and shutil.which(known[desktop][0])), None)
    return found or (("loginctl", "lock-session") if name == "lock" else None)


def command(action):
    """The program and the arguments of an action, or None when this computer cannot do it."""
    family, _, name = action.partition(":")
    if family == "folder":
        return ("gio", "open", folder(name))
    if family in ("app", "program"):
        path = applications().get(name) if family == "app" else program(name)
        return path and ("gio", "launch", str(path))
    return volume(name) if family == "volume" else session(name)


def start(arguments):
    """Start a program in a service of its own, so that it stays open when the theme changes."""
    keep = ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "XDG_CURRENT_DESKTOP", "XDG_SESSION_TYPE")
    return subprocess.Popen(("systemd-run", "--user", "--collect", "--quiet", "--expand-environment=no", "--property=ExitType=cgroup",
                             *(f"--setenv={key}={os.environ[key]}" for key in keep if key in os.environ), "--", *arguments),
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)


def run(action):
    """Do what the click asks. False when this computer cannot."""
    if not action or not valid(action):
        return False
    family, _, name = action.partition(":")
    if family == "media":
        return media.press(MEDIA[name][1])
    arguments = None if sandbox.ACTIVE else command(action)  # the Flatpak only reaches the music players
    if not arguments:
        print(f"Conky Atelier: {action} is not available on this computer", file=sys.stderr, flush=True)
        return False
    start(arguments)
    return True
