"""Read and write drive presets so they can be shared between machines.

A preset is a JSON file:

    {
        "app": "deed_virtual_drive",
        "version": 1,
        "drives": {"X:": "C:\\some\\folder"}
    }
"""
import json
import string

APP_NAME = "deed_virtual_drive"
VERSION = 1
FILE_FILTER = "Drive preset (*.json);;All files (*)"


class PresetError(ValueError):
    """Raised when a preset file cannot be read."""


def normalize_letter(letter) -> str:
    """Return "X:" for "x", "X:" or "x:\\", or "" if it is not a drive letter."""
    if not isinstance(letter, str):
        return ""
    letter = letter.strip().rstrip("\\/").rstrip(":").upper()
    if len(letter) == 1 and letter in string.ascii_uppercase:
        return letter + ":"
    return ""


def export_preset(file_path: str, drive_dict: dict) -> None:
    data = {
        "app": APP_NAME,
        "version": VERSION,
        "drives": dict(sorted(drive_dict.items())),
    }
    with open(file_path, "w", encoding="utf-8") as f_preset:
        json.dump(data, f_preset, indent=4, ensure_ascii=False)


def import_preset(file_path: str) -> dict:
    """Return {"X:": "path"} from a preset file.

    Raises PresetError when the file is not a valid preset.
    """
    try:
        with open(file_path, "r", encoding="utf-8-sig") as f_preset:
            data = json.load(f_preset)
    except (OSError, UnicodeDecodeError) as error:
        raise PresetError("Could not read the file:\n{}".format(error)) from error
    except ValueError as error:
        raise PresetError("The file is not valid JSON:\n{}".format(error)) from error

    if not isinstance(data, dict) or data.get("app") != APP_NAME:
        raise PresetError("The file is not a DEED Virtual Drive preset.")

    version = data.get("version")
    if not isinstance(version, int):
        raise PresetError("The preset has no valid version number.")
    if version > VERSION:
        raise PresetError(
            "This preset was made by a newer version of DEED Virtual Drive."
        )

    drives = data.get("drives")
    if not isinstance(drives, dict):
        raise PresetError("The preset has no drive list.")

    drive_dict = {}
    for letter, path in drives.items():
        letter = normalize_letter(letter)
        if letter and isinstance(path, str) and path.strip():
            drive_dict[letter] = path.strip()
    return drive_dict
