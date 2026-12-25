"""The start at sign-in from a Flatpak, with a stand-in for the desktop portal on a private bus."""

import json
import subprocess
import time
import unittest
from unittest.mock import patch

import autostart
import library as lib
import sandbox
from desktop import DesktopCase
from language import tr
from PyQt6.QtCore import QObject, QTimer, pyqtClassInfo, pyqtSlot
from PyQt6.QtDBus import QDBusAbstractAdaptor, QDBusConnection, QDBusMessage, QDBusObjectPath
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QCheckBox, QDialog


# No service folder: this bus never starts the portals of the computer.
BUS = """<busconfig><type>session</type><listen>unix:dir={folder}</listen><policy context="default">
<allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/></policy></busconfig>"""


@pyqtClassInfo("D-Bus Interface", "org.freedesktop.portal.Background")
class Background(QDBusAbstractAdaptor):
    def __init__(self, parent):
        super().__init__(parent)
        self.requests = []
        self.code, self.allowed, self.moved = 0, True, False

    @pyqtSlot(str, "QVariantMap", QDBusMessage, result=QDBusObjectPath)
    def RequestBackground(self, window, options, message):
        self.requests.append(options)
        sender = message.service()[1:].replace(".", "_")
        path = f"{autostart.FOLDER}/request/{sender}/" + ("other" if self.moved else options["handle_token"])
        if self.code is not None:
            answer = QDBusMessage.createSignal(path, "org.freedesktop.portal.Request", "Response")
            given = self.allowed and options["autostart"]
            code = self.code
            timer = QTimer(self, singleShot=True)  # it ends with the portal
            timer.timeout.connect(lambda: self.send(answer, code, given))
            timer.start(50)
        return QDBusObjectPath(path)

    def send(self, answer, code, given):
        # Qt sends whole numbers as signed: the application reads both.
        answer.setArguments([code, dict(background=self.allowed, autostart=given)])
        self.parent().bus.send(answer)


class AutostartTests(DesktopCase):
    number = 0

    def setUp(self):
        super().setUp()
        rules = self.work / "bus.conf"
        rules.write_text(BUS.format(folder=self.work))
        daemon = subprocess.Popen(["dbus-daemon", f"--config-file={rules}", "--nofork", "--print-address"],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(daemon.stdout.close)
        self.addCleanup(daemon.wait)
        self.addCleanup(daemon.terminate)
        self.address = address = daemon.stdout.readline().strip()
        AutostartTests.number += 1
        names = [f"{role}{self.number}" for role in ("portal", "client")]
        server, self.client = (QDBusConnection.connectToBus(address, name) for name in names)
        # Closing them here could block: the D-Bus thread of Qt and Python wait for each other.
        self.host = QObject()
        self.host.bus = server
        self.portal = Background(self.host)
        self.assertTrue(server.registerObject(autostart.FOLDER, self.host))
        self.assertTrue(server.registerService(autostart.SERVICE))
        self.server = server
        for patcher in (patch.object(sandbox, "ACTIVE", True),
                        patch.object(QDBusConnection, "sessionBus", staticmethod(lambda: self.client))):
            patcher.start()
            self.addCleanup(patcher.stop)
        # Themes are not the subject here.
        for name in ("ensure_theme", "stop_theme"):
            patcher = patch.object(lib, name)
            patcher.start()
            self.addCleanup(patcher.stop)

    def until(self, check):
        deadline = time.monotonic() + 3
        while not check():
            self.assertLess(time.monotonic(), deadline)
            QTest.qWait(10)

    def saved(self):
        return json.loads(lib.STATE.read_text()).get("autostart") if lib.STATE.exists() else None

    def preferences(self, window, checked):
        def fill(dialog):
            box = next(b for b in dialog.findChildren(QCheckBox) if b.text() == tr("Start Conky Atelier at sign-in"))
            self.shown = box.isChecked()
            box.setChecked(checked)
            return 1
        with patch.object(QDialog, "exec", fill):
            window.settings()

    def test_the_first_launch_registers_the_start_once(self):
        window = self.manager()
        window.start_at_sign_in()
        self.until(lambda: self.saved() is True)
        request = self.portal.requests[0]
        self.assertEqual(request["commandline"], ["conky-atelier", "--session"])
        self.assertIs(request["autostart"], True)
        window.start_at_sign_in()
        QTest.qWait(100)
        self.assertEqual(len(self.portal.requests), 1)  # a change made in the desktop settings is kept

    def test_the_command_is_sent_as_plain_strings(self):
        """The real portal refuses a list of variants, which PyQt sends for a Python list."""
        spy = subprocess.Popen(["dbus-monitor", "--address", self.address, "member='RequestBackground'"], stdout=subprocess.PIPE, text=True)
        self.addCleanup(spy.stdout.close)
        self.addCleanup(spy.wait)
        self.addCleanup(spy.terminate)
        spy.stdout.readline()  # it is listening
        self.manager().start_at_sign_in()
        self.until(lambda: self.saved() is True)
        spy.terminate()
        self.assertRegex(spy.stdout.read(), r'"commandline"\s+variant\s+array \[\s+string "conky-atelier"\s+string "--session"\s+\]')

    def test_a_refusal_is_kept_and_explained(self):
        for code, allowed in ((0, False), (1, True)):
            with self.subTest(code=code):
                self.portal.code, self.portal.allowed = code, allowed
                lib.STATE.unlink(missing_ok=True)
                window = self.manager()
                window.start_at_sign_in()
                self.until(lambda: self.saved() is False)
                self.assertEqual(window.statusBar().currentMessage(), tr("The desktop did not allow the start at sign-in."))

    def test_no_portal_is_asked_again_next_time(self):
        self.server.unregisterService(autostart.SERVICE)
        window = self.manager()
        window.start_at_sign_in()
        self.until(lambda: window.statusBar().currentMessage())
        self.assertNotIn("autostart", self.state)

    def test_an_older_portal_chooses_the_path_of_the_answer(self):
        self.portal.moved = True
        window = self.manager()
        window.start_at_sign_in()
        self.until(lambda: self.saved() is True)

    def test_the_preference_turns_it_off_and_on(self):
        window = self.manager()
        window.start_at_sign_in()
        self.until(lambda: self.saved() is True)
        self.preferences(window, False)
        self.assertTrue(self.shown)
        self.until(lambda: len(self.portal.requests) == 2 and self.saved() is False)
        self.assertIs(self.portal.requests[1]["autostart"], False)
        QTest.qWait(100)
        self.assertEqual(window.statusBar().currentMessage(), "")  # turning it off is no refusal
        self.preferences(window, True)
        self.assertFalse(self.shown)
        self.until(lambda: len(self.portal.requests) == 3 and self.saved() is True)
        self.until(lambda: window.autostart.path is None)  # answered

    def test_the_debian_package_never_asks(self):
        with patch.object(sandbox, "ACTIVE", False):
            window = self.manager()
            window.start_at_sign_in()
            with patch.object(QDialog, "exec", lambda d: self.assertNotIn(
                    tr("Start Conky Atelier at sign-in"), [b.text() for b in d.findChildren(QCheckBox)]) or 0):
                window.settings()
        QTest.qWait(50)
        self.assertEqual(self.portal.requests, [])


if __name__ == "__main__":
    unittest.main()
