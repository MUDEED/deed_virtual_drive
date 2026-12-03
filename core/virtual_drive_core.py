import os
import ctypes
import string
import subprocess


ASCII_LETTERS = string.ascii_uppercase

# Prefix QueryDosDeviceW returns for drives created by `subst`.
_SUBST_PREFIX = "\\??\\"
# Large enough for any long path (32767 chars max on Windows).
_DOS_DEVICE_BUFFER_SIZE = 32768

# Prevent a console window from flashing when the app is built with --windowed.
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# `subst` writes its messages in the console OEM code page.
_SUBST_ENCODING = "oem" if os.name == "nt" else "utf-8"


def get_unavailable_drives() -> list[str]:
    drive_bit = ctypes.windll.kernel32.GetLogicalDrives()
    drive_letter_list = []
    for letter in ASCII_LETTERS:
        if drive_bit & 1:
            drive_letter_list.append(letter)
        drive_bit >>= 1

    return drive_letter_list


def get_available_drives() -> list[str]:
    used_drive = set(get_unavailable_drives())
    return [letter for letter in ASCII_LETTERS if letter not in used_drive]


def subst_drive(drive_letter="", path="", remove=False):
    """Add or remove a subst drive.

    Returns None on success, otherwise the error message from `subst`.
    """
    if remove:
        args = ["subst", drive_letter, "/D"]
    else:
        args = ["subst", drive_letter, path]

    proc = subprocess.run(
        args,
        capture_output=True,
        check=False,
        creationflags=_NO_WINDOW,
    )

    output = b"\n".join(o for o in (proc.stdout, proc.stderr) if o)
    if proc.returncode != 0 or output:
        message = output.decode(_SUBST_ENCODING, errors="replace").strip()
        return message or "subst failed with exit code {}".format(proc.returncode)

    return None


def parse_dos_device_target(target: str):
    """Return the subst source path for a DOS device target, else None.

    Subst drives map to "\\??\\C:\\some\\path"; physical, network and
    other drives map to "\\Device\\..." and are ignored.
    """
    if target.startswith(_SUBST_PREFIX):
        return target[len(_SUBST_PREFIX):]
    return None


def get_subst_drive_dict() -> dict[str, str]:
    """Return {"X:": "C:\\source\\path"} for every subst drive.

    Asks Windows directly instead of starting `cmd`/`chcp`/`subst`
    processes, which is much faster and handles non-ASCII paths.
    """
    query_dos_device = ctypes.windll.kernel32.QueryDosDeviceW
    buffer = ctypes.create_unicode_buffer(_DOS_DEVICE_BUFFER_SIZE)

    drive_dict = {}
    for letter in get_unavailable_drives():
        device = "{}:".format(letter)
        if not query_dos_device(device, buffer, _DOS_DEVICE_BUFFER_SIZE):
            continue
        source_path = parse_dos_device_target(buffer.value)
        if source_path:
            drive_dict[device] = source_path

    return drive_dict
