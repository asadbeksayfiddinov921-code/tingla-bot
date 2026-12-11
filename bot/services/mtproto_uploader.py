import logging
from pathlib import Path
from typing import Optional

from telethon import TelegramClient
from telethon.tl.types import DocumentAttributeAudio, DocumentAttributeVideo

logger = logging.getLogger("tinglabot.mtproto")


class MTProtoUploader:
    """Optional Telethon uploader for sending large files (>50 MB up to 2 GB) using API_ID & API_HASH."""

    def __init__(
        self,
        api_id: Optional[int],
        api_hash: Optional[str],
        bot_token: str,
        session_dir: Path,
    ) -> None:
        self.api_id = api_id
        self.api_hash = api_hash
        self.bot_token = bot_token
        self.session_path = session_dir / "mtproto_bot"
        self._client: Optional[TelegramClient] = None

    @property
    def enabled(self) -> bool:
        return self._client is not None and self._client.is_connected()

    async def start(self) -> None:
        """Start Telethon bot session if API_ID and API_HASH are configured."""
        if not (self.api_id and self.api_hash):
            logger.info("API_ID/API_HASH not set; MTProto large-file uploader disabled (50 MB Bot API limit).")
            return
        try:
            self._client = TelegramClient(str(self.session_path), self.api_id, self.api_hash)
            await self._client.start(bot_token=self.bot_token)
            logger.info("MTProtoUploader started (up to 2000 MB uploads enabled).")
        except Exception as exc:
            logger.warning("Failed to start MTProtoUploader: %s", exc)
            self._client = None

    async def stop(self) -> None:
        """Disconnect Telethon client."""
        if self._client is not None:
            await self._client.disconnect()
            self._client = None

    async def send_video(
        self,
        chat_id: int,
        file_path: Path,
        caption: str,
        duration: int = 0,
    ) -> None:
        if not self._client:
            raise RuntimeError("MTProtoUploader is not enabled.")
        await self._client.send_file(
            entity=chat_id,
            file=str(file_path),
            caption=caption,
            parse_mode="html",
            supports_streaming=True,
            attributes=[DocumentAttributeVideo(duration=duration, w=0, h=0, supports_streaming=True)],
        )

    async def send_audio(
        self,
        chat_id: int,
        file_path: Path,
        title: str,
        performer: str,
        duration: int = 0,
    ) -> None:
        if not self._client:
            raise RuntimeError("MTProtoUploader is not enabled.")
        await self._client.send_file(
            entity=chat_id,
            file=str(file_path),
            attributes=[
                DocumentAttributeAudio(
                    duration=duration,
                    title=title[:64],
                    performer=performer[:64],
                )
            ],
        )
