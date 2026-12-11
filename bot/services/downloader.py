import asyncio
import html as html_lib
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional
import aiohttp
import yt_dlp

URL_REGEX = re.compile(r"https?://[^\s]+", re.IGNORECASE)
OG_IMAGE_REGEX = re.compile(
    r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)

SUPPORTED_PLATFORMS: Dict[str, tuple[str, ...]] = {
    "instagram": ("instagram.com", "instagr.am"),
    "tiktok": ("tiktok.com", "vm.tiktok.com", "vt.tiktok.com"),
    "youtube": ("youtube.com", "youtu.be", "music.youtube.com"),
    "pinterest": ("pinterest.com", "pin.it"),
    "threads": ("threads.net",),
    "likee": ("likee.video", "l.likee.video"),
    "snapchat": ("snapchat.com", "t.snapchat.com"),
    "twitter": ("twitter.com", "x.com", "t.co"),
    "facebook": ("facebook.com", "fb.watch"),
}


@dataclass
class DownloadedMedia:
    file_path: Path
    title: str
    platform: str
    media_type: str = "video"
    duration: int = 0
    performer: Optional[str] = None
    thumbnail_url: Optional[str] = None


@dataclass
class MusicSearchResult:
    video_id: str
    title: str
    artist: str
    duration: int
    url: str


class MediaDownloader:
    """Async wrapper around yt-dlp for downloading videos, audio, and searching music."""

    def __init__(self, download_dir: Path, max_file_size_mb: int = 50) -> None:
        self.download_dir = download_dir
        self.max_bytes = max_file_size_mb * 1024 * 1024
        self.download_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def extract_url(text: str) -> Optional[str]:
        match = URL_REGEX.search(text or "")
        return match.group(0) if match else None

    @staticmethod
    def detect_platform(url: str) -> Optional[str]:
        lowered = url.lower()
        for platform, domains in SUPPORTED_PLATFORMS.items():
            if any(domain in lowered for domain in domains):
                return platform
        return None

    def _base_ydl_opts(self, output_template: str) -> Dict[str, object]:
        return {
            "outtmpl": output_template,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "max_filesize": self.max_bytes,
            "socket_timeout": 20,
            "retries": 2,
        }

    async def download_video(self, url: str, platform: str) -> DownloadedMedia:
        """Download video (preferring mp4 <= max_bytes) in a worker thread."""
        job_id = uuid.uuid4().hex[:12]
        out_tmpl = str(self.download_dir / f"{job_id}.%(ext)s")

        opts = self._base_ydl_opts(out_tmpl)
        opts.update(
            {
                "format": (
                    f"bestvideo[ext=mp4][filesize<={self.max_bytes}]+bestaudio[ext=m4a]/"
                    f"best[ext=mp4][filesize<={self.max_bytes}]/best[ext=mp4]/best"
                ),
                "merge_output_format": "mp4",
            }
        )

        def _run() -> DownloadedMedia:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                file_path = Path(ydl.prepare_filename(info))
                if not file_path.exists():
                    mp4_candidate = file_path.with_suffix(".mp4")
                    if mp4_candidate.exists():
                        file_path = mp4_candidate
                return DownloadedMedia(
                    file_path=file_path,
                    title=info.get("title") or "Video",
                    platform=platform,
                    duration=int(info.get("duration") or 0),
                    performer=info.get("uploader"),
                    thumbnail_url=info.get("thumbnail"),
                )

        try:
            return await asyncio.to_thread(_run)
        except Exception:
            if platform in {"pinterest", "threads", "instagram"}:
                photo = await self._download_og_image(url, platform, job_id)
                if photo:
                    return photo
            raise

    async def _download_og_image(
        self, url: str, platform: str, job_id: str
    ) -> Optional[DownloadedMedia]:
        """Fallback for image-only posts (Pinterest pins, Threads/Instagram photos)."""
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            )
        }
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
            async with session.get(url, allow_redirects=True) as resp:
                if resp.status != 200:
                    return None
                page_html = await resp.text()

            match = OG_IMAGE_REGEX.search(page_html)
            if not match:
                return None

            img_url = html_lib.unescape(match.group(1))
            async with session.get(img_url) as img_resp:
                if img_resp.status != 200:
                    return None
                data = await img_resp.read()
                if len(data) > self.max_bytes:
                    return None
                img_path = self.download_dir / f"{job_id}.jpg"
                img_path.write_bytes(data)
                return DownloadedMedia(
                    file_path=img_path,
                    title="Photo",
                    platform=platform,
                    media_type="photo",
                )

    async def download_audio(self, url: str, platform: str = "youtube") -> DownloadedMedia:
        """Download audio stream (MP3 if ffmpeg is available, otherwise m4a/webm)."""
        job_id = uuid.uuid4().hex[:12]
        out_tmpl = str(self.download_dir / f"{job_id}.%(ext)s")

        opts = self._base_ydl_opts(out_tmpl)
        opts.update(
            {
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
            }
        )

        def _run(use_postprocessor: bool) -> DownloadedMedia:
            run_opts = dict(opts)
            if not use_postprocessor:
                run_opts.pop("postprocessors", None)
                run_opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
            with yt_dlp.YoutubeDL(run_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                base_path = Path(ydl.prepare_filename(info))
                mp3_path = base_path.with_suffix(".mp3")
                final_path = mp3_path if mp3_path.exists() else base_path
                return DownloadedMedia(
                    file_path=final_path,
                    title=info.get("title") or "Audio",
                    platform=platform,
                    duration=int(info.get("duration") or 0),
                    performer=info.get("artist") or info.get("uploader"),
                    thumbnail_url=info.get("thumbnail"),
                )

        try:
            return await asyncio.to_thread(_run, True)
        except Exception:
            # Fallback if ffmpeg is not installed on the host
            return await asyncio.to_thread(_run, False)

    async def search_music(self, query: str, limit: int = 6) -> List[MusicSearchResult]:
        """Search YouTube for music tracks matching `query`."""
        opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
            "skip_download": True,
        }

        def _search() -> List[MusicSearchResult]:
            results: List[MusicSearchResult] = []
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)
                entries = info.get("entries") or []
                for entry in entries:
                    video_id = entry.get("id")
                    if not video_id:
                        continue
                    results.append(
                        MusicSearchResult(
                            video_id=video_id,
                            title=entry.get("title") or "Unknown track",
                            artist=entry.get("uploader") or entry.get("channel") or "Unknown",
                            duration=int(entry.get("duration") or 0),
                            url=f"https://www.youtube.com/watch?v={video_id}",
                        )
                    )
            return results

        return await asyncio.to_thread(_search)

    @staticmethod
    def cleanup(path: Optional[Path]) -> None:
        """Delete temporary downloaded file if it exists."""
        if path and path.exists():
            try:
                path.unlink()
            except OSError:
                pass
