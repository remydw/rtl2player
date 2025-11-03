"""Textual application that streams RTL2 live radio with an amber theme."""

from __future__ import annotations

import asyncio
import base64
import math
import random
from contextlib import suppress
from datetime import datetime
from io import BytesIO
from pathlib import Path
from time import monotonic
from typing import Optional

import httpx
from rich.align import Align
from rich.console import RenderableType
from rich.panel import Panel
from rich.style import Style
from rich.text import Text

try:
    from PIL import Image as PILImage
except Exception:  # pragma: no cover - pillow missing
    PILImage = None

try:
    from rich.image import Image as RichImage
except Exception:  # pragma: no cover - rich image support missing
    RichImage = None
from textual import events
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal
from textual.reactive import reactive
from textual.widgets import Footer, ProgressBar, Sparkline, Static

from .audio import AudioBackendError, PlaybackStatus, VLCStreamPlayer
from .metadata import TrackFetchError, TrackInfo, fetch_current_track


STREAM_URL = "https://streaming.radio.rtl2.fr/rtl2-1-44-128"
FALLBACK_LOGO_WIDTH = 38
ARTWORK_WIDTH = 48
FALLBACK_LOGO_BASE64 = """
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
"""

class StatusDisplay(Static):
    """Widget used to render status messages."""

    DEFAULT_CSS = """
    StatusDisplay {
        padding: 0 2 1 2;
        color: #ffd166;
        text-align: center;
    }
    """


class RTL2PlayerApp(App):
    """Terminal UI for streaming RTL2 with Textual."""

    CSS = """
    Screen {
        background: #271308;
        color: #f4c16e;
    }

    .main-container {
        align-horizontal: center;
        align-vertical: top;
        content-align: center top;
        height: 100%;
        padding: 1 2;
        width: 100%;
        background: #271308;
    }

    Static#app-header {
        background: #ffb000;
        color: #1b1300;
        text-style: bold;
        padding: 1 4;
        border: heavy #ffcf53;
        border-title-color: #1b1300;
        width: 100%;
        text-align: center;
        align: center top;
    }

    #info-panel {
        width: 100%;
        border: round #ffcf53;
        background: #26160b;
        color: #ffd166;
        padding: 1 2;
        align: center top;
        height: auto;
        min-height: 0;
    }

    #status-panel {
        width: 100%;
        padding: 1 2;
        border: round #ffcf53;
        background: #2d1a0f;
        align: center middle;
        content-align: center middle;
        layout: vertical;
    }

    Static#track-info {
        padding: 0 1 1 1;
        text-align: center;
        color: #ffe29a;
    }

    Static#track-art {
        padding: 1 0 0 0;
        align: center middle;
        height: auto;
    }

    Static#track-info-spacer {
        min-height: 1;
    }

    Sparkline#playback-spark {
        height: 1;
        width: 100%;
        color: #ffcf53;
        background: #3a200c;
        margin-top: 1;
    }

    Sparkline#playback-spark > .sparkline--max-color {
        color: #ffd166;
    }

    Sparkline#playback-spark > .sparkline--min-color {
        color: #f7c66a;
    }

    #time-label {
        padding: 0 2;
        text-align: center;
        color: #ffda85;
    }

    Static#info-spacer {
        min-height: 1;
    }

    #volume-row {
        align-horizontal: center;
        align-vertical: middle;
        padding: 0 1;
        height: 1;
    }

    Static#volume-caption {
        width: 12;
        text-align: right;
        padding-right: 1;
    }

    ProgressBar#volume-bar {
        width: 1fr;
        height: 1;
        border: none;
        background: #3a200c;
        min-width: 30;
    }

    ProgressBar#volume-bar > Bar {
        width: 1fr;
        background: #3a200c;
    }

    ProgressBar#volume-bar > Bar > .bar--bar {
        color: #ffcf53;
        background: #3a200c;
    }

    ProgressBar#volume-bar > Bar > .bar--complete {
        color: #ffd166;
        background: #3a200c;
    }

    Static#volume-value {
        width: 8;
        text-align: left;
        padding-left: 1;
    }

    """

    TITLE = "RTL2 Live Radio"
    BINDINGS = [
        Binding("space", "toggle_play", "Play/Pause"),
        Binding("p", "toggle_play", "Play/Pause"),
        Binding("+", "volume_up", "Volume +"),
        Binding("=", "volume_up", "Volume +"),
        Binding("plus", "volume_up", "Volume +", show=False),
        Binding("KP_PLUS", "volume_up", "Volume +", show=False),
        Binding("-", "volume_down", "Volume -"),
        Binding("minus", "volume_down", "Volume -", show=False),
        Binding("KP_MINUS", "volume_down", "Volume -", show=False),
        Binding("q", "quit", "Quit"),
    ]

    playing: reactive[bool] = reactive(False)
    volume: reactive[int] = reactive(70)
    status_message: reactive[str] = reactive("|| Paused")
    elapsed_seconds: reactive[int] = reactive(0)
    track_display: reactive[str] = reactive("Titre en cours indisponible")
    track_timestamp: reactive[Optional[datetime]] = reactive(None)
    track_art_url: reactive[Optional[str]] = reactive(None)

    def __init__(self, stream_url: str = STREAM_URL) -> None:
        super().__init__()
        self.stream_url = stream_url
        self._player: Optional[VLCStreamPlayer] = None
        self._status_widget: Optional[StatusDisplay] = None
        self._volume_bar: Optional[ProgressBar] = None
        self._volume_value: Optional[Static] = None
        self._time_widget: Optional[Static] = None
        self._track_widget: Optional[Static] = None
        self._art_widget: Optional[Static] = None
        self._status_poll = None
        self._sparkline: Optional[Sparkline] = None
        self._spark_timer = None
        self._spark_values = [0.0] * 32
        self._spark_phase = 0.0
        self._track_timer = None
        self._track_task: Optional[asyncio.Task[None]] = None
        self._latest_track: Optional[TrackInfo] = None
        self._art_task: Optional[asyncio.Task[None]] = None
        self._current_art_url: Optional[str] = None
        self._cached_art: Optional[RenderableType] = None
        self._logo_cached: Optional[RenderableType] = None
        self._ansi_logo: Optional[RenderableType] = None
        self._play_started_at: Optional[float] = None
        self._elapsed_accum = 0.0
        self._status_locked = False

    def compose(self) -> ComposeResult:
        yield Container(
            Static(" RTL2 Live • Amber Edition ", id="app-header"),
            Container(
                StatusDisplay(self.status_message, id="status-display"),
                Sparkline([0.0] * 32, id="playback-spark"),
                Static("", id="track-info-spacer"),
                Static(self.track_display, id="track-info"),
                Static("", id="track-art"),
                id="status-panel",
            ),
            Container(
                Static("Elapsed: 00:00:00", id="time-label"),
                Static("", id="info-spacer"),
                Horizontal(
                    Static("Volume", id="volume-caption"),
                    ProgressBar(total=100, id="volume-bar", show_percentage=False, show_eta=False),
                    Static(f"{self.volume}%", id="volume-value"),
                    id="volume-row",
                ),
                id="info-panel",
            ),
            Footer(),
            classes="main-container",
        )

    async def on_mount(self) -> None:
        self._status_widget = self.query_one("#status-display", StatusDisplay)
        self._sparkline = self.query_one("#playback-spark", Sparkline)
        self._volume_bar = self.query_one("#volume-bar", ProgressBar)
        self._volume_value = self.query_one("#volume-value", Static)
        self._time_widget = self.query_one("#time-label", Static)
        self._track_widget = self.query_one("#track-info", Static)
        self._art_widget = self.query_one("#track-art", Static)
        self._update_track_widget()
        self._apply_artwork(self._cached_art)

        try:
            self._player = VLCStreamPlayer(self.stream_url, on_error=self._handle_stream_error)
        except AudioBackendError as exc:
            self.status_message = str(exc)
            self.notify(str(exc), severity="error")
            return

        status = self._player.get_status()
        self.playing = status.is_playing
        self.volume = status.volume
        if self._volume_bar is not None:
            self._volume_bar.update(progress=self.volume)
        if self._volume_value is not None:
            self._volume_value.update(f"{self.volume}%")
        self._status_poll = self.set_interval(1.0, self._refresh_status, pause=False)
        if self._sparkline is not None:
            self._sparkline.data = list(self._spark_values)
        self._spark_timer = self.set_interval(0.18, self._advance_sparkline, pause=not self.playing)
        self._track_timer = self.set_interval(30.0, self._refresh_track_info, pause=False)
        await self._ensure_track_task()
        if self.playing:
            self._play_started_at = monotonic()
        self._update_status_display()

    def watch_status_message(self, message: str) -> None:
        if self._status_widget is not None:
            self._status_widget.update(message)

    def watch_volume(self, volume: int) -> None:
        if self._volume_bar is not None:
            self._volume_bar.update(progress=volume)
        if self._volume_value is not None:
            self._volume_value.update(f"{volume}%")

    def watch_playing(self, playing: bool) -> None:
        now = monotonic()
        if playing:
            if self._play_started_at is None:
                self._play_started_at = now
            if self._spark_timer is not None:
                self._spark_timer.resume()
        else:
            if self._play_started_at is not None:
                self._elapsed_accum += now - self._play_started_at
                self._play_started_at = None
            if self._spark_timer is not None:
                self._spark_timer.pause()
            self._flatten_sparkline()
        if not self._status_locked:
            self._update_status_display()

    def watch_elapsed_seconds(self, elapsed: int) -> None:
        if self._time_widget is not None:
            self._time_widget.update(f"Elapsed: {self._format_elapsed(elapsed)}")

    def watch_track_display(self, _display: str) -> None:
        self._update_track_widget()

    def watch_track_timestamp(self, _timestamp: Optional[datetime]) -> None:
        self._update_track_widget()

    def watch_track_art_url(self, url: Optional[str]) -> None:
        if not url:
            self._current_art_url = None
            self._cached_art = None
            self._show_fallback_logo()
            return
        if url == self._current_art_url and self._cached_art is not None:
            self._apply_artwork(self._cached_art)
            return
        self._current_art_url = url
        if self._art_task is not None and not self._art_task.done():
            self._art_task.cancel()
        self._art_task = asyncio.create_task(self._fetch_artwork(url))

    async def action_toggle_play(self) -> None:
        if self._player is None:
            self.notify("Audio backend unavailable", severity="error")
            return
        status = self._player.get_status()
        if status.is_playing:
            self._pause_playback()
        else:
            self._start_playback()

    async def action_volume_up(self) -> None:
        self._adjust_volume(5)

    async def action_volume_down(self) -> None:
        self._adjust_volume(-5)

    def on_key(self, event: events.Key) -> None:
        key = event.key.lower()
        if key in {"+", "=", "plus", "kp_plus"}:
            event.stop()
            self._adjust_volume(5)
            return
        if key in {"-", "minus", "kp_minus"}:
            event.stop()
            self._adjust_volume(-5)
            return

    def on_mouse_scroll_up(self, event: events.MouseScrollUp) -> None:
        self._adjust_volume(5)
        event.stop()

    def on_mouse_scroll_down(self, event: events.MouseScrollDown) -> None:
        self._adjust_volume(-5)
        event.stop()

    def on_mouse_down(self, event: events.MouseDown) -> None:
        if event.button == 2:
            self.call_later(self.action_toggle_play)
            event.stop()

    def on_click(self, event: events.Click) -> None:
        control_id = getattr(event.control, "id", None)
        if control_id == "track-art" and event.button == 1:
            event.stop()
            self._refresh_track_info()

    def _refresh_track_info(self) -> None:
        if self._track_task is None or self._track_task.done():
            self._track_task = asyncio.create_task(self._fetch_track_info())

    async def _ensure_track_task(self) -> None:
        if self._track_task is None or self._track_task.done():
            self._track_task = asyncio.create_task(self._fetch_track_info())
        await self._track_task

    def _start_playback(self) -> None:
        if self._player is None:
            return
        try:
            self._status_locked = False
            self.status_message = "Connecting to RTL2 stream…"
            self._player.play()
            self.playing = True
            self._update_status_display()
        except AudioBackendError as exc:
            self.playing = False
            self._report_error(str(exc))

    def _pause_playback(self) -> None:
        if self._player is None:
            return
        self._player.pause()
        self.playing = False
        if not self._status_locked:
            self._update_status_display()

    def _adjust_volume(self, delta: int) -> None:
        if self._player is None:
            return
        new_volume = self._player.increase_volume(delta)
        self.volume = new_volume

    def _refresh_status(self) -> None:
        if self._player is None:
            return
        status: PlaybackStatus = self._player.get_status()
        self.volume = status.volume
        if status.is_playing != self.playing:
            self.playing = status.is_playing
        now = monotonic()
        if self.playing and self._play_started_at is None:
            self._play_started_at = now
        total_elapsed = self._elapsed_accum
        if self._play_started_at is not None:
            total_elapsed += now - self._play_started_at
        elapsed_int = int(total_elapsed)
        if elapsed_int != self.elapsed_seconds:
            self.elapsed_seconds = elapsed_int
        if not self._status_locked:
            self._update_status_display()

    def _advance_sparkline(self) -> None:
        if not self.playing or self._status_locked:
            return
        self._spark_phase += 0.4
        base = (math.sin(self._spark_phase) + 1) / 2
        jitter = random.uniform(-0.2, 0.2)
        value = min(max(base + jitter, 0.0), 1.0)
        self._spark_values.append(value)
        if len(self._spark_values) > 32:
            self._spark_values.pop(0)
        if self._sparkline is not None:
            self._sparkline.data = list(self._spark_values)
            self._sparkline.refresh()
        self._update_status_display()

    def _flatten_sparkline(self) -> None:
        self._spark_values = [max(v * 0.6, 0.02) for v in self._spark_values]
        if self._sparkline is not None:
            self._sparkline.data = list(self._spark_values)
            self._sparkline.refresh()

    async def _fetch_track_info(self) -> None:
        try:
            info = await fetch_current_track()
        except TrackFetchError as exc:
            self._handle_track_failure(str(exc))
            return
        except Exception as exc:  # pragma: no cover - defensive
            self._handle_track_failure(f"Erreur métadonnées RTL2: {exc}")
            return

        if info is None:
            self._handle_track_failure("Titre en cours indisponible")
            return

        if (
            self._latest_track
            and self._latest_track.artist == info.artist
            and self._latest_track.title == info.title
        ):
            self.track_timestamp = info.fetched_at
            self.track_art_url = info.thumbnail_url
        else:
            self._latest_track = info
            base = self._format_track_label(info)
            self.track_display = base
            self.track_timestamp = info.fetched_at
            self.track_art_url = info.thumbnail_url

    def _handle_track_failure(self, message: str) -> None:
        self.track_display = ""
        self.track_timestamp = None
        self.track_art_url = None

    def _format_track_label(self, info: TrackInfo) -> str:
        artist = self._sanitize_label(info.artist or "Artiste inconnu")
        title = self._sanitize_label(info.title or "Titre inconnu")
        return f"{artist} — {title}"

    @staticmethod
    def _sanitize_label(text: str) -> str:
        cleaned = text.strip()
        while cleaned.startswith("*"):
            cleaned = cleaned[1:].lstrip()
        return cleaned

    def _update_track_widget(self) -> None:
        if self._track_widget is None:
            return
        summary = self.track_display
        if not summary:
            summary = "RTL2.fr"
        timestamp = self.track_timestamp
        label = summary
        if timestamp is not None:
            local_time = timestamp.astimezone().strftime("%H:%M")
            label = f"{summary} (last updated {local_time})"
        self._track_widget.update(label)

    async def _fetch_artwork(self, url: str) -> None:
        if PILImage is None:
            self._show_fallback_logo()
            return
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()
        except Exception as exc:  # pragma: no cover - network failures
            self._handle_art_failure(str(exc))
            return

        try:
            image = PILImage.open(BytesIO(response.content)).convert("RGB")
        except Exception as exc:  # pragma: no cover - image decode issues
            self._handle_art_failure(str(exc))
            return

        renderable: Optional[RenderableType]
        if self._supports_image_rendering() and RichImage is not None:
            renderable = RichImage.from_pil(image, width=ARTWORK_WIDTH)
        else:
            renderable = self._image_to_ansi(image, width=ARTWORK_WIDTH)

        if renderable is None:
            self._handle_art_failure("Échec de la conversion de la pochette RTL2.")
            return

        self._cached_art = renderable
        self._apply_artwork(renderable)

    def _handle_art_failure(self, _message: str) -> None:
        self._cached_art = None
        self._show_fallback_logo()

    def _apply_artwork(self, art: Optional[RenderableType]) -> None:
        if self._art_widget is None:
            return
        if art is None:
            self._art_widget.update("")
        else:
            renderable = art if isinstance(art, Align) else Align.center(art)
            self._art_widget.update(renderable)

    def _show_fallback_logo(self) -> None:
        if self._logo_cached is not None:
            self._cached_art = self._logo_cached
            self._apply_artwork(self._logo_cached)
            return

        if self._supports_image_rendering() and PILImage is not None and RichImage is not None:
            try:
                data = base64.b64decode(FALLBACK_LOGO_BASE64)
                image = PILImage.open(BytesIO(data)).convert("RGB")
                rich_image = RichImage.from_pil(image, width=FALLBACK_LOGO_WIDTH)
                self._logo_cached = rich_image
                self._cached_art = rich_image
                self._apply_artwork(rich_image)
                return
            except Exception:  # pragma: no cover - decoding issues
                pass

        ansi_logo = self._get_ansi_logo()
        if ansi_logo is not None:
            self._cached_art = ansi_logo
            self._apply_artwork(ansi_logo)
            return
        fallback = self._fallback_logo()
        self._logo_cached = fallback
        self._cached_art = fallback
        self._apply_artwork(fallback)

    def _get_ansi_logo(self) -> Optional[RenderableType]:
        if self._ansi_logo is not None:
            return self._ansi_logo
        ansi_path = Path(__file__).with_name("assets") / "rtl2_logo_ansi.txt"
        try:
            ansi_art = ansi_path.read_text()
        except Exception:
            return None
        if not ansi_art.strip():
            return None
        ansi_text = Text.from_ansi(ansi_art)
        panel = Panel(Align.center(ansi_text), border_style="red")
        self._ansi_logo = panel
        return panel

    def _fallback_logo(self) -> RenderableType:
        text = Text(justify="center")
        text.append(" RTL2 ", style="bold white on red")
        text.append("\n")
        text.append(" www.rtl2.fr ", style="bold red on #ffd166")
        panel = Panel(text, border_style="red", padding=(0, 4))
        return Align.center(panel)

    def _supports_image_rendering(self) -> bool:
        console = getattr(self, "console", None)
        return bool(getattr(getattr(console, "features", None), "image", False))

    def _image_to_ansi(self, image: "PILImage.Image", *, width: int) -> Optional[RenderableType]:
        if PILImage is None:
            return None
        if image.width == 0 or image.height == 0:
            return None

        aspect_ratio = image.height / image.width
        target_height = max(1, int(round(aspect_ratio * width * 0.5)))
        try:
            resized = image.resize(
                (width, target_height),
                resample=getattr(PILImage, "BICUBIC", PILImage.BILINEAR),
            )
        except Exception:
            return None

        block = Text()
        for y in range(resized.height):
            if y:
                block.append("\n")
            line = Text()
            for x in range(resized.width):
                r, g, b = resized.getpixel((x, y))
                line.append(" ", style=Style(bgcolor=f"#{r:02x}{g:02x}{b:02x}"))
            block.append_text(line)

        return Panel(block, border_style="#ffcf53", padding=0)

    def _update_status_display(self) -> None:
        if self._status_locked:
            return
        if self.playing:
            message = "▶ Playing RTL2 live"
        else:
            message = "|| Paused"
        self.status_message = message

    @staticmethod
    def _format_elapsed(seconds: int) -> str:
        hours, remainder = divmod(seconds, 3600)
        minutes, secs = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def _handle_stream_error(self, message: str) -> None:
        self.call_from_thread(lambda: self._report_error(message))

    def _report_error(self, message: str) -> None:
        self._status_locked = True
        if self._spark_timer is not None:
            self._spark_timer.pause()
        if self._play_started_at is not None:
            self._elapsed_accum += monotonic() - self._play_started_at
            self._play_started_at = None
        self._flatten_sparkline()
        self.playing = False
        self.status_message = message
        self.notify(message, severity="error")

    async def on_shutdown(self, event: events.Shutdown) -> None:
        await super().on_shutdown(event)
        if self._status_poll is not None:
            self._status_poll.stop()
        if self._track_timer is not None:
            self._track_timer.stop()
        if self._track_task is not None:
            self._track_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._track_task
        if self._art_task is not None:
            self._art_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._art_task
        if self._spark_timer is not None:
            self._spark_timer.stop()
        if self._player is not None:
            self._player.close()


def run() -> None:
    """Entry point for launching the Textual RTL2 player."""

    app = RTL2PlayerApp()
    app.run()


__all__ = ["RTL2PlayerApp", "run", "STREAM_URL"]
