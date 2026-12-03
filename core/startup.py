"""Start the app when the user signs in to Windows.

Uses the per-user Run key, so no admin rights are needed.
"""
import os
import sys

try:
    import winreg
except ImportError:  # not on Windows
    winreg = None

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "DEED Virtual Drive"
STARTUP_ARG = "--startup"
ROOT_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def is_supported() -> bool:
    return winreg is not None


def get_startup_command() -> str:
    """Command line Windows runs at sign-in."""
    if getattr(sys, "frozen", False):
        # PyInstaller build: the .exe itself.
        return '"{}" {}'.format(sys.executable, STARTUP_ARG)

    # Running from source: prefer pythonw.exe so no console window opens.
    python = sys.executable
    pythonw = os.path.join(os.path.dirname(python), "pythonw.exe")
    if os.path.isfile(pythonw):
        python = pythonw
    script = os.path.join(ROOT_PATH, "deed_virtual_drive_ui.py")
    return '"{}" "{}" {}'.format(python, script, STARTUP_ARG)


def _read_value():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, APP_NAME)
            return value
    except OSError:
        return None


def is_enabled() -> bool:
    return is_supported() and _read_value() is not None


def set_enabled(enabled: bool) -> None:
    if not is_supported():
        return

    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
    ) as key:
        if enabled:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, get_startup_command())
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass


def refresh_command() -> None:
    """Point the startup entry at this copy of the app, if it is enabled.

    Keeps start-up working after the app folder is moved or updated.
    """
    if is_enabled() and _read_value() != get_startup_command():
        set_enabled(True)


def launched_at_startup() -> bool:
    return STARTUP_ARG in sys.argv[1:]
