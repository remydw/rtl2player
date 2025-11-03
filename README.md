# RTL2 Textual Radio Player

Amber-themed terminal radio for [RTL2](https://www.rtl2.fr/) built with [Textual](https://textual.textualize.io/). The player streams the live station via VLC, polls rtl2.fr for now-playing metadata, and renders artwork directly in the terminal using an ANSI mosaic that works in Alacritty, Windows Terminal, and other text-only environments. Developed and tested on Linux with Omarchy, Windows reference for future port.

## Highlights
- Full-window amber UI with responsive sections that stretch to the current terminal width.
- Animated sparkline waveform and spark effect that slows when playback pauses.
- Album art retrieval every 30 seconds with fallbacks: live cover image → ANSI-rendered logo → embedded minimal text panel.
- ANSI artwork pipeline rescales covers to 48 characters wide and maps pixels to background-coloured block characters for crisp square imagery.
- Manual metadata refresh by left-clicking the artwork; mouse scroll adjusts volume, and middle-click toggles playback.
- Keyboard shortcuts: `Space` / `P` (play/pause), `+`/`=` (volume up), `-` (volume down), `Q` (quit). Footer shows active bindings.
- Automatic VLC discovery for packaged builds plus friendly guidance if libVLC is missing.
- Graceful handling of stream outages and metadata fetch failures with banner notifications.

## How It Works (Key Algorithms)
- **Metadata fetcher (`rtl2_player/metadata.py`)** scrapes the daily playlist page for the current Paris programme. It prioritises structured JSON fragments, then falls back to card markup, and finally to the sticky player’s live data. Thumbnail URLs are recovered from `data-qect-info` attributes and `<picture>` elements when the JSON thumbnail is empty.
- **Artwork renderer (`rtl2_player/app.py`)** requests album covers with `httpx`, converts them to RGB via Pillow, and renders them either as native Rich images (if the terminal supports inline graphics) or as ANSI mosaics. The ANSI conversion resizes covers to 48 characters wide, compensates for terminal cell aspect ratio (roughly 1:2), then writes coloured background blocks inside a bordered Panel.
- **Fallback logo** is pre-generated ANSI art shipped in `rtl2_player/assets/rtl2_logo_ansi.txt`. The player centers it when metadata is unavailable or art decoding fails.
- **Input model** uses Textual reactive state: timers advance elapsed playback time, sparkline data, and metadata refresh. Mouse scroll events feed directly into the VLC volume API for smooth adjustments.

## Requirements
- Python 3.9+
- VLC / libVLC runtime (the standard VLC desktop install is sufficient)
- Internet connection for the live stream and metadata
- A 256-colour terminal (ANSI artwork adapts automatically)

> **Windows:** Install the 64-bit VLC desktop build from videolan.org so `libvlc.dll` and the plugin folder are available under `C:\Program Files\VideoLAN\VLC`. The Microsoft Store package hides these DLLs from python-vlc.

Python dependencies are managed via `pyproject.toml` and include Textual, Rich, Pillow, httpx, and python-vlc.

## Developer Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e .
```

> **Windows:** Activate the virtual environment with `.\.venv\Scripts\Activate.ps1` (PowerShell) or `.\.venv\Scripts\activate.bat` (Command Prompt). Using `py -m pip` mirrors the system Python launcher and avoids PATH issues.

Useful commands:
- `rtl2-player` – run the app from the editable install.
- `textual run rtl2_player.app:RTL2PlayerApp` – alternate entry via Textual CLI.
- `python -m build` – produce wheel and source distribution under `dist/`.

### Running the Test App Interactively
```bash
source .venv/bin/activate
rtl2-player
```

If VLC is not detected you’ll receive a message explaining which environment variables to set (`PYTHON_VLC_LIB_PATH`, `PYTHON_VLC_MODULE_PATH`, `VLC_PLUGIN_PATH`). On Arch-based systems they typically point to `/usr/lib/libvlc.so.5` and `/usr/lib/vlc/plugins`.

> **Windows:** Run these commands in Windows Terminal or PowerShell for full ANSI colour support, and activate the environment first via `.\.venv\Scripts\Activate.ps1`. The player falls back if the console lacks 24-bit colour, but Windows Terminal gives the best result.

## Building a Standalone Binary (PyInstaller)
1. Ensure VLC is installed locally so python-vlc can find libVLC.
2. Run:
   ```bash
   pyinstaller \
     --name rtl2-player \
     --onefile \
     --add-data "rtl2_player/assets/rtl2_logo_ansi.txt:rtl2_player/assets" \
     --icon assets/RTL2_Logo.png \
     run_rtl2.py
   ```
3. Distribute `dist/rtl2-player`. The launcher auto-attempts to locate libVLC but still prints guidance if it cannot be loaded on the target machine.

> **Windows:** PyInstaller expects `--add-data` arguments to use semicolons; for example: `py -m PyInstaller --name rtl2-player --onefile --add-data "rtl2_player\assets\rtl2_logo_ansi.txt;rtl2_player/assets" --icon assets/RTL2_Logo.png run_rtl2.py`. If the packaged build cannot find codecs, set `VLC_PLUGIN_PATH` to `C:\Program Files\VideoLAN\VLC\plugins` before launching.

## User Installation (Wheel)
For users who simply want the CLI:
```bash
python -m venv rtl2-player
source rtl2-player/bin/activate
pip install rtl2textual-0.1.0-py3-none-any.whl  # replace with latest wheel
rtl2-player
```

> **Windows:** Activate with `.\rtl2-player\Scripts\Activate.ps1` (PowerShell) or `.\rtl2-player\Scripts\activate.bat` (Command Prompt), then run `py -m pip install ...` followed by `rtl2-player`.

## Troubleshooting
- **“Unable to load libVLC”** – install VLC or set the VLC-related environment variables to the library and plugin directories.
- **No audio / low volume** – adjust system mixer; the app reflects the current VLC volume but cannot override OS-level muting.
- **Artwork still shows logo** – confirm the terminal supports ANSI colours. You can left-click the artwork to force a refresh; if metadata is missing, the logo fallback remains.
- **Network issues** – the status banner displays connectivity errors. Verify access to `https://streaming.radio.rtl2.fr/rtl2-1-44-128` and the playlist pages (daily `https://www.rtl2.fr/quel-est-ce-titre/<date>`).

> **Windows:** Point `PYTHON_VLC_LIB_PATH` to `C:\Program Files\VideoLAN\VLC\libvlc.dll` (use the 32-bit path if matching a 32-bit Python) and `VLC_PLUGIN_PATH` to `C:\Program Files\VideoLAN\VLC\plugins`. Restart your shell after changing environment variables so python-vlc picks them up.

## Project Layout
- `rtl2_player/app.py` – Textual UI, reactive logic, artwork rendering, VLC control.
- `rtl2_player/audio.py` – thin python-vlc wrapper that manages stream playback.
- `rtl2_player/metadata.py` – HTML scraping utilities for track info and artwork URLs.
- `rtl2_player/assets/rtl2_logo_ansi.txt` – ANSI fallback logo.
- `run_rtl2.py` – PyInstaller-friendly launcher with libVLC detection.

Enjoy streaming RTL2 with a terminal-first interface! Contributions, tweaks, and additional themes are welcome.

## Architecture Overview

```mermaid
flowchart TB
    subgraph UI["Textual UI (rtl2_player/app.py)"]
        Header["Header & Status Panel"]
        Spark["Sparkline Animation"]
        TrackWidget["Track Info & ANSI Artwork"]
        Volume["Elapsed Time & Volume Row"]
    end

    subgraph Backend["Backend Services"]
        Metadata["Metadata Fetcher (httpx → rtl2.fr)"]
        Artwork["Artwork Renderer (Pillow ➜ ANSI/Rich)"]
        Audio["VLCStreamPlayer (python-vlc)"]
    end

    subgraph Assets["Assets"]
        ANSI["rtl2_logo_ansi.txt"]
        Icon["RTL2_Logo.png"]
    end

    UI --> Metadata
    UI --> Artwork
    UI --> Audio

    Metadata --> Artwork
    Artwork --> UI
    Audio --> UI

    Artwork --> ANSI
    UI --> Icon
```
