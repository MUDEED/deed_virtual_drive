# -*- coding: utf-8 -*-
import os
import sys

from Qt import QtCompat
from Qt import QtWidgets
from Qt import QtCore
from Qt import QtGui

from core import virtual_drive_core
from core import qt_utils
from core import startup
from widget import item_button
from widget import setting_widget

ROOT_PATH = os.path.dirname(os.path.abspath(__file__))
MAIN_UI_PATH = os.path.join(ROOT_PATH, "ui", "deed_virtual_drive.ui")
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

        reload_icon = QtGui.QPixmap(os.path.join(ROOT_PATH, "rsrc", "reload.png"))
        self.hdd_icon = QtGui.QPixmap(os.path.join(ROOT_PATH, "rsrc", "hdd.png"))

        self.setWindowIcon(self.hdd_icon)
        qt_utils.set_stylesheet(os.path.join(ROOT_PATH, "style", "bl_dark.qss"), self)

        self.comboBox.setView(QtWidgets.QListView())
        self.reload_btn.setText("")
        self.reload_btn.setIcon(QtGui.QIcon(reload_icon))

        self.comboBox.setCurrentIndex(0)
        self.settings = QtCore.QSettings(
            "deed_virtual_drive",
            "dvd_settings.ini",
        )

        self.lineEdit.textChanged.connect(self.line_edit_changed)

        self.lineEdit.setPlaceholderText("E.g. C:\\Program Files")
        self.pushButton.clicked.connect(self.add_drive)
        self.pushButton_2.clicked.connect(self.lineEdit.clear)
        self.toolButton.clicked.connect(self.set_directory_path)
        self.reload_btn.clicked.connect(self.update_drive)

        self.pushButton.setDisabled(True)
        self.actionAdd_drive.setDisabled(True)

        self.actionRefresh.triggered.connect(self.update_drive)
        self.actionAdd_drive.triggered.connect(self.add_drive)
        self.actionRemove_drive.triggered.connect(self.delete_drive)
        self.actionRemove_All.triggered.connect(self.delete_all_drive)
        self.actionSetting.triggered.connect(lambda: self.open_setting_widget(self))

        # subst drives are removed when Windows restarts, so restore them
        # when launched at sign-in, or when the user chose auto load.
        if (
            startup.launched_at_startup()
            or self.settings.value("auto_load") in qt_utils.TRUE_VALUE
        ):
            self.load_drive_from_setting()
        self.update_drive()

    def line_edit_changed(self):

        path = self.lineEdit.text().strip()
        # subst only accepts folders, and a free drive letter is needed.
        can_add = bool(path) and os.path.isdir(path) and self.comboBox.count() > 0
        self.pushButton.setEnabled(can_add)
        self.actionAdd_drive.setEnabled(can_add)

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
        item_list = [
            QtWidgets.QTreeWidgetItem([drive_letter, drive_path])
            for drive_letter, drive_path in drive_dict.items()
        ]
        self.treeWidget.addTopLevelItems(item_list)

        has_drives = bool(item_list)
        self.actionRemove_drive.setEnabled(has_drives)
        self.actionRemove_All.setEnabled(has_drives)

        # remove button widget
        for item in item_list:
            item_btn = item_button.ItemButton(*DELETE_ICON_PATHS)
            item_btn.setFixedSize(30, 30)
            item_btn.setToolTip("remove")

            # Ignore the "checked" argument clicked() sends.
            item_btn.clicked.connect(
                lambda _checked=False, it=item: self.delete_drive(it)
            )
            self.treeWidget.setItemWidget(item, 2, item_btn)

        self.treeWidget.header().resizeSection(1, 500)
        self.treeWidget.resizeColumnToContents(2)
        self.line_edit_changed()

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

        errors = []
        for index in range(self.treeWidget.topLevelItemCount()):
            item = self.treeWidget.topLevelItem(index)
            error = virtual_drive_core.subst_drive(item.text(0), remove=True)
            if error:
                errors.append("{} {}".format(item.text(0), error))

        self.update_drive()
        if errors:
            self.show_message("\n".join(errors), "Could not remove drive")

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
