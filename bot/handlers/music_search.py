import logging
import uuid
from collections import OrderedDict
from html import escape
from typing import List
from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message,
)

from bot.config import Settings
from bot.database import Database
from bot.keyboards import search_results_keyboard
from bot.locales import t
from bot.services import MTProtoUploader, MediaDownloader, MusicSearchResult

logger = logging.getLogger("tinglabot.search")

router = Router(name="music_search")

PAGE_SIZE = 10
_SEARCH_CACHE: OrderedDict[str, tuple[str, List[MusicSearchResult]]] = OrderedDict()
_MAX_CACHE = 500


def _cache_search(query: str, results: List[MusicSearchResult]) -> str:
    token = uuid.uuid4().hex[:8]
    _SEARCH_CACHE[token] = (query, results)
    if len(_SEARCH_CACHE) > _MAX_CACHE:
        _SEARCH_CACHE.popitem(last=False)
    return token


def _format_duration(seconds: int) -> str:
    if not seconds:
        return "0:00"
    mins, secs = divmod(seconds, 60)
    return f"{mins}:{secs:02d}"


def _format_results_page(
    query: str,
    results: List[MusicSearchResult],
    page: int = 0,
) -> str:
    start = page * PAGE_SIZE
    page_items = results[start : start + PAGE_SIZE]
    lines = [f"🔍 <code>{escape(query)}</code>\n"]
    for idx, item in enumerate(page_items, start=1):
        dur = _format_duration(item.duration)
        lines.append(f"<b>{idx}.</b> {escape(item.title)} <b>{dur}</b>")
    return "\n".join(lines)


async def _perform_search(
    message: Message,
    query: str,
    db: Database,
    downloader: MediaDownloader,
    lang: str,
) -> None:
    if len(query) < 2:
        return

    status_msg = await message.answer(t(lang, "searching"))
    try:
        results = await downloader.search_music(query, limit=20)
        if not results:
            await status_msg.edit_text(t(lang, "no_results", query=escape(query)))
            return

        token = _cache_search(query, results)
        await status_msg.edit_text(
            _format_results_page(query, results, page=0),
            reply_markup=search_results_keyboard(results, token, page=0, page_size=PAGE_SIZE),
        )
        if message.from_user:
            await db.log_activity(
                user_id=message.from_user.id,
                action_type="search_music",
                platform="youtube",
                query=query,
            )
    except Exception as exc:
        logger.exception("Music search failed for '%s': %s", query, exc)
        await status_msg.edit_text(t(lang, "no_results", query=escape(query)))


@router.message(Command("search", "music"))
async def cmd_search_music(
    message: Message,
    command: CommandObject,
    db: Database,
    downloader: MediaDownloader,
    lang: str,
) -> None:
    """Search music via /search <query> (works in both private chats and groups)."""
    query = (command.args or "").strip()
    await _perform_search(message, query, db, downloader, lang)


@router.message(F.text & ~F.text.startswith("/"))
async def handle_music_search(
    message: Message,
    bot: Bot,
    db: Database,
    downloader: MediaDownloader,
    lang: str,
) -> None:
    """Search for music by song title, artist, or lyrics snippet."""
    query = (message.text or "").strip()
    if message.chat.type != "private":
        me = await bot.get_me()
        mention = f"@{me.username}" if me.username else ""
        if not mention or mention.lower() not in query.lower():
            return
        query = query.replace(mention, "").replace(mention.lower(), "").strip()

    await _perform_search(message, query, db, downloader, lang)


@router.callback_query(F.data.startswith("search_page:"))
async def cb_search_page(callback: CallbackQuery) -> None:
    """Paginate between search result pages."""
    _, token, page_str = callback.data.split(":", 2)
    page = int(page_str)
    cached = _SEARCH_CACHE.get(token)
    if not cached:
        await callback.answer("⏳ Qidiruv eskirgan, qaytadan qidiring.", show_alert=True)
        return

    query, results = cached
    max_page = max(0, (len(results) - 1) // PAGE_SIZE)
    if page < 0 or page > max_page:
        await callback.answer()
        return

    await callback.message.edit_text(
        _format_results_page(query, results, page=page),
        reply_markup=search_results_keyboard(results, token, page=page, page_size=PAGE_SIZE),
    )
    await callback.answer()


@router.callback_query(F.data == "search_close")
async def cb_search_close(callback: CallbackQuery) -> None:
    """Delete the search results message when ❌ is pressed."""
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("pick_track:"))
async def cb_pick_track(
    callback: CallbackQuery,
    bot: Bot,
    db: Database,
    downloader: MediaDownloader,
    mtproto: MTProtoUploader,
    settings: Settings,
    lang: str,
) -> None:
    """Download and send the selected track from search results."""
    video_id = callback.data.split(":", 1)[1]
    url = f"https://www.youtube.com/watch?v={video_id}"
    await callback.answer(t(lang, "downloading"))

    media = None
    try:
        if callback.message:
            await bot.send_chat_action(chat_id=callback.message.chat.id, action="upload_audio")

        media = await downloader.download_audio(url, platform="youtube")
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
                platform="youtube",
                query=url,
            )
    except Exception as exc:
        logger.exception("Track download failed for %s: %s", video_id, exc)
        if callback.message:
            await callback.message.answer(t(lang, "download_error"))
    finally:
        if media:
            downloader.cleanup(media.file_path)


@router.inline_query()
async def handle_inline_search(
    inline_query: InlineQuery,
    downloader: MediaDownloader,
) -> None:
    """Support inline mode: `@bot_username song name`."""
    query = inline_query.query.strip()
    if len(query) < 2:
        await inline_query.answer([], cache_time=5)
        return

    results = await downloader.search_music(query, limit=5)
    articles = [
        InlineQueryResultArticle(
            id=item.video_id,
            title=item.title,
            description=f"{item.artist}",
            input_message_content=InputTextMessageContent(message_text=item.url),
        )
        for item in results
    ]
    await inline_query.answer(articles, cache_time=30)
