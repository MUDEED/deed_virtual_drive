# -*- coding: utf-8 -*-
import os
import sys

from Qt import QtCompat
from Qt import QtWidgets
from Qt import QtCore
from Qt import QtGui

from core import virtual_drive_core
from core import preset
from core import qt_utils
from core import startup
from widget import item_button
from widget import setting_widget
from widget import tutorial_widget

ROOT_PATH = os.path.dirname(os.path.abspath(__file__))
MAIN_UI_PATH = os.path.join(ROOT_PATH, "ui", "deed_virtual_drive.ui")
ROW_HEIGHT = 28
DELETE_ICON_PATHS = (
    os.path.join(ROOT_PATH, "rsrc", "delete-button.png"),
    os.path.join(ROOT_PATH, "rsrc", "delete-button_hover.png"),
    os.path.join(ROOT_PATH, "rsrc", "delete-button_press.png"),
)


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, parent=None):

        super(MainWindow, self).__init__(parent=parent)
        QtCompat.loadUi(MAIN_UI_PATH, self)
        self.setWindowTitle("DEED Virtual Drive")
        qt_utils.dark_title_bar(self)

        self.hdd_icon = QtGui.QPixmap(os.path.join(ROOT_PATH, "rsrc", "hdd.png"))
        self.setWindowIcon(self.hdd_icon)
        qt_utils.set_stylesheet(os.path.join(ROOT_PATH, "style", "bl_dark.qss"), self)

        self.settings = QtCore.QSettings(
            "deed_virtual_drive",
            "dvd_settings.ini",
        )

        self._setup_widgets()
        self._connect_signals()

        # subst drives are removed when Windows restarts, so restore them
        # when launched at sign-in, or when the user chose auto load.
        if (
            startup.launched_at_startup()
            or self.settings.value("auto_load") in qt_utils.TRUE_VALUE
        ):
            self.load_drive_from_setting()
        self.update_drive()

    def _setup_widgets(self):

        self.comboBox.setView(QtWidgets.QListView())
        self.reload_btn.setIcon(
            QtGui.QIcon(os.path.join(ROOT_PATH, "rsrc", "reload.png"))
        )
        self.reload_btn.setIconSize(QtCore.QSize(16, 16))

        self.lineEdit.setPlaceholderText(
            "Folder path, e.g. C:\\Projects  (or drop a folder here)"
        )
        self.lineEdit.setClearButtonEnabled(True)
        self.pushButton.setDisabled(True)
        self.setAcceptDrops(True)

        header = self.treeWidget.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.Fixed)
        header.resizeSection(2, ROW_HEIGHT + 8)
        header.setSectionsClickable(False)

        # Shown on top of the list while there are no drives.
        self.empty_label = QtWidgets.QLabel(
            "No virtual drives yet.\n"
            "Pick a letter and a folder above, then click Add Drive.",
            self.treeWidget.viewport(),
        )
        self.empty_label.setObjectName("empty_label")
        self.empty_label.setAlignment(QtCore.Qt.AlignCenter)
        self.empty_label.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        empty_layout = QtWidgets.QVBoxLayout(self.treeWidget.viewport())
        empty_layout.addWidget(self.empty_label)

        # Delete only removes a drive while the list has focus, so it still
        # deletes text in the path field.
        delete_shortcut = QtWidgets.QShortcut(
            QtGui.QKeySequence(QtCore.Qt.Key_Delete), self.treeWidget
        )
        delete_shortcut.setContext(QtCore.Qt.WidgetShortcut)
        delete_shortcut.activated.connect(self.delete_drive)

    def _connect_signals(self):

        self.lineEdit.textChanged.connect(self.line_edit_changed)
        self.lineEdit.returnPressed.connect(self.add_drive)
        self.pushButton.clicked.connect(self.add_drive)
        self.toolButton.clicked.connect(self.set_directory_path)
        self.reload_btn.clicked.connect(self.update_drive)

        self.treeWidget.itemDoubleClicked.connect(
            lambda item, _column: self.open_drive(item)
        )
        self.treeWidget.customContextMenuRequested.connect(self.show_drive_menu)

        self.actionRefresh.triggered.connect(self.update_drive)
        self.actionRemove_drive.triggered.connect(self.delete_drive)
        self.actionRemove_All.triggered.connect(self.delete_all_drive)
        self.actionSetting.triggered.connect(lambda: self.open_setting_widget(self))
        self.actionImport.triggered.connect(self.import_preset)
        self.actionExport.triggered.connect(self.export_preset)
        # close() goes through closeEvent, so auto save still runs.
        self.actionExit.triggered.connect(self.close)
        self.actionTutorial.triggered.connect(self.open_tutorial)

    def line_edit_changed(self):

        path = self.lineEdit.text().strip()
        is_folder = bool(path) and os.path.isdir(path)
        # subst only accepts folders, and a free drive letter is needed.
        self.pushButton.setEnabled(is_folder and self.comboBox.count() > 0)

        invalid = bool(path) and not is_folder
        if self.lineEdit.property("invalid") != invalid:
            self.lineEdit.setProperty("invalid", invalid)
            qt_utils.repolish(self.lineEdit)

        if invalid:
            self.statusbar.showMessage("Folder not found")
        elif self.comboBox.count() == 0:
            self.statusbar.showMessage("No free drive letters left")
        else:
            self.statusbar.clearMessage()

    def update_drive(self):
        # Keep the chosen letter selected if it is still free.
        current_letter = self.comboBox.currentText()
        self.comboBox.clear()
        self.comboBox.addItems(
            [
                "{}:".format(drive_lt)
                for drive_lt in virtual_drive_core.get_available_drives()
            ]
        )
        index = self.comboBox.findText(current_letter)
        if index >= 0:
            self.comboBox.setCurrentIndex(index)

        self.treeWidget.clear()

        drive_dict = virtual_drive_core.get_subst_drive_dict()
        item_list = []
        for drive_letter, drive_path in drive_dict.items():
            item = QtWidgets.QTreeWidgetItem([drive_letter, drive_path])
            item.setToolTip(0, "Double-click to open {}".format(drive_letter))
            item.setToolTip(1, drive_path)
            item.setSizeHint(0, QtCore.QSize(0, ROW_HEIGHT))
            item_list.append(item)
        self.treeWidget.addTopLevelItems(item_list)

        has_drives = bool(item_list)
        self.empty_label.setVisible(not has_drives)
        self.actionRemove_drive.setEnabled(has_drives)
        self.actionRemove_All.setEnabled(has_drives)
        self.actionExport.setEnabled(has_drives)
        self.drives_label.setText(
            "Drives ({})".format(len(item_list)) if has_drives else "Drives"
        )

        # remove button widget
        for item in item_list:
            self.treeWidget.setItemWidget(item, 2, self._make_remove_button(item))

        self.line_edit_changed()

    def _make_remove_button(self, item):

        item_btn = item_button.ItemButton(*DELETE_ICON_PATHS)
        item_btn.setFixedSize(18, 18)
        item_btn.setToolTip("Remove {}".format(item.text(0)))
        item_btn.setCursor(QtCore.Qt.PointingHandCursor)

        # Ignore the "checked" argument clicked() sends.
        item_btn.clicked.connect(lambda _checked=False, it=item: self.delete_drive(it))

        # Center the button in its cell.
        container = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(item_btn, alignment=QtCore.Qt.AlignCenter)
        return container

    def open_drive(self, item):

        drive_root = item.text(0) + "\\"
        try:
            os.startfile(drive_root)
        except OSError as error:
            self.show_message(
                "Could not open {}:\n{}".format(drive_root, error), "Open drive"
            )

    def show_drive_menu(self, position):

        item = self.treeWidget.itemAt(position)
        if item is None:
            return
        self.treeWidget.setCurrentItem(item)

        menu = QtWidgets.QMenu(self)
        open_action = menu.addAction("Open {}".format(item.text(0)))
        copy_action = menu.addAction("Copy Folder Path")
        menu.addSeparator()
        remove_action = menu.addAction("Remove Drive")

        chosen = menu.exec_(self.treeWidget.viewport().mapToGlobal(position))
        if chosen is open_action:
            self.open_drive(item)
        elif chosen is copy_action:
            QtWidgets.QApplication.clipboard().setText(item.text(1))
            self.statusbar.showMessage("Copied {}".format(item.text(1)), 3000)
        elif chosen is remove_action:
            self.delete_drive(item)

    def dragEnterEvent(self, event):

        if _dropped_folder(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):

        folder = _dropped_folder(event.mimeData())
        if folder:
            self.lineEdit.setText(folder)
            self.lineEdit.setFocus()
            event.acceptProposedAction()

    def add_drive(self):

        drive_letter = self.comboBox.currentText()
        path = self.lineEdit.text().strip()
        if not drive_letter or not os.path.isdir(path):
            return

        error = virtual_drive_core.subst_drive(drive_letter, os.path.realpath(path))
        if error:
            self.show_message(error, "Could not add drive")
            return

        self.lineEdit.clear()
        self.update_drive()

    def set_directory_path(self):
        exist_dir = QtWidgets.QFileDialog.getExistingDirectory()
        if exist_dir:
            self.lineEdit.setText(exist_dir)

    def delete_drive(self, item=None):

        if not isinstance(item, QtWidgets.QTreeWidgetItem):
            item_list = self.treeWidget.selectedItems()

            if not item_list:
                self.show_message(
                    "Please select a Drive item in table",
                    "Please select a Drive",
                )
                return
            item = item_list[0]

        error = virtual_drive_core.subst_drive(item.text(0), remove=True)
        self.update_drive()
        if error:
            self.show_message(error, "Could not remove drive")

    def delete_all_drive(self):

        count = self.treeWidget.topLevelItemCount()
        if not count:
            return
        answer = QtWidgets.QMessageBox.question(
            self,
            "Remove all drives",
            "Remove all {} drive(s)?\nThe folders and their files are not deleted.".format(
                count
            ),
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.Cancel,
            QtWidgets.QMessageBox.Cancel,
        )
        if answer != QtWidgets.QMessageBox.Yes:
            return

        errors = []
        for index in range(self.treeWidget.topLevelItemCount()):
            item = self.treeWidget.topLevelItem(index)
            error = virtual_drive_core.subst_drive(item.text(0), remove=True)
            if error:
                errors.append("{} {}".format(item.text(0), error))

        self.update_drive()
        if errors:
            self.show_message("\n".join(errors), "Could not remove drive")

    def export_preset(self):

        drive_dict = virtual_drive_core.get_subst_drive_dict()
        if not drive_dict:
            self.show_message("There are no drives to export.", "Export preset")
            return

        file_path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Export drive preset", "drive_preset.json", preset.FILE_FILTER
        )
        if not file_path:
            return

        try:
            preset.export_preset(file_path, drive_dict)
        except OSError as error:
            self.show_message(
                "Could not save the preset:\n{}".format(error), "Export preset"
            )
            return

        self.statusbar.showMessage(
            "Exported {} drive(s) to {}".format(len(drive_dict), file_path), 5000
        )

    def import_preset(self):

        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Import drive preset", "", preset.FILE_FILTER
        )
        if not file_path:
            return

        try:
            drive_dict = preset.import_preset(file_path)
        except preset.PresetError as error:
            self.show_message(str(error), "Import preset")
            return

        current_drives = virtual_drive_core.get_subst_drive_dict()
        used_drives = set(virtual_drive_core.get_unavailable_drives())
        added = 0
        problems = []
        for drive_letter, drive_path in drive_dict.items():
            # Already set up exactly like the preset: nothing to do.
            if _same_path(current_drives.get(drive_letter), drive_path):
                continue
            if drive_letter.rstrip(":") in used_drives:
                problems.append("{} is already in use".format(drive_letter))
                continue
            if not os.path.isdir(drive_path):
                problems.append(
                    "{} folder not found: {}".format(drive_letter, drive_path)
                )
                continue

            error = virtual_drive_core.subst_drive(drive_letter, drive_path)
            if error:
                problems.append("{} {}".format(drive_letter, error))
            else:
                added += 1

        self.update_drive()
        self.statusbar.showMessage("Imported {} drive(s)".format(added), 5000)
        if problems:
            self.show_message(
                "Added {} drive(s). These were skipped:\n\n{}".format(
                    added, "\n".join(problems)
                ),
                "Import preset",
            )

    def show_message(self, text="", title=" "):

        message_box = QtWidgets.QMessageBox(parent=self)

        qt_utils.dark_title_bar(message_box)
        message_box.setText(text)
        message_box.setWindowTitle(title)

        message_box.setIcon(QtWidgets.QMessageBox.Warning)
        message_box.setWindowFlags(
            QtCore.Qt.Dialog
            | QtCore.Qt.CustomizeWindowHint
            | QtCore.Qt.WindowTitleHint
            | QtCore.Qt.WindowCloseButtonHint
        )
        message_box.exec_()

    def open_setting_widget(self, parent=None):
        _setting_widget = setting_widget.SettingWidget(parent)
        _setting_widget.exec()

        if _setting_widget.result():
            self.settings.setValue(
                "auto_load", _setting_widget.is_auto_load.isChecked()
            )
            self.settings.setValue(
                "auto_save", _setting_widget.is_auto_save_drive.isChecked()
            )

            start_with_windows = _setting_widget.is_start_with_windows.isChecked()
            if start_with_windows != startup.is_enabled():
                try:
                    startup.set_enabled(start_with_windows)
                except OSError as error:
                    self.show_message(
                        "Could not change the Windows startup setting:\n{}".format(error),
                        "Start with Windows",
                    )

            self.save_setting_drive()
            self.settings.sync()

    def open_tutorial(self):
        tutorial_widget.TutorialWidget(self).exec()

    def load_drive_from_setting(self):

        drive_dict = self.settings.value("drive_dict") or {}
        if not isinstance(drive_dict, dict):
            return

        used_drives = set(virtual_drive_core.get_unavailable_drives())
        for drive_letter, drive_path in drive_dict.items():
            # Skip letters already in use and folders that no longer exist.
            if drive_letter.rstrip(":") in used_drives or not os.path.isdir(drive_path):
                continue
            virtual_drive_core.subst_drive(
                drive_letter,
                drive_path,
            )

    def closeEvent(self, event):

        super(MainWindow, self).closeEvent(event)

        if self.settings.value("auto_save") in qt_utils.TRUE_VALUE:
            self.save_setting_drive()

    def save_setting_drive(self):
        drive_dict = {}
        for idx in range(self.treeWidget.topLevelItemCount()):
            item = self.treeWidget.topLevelItem(idx)
            drive_dict[item.text(0)] = str(item.text(1))

        self.settings.setValue("drive_dict", drive_dict)


def _dropped_folder(mime_data):
    """Return the first local folder in dropped data, else None."""
    if not mime_data.hasUrls():
        return None
    for url in mime_data.urls():
        path = os.path.normpath(url.toLocalFile()) if url.isLocalFile() else ""
        if path and os.path.isdir(path):
            return path
    return None


def _same_path(path_a, path_b):
    if not path_a or not path_b:
        return False
    return os.path.normcase(os.path.normpath(path_a)) == os.path.normcase(
        os.path.normpath(path_b)
    )


if __name__ == "__main__":

    app = QtWidgets.QApplication(sys.argv)
    try:
        startup.refresh_command()
    except OSError:
        pass
    ui = MainWindow()
    if startup.launched_at_startup():
        # Restore drives quietly at sign-in: keep the window in the taskbar.
        ui.showMinimized()
    else:
        ui.show()

    sys.exit(app.exec())
