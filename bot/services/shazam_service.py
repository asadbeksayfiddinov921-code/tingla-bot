from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from shazamio import Shazam


@dataclass
class RecognizedTrack:
    title: str
    artist: str
    album: str
    cover_url: Optional[str] = None
    shazam_url: Optional[str] = None


class ShazamService:
    """Identify songs from voice messages, audio files, or video clips via ShazamIO."""

    def __init__(self) -> None:
        self._shazam = Shazam()

    async def recognize(self, file_path: Path) -> Optional[RecognizedTrack]:
        """Run Shazam recognition on `file_path` and return metadata if matched."""
        result = await self._shazam.recognize(str(file_path))
        track = result.get("track")
        if not track:
            return None

        album = "—"
        for section in track.get("sections", []):
            for meta in section.get("metadata", []):
                if meta.get("title") == "Album":
                    album = meta.get("text", "—")
                    break

        images = track.get("images") or {}
        cover_url = images.get("coverarthq") or images.get("coverart")

        return RecognizedTrack(
            title=track.get("title") or "Unknown",
            artist=track.get("subtitle") or "Unknown",
            album=album,
            cover_url=cover_url,
            shazam_url=track.get("url"),
        )
