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


def player():
    """The name and the state of the player that plays, else of the first paused one. None without a player."""
    session, paused = bus(), None
    names = ask(session, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames") or []
    for name in sorted(name for name in names if name.startswith(PREFIX)):
        state = ask(session, name, PATH, "org.freedesktop.DBus.Properties", "GetAll", PLAYER)
        if state:
            if state.get("PlaybackStatus") == "Playing":
                return name, state
            paused = paused or (name, state)
    return paused


def current():
    found = player()
    return describe(found[1]) if found else None


def press(button):
    """PlayPause, Next or Previous on that player. False without a player."""
    found = player()
    if found:
        from PyQt6.QtDBus import QDBusMessage
        bus().send(QDBusMessage.createMethodCall(found[0], PATH, PLAYER, button))
    return bool(found)
