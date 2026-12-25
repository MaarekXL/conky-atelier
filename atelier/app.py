#!/usr/bin/python3
from copy import deepcopy
import fcntl
import os
import shutil
import sys
import traceback
from pathlib import Path

from PyQt6.QtCore import (QLibraryInfo, QProcess, QSize, Qt, QThread, QTimer, QTranslator, pyqtSignal)
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap, QShortcut
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog,
    QDialogButtonBox, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPushButton, QSplitter,
    QSystemTrayIcon, QToolButton, QVBoxLayout, QWidget)
from language import tr
import language
import library as lib
import online
import performance
import sandbox
import screens
import studio
import weather
from editor import Editor, Preview, SceneEditor
from metric_picker import NOTICE, plain
from placement import Placement
from weather_dialog import CityDialog

ICON = str(Path(__file__).resolve().with_name("conky-atelier.png"))
ROLE = Qt.ItemDataRole.UserRole
STYLE = """
QMainWindow, QDialog { background: #192223; color: #edf2e8; }
QWidget { font-size: 14px; }
QCheckBox, QLabel { color: #e6eee6; }
QLabel#title { font-size: 27px; font-weight: 650; }
QLabel#name { font-size: 23px; font-weight: 600; }
QLabel#heading { color: #9db8a8; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
QLabel#muted { color: #b6c6bd; }
QSpinBox, QComboBox, QLineEdit { background: #263634; color: #edf2e8; border: 1px solid #485b53; border-radius: 4px; padding: 5px; }
QComboBox QAbstractItemView { background: #263634; color: #edf2e8; selection-background-color: #40564d; }
QPushButton#primary, QPushButton#customize { background: #c1e797; color: #1b2b21; }
QStatusBar { background: #192223; }
QListWidget { background: #202c2c; color: #ecf1ea; border: 1px solid #364444; border-radius: 8px; padding: 5px; }
QListWidget::item { padding: 8px; border-radius: 4px; }
QListWidget::item:selected { background: #354e43; color: #e6f4d9; }
QPushButton, QToolButton { background: #30413e; color: #f0f3ea; padding: 7px 11px; border: 1px solid #485b53; border-radius: 5px; }
QPushButton:hover, QToolButton:hover { background: #40564d; }
QPushButton:checked { background: #c1e797; color: #1b2b21; }
QToolButton#card { padding: 8px; }
QToolButton#card:checked { background: #354e43; border: 2px solid #c1e797; padding: 7px; }
QPushButton:disabled, QPushButton#primary:disabled, QPushButton#customize:disabled, QToolButton:disabled { color: #899690; background: #293330; }
QToolButton::menu-indicator { subcontrol-position: right center; }
QMenu { background: #25322f; color: #edf2e8; padding: 4px; }
QMenu::item { padding: 7px 18px; } QMenu::item:selected { background: #415a4b; }
QStatusBar { color: #bccbc1; }
QToolTip { background: #25322f; color: #edf2e8; border: 1px solid #485b53; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #485b53; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page { background: none; height: 0; }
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


def heading(text):
    label = QLabel(text.upper())
    label.setObjectName("heading")
    return label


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
        state.setdefault("profiles", {})
        self.displayed = set()
        self.welcome = None
        self.worker = None
        self.autostart = None
        self.power_timer = QTimer(self, interval=15000)
        self.power_timer.timeout.connect(self.check_power)
        self.configure_power()
        self.setAcceptDrops(True)
        self.setWindowTitle("Conky Atelier")
        self.setWindowIcon(QIcon(ICON))
        self.resize(1180, 690)
        outer = QWidget()
        self.setCentralWidget(outer)
        layout = QVBoxLayout(outer)
        layout.setContentsMargins(22, 18, 22, 16)
        header = QHBoxLayout()
        label = QLabel(tr("Theme library"))
        label.setObjectName("title")
        header.addWidget(label)
        header.addStretch()
        self.profile_menu = QMenu(self)
        self.profile_button = menu_button(tr("Profiles"), self.profile_menu)
        header.addWidget(self.profile_button)
        sources = QMenu(self)
        for label, kind in ((tr("Local folder…"), "folder"), (tr("Archive…"), "archive"),
                            ("ConkyForge ZIP…", "forge"), (tr("Public GitHub repository…"), "github")):
            sources.addAction(label, lambda checked=False, k=kind: self.import_dialog(k))
        sources.addSeparator()
        sources.addAction(tr("3D model (GLB, glTF)…"), lambda: self.models("--choose"))
        sources.addAction(tr("Atelier project…"), lambda: self.models("--project"))
        sources.addSeparator()
        sources.addAction(tr("3D model library…"), lambda: self.models())
        self.importer = menu_button(tr("Import"), sources)
        header.addWidget(self.importer)
        header.addWidget(button(tr("Settings"), self.settings))
        layout.addLayout(header)
        split = QSplitter()
        layout.addWidget(split, 1)
        split.addWidget(self.build_side())
        pane = QWidget()
        right = QVBoxLayout(pane)
        right.setContentsMargins(18, 4, 2, 4)
        self.preview = Preview(self)
        right.addWidget(self.preview, 1)
        self.name = QLabel()
        self.name.setWordWrap(True)
        self.name.setObjectName("name")
        self.meta = QLabel()
        self.meta.setObjectName("muted")
        right.addWidget(self.name)
        right.addWidget(self.meta)
        actions = QHBoxLayout()
        self.activate_button = button(tr("Activate"), lambda: self.activate(self.selected()))
        self.activate_button.setObjectName("primary")
        self.remove_button = button(tr("Remove from desktop"), self.deactivate)
        self.edit_button = button(tr("Edit in Studio"), self.edit_scene)
        self.customize_button = button(tr("Customize"), self.customize)
        for item in (self.activate_button, self.remove_button, self.edit_button, self.customize_button):
            actions.addWidget(item)
        self.more_menu = QMenu(self)
        self.more_menu.addAction(tr("Position on desktop…"), self.place)
        self.more_menu.addAction(tr("Rename…"), self.rename)
        self.more_menu.addSeparator()
        self.delete_action = self.more_menu.addAction(tr("Delete from library…"), self.remove)
        self.more = menu_button(tr("Options"), self.more_menu)
        actions.addWidget(self.more)
        actions.addStretch()
        right.addLayout(actions)
        split.addWidget(pane)
        split.setSizes([330, 800])
        split.setStretchFactor(1, 1)
        self.tray = QSystemTrayIcon(QIcon(ICON), self)
        self.tray.setToolTip("Conky Atelier")
        self.tray_menu = QMenu(self)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(lambda reason: self.present() if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()
        self.refresh()
        self.statusBar().showMessage("")

    def build_side(self):
        """Create at the top, choose one of the themes below."""
        side = QWidget()
        column = QVBoxLayout(side)
        column.setContentsMargins(0, 4, 10, 0)
        grid = QGridLayout()
        for (row, place, span), text, tip, source in (
                ((0, 0, 2), "Choose a model…", "Complete themes, ready to use.", "--gallery"),
                ((1, 0, 1), "Studio 2D", "Draw a dashboard: texts, icons, gauges, images.", "--flat"),
                ((1, 1, 1), "Studio 3D", "Build a scene with volumes, lights and a camera.", "--studio"),
                ((2, 0, 2), "New dashboard…", "Tick measurements, the page is laid out for you.", "--assistant")):
            create = button(tr(text), lambda checked=False, s=source: self.models(s))
            create.setToolTip(tr(tip))
            create.setObjectName("primary" if source == "--gallery" else "")
            grid.addWidget(create, row, place, 1, span)
        column.addWidget(heading(tr("Create")))
        column.addLayout(grid)
        column.addSpacing(8)
        column.addWidget(heading(tr("My themes")))
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search a theme…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        column.addWidget(self.search)
        self.list = QListWidget()
        self.list.setIconSize(QSize(42, 42))
        self.list.setToolTip(tr("Double-click to activate. Right-click for the other actions."))
        self.list.currentItemChanged.connect(self.details)
        self.list.itemDoubleClicked.connect(lambda *_: self.activate_button.click())
        for key, action in (("Return", lambda: self.activate_button.click()), ("Delete", lambda: self.delete_action.trigger())):
            QShortcut(key, self.list, action, context=Qt.ShortcutContext.WidgetShortcut)
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self.context)
        column.addWidget(self.list, 1)
        return side

    def filter(self, *_):
        """Hide the themes whose name does not contain the words."""
        words = plain(self.search.text()).split()
        for item in map(self.list.item, range(self.list.count())):
            item.setHidden(not all(word in plain(item.text()) for word in words))
        if self.list.currentItem() and self.list.currentItem().isHidden():
            self.list.setCurrentItem(next((item for item in map(self.list.item, range(self.list.count())) if not item.isHidden()), None))

    def context(self, point):
        if self.list.itemAt(point):
            self.context_menu().popup(self.list.viewport().mapToGlobal(point))

    def context_menu(self):
        """The buttons that apply to this theme, then the options."""
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        for item in (self.activate_button, self.remove_button, self.edit_button, self.customize_button):
            if not item.isHidden() and item.isEnabled():
                menu.addAction(item.text(), item.click)
        menu.addSeparator()
        menu.addActions(self.more_menu.actions())
        return menu

    def present(self):
        shown = self
        if self.state.get("welcome"):
            if not self.welcome:
                from welcome import Welcome  # with the models, that the manager does not need afterwards
                self.welcome = Welcome(self)
            shown = self.welcome
        shown.showNormal()
        shown.raise_()
        shown.activateWindow()

    def front(self):
        """The window that the user sees, for a message. None when the manager only runs."""
        return next((window for window in (self.welcome, self) if window and window.isVisible()), None)

    def closeEvent(self, event):
        # Without a notification area, as on GNOME, the applications menu shows the window again.
        self.hide()
        event.ignore()

    def quit(self):
        if self.worker and self.worker.isRunning():
            self.statusBar().showMessage(tr("Importing…"))
            return
        self.preview.stop()
        QApplication.quit()

    def error(self, msg):
        self.statusBar().showMessage(str(msg), 15000)
        if not self.isVisible() and not self.tray.isSystemTrayAvailable():
            self.present()
        if self.front():
            QMessageBox.warning(self.front(), "Conky Atelier", str(msg))
        else:
            self.tray.showMessage("Conky Atelier", str(msg))

    def selected(self):
        item = self.list.currentItem()
        return item.data(ROLE) if item else None

    def icon_for(self, uid):
        theme = self.state["themes"][uid]
        if theme.get("design"):
            icon = QPixmap(42, 42)
            icon.fill(QColor("#" + theme["style"]["background"]))
            painter = QPainter(icon)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#" + theme["style"]["accent"]))
            painter.drawEllipse(9, 9, 24, 24)
            painter.setBrush(QColor("#" + theme["style"]["background"]))
            painter.drawEllipse(13, 13, 16, 16)
            painter.end()
            return QIcon(icon)
        path = theme["preview"]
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
        self.populate_profiles(tray.addMenu(tr("Profiles")))
        for uid, theme in self.state["themes"].items():
            active = uid in self.displayed
            kind = tr("Studio scene" if theme.get("scene") else "Official theme" if theme.get("design") else "Conky theme")
            item = QListWidgetItem(self.icon_for(uid), theme["name"] + "\n" + ("● " + tr("On the desktop") if active else kind))
            item.setData(ROLE, uid)
            if active:
                item.setForeground(QColor("#c1e797"))
            self.list.addItem(item)
            if uid == selected:
                self.list.setCurrentItem(item)
            sub = tray.addMenu(theme["name"])
            if self.displayed != {uid}:
                sub.addAction(tr("Activate"), lambda checked=False, u=uid: self.activate(u))
            if active:
                sub.addAction(tr("Remove from desktop"), lambda checked=False, u=uid: self.deactivate_uid(u))
        if self.list.currentRow() < 0 and self.list.count():
            self.list.setCurrentRow(0)
        self.list.blockSignals(False)
        self.filter()
        tray.addSeparator()
        tray.addAction(tr("Settings…"), self.settings)
        tray.addAction(tr("Quit manager"), self.quit)
        self.details()
        if self.welcome:
            self.welcome.tell()

    def details(self):
        uid = self.selected()
        self.more.setEnabled(bool(uid))
        self.activate_button.setEnabled(bool(uid) and self.displayed != {uid})
        self.activate_button.setVisible(self.activate_button.isEnabled() or not uid)
        self.remove_button.setVisible(bool(uid) and uid in self.state["active"])
        official = bool(uid and self.state["themes"][uid].get("design"))
        scene = bool(uid and self.state["themes"][uid].get("scene"))
        self.customize_button.setVisible(official or scene)
        self.edit_button.setVisible(scene)
        self.delete_action.setEnabled(not official)
        if not uid:
            self.name.setText(tr("No themes"))
            self.meta.setText(tr("Import a theme to get started.") if not self.search.text() else "")
            self.preview.setPixmap(QIcon(ICON).pixmap(96, 96))
            return
        theme = self.state["themes"][uid]
        count = len(theme["configs"])
        self.name.setText(theme["name"])
        self.meta.setText((tr("On the desktop") if uid in self.displayed else tr("In the library"))
                          + f"  ·  {count} configuration" + ("s" if count > 1 else ""))
        if theme.get("scene"):
            self.meta.setText(self.meta.text().split("  ·  ")[0] + "  ·  "
                              + performance.describe(performance.selected(theme)))
        path = lib.SKINS / uid / theme["preview"] if theme["preview"] else None
        pic = QPixmap(str(path)) if path else QPixmap()
        if official:
            self.meta.setText(tr("Official theme") + "  ·  " + self.meta.text())
            self.preview.request(theme)
        else:
            self.preview.setPixmap(pic if not pic.isNull() else QIcon(ICON).pixmap(112, 112))

    def configure_power(self):
        self.power_timer.stop()
        if any(self.state.get("power_profiles", {}).values()):
            self.power = studio.power_source()
            self.power_timer.start()

    def check_power(self):
        if QApplication.activeModalWidget() or QApplication.activePopupWidget():
            return
        current = studio.power_source()
        if current is None or current == self.power:
            return
        previous, self.power = self.power, current
        name = self.state["power_profiles"].get(current)
        profiles = self.state["profiles"]
        if previous is not None and name in profiles:
            # Do not silently overwrite an edited desktop.
            if profiles.get(self.state.get("profile")) == studio.snapshot(self.state):
                self.apply_profile(name)

    def populate_profiles(self, tray):
        menu = self.profile_menu
        menu.clear()
        profiles = self.state["profiles"]
        current = self.state.get("profile")
        title = tr("Profiles")
        if current in profiles:
            title += " · " + current[:24]
            if studio.snapshot(self.state) != profiles[current]:
                title += " *"
        self.profile_button.setText(title.replace("&", "&&") + "  ")
        self.profile_button.setToolTip(tr("An asterisk marks changes outside the saved profile."))
        for name in profiles:
            for target in (menu, tray):
                action = target.addAction(name.replace("&", "&&"),
                                          lambda checked=False, n=name: self.apply_profile(n))
                action.setCheckable(True)
                action.setChecked(name == current and profiles[name] == studio.snapshot(self.state))
        menu.addSeparator()
        menu.addAction(tr("Save desktop as…"), self.save_profile)
        if current in profiles:
            menu.addAction(tr("Update current profile"), self.update_profile)
            menu.addAction(tr("Rename profile…"), self.rename_profile)
            menu.addAction(tr("Delete profile…"), self.delete_profile)

    def commit_state(self, updated):
        lib.save(updated)
        self.state.update(updated)
        self.refresh()

    def profile_name(self, previous=""):
        name, ok = QInputDialog.getText(self, tr("Profiles"), tr("Name"), text=previous)
        name = name.strip()
        if not ok or not name or name == previous:
            return None
        if name in self.state["profiles"]:
            self.error(tr("A profile with that name already exists."))
            return None
        return name

    def save_profile(self):
        name = self.profile_name()
        if name:
            updated = deepcopy(self.state)
            updated["profiles"][name] = studio.snapshot(updated)
            updated["profile"] = name
            self.commit_state(updated)

    def update_profile(self):
        updated = deepcopy(self.state)
        updated["profiles"][updated["profile"]] = studio.snapshot(updated)
        self.commit_state(updated)
        self.statusBar().showMessage(tr("Profile saved."), 4000)

    def rename_profile(self):
        current = self.state["profile"]
        name = self.profile_name(current)
        if name:
            updated = deepcopy(self.state)
            updated["profiles"][name] = updated["profiles"].pop(current)
            updated["profile"] = name
            for source, target in updated.get("power_profiles", {}).items():
                if target == current:
                    updated["power_profiles"][source] = name
            self.commit_state(updated)

    def delete_profile(self):
        name = self.state["profile"]
        if QMessageBox.question(self, tr("Profiles"),
                                tr("Delete profile “{name}” and keep its themes?").format(name=name)
                                ) == QMessageBox.StandardButton.Yes:
            updated = deepcopy(self.state)
            del updated["profiles"][name]
            updated["profile"] = None
            for source, target in updated.get("power_profiles", {}).items():
                if target == name:
                    updated["power_profiles"][source] = None
            self.commit_state(updated)
            self.configure_power()

    def apply_profile(self, name):
        self.change_desktop(studio.with_profile(self.state, name))
        if self.state["active"]:
            self.refresh(self.state["active"][0])

    def customize(self):
        uid = self.selected()
        theme = self.state["themes"][uid]
        if theme.get("scene"):
            dialog = SceneEditor(theme, self, lib.frame_cost(uid) if uid in self.displayed else None)
        else:
            dialog = Editor(theme, self)
        if dialog.exec():
            updated = deepcopy(self.state)
            updated["themes"][uid] = dialog.theme
            if self.change_desktop(updated, retry_missing=False):
                self.check_speed(uid)
        dialog.deleteLater()

    def check_speed(self, uid):
        """Offer a lighter desktop when this computer cannot follow the chosen quality."""
        theme = self.state["themes"][uid]
        if not theme.get("scene") or uid not in self.displayed:
            return
        quality = performance.selected(theme)
        cost = lib.frame_cost(uid)
        lighter = performance.fitting(cost, quality) if cost is not None else quality
        if lighter == quality:
            return
        box = QMessageBox(QMessageBox.Icon.Warning, "Conky Atelier",
                          tr("“{name}” takes {n} ms per frame, too long for {fps} FPS on this computer.").format(
                              name=theme["name"], n=language.decimal(cost, 1), fps=performance.QUALITIES[quality].fps), parent=self.front() or self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        roles = QMessageBox.ButtonRole
        reduce = box.addButton(performance.describe(lighter), roles.AcceptRole)
        classic = box.addButton(tr("Classic theme"), roles.ActionRole)
        box.setDefaultButton(reduce)
        box.setEscapeButton(box.addButton(tr("Keep"), roles.RejectRole))

        def answer(choice):
            if choice is reduce:
                updated = deepcopy(self.state)
                updated["themes"][uid].setdefault("style", {})["quality"] = lighter
                self.change_desktop(updated, retry_missing=False)
            elif choice is classic:
                self.activate(next(key for key, item in self.state["themes"].items()
                                   if item.get("design") in studio.DESIGNS))

        box.buttonClicked.connect(answer)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        box.open()

    def change_desktop(self, updated, retry_missing=True, selected=None):
        """Restart changed themes only, rolling back on launch or persistence failure."""
        before = self.state["themes"]
        after = updated["themes"]
        wanted = set(updated["active"]) if retry_missing else self.displayed.copy()
        changed = {uid for uid in wanted & self.displayed if before[uid] != after[uid]}
        stopped, started, done = [], [], False
        try:
            for uid in (self.displayed - wanted) | changed:
                stopped.append(uid)
                lib.stop_theme(uid, before[uid])
            for uid in updated["active"]:
                if uid in wanted and (uid not in self.displayed or uid in changed):
                    lib.ensure_theme(uid, after[uid])
                    started.append(uid)
            lib.save(updated)
        except Exception as err:
            errors = []
            for uid in reversed(started):
                try:
                    lib.stop_theme(uid, after[uid])
                except Exception as rollback:
                    errors.append(str(rollback))
            for uid in stopped:
                try:
                    lib.ensure_theme(uid, before[uid])
                except Exception as rollback:
                    self.displayed.discard(uid)
                    errors.append(str(rollback))
            message = str(err)
            if errors:
                message += "\n" + tr("Could not restore the previous desktop.") + "\n" + "\n".join(errors)
            self.error(message)
        else:
            self.state.update(updated)
            self.displayed = wanted
            done = True
        self.refresh(selected)
        return done

    def edit_scene(self):
        uid = self.selected()
        self.models("--edit", lib.SKINS / uid / self.state["themes"][uid]["scene"])

    def models(self, source=None, *rest):
        editor = source in ("--studio", "--flat", "--assistant", "--gallery", "--edit")
        viewer = Path(__file__).resolve().with_name("visual_editor.py" if editor else "model_viewer.py")
        args = [str(viewer), language.current]
        if source and source != "--studio":
            args += map(str, (source, *rest))
        started, _ = QProcess.startDetached("/usr/bin/python3", args)
        if not started:
            self.error(tr("The 3D preview could not be loaded."))

    def dragEnterEvent(self, event):
        from model_viewer import drag_enter
        drag_enter(event)

    def dropEvent(self, event):
        from model_viewer import drag_enter, dropped_path
        source = dropped_path(event)
        if source:
            drag_enter(event)
            self.models(source)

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

    def activate_scene(self, path, quality=None):
        """Replace the desktop with a Studio scene. A failure keeps the previous one."""
        if QApplication.activeModalWidget() or QApplication.activePopupWidget():
            QTimer.singleShot(500, lambda: self.activate_scene(path, quality))
            return
        path = Path(path)
        try:
            uid, theme = lib.import_scene(path, self.state["themes"])
        except (OSError, ValueError) as err:
            self.error(err)
            return
        finally:
            if path.parent == lib.PENDING:
                path.unlink(missing_ok=True)
        if quality in performance.QUALITIES:
            theme["style"]["quality"] = quality
        previous = self.state["themes"].get(uid)
        updated = deepcopy(self.state)
        updated["themes"][uid] = theme
        updated["active"] = [uid]
        if uid in self.displayed and lib.unit(uid, 0) not in lib.active_units():
            self.displayed.discard(uid)  # it stopped by itself: start it again
        done = self.change_desktop(updated, selected=uid)
        lib.discard_scene(uid, *((previous, theme) if done else (theme, previous)))
        if done:
            self.statusBar().showMessage(tr("On the desktop") + " · " + theme["name"], 5000)
            self.check_speed(uid)
        return done

    def activate(self, uid):
        """A direct activation replaces the desktop, including pending selections."""
        if uid in self.state["themes"]:
            if self.change_desktop({**self.state, "active": [uid]}, selected=uid):
                self.check_speed(uid)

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
        question = tr("Delete the library copy of “{name}”?").format(name=name)
        if QMessageBox.question(self, tr("Delete theme"), question) != QMessageBox.StandardButton.Yes:
            return
        self.deactivate_uid(uid)
        self.state["themes"].pop(uid)
        for profile in self.state["profiles"].values():
            profile.pop(uid, None)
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

        previous = deepcopy({key: theme[key] for key in ("placements", "style") if key in theme})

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
        if dlg.screens:
            screens.keep(theme, dlg.result_screen)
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
                theme.update(previous)
                restart()
                raise
        lib.save(self.state)
        self.refresh(uid)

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
        start = None
        if sandbox.ACTIVE:
            start = QCheckBox(tr("Start Conky Atelier at sign-in"))
            start.setChecked(self.state.get("autostart", False))
            form.addRow("", start)
        city = QPushButton()

        def name_city():
            known = weather.place()
            city.setText(known[0] if known else tr("Choose a city…"))

        def choose_city():
            CityDialog(d).exec()
            name_city()

        name_city()
        city.setAutoDefault(False)
        city.clicked.connect(choose_city)
        form.addRow(tr("Weather"), city)
        address = QCheckBox(tr("Ask for the public IP address"))
        address.setToolTip(tr(NOTICE))
        address.setChecked(online.allowed())
        form.addRow(tr("Network"), address)
        fixed = QListWidget()
        for uid, theme in self.state["themes"].items():
            item = QListWidgetItem(theme["name"], fixed)
            item.setData(ROLE, uid)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if uid in self.state["fixed"] else Qt.CheckState.Unchecked)
        fixed.setEnabled(mode.currentIndex() == 1)
        mode.currentIndexChanged.connect(lambda i: fixed.setEnabled(i == 1))
        form.addRow(tr("Fixed selection"), fixed)
        power = {}
        for source, label in (("battery", "When unplugged"), ("ac", "When plugged in")):
            combo = QComboBox()
            combo.addItem(tr("Keep current desktop"), None)
            for name in self.state["profiles"]:
                combo.addItem(name, name)
            selected = self.state.get("power_profiles", {}).get(source)
            if selected in self.state["profiles"]:
                combo.setCurrentIndex(combo.findData(selected))
            form.addRow(tr(label), combo)
            power[source] = combo
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(d.accept)
        buttons.rejected.connect(d.reject)
        if not self.tray.isSystemTrayAvailable():
            leave = buttons.addButton(tr("Quit manager"), QDialogButtonBox.ButtonRole.ResetRole)
            leave.clicked.connect(lambda: (d.reject(), self.quit()))
        form.addRow(buttons)
        if d.exec():
            selected = codes[languages.currentIndex()]
            changed = selected != self.state.get("language", "system")
            self.state["language"] = selected
            self.state["mode"] = modes[mode.currentIndex()]
            self.state["power_profiles"] = {key: box.currentData() for key, box in power.items()}
            self.configure_power()
            online.allow(address.isChecked())
            self.state["fixed"] = [fixed.item(i).data(ROLE) for i in range(fixed.count())
                                   if fixed.item(i).checkState() == Qt.CheckState.Checked]
            if start and start.isChecked() != self.state.get("autostart", False):
                self.state["autostart"] = start.isChecked()  # a new language replaces this window before the answer
                self.start_at_sign_in(start.isChecked())
            lib.save(self.state)
            if changed:
                if self.worker and self.worker.isRunning():
                    self.worker.finished.connect(self.language_changed.emit)
                else:
                    self.language_changed.emit()

    def start_at_sign_in(self, wanted=None):
        """Inside Flatpak, register the start once. Later changes in the desktop settings are kept."""
        if not sandbox.ACTIVE or (wanted is None and "autostart" in self.state):
            return
        if not self.autostart:
            from autostart import Autostart
            self.autostart = Autostart(self)
            self.autostart.answered.connect(self.sign_in_answered)
        self.autostart_wanted = wanted is None or wanted
        self.autostart.request(self.autostart_wanted, tr("Show the theme on the desktop at sign-in."))

    def sign_in_answered(self, enabled):
        if enabled is not None:
            self.state["autostart"] = enabled
            lib.save(self.state)
        if self.autostart_wanted and not enabled:
            self.statusBar().showMessage(tr("The desktop did not allow the start at sign-in."), 15000)

    def restore(self, session):
        wanted = self.state["active"][:]
        if session and self.state["mode"] != "last":
            wanted = self.state["fixed"][:] if self.state["mode"] == "fixed" else []
        wanted = [uid for uid in wanted if uid in self.state["themes"]]
        # In 1.2.0 the official themes all opened in the same corner.
        # Preserve explicitly saved groups, imported themes and custom placements.
        if len(wanted) > 1:
            group = set(wanted)
            saved = group == set(self.state["fixed"]) or any(
                group == set(profile) for profile in self.state["profiles"].values())
            themes = [self.state["themes"][uid] for uid in wanted]
            if not saved and all(t.get("design") and not t["placements"] for t in themes):
                wanted = wanted[-1:]
        self.displayed.clear()
        errors = []
        for uid, theme in self.state["themes"].items():
            try:
                if theme.get("restart"):
                    lib.stop_theme(uid, theme)
                    theme.pop("restart")
                if uid in wanted:
                    lib.ensure_theme(uid, theme)
                    self.displayed.add(uid)
                else:
                    lib.stop_theme(uid, theme)
            except Exception as err:
                errors.append(theme["name"] + " — " + str(err))
        self.state["active"] = wanted
        lib.save(self.state)
        self.refresh(wanted[-1] if wanted else None)
        if errors:
            self.error("\n".join(errors))


def main():
    if len(sys.argv) == 2 and sys.argv[1].lower().endswith(".atelier"):
        # File associations must also work when the desktop manager already owns its lock.
        import json
        try:
            pref = json.loads(lib.STATE.read_text()).get("language", "system")
        except (OSError, ValueError, AttributeError):
            pref = "system"
        path = str(Path(sys.argv[1]).absolute())
        viewer = str(Path(__file__).resolve().with_name("model_viewer.py"))
        os.execv(sys.executable, [sys.executable, viewer, language.select(pref), path])
    app = QApplication(sys.argv)
    app.setApplicationName("Conky Atelier")
    app.setDesktopFileName(os.getenv("FLATPAK_ID", "conky-atelier"))
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(ICON))
    session = "--session" in sys.argv
    # --activate scene.atelier [quality]
    scene = sys.argv[2:4] if len(sys.argv) in (3, 4) and sys.argv[1] == "--activate" else None
    runtime = sandbox.runtime()
    socket = str(runtime / "conky-atelier.sock")
    lock = (runtime / "conky-atelier.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        if not session:
            client = QLocalSocket()
            client.connectToServer(socket)
            if not client.waitForConnected(1500):
                return 1
            if scene:
                client.write(b"\0".join(map(os.fsencode, (os.path.abspath(scene[0]), *scene[1:]))))
                client.waitForBytesWritten(1500)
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
        visible = previous.isVisible() or bool(previous.welcome and previous.welcome.isVisible())
        uid = previous.selected()
        configure_language()
        window = Window(state)
        window.displayed = previous.displayed.copy()
        window.setGeometry(previous.geometry())
        window.refresh(uid)
        window.language_changed.connect(switch_language)
        previous.preview.stop()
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
    def answer(client):
        # The Studio sends the path of a scene. Any other launch shows the library.
        request = [os.fsdecode(part) for part in bytes(client.readAll()).split(b"\0")]
        client.deleteLater()
        if request[0]:
            window.activate_scene(*request[:2])
        else:
            window.present()
    def show_existing():
        while server.hasPendingConnections():
            client = server.nextPendingConnection()
            if client.state() == QLocalSocket.LocalSocketState.UnconnectedState:
                answer(client)
            else:
                client.disconnected.connect(lambda c=client: answer(c))
    server.newConnection.connect(show_existing)
    def report(kind, value, tb):
        traceback.print_exception(kind, value, tb)
        window.error(str(value))
    sys.excepthook = report
    if not session and not scene:
        window.present()
    def start():
        window.restore(session)
        if scene:
            window.activate_scene(*scene)
        window.start_at_sign_in()
    QTimer.singleShot(0, start)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
