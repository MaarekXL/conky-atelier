#!/usr/bin/python3
import fcntl
import os
import shutil
import sys
import traceback
from pathlib import Path

from PyQt6.QtCore import (QLibraryInfo, QSize, Qt, QThread, QTimer, QTranslator, pyqtSignal)
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (QApplication, QComboBox, QDialog,
    QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QInputDialog, QLabel, QListWidget,
    QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPushButton, QSplitter,
    QSystemTrayIcon, QToolButton, QVBoxLayout, QWidget)
from language import tr
import language
import library as lib
from placement import Placement

ICON = str(Path(__file__).resolve().with_name("conky-atelier.png"))
ROLE = Qt.ItemDataRole.UserRole
STYLE = """
QMainWindow, QDialog { background: #192223; color: #edf2e8; }
QWidget { font-size: 14px; }
QLabel { color: #e6eee6; }
QLabel#title { font-size: 27px; font-weight: 650; }
QLabel#name { font-size: 23px; font-weight: 600; }
QLabel#muted { color: #b6c6bd; }
QLabel#preview { background: #10191a; border-radius: 9px; }
QListWidget { background: #202c2c; color: #ecf1ea; border: 1px solid #364444; border-radius: 8px; padding: 5px; }
QListWidget::item { padding: 8px; border-radius: 4px; }
QListWidget::item:selected { background: #354e43; color: #e6f4d9; }
QPushButton, QToolButton { background: #30413e; color: #f0f3ea; padding: 7px 11px; border: 1px solid #485b53; border-radius: 5px; }
QPushButton:hover, QToolButton:hover { background: #40564d; }
QPushButton:checked, QToolButton#import { background: #c1e797; color: #1b2b21; }
QPushButton:disabled, QToolButton:disabled { color: #899690; background: #293330; }
QToolButton::menu-indicator { subcontrol-position: right center; }
QMenu { background: #25322f; color: #edf2e8; padding: 4px; }
QMenu::item { padding: 7px 18px; } QMenu::item:selected { background: #415a4b; }
QStatusBar { color: #bccbc1; }
"""


class ImportWorker(QThread):
    imported = pyqtSignal(str, object)
    failed = pyqtSignal(str)

    def __init__(self, kind, source, parent):
        super().__init__(parent)
        self.kind, self.source = kind, source

    def run(self):
        try:
            uid, theme = lib.import_theme(self.kind, self.source)
            self.imported.emit(uid, theme)
        except Exception as err:
            self.failed.emit(str(err))


def button(label, fn):
    b = QPushButton(label)
    b.clicked.connect(fn)
    return b


def menu_button(label, menu):
    b = QToolButton()
    b.setText(label + "  ")
    b.setMenu(menu)
    b.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    return b


class Window(QMainWindow):
    language_changed = pyqtSignal()

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.displayed = set()
        self.worker = None
        self.setWindowTitle("Conky Atelier")
        self.setWindowIcon(QIcon(ICON))
        self.resize(850, 530)
        outer = QWidget()
        self.setCentralWidget(outer)
        layout = QVBoxLayout(outer)
        layout.setContentsMargins(22, 18, 22, 16)
        header = QHBoxLayout()
        label = QLabel(tr("Theme library"))
        label.setObjectName("title")
        header.addWidget(label)
        header.addStretch()
        header.addWidget(button(tr("Settings"), self.settings))
        sources = QMenu(self)
        for label, kind in ((tr("Local folder…"), "folder"), (tr("Archive…"), "archive"),
                            ("ConkyForge ZIP…", "forge"), (tr("Public GitHub repository…"), "github")):
            sources.addAction(label, lambda checked=False, k=kind: self.import_dialog(k))
        self.importer = menu_button(tr("Import"), sources)
        self.importer.setObjectName("import")
        header.addWidget(self.importer)
        layout.addLayout(header)
        split = QSplitter()
        layout.addWidget(split)
        self.list = QListWidget()
        self.list.setIconSize(QSize(42, 42))
        self.list.currentItemChanged.connect(self.details)
        split.addWidget(self.list)
        pane = QWidget()
        right = QVBoxLayout(pane)
        right.setContentsMargins(18, 4, 2, 4)
        self.preview = QLabel()
        self.preview.setObjectName("preview")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(155)
        right.addWidget(self.preview, 1)
        self.name = QLabel()
        self.name.setWordWrap(True)
        self.name.setObjectName("name")
        self.meta = QLabel()
        self.meta.setObjectName("muted")
        right.addWidget(self.name)
        right.addWidget(self.meta)
        actions = QHBoxLayout()
        self.add = button(tr("Add to desktop"), lambda: self.activate(self.selected(), []))
        actions.addWidget(self.add)
        self.replacements = QMenu(self)
        self.replace = menu_button(tr("Replace"), self.replacements)
        actions.addWidget(self.replace)
        self.more_menu = QMenu(self)
        self.more_menu.addAction(tr("Position on desktop…"), self.place)
        self.more_menu.addAction(tr("Rename…"), self.rename)
        self.more_menu.addAction(tr("Remove from desktop"), self.deactivate)
        self.more_menu.addSeparator()
        self.more_menu.addAction(tr("Delete from library…"), self.remove)
        self.more = menu_button(tr("Options"), self.more_menu)
        actions.addWidget(self.more)
        actions.addStretch()
        right.addLayout(actions)
        split.addWidget(pane)
        split.setSizes([280, 500])
        self.tray = QSystemTrayIcon(QIcon(ICON), self)
        self.tray.setToolTip("Conky Atelier")
        self.tray_menu = QMenu(self)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(lambda reason: self.present() if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()
        self.refresh()
        self.statusBar().showMessage("")

    def present(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        if self.tray.isSystemTrayAvailable():
            self.hide()
            event.ignore()
        else:
            self.quit()
            event.accept()

    def quit(self):
        if self.worker and self.worker.isRunning():
            self.statusBar().showMessage(tr("Importing…"))
            return
        QApplication.quit()

    def error(self, msg):
        self.statusBar().showMessage(str(msg), 15000)
        if self.isVisible():
            QMessageBox.warning(self, "Conky Atelier", str(msg))
        else:
            self.tray.showMessage("Conky Atelier", str(msg))

    def selected(self):
        item = self.list.currentItem()
        return item.data(ROLE) if item else None

    def icon_for(self, uid):
        path = self.state["themes"][uid]["preview"]
        icon = QIcon(str(lib.SKINS / uid / path)) if path else QIcon()
        return QIcon(ICON) if icon.isNull() else icon

    def refresh(self, selected=None):
        selected = selected or self.selected()
        self.list.blockSignals(True)
        self.list.clear()
        tray = self.tray_menu
        tray.clear()
        tray.addAction(tr("Open Conky Atelier"), self.present)
        tray.addSeparator()
        for uid, theme in self.state["themes"].items():
            active = uid in self.displayed
            item = QListWidgetItem(self.icon_for(uid), theme["name"] + ("  •" if active else ""))
            item.setData(ROLE, uid)
            self.list.addItem(item)
            if uid == selected:
                self.list.setCurrentItem(item)
            sub = tray.addMenu(theme["name"])
            sub.addAction(tr("Remove from desktop") if active else tr("Add to desktop"),
                          lambda checked=False, u=uid, a=active: self.deactivate_uid(u) if a else self.activate(u, []))
            self.populate_replace(sub.addMenu(tr("Replace")), uid)
        if self.list.currentRow() < 0 and self.list.count():
            self.list.setCurrentRow(0)
        self.list.blockSignals(False)
        tray.addSeparator()
        tray.addAction(tr("Settings…"), self.settings)
        tray.addAction(tr("Quit manager"), self.quit)
        self.details()

    def populate_replace(self, menu, uid):
        others = [u for u in self.state["active"] if u in self.displayed and u != uid]
        for u in others:
            menu.addAction(self.state["themes"][u]["name"], lambda checked=False, old=u: self.activate(uid, [old]))
        if others:
            menu.addSeparator()
            menu.addAction(tr("Replace all"), lambda: self.activate(uid, others))
        menu.setEnabled(bool(others))

    def details(self):
        uid = self.selected()
        self.replacements.clear()
        self.more.setEnabled(bool(uid))
        self.add.setEnabled(bool(uid) and uid not in self.displayed)
        self.replace.setEnabled(bool(self.displayed - {uid}) and bool(uid))
        if not uid:
            self.name.setText(tr("No themes"))
            self.meta.setText(tr("Import a theme to get started."))
            self.preview.setPixmap(QIcon(ICON).pixmap(96, 96))
            return
        theme = self.state["themes"][uid]
        count = len(theme["configs"])
        self.name.setText(theme["name"])
        self.meta.setText((tr("On the desktop") if uid in self.displayed else tr("In the library"))
                          + f"  ·  {count} configuration" + ("s" if count > 1 else ""))
        path = lib.SKINS / uid / theme["preview"] if theme["preview"] else None
        pic = QPixmap(str(path)) if path else QPixmap()
        self.preview.setPixmap(pic.scaled(380, 205, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation) if not pic.isNull() else QIcon(ICON).pixmap(112, 112))
        self.populate_replace(self.replacements, uid)
        self.more_menu.actions()[2].setEnabled(uid in self.state["active"])

    def import_dialog(self, kind):
        if kind == "folder":
            source = QFileDialog.getExistingDirectory(self, tr("Import a folder"))
        elif kind == "archive":
            source, _ = QFileDialog.getOpenFileName(self, tr("Import an archive"), "", "Archives (*.zip *.tar.gz *.tgz *.tar)")
        elif kind == "forge":
            source, _ = QFileDialog.getOpenFileName(self, tr("Import a ConkyForge theme"), "", "ZIP (*.zip)")
        else:
            source, ok = QInputDialog.getText(self, tr("Public GitHub repository"), tr("Repository URL (https://github.com/…)"))
            if not ok:
                return
        if not source:
            return
        self.importer.setEnabled(False)
        self.statusBar().showMessage(tr("Importing…"))
        worker = ImportWorker(kind, source, self)
        self.worker = worker
        worker.imported.connect(self.imported)
        worker.failed.connect(self.error)
        worker.finished.connect(lambda: self.importer.setEnabled(True))
        worker.start()

    def imported(self, uid, theme):
        self.state["themes"][uid] = theme
        lib.save(self.state)
        self.refresh(uid)
        self.statusBar().showMessage(tr("Theme added to the library."), 5000)

    def activate(self, uid, replace):
        if not uid:
            return
        themes = self.state["themes"]
        active = self.state["active"]
        replaced = []
        started = False
        try:
            lib.ensure_theme(uid, themes[uid])
            started = uid not in self.displayed
            for old in replace:
                if old != uid and old in self.displayed:
                    replaced.append(old)
                    lib.stop_theme(old, themes[old])
            updated = [u for u in active if u not in replaced]
            if uid not in updated:
                updated.append(uid)
            lib.save({**self.state, "active": updated})
        except Exception as err:
            rollback_errors = []
            for old in replaced:
                try:
                    lib.ensure_theme(old, themes[old])
                except Exception as rollback_error:
                    self.displayed.discard(old)
                    rollback_errors.append(str(rollback_error))
            if started:
                try:
                    lib.stop_theme(uid, themes[uid])
                except Exception as rollback_error:
                    rollback_errors.append(str(rollback_error))
            message = str(err)
            if rollback_errors:
                message += "\n" + tr("Could not restore the previous desktop.") + "\n" + "\n".join(rollback_errors)
            self.error(message)
        else:
            self.state["active"] = updated
            self.displayed.difference_update(replaced)
            self.displayed.add(uid)
        self.refresh(uid)

    def deactivate_uid(self, uid):
        lib.stop_theme(uid, self.state["themes"][uid])
        self.displayed.discard(uid)
        if uid in self.state["active"]:
            self.state["active"].remove(uid)
        lib.save(self.state)
        self.refresh(uid)

    def deactivate(self):
        self.deactivate_uid(self.selected())

    def rename(self):
        uid = self.selected()
        theme = self.state["themes"][uid]
        name, ok = QInputDialog.getText(self, tr("Rename theme"), tr("Name"), text=theme["name"])
        if ok and name.strip():
            theme["name"] = name.strip()
            lib.save(self.state)
            self.refresh(uid)

    def remove(self):
        uid = self.selected()
        name = self.state["themes"][uid]["name"]
        if QMessageBox.question(self, tr("Delete theme"), tr("Delete the library copy of “{name}”?").format(name=name)) != QMessageBox.StandardButton.Yes:
            return
        self.deactivate_uid(uid)
        self.state["themes"].pop(uid)
        if uid in self.state["fixed"]:
            self.state["fixed"].remove(uid)
        lib.save(self.state)
        shutil.rmtree(lib.SKINS / uid)
        self.refresh()

    def place(self):
        uid = self.selected()
        theme = self.state["themes"][uid]
        configs = theme["configs"]
        groups = theme.get("placement_groups", [])
        hidden = {part for group in groups for part in group[1:]}
        choices = [part for part in configs if part not in hidden]
        rel = choices[0]
        if len(choices) > 1:
            rel, ok = QInputDialog.getItem(self, tr("Placement"), tr("Theme component"), choices, 0, False)
            if not ok:
                return
        parts = next((group for group in groups if rel in group), [rel])
        index = configs.index(rel)
        dlg = Placement(uid, theme, index, self)
        if not dlg.exec():
            return

        previous = theme["placements"].copy()

        def apply(place):
            for part in parts:
                if place is None:
                    theme["placements"].pop(part, None)
                else:
                    theme["placements"][part] = place

        def restart():
            for part in parts:
                lib.stop_unit(lib.unit(uid, configs.index(part)))
            lib.ensure_theme(uid, theme)

        apply(dlg.result_place)
        if uid in self.displayed:
            try:
                restart()
                if dlg.drag_target:
                    x, y, _, _ = lib.window_rect(uid, index)
                    dx, dy = dlg.drag_target[0] - x, dlg.drag_target[1] - y
                    if dx or dy:
                        anchor, gap_x, gap_y = dlg.result_place
                        apply([anchor, gap_x + dx, gap_y + dy])
                        restart()
            except Exception:
                theme["placements"] = previous
                restart()
                raise
        lib.save(self.state)

    def settings(self):
        d = QDialog(self)
        d.setWindowTitle(tr("Preferences"))
        form = QFormLayout(d)
        languages = QComboBox()
        codes = ["system", "en", "fr"]
        languages.addItems([tr("System language"), "English", "Français"])
        languages.setCurrentIndex(codes.index(self.state.get("language", "system")))
        form.addRow(tr("Language"), languages)
        mode = QComboBox()
        modes = ["last", "fixed", "none"]
        mode.addItems([tr("Restore the last selection"), tr("Start a fixed selection"), tr("Start without themes")])
        mode.setCurrentIndex(modes.index(self.state["mode"]))
        form.addRow(tr("At sign-in"), mode)
        fixed = QListWidget()
        for uid, theme in self.state["themes"].items():
            item = QListWidgetItem(theme["name"], fixed)
            item.setData(ROLE, uid)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if uid in self.state["fixed"] else Qt.CheckState.Unchecked)
        fixed.setEnabled(mode.currentIndex() == 1)
        mode.currentIndexChanged.connect(lambda i: fixed.setEnabled(i == 1))
        form.addRow(tr("Fixed selection"), fixed)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(d.accept)
        buttons.rejected.connect(d.reject)
        form.addRow(buttons)
        if d.exec():
            selected = codes[languages.currentIndex()]
            changed = selected != self.state.get("language", "system")
            self.state["language"] = selected
            self.state["mode"] = modes[mode.currentIndex()]
            self.state["fixed"] = [fixed.item(i).data(ROLE) for i in range(fixed.count())
                                   if fixed.item(i).checkState() == Qt.CheckState.Checked]
            lib.save(self.state)
            if changed:
                if self.worker and self.worker.isRunning():
                    self.worker.finished.connect(self.language_changed.emit)
                else:
                    self.language_changed.emit()

    def restore(self, session):
        wanted = self.state["active"][:]
        if session and self.state["mode"] != "last":
            wanted = self.state["fixed"][:] if self.state["mode"] == "fixed" else []
        self.displayed.clear()
        errors = []
        for uid, theme in self.state["themes"].items():
            try:
                if uid in wanted:
                    lib.ensure_theme(uid, theme)
                    self.displayed.add(uid)
                else:
                    lib.stop_theme(uid, theme)
            except Exception as err:
                errors.append(theme["name"] + " — " + str(err))
        self.state["active"] = [uid for uid in wanted if uid in self.state["themes"]]
        lib.save(self.state)
        self.refresh()
        if errors:
            self.error("\n".join(errors))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Conky Atelier")
    app.setDesktopFileName("conky-atelier")
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(ICON))
    session = "--session" in sys.argv
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    socket = str(runtime / "conky-atelier.sock")
    lock = (runtime / "conky-atelier.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        if not session:
            client = QLocalSocket()
            client.connectToServer(socket)
            client.waitForConnected(1500)
            client.disconnectFromServer()
        return 0
    QLocalServer.removeServer(socket)
    server = QLocalServer()
    if not server.listen(socket):
        raise RuntimeError(server.errorString())
    state = lib.load()
    translation = QTranslator()
    def configure_language():
        code = language.select(state.get("language", "system"))
        app.removeTranslator(translation)
        if code == "fr" and translation.load("qtbase_fr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
            app.installTranslator(translation)
    configure_language()
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = Window(state)
    def switch_language():
        nonlocal window
        previous = window
        visible = previous.isVisible()
        uid = previous.selected()
        configure_language()
        window = Window(state)
        window.displayed = previous.displayed.copy()
        window.setGeometry(previous.geometry())
        window.refresh(uid)
        window.language_changed.connect(switch_language)
        previous.tray.hide()
        previous.hide()
        previous.deleteLater()
        if visible:
            window.present()
        for uid in list(window.displayed):
            theme = state["themes"][uid]
            if theme.get("bundled"):
                try:
                    lib.stop_theme(uid, theme)
                    lib.ensure_theme(uid, theme)
                except Exception as err:
                    window.displayed.discard(uid)
                    window.refresh()
                    window.error(err)
    window.language_changed.connect(switch_language)
    def show_existing():
        while server.hasPendingConnections():
            server.nextPendingConnection().deleteLater()
        window.present()
    server.newConnection.connect(show_existing)
    def report(kind, value, tb):
        traceback.print_exception(kind, value, tb)
        window.error(str(value))
    sys.excepthook = report
    if not session:
        window.present()
    QTimer.singleShot(0, lambda: window.restore(session))
    if session:
        QTimer.singleShot(10000, lambda: None if window.tray.isSystemTrayAvailable() else window.present())
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
