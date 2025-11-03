"""Fetch metadata for the currently playing RTL2 track."""

from __future__ import annotations

import asyncio
import html
import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

import httpx

PARIS_TZ = ZoneInfo("Europe/Paris")
DATE_FORMAT = "%d-%m-%Y"
URL_TEMPLATE = "https://www.rtl2.fr/quel-est-ce-titre/{date}"
USER_AGENT = "rtl2textual/0.1 (+https://github.com/)"


@dataclass
class TrackInfo:
    """Information about the currently playing track."""

    artist: str
    title: str
    fetched_at: datetime
    thumbnail_url: Optional[str] = None


class TrackFetchError(RuntimeError):
    """Raised when the track metadata cannot be retrieved or parsed."""


JSON_PATTERNS = [
    re.compile(
        r'"artist"\s*:\s*"(?P<artist>[^"]+)"[^}]*?"title"\s*:\s*"(?P<title>[^"]+)"',
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(
        r'"title"\s*:\s*"(?P<title>[^"]+)"[^}]*?"artist"\s*:\s*"(?P<artist>[^"]+)"',
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(
        r'"artiste"\s*:\s*"(?P<artist>[^"]+)"[^}]*?"titre"\s*:\s*"(?P<title>[^"]+)"',
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(
        r'"titre"\s*:\s*"(?P<title>[^"]+)"[^}]*?"artiste"\s*:\s*"(?P<artist>[^"]+)"',
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(
        r'data-artiste="(?P<artist>[^"]+)"[^>]*data-titre="(?P<title>[^"]+)"',
        re.IGNORECASE,
    ),
    re.compile(
        r'data-title="(?P<title>[^"]+)"[^>]*data-artist="(?P<artist>[^"]+)"',
        re.IGNORECASE,
    ),
]

CARD_INFO_PATTERN = re.compile(
    r'<div[^>]+class="[^"]*card-qect[^"]*"[^>]*data-qect-info="(?P<info>[^"]+)"',
    re.IGNORECASE,
)

PLAYER_COVER_PATTERN = re.compile(
    r'<div[^>]+class="[^"]*container-cover[^"]*"[^>]*>(?P<cover>.*?)</div>',
    re.IGNORECASE | re.DOTALL,
)
PLAYER_TITLE_PATTERN = re.compile(
    r'<div[^>]+data-player-title[^>]*>(?P<title>.*?)</div>',
    re.IGNORECASE | re.DOTALL,
)
PLAYER_ARTIST_PATTERN = re.compile(
    r'<div[^>]+data-player-hosts[^>]*>(?P<artist>.*?)</div>',
    re.IGNORECASE | re.DOTALL,
)

SRCSET_PATTERN = re.compile(r'(?:data-srcset|srcset)\s*=\s*"(?P<srcset>[^"]+)"', re.IGNORECASE)
IMG_SRC_PATTERN = re.compile(r'(?:data-src|src)\s*=\s*"(?P<src>[^"]+)"', re.IGNORECASE)

TITLE_PATTERNS = [
    re.compile(
        r'class="[^"]*(?:song|timeline|current|titre)[^"]*(?:title|titre)[^"]*"[^>]*>(?P<title>[^<]+)',
        re.IGNORECASE,
    ),
]

ARTIST_PATTERNS = [
    re.compile(
        r'class="[^"]*(?:song|timeline|current|artiste|artist)[^"]*(?:artist|artiste)[^"]*"[^>]*>(?P<artist>[^<]+)',
        re.IGNORECASE,
    ),
]


def _normalise(text: str) -> str:
    """Normalise whitespace and convert HTML entities."""

    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _extract_from_patterns(html_text: str) -> Optional[tuple[str, str, Optional[str]]]:
    """Attempt to extract artist/title/thumbnail using a set of regex patterns."""

    card_match = CARD_INFO_PATTERN.search(html_text)
    if card_match:
        raw_info = html.unescape(card_match.group("info"))
        try:
            info = json.loads(raw_info)
        except json.JSONDecodeError:
            info = None
        if isinstance(info, dict):
            artist = _normalise(str(info.get("singer", "")))
            title = _normalise(str(info.get("title", "")))
            thumbnail = str(info.get("thumbnail") or "").strip() or None
            if thumbnail is None:
                snippet = html_text[card_match.end() : card_match.end() + 4000]
                thumbnail = _extract_thumbnail_from_markup(snippet)
            if (not artist or not title) or thumbnail is None:
                player_info = _extract_from_player_markup(html_text)
                if player_info is not None:
                    p_artist, p_title, player_thumbnail = player_info
                    artist = artist or p_artist
                    title = title or p_title
                    if player_thumbnail:
                        thumbnail = player_thumbnail
            if artist or title:
                return artist, title, thumbnail

    for pattern in JSON_PATTERNS:
        match = pattern.search(html_text)
        if match:
            artist = _normalise(match.group("artist"))
            title = _normalise(match.group("title"))
            if artist or title:
                return artist, title, None

    # Fallback to paired class-based extraction
    title_match = None
    for pattern in TITLE_PATTERNS:
        title_match = pattern.search(html_text)
        if title_match:
            break

    artist_match = None
    for pattern in ARTIST_PATTERNS:
        artist_match = pattern.search(html_text)
        if artist_match:
            break

    if title_match and artist_match:
        title = _normalise(title_match.group("title"))
        artist = _normalise(artist_match.group("artist"))
        if artist or title:
            return artist, title, None

    player_info = _extract_from_player_markup(html_text)
    if player_info is not None:
        return player_info

    return None


def _extract_thumbnail_from_markup(markup: str) -> Optional[str]:
    """Search nearby markup for an album-art URL."""

    for srcset_match in SRCSET_PATTERN.finditer(markup):
        srcset = srcset_match.group("srcset")
        candidate = _select_from_srcset(srcset)
        if candidate:
            return candidate

    for img_match in IMG_SRC_PATTERN.finditer(markup):
        src = img_match.group("src").strip()
        if not src or src.lower().startswith("data:"):
            continue
        return src

    return None


def _select_from_srcset(srcset: str) -> Optional[str]:
    """Pick the first usable URL from a srcset attribute."""

    for entry in srcset.split(","):
        url = entry.strip().split(" ")[0]
        if url.startswith("http"):
            return url
    return None


def _extract_from_player_markup(html_text: str) -> Optional[tuple[str, str, Optional[str]]]:
    """Handle the fullscreen player section that exposes title/artist/cover."""

    cover_match = PLAYER_COVER_PATTERN.search(html_text)
    cover_url = None
    if cover_match:
        cover_markup = cover_match.group("cover")
        cover_url = _extract_thumbnail_from_markup(cover_markup)

    title_match = PLAYER_TITLE_PATTERN.search(html_text)
    artist_match = PLAYER_ARTIST_PATTERN.search(html_text)
    if not title_match and not artist_match:
        return None

    title = _normalise(_strip_tags(title_match.group("title")) if title_match else "")
    artist = _normalise(_strip_tags(artist_match.group("artist")) if artist_match else "")

    if not artist and not title:
        return None

    return artist, title, cover_url


def _strip_tags(fragment: str) -> str:
    """Remove HTML tags and collapse whitespace."""

    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


async def fetch_current_track(timeout: float = 10.0) -> Optional[TrackInfo]:
    """Fetch the current RTL2 track metadata.

    Args:
        timeout: Request timeout in seconds.

    Returns:
        TrackInfo if parsing succeeded, otherwise None.

    Raises:
        TrackFetchError: If the request fails irrecoverably.
    """

    paris_now = datetime.now(PARIS_TZ)
    date_fragment = paris_now.strftime(DATE_FORMAT)
    url = URL_TEMPLATE.format(date=date_fragment)

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    try:
        async with httpx.AsyncClient(timeout=timeout, headers=headers) as client:
            response = await client.get(url)
            response.raise_for_status()
    except (httpx.HTTPError, asyncio.TimeoutError) as exc:
        raise TrackFetchError(f"Impossible de récupérer le titre RTL2 ({exc})") from exc

    artist_title = _extract_from_patterns(response.text)
    if artist_title is None:
        return None

    artist, title, thumbnail = artist_title
    fetched_at = paris_now
    return TrackInfo(artist=artist, title=title, fetched_at=fetched_at, thumbnail_url=thumbnail)


__all__ = ["TrackInfo", "TrackFetchError", "fetch_current_track"]
