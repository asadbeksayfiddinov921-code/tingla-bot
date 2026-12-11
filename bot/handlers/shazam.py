import logging
import uuid
from collections import OrderedDict
from html import escape
from pathlib import Path
from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, FSInputFile, Message

from bot.config import Settings
from bot.database import Database
from bot.keyboards import shazam_download_keyboard
from bot.locales import t
from bot.services import MediaDownloader, ShazamService

logger = logging.getLogger("tinglabot.shazam")

router = Router(name="shazam")

_SHAZAM_CACHE: OrderedDict[str, str] = OrderedDict()
_MAX_CACHE = 1000


def _cache_query(query: str) -> str:
    token = uuid.uuid4().hex[:10]
    _SHAZAM_CACHE[token] = query
    if len(_SHAZAM_CACHE) > _MAX_CACHE:
        _SHAZAM_CACHE.popitem(last=False)
    return token


@router.message(F.voice | F.audio | F.video | F.video_note)
async def handle_shazam_media(
    message: Message,
    bot: Bot,
    db: Database,
    downloader: MediaDownloader,
    shazam: ShazamService,
    settings: Settings,
    lang: str,
) -> None:
    """Recognize music from voice note, audio, video, or video_note."""
    file_obj = message.voice or message.audio or message.video or message.video_note
    if file_obj is None:
        return

    if getattr(file_obj, "file_size", 0) > 20 * 1024 * 1024:
        await message.answer(t(lang, "file_too_large", limit=20))
        return

    status_msg = await message.answer(t(lang, "recognizing"))
    temp_path: Path | None = None
    try:
        tg_file = await bot.get_file(file_obj.file_id)
        ext = Path(tg_file.file_path or "sample.ogg").suffix or ".ogg"
        temp_path = settings.download_dir / f"shazam_{uuid.uuid4().hex[:10]}{ext}"
        await bot.download_file(tg_file.file_path, destination=temp_path)

        track = await shazam.recognize(temp_path)
        if not track:
            await status_msg.edit_text(t(lang, "shazam_not_found"))
            return

        caption = t(
            lang,
            "shazam_found",
            title=escape(track.title),
            artist=escape(track.artist),
            album=escape(track.album),
        )
        token = _cache_query(f"{track.artist} - {track.title}")
        kb = shazam_download_keyboard(lang, token)

        if track.cover_url:
            await message.answer_photo(
                photo=track.cover_url,
                caption=caption,
                reply_markup=kb,
            )
            await status_msg.delete()
        else:
            await status_msg.edit_text(caption, reply_markup=kb)

        if message.from_user:
            await db.log_activity(
                user_id=message.from_user.id,
                action_type="shazam",
                platform="shazam",
                query=f"{track.artist} - {track.title}",
            )
    except Exception as exc:
        logger.exception("Shazam recognition error: %s", exc)
        await status_msg.edit_text(t(lang, "shazam_not_found"))
    finally:
        downloader.cleanup(temp_path)


@router.callback_query(F.data.startswith("shazam_dl:"))
async def cb_download_shazam_track(
    callback: CallbackQuery,
    bot: Bot,
    db: Database,
    downloader: MediaDownloader,
    settings: Settings,
    lang: str,
) -> None:
    """Search and download the recognized track from YouTube."""
    token = callback.data.split(":", 1)[1]
    query = _SHAZAM_CACHE.get(token)
    if not query:
        await callback.answer(t(lang, "download_error"), show_alert=True)
        return

    await callback.answer(t(lang, "downloading"))
    media = None
    try:
        results = await downloader.search_music(query, limit=1)
        if not results:
            if callback.message:
                await callback.message.answer(t(lang, "no_results", query=escape(query)))
            return

        if callback.message:
            await bot.send_chat_action(chat_id=callback.message.chat.id, action="upload_audio")

        media = await downloader.download_audio(results[0].url, platform="youtube")
        if media.file_path.stat().st_size > settings.max_file_size_mb * 1024 * 1024:
            if callback.message:
                await callback.message.answer(
                    t(lang, "file_too_large", limit=settings.max_file_size_mb)
                )
            return

        if callback.message:
            await callback.message.answer_audio(
                audio=FSInputFile(media.file_path),
                title=media.title[:64],
                performer=(media.performer or "Tingla Bot")[:64],
                duration=media.duration or None,
            )
        if callback.from_user:
            await db.log_activity(
                user_id=callback.from_user.id,
                action_type="download_audio",
                platform="youtube",
                query=query,
            )
    except Exception as exc:
        logger.exception("Shazam track download error: %s", exc)
        if callback.message:
            await callback.message.answer(t(lang, "download_error"))
    finally:
        if media:
            downloader.cleanup(media.file_path)
