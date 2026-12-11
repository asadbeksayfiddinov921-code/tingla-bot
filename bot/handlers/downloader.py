import logging
import uuid
from collections import OrderedDict
from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, FSInputFile, Message

from bot.config import Settings
from bot.database import Database
from bot.keyboards import extract_audio_keyboard
from bot.locales import t
from bot.services import MTProtoUploader, MediaDownloader

logger = logging.getLogger("tinglabot.downloader")

router = Router(name="downloader")

# Bounded LRU-style cache mapping short tokens -> (url, platform)
_URL_CACHE: OrderedDict[str, tuple[str, str]] = OrderedDict()
_MAX_CACHE = 1000


def _cache_url(url: str, platform: str) -> str:
    token = uuid.uuid4().hex[:10]
    _URL_CACHE[token] = (url, platform)
    if len(_URL_CACHE) > _MAX_CACHE:
        _URL_CACHE.popitem(last=False)
    return token


@router.message(F.text.regexp(r"https?://[^\s]+"))
async def handle_video_link(
    message: Message,
    bot: Bot,
    db: Database,
    downloader: MediaDownloader,
    mtproto: MTProtoUploader,
    settings: Settings,
    lang: str,
) -> None:
    """Download video (or photo for Pinterest/Threads) from supported social media links."""
    url = downloader.extract_url(message.text or "")
    if not url:
        return

    platform = downloader.detect_platform(url)
    if not platform:
        await message.answer(t(lang, "unsupported_link"))
        return

    status_msg = await message.answer(t(lang, "downloading"))
    media = None
    try:
        await bot.send_chat_action(chat_id=message.chat.id, action="upload_video")
        media = await downloader.download_video(url, platform)

        if not media.file_path.exists():
            await status_msg.edit_text(t(lang, "download_error"))
            return

        file_size = media.file_path.stat().st_size
        bot_api_limit = 50 * 1024 * 1024
        max_limit_mb = settings.effective_max_file_size_mb

        if file_size > max_limit_mb * 1024 * 1024:
            await status_msg.edit_text(t(lang, "file_too_large", limit=max_limit_mb))
            return

        me = await bot.get_me()
        caption = t(lang, "video_caption", bot_username=me.username or "tinglabot")

        if media.media_type == "photo":
            await message.answer_photo(
                photo=FSInputFile(media.file_path),
                caption=caption,
            )
        elif file_size > bot_api_limit and mtproto.enabled:
            await mtproto.send_video(
                chat_id=message.chat.id,
                file_path=media.file_path,
                caption=caption,
                duration=media.duration,
            )
        else:
            token = _cache_url(url, platform)
            await message.answer_video(
                video=FSInputFile(media.file_path),
                caption=caption,
                duration=media.duration or None,
                supports_streaming=True,
                reply_markup=extract_audio_keyboard(lang, token),
            )
        await status_msg.delete()

        if message.from_user:
            await db.log_activity(
                user_id=message.from_user.id,
                action_type="download_video",
                platform=platform,
                query=url,
            )
    except Exception as exc:
        logger.exception("Video download failed for %s: %s", url, exc)
        await status_msg.edit_text(t(lang, "download_error"))
    finally:
        if media:
            downloader.cleanup(media.file_path)


@router.callback_query(F.data.startswith("dl_audio:"))
async def cb_extract_audio(
    callback: CallbackQuery,
    bot: Bot,
    db: Database,
    downloader: MediaDownloader,
    mtproto: MTProtoUploader,
    settings: Settings,
    lang: str,
) -> None:
    """Extract and send audio (MP3) from a previously downloaded video URL."""
    token = callback.data.split(":", 1)[1]
    cached = _URL_CACHE.get(token)
    if not cached:
        await callback.answer(t(lang, "download_error"), show_alert=True)
        return

    url, platform = cached
    await callback.answer(t(lang, "downloading"))

    media = None
    try:
        if callback.message:
            await bot.send_chat_action(chat_id=callback.message.chat.id, action="upload_audio")
        media = await downloader.download_audio(url, platform)

        if not media.file_path.exists():
            if callback.message:
                await callback.message.answer(t(lang, "download_error"))
            return

        file_size = media.file_path.stat().st_size
        max_limit_mb = settings.effective_max_file_size_mb
        if file_size > max_limit_mb * 1024 * 1024:
            if callback.message:
                await callback.message.answer(
                    t(lang, "file_too_large", limit=max_limit_mb)
                )
            return

        if callback.message:
            if file_size > 50 * 1024 * 1024 and mtproto.enabled:
                await mtproto.send_audio(
                    chat_id=callback.message.chat.id,
                    file_path=media.file_path,
                    title=media.title,
                    performer=media.performer or "Tingla Bot",
                    duration=media.duration,
                )
            else:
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
                platform=platform,
                query=url,
            )
    except Exception as exc:
        logger.exception("Audio extraction failed for %s: %s", url, exc)
        if callback.message:
            await callback.message.answer(t(lang, "download_error"))
    finally:
        if media:
            downloader.cleanup(media.file_path)
