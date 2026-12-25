"""What the music or video player shows about itself on the session bus (MPRIS)."""

PREFIX = "org.mpris.MediaPlayer2."
PATH, PLAYER = "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player"


def bus():
    from PyQt6.QtDBus import QDBusConnection
    return QDBusConnection.sessionBus()


def ask(session, service, path, interface, method, *arguments):
    from PyQt6.QtDBus import QDBus, QDBusMessage
    call = QDBusMessage.createMethodCall(service, path, interface, method)
    call.setArguments(list(arguments))
    answer = session.call(call, QDBus.CallMode.Block, 300)
    return answer.arguments()[0] if answer.type() == QDBusMessage.MessageType.ReplyMessage else None


def describe(state):
    """Title, artist and progress from the properties of a player."""
    data = state.get("Metadata") or {}
    artist, length = data.get("xesam:artist") or "", data.get("mpris:length") or 0
    return dict(title=str(data.get("xesam:title") or ""),
                artist=artist if isinstance(artist, str) else ", ".join(map(str, artist)),
                progress=max(0.0, min(100.0, 100 * (state.get("Position") or 0) / length)) if length > 0 else None,
                playing=float(state.get("PlaybackStatus") == "Playing"))


def current():
    """The player that plays, else the first paused one. None without a player."""
    session, paused = bus(), None
    names = ask(session, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames") or []
    for name in sorted(name for name in names if name.startswith(PREFIX)):
        state = ask(session, name, PATH, "org.freedesktop.DBus.Properties", "GetAll", PLAYER)
        if state:
            found = describe(state)
            if found["playing"]:
                return found
            paused = paused or found
    return paused
