"""Ask the desktop to start the application at sign-in from a Flatpak.

The Debian package installs its own start-up entry. A Flatpak goes through the Background portal."""

import itertools

from PyQt6.QtCore import QMetaType, QObject, pyqtSignal, pyqtSlot
from PyQt6.QtDBus import QDBusArgument, QDBusConnection, QDBusMessage, QDBusPendingCallWatcher, QDBusPendingReply

SERVICE = "org.freedesktop.portal.Desktop"
FOLDER = "/org/freedesktop/portal/desktop"
COMMAND = ["conky-atelier", "--session"]
TOKENS = itertools.count(1)


class Autostart(QObject):
    # What is in place now, or None when the desktop gave no answer.
    answered = pyqtSignal(object)

    def __init__(self, parent=None, bus=None):
        super().__init__(parent)
        self.bus = bus or QDBusConnection.sessionBus()
        self.path = self.watcher = None

    def request(self, enabled, reason):
        """Turn the start at sign-in on or off. The desktop may ask the user first."""
        self.forget()
        token = f"atelier{next(TOKENS)}"
        # Listening starts before the call: the answer may come first.
        self.listen(f"{FOLDER}/request/{self.bus.baseService()[1:].replace('.', '_')}/{token}")
        call = QDBusMessage.createMethodCall(SERVICE, FOLDER, "org.freedesktop.portal.Background", "RequestBackground")
        command = QDBusArgument(COMMAND, QMetaType.Type.QStringList.value)  # a plain list is refused by the portal
        call.setArguments(["", dict(handle_token=token, reason=reason, autostart=enabled, commandline=command)])
        self.watcher = QDBusPendingCallWatcher(self.bus.asyncCall(call), self)
        self.watcher.finished.connect(self.called)

    def listen(self, path):
        self.path = path
        self.bus.connect(SERVICE, path, "org.freedesktop.portal.Request", "Response", self.response)

    def forget(self):
        if self.path:
            self.bus.disconnect(SERVICE, self.path, "org.freedesktop.portal.Request", "Response", self.response)
        self.path = None
        if self.watcher:
            self.watcher.finished.disconnect(self.called)
            self.watcher.deleteLater()
        self.watcher = None

    def called(self, watcher):
        answer = QDBusPendingReply(watcher).reply()
        if answer.type() != QDBusMessage.MessageType.ReplyMessage:
            self.forget()
            self.answered.emit(None)
        elif self.path and answer.arguments()[0] != self.path:  # portals before 0.9 choose the path
            self.bus.disconnect(SERVICE, self.path, "org.freedesktop.portal.Request", "Response", self.response)
            self.listen(answer.arguments()[0])

    @pyqtSlot(QDBusMessage)
    def response(self, message):
        code, results = message.arguments()
        self.forget()
        # 0 is a decision, 1 a dialog the user closed, 2 a failure.
        self.answered.emit(bool(results.get("autostart")) if code == 0 else False if code == 1 else None)
