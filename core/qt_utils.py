import ctypes
import os
import sys

from Qt import QtWidgets

TRUE_VALUE = (True, "True", "true")


def set_stylesheet(qss_file: str, widget: QtWidgets.QWidget):

    with open(qss_file, "r", encoding="utf-8") as f_style:
        style = f_style.read()

    # Qt resolves url("rsrc/...") against the current folder, which is not
    # the app folder when Windows starts the app at sign-in.
    app_root = os.path.dirname(os.path.dirname(os.path.abspath(qss_file)))
    rsrc_path = os.path.join(app_root, "rsrc").replace("\\", "/")
    widget.setStyleSheet(style.replace('url("rsrc/', 'url("{}/'.format(rsrc_path)))


def repolish(widget: QtWidgets.QWidget):
    """Re-apply the stylesheet after a dynamic property changed."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def dark_title_bar(widget=None):
    """
    MORE INFO:
    https://docs.microsoft.com/en-us/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
    """
    if widget is None or sys.platform != "win32":
        return

    dwmwa_use_immersive_dark_mode = 20
    try:
        set_window_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
    except (AttributeError, OSError):
        # dwmapi unavailable: keep the default title bar.
        return

    hwnd = int(widget.winId())
    value = ctypes.c_int(1)
    set_window_attribute(
        hwnd,
        dwmwa_use_immersive_dark_mode,
        ctypes.byref(value),
        ctypes.sizeof(value),
    )
