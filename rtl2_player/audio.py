"""Audio playback support for the RTL2 Textual player."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Callable, Optional


class AudioBackendError(RuntimeError):
    """Raised when the audio backend cannot be initialised or used."""


@dataclass
class PlaybackStatus:
    """Represents the current playback state."""

    is_playing: bool
    volume: int


class VLCStreamPlayer:
    """Thin wrapper around python-vlc for streaming audio playback."""

    def __init__(self, stream_url: str, *, on_error: Optional[Callable[[str], None]] = None) -> None:
        self.stream_url = stream_url
        self._on_error = on_error
        self._lock = threading.RLock()
        self._volume = 70

        try:
            import vlc  # type: ignore
        except Exception as exc:  # pragma: no cover - import guard
            raise AudioBackendError(
                "python-vlc is required to play the RTL2 stream. Please install libVLC and python-vlc."
            ) from exc

        self._vlc = vlc

        try:
            self._instance = vlc.Instance()
            self._player = self._instance.media_player_new()
        except Exception as exc:  # pragma: no cover - lib initialisation failure
            raise AudioBackendError("Failed to initialise the VLC media player") from exc

        event_manager = self._player.event_manager()
        event_manager.event_attach(vlc.EventType.MediaPlayerEncounteredError, self._handle_error)

    def _handle_error(self, _event) -> None:  # pragma: no cover - relies on VLC callback
        callback = self._on_error
        if callback is not None:
            callback("Unable to continue streaming RTL2. Please check your connection and retry.")

    def play(self) -> None:
        """Start playback of the configured stream."""
        with self._lock:
            media = self._instance.media_new(self.stream_url)
            self._player.set_media(media)
            result = self._player.play()
            if result == -1:
                raise AudioBackendError("Failed to start streaming from RTL2.")
            self._player.audio_set_volume(self._volume)

    def pause(self) -> None:
        """Pause playback if currently playing."""
        with self._lock:
            if self._player.is_playing():
                self._player.set_pause(True)

    def resume(self) -> None:
        """Resume playback if currently paused."""
        with self._lock:
            self._player.set_pause(False)
            self._player.audio_set_volume(self._volume)

    def stop(self) -> None:
        """Stop playback and reset the stream."""
        with self._lock:
            self._player.stop()

    def toggle(self) -> bool:
        """Toggle playback state.

        Returns:
            bool: True if playback is now active, False if paused.
        """
        with self._lock:
            if self._player.is_playing():
                self._player.set_pause(True)
                return False
            self.resume()
            return True

    def increase_volume(self, step: int = 5) -> int:
        with self._lock:
            self._volume = max(0, min(100, self._volume + step))
            self._player.audio_set_volume(self._volume)
            return self._volume

    def decrease_volume(self, step: int = 5) -> int:
        return self.increase_volume(-step)

    def get_status(self) -> PlaybackStatus:
        with self._lock:
            playing = bool(self._player.is_playing())
            volume = self._player.audio_get_volume()
            if volume < 0:
                volume = self._volume
            return PlaybackStatus(is_playing=playing, volume=volume)

    def close(self) -> None:
        with self._lock:
            self._player.stop()
            self._player.release()
            self._instance.release()


__all__ = ["VLCStreamPlayer", "AudioBackendError", "PlaybackStatus"]
