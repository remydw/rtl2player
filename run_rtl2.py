"""PyInstaller-friendly launcher for the RTL2 Textual player."""

from __future__ import annotations

import os
import platform
import sys
from ctypes import CDLL
from ctypes.util import find_library
from pathlib import Path


def _candidate_dirs() -> list[Path]:
    system = platform.system()
    if system == "Linux":
        return [Path("/usr/lib"), Path("/usr/lib64"), Path("/lib"), Path("/lib64")]
    if system == "Darwin":
        return [Path("/usr/lib"), Path("/opt/homebrew/lib"), Path("/usr/local/lib")]
    if system == "Windows":
        roots = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "VideoLAN" / "VLC",
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "VideoLAN" / "VLC",
        ]
        return roots
    return []


def _ensure_vlc_env() -> None:
    """Best-effort attempt to configure libVLC paths before importing python-vlc."""

    lib_path_env = os.environ.get("PYTHON_VLC_LIB_PATH")
    module_path_env = os.environ.get("PYTHON_VLC_MODULE_PATH")

    if lib_path_env:
        return

    lib_name = find_library("vlc")
    library_names = [
        name
        for name in (
            lib_name,
            "libvlc.so",
            "libvlc.so.5",
            "libvlc.dylib",
            "libvlc.dll",
        )
        if name
    ]

    chosen_file: Path | None = None
    for directory in _candidate_dirs():
        for name in library_names:
            candidate = directory / name
            if candidate.exists():
                chosen_file = candidate
                break
        if chosen_file:
            break

    if chosen_file is None:
        return

    os.environ.setdefault("PYTHON_VLC_LIB_PATH", str(chosen_file))
    os.environ.setdefault("PYTHON_VLC_MODULE_PATH", str(chosen_file.parent))

    plugin_candidate = chosen_file.parent / "vlc" / "plugins"
    if plugin_candidate.is_dir():
        os.environ.setdefault("VLC_PLUGIN_PATH", str(plugin_candidate))


def _load_vlc() -> bool:
    """Return True if libVLC loads successfully."""

    lib_hint = os.environ.get("PYTHON_VLC_LIB_PATH")
    if lib_hint:
        try:
            CDLL(lib_hint)
        except OSError:
            # If loading the exact path fails, fall back to default search.
            pass

    try:
        import vlc  # type: ignore
    except Exception:
        return False

    try:
        vlc.libvlc_get_version()  # type: ignore[attr-defined]
    except Exception:
        return False
    return True


def main() -> None:
    _ensure_vlc_env()
    if not _load_vlc():
        sys.stderr.write(
            "Unable to load libVLC. Install VLC (libvlc) or set the environment variables\n"
            "PYTHON_VLC_LIB_PATH, PYTHON_VLC_MODULE_PATH, and VLC_PLUGIN_PATH to point to\n"
            "your VLC installation. On Arch-based systems these are typically /usr/lib and\n"
            "/usr/lib/vlc/plugins.\n"
        )
        sys.exit(1)

    from rtl2_player.app import run

    run()


if __name__ == "__main__":
    main()
