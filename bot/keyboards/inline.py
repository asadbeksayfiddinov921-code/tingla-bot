from typing import List
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.locales import t
from bot.services import MusicSearchResult


def language_keyboard() -> InlineKeyboardMarkup:
    """Language selection inline keyboard."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 O'zbekcha", callback_data="lang:uz"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
            ]
        ]
    )


def add_to_group_keyboard(lang: str, bot_username: str) -> InlineKeyboardMarkup:
    """'Add to group' URL button shown on /start."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "add_to_group_btn"),
                    url=f"https://t.me/{bot_username}?startgroup=true",
                )
            ]
        ]
    )


def extract_audio_keyboard(lang: str, token: str) -> InlineKeyboardMarkup:
    """Button attached to downloaded videos to extract MP3 audio."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "extract_audio_btn"),
                    callback_data=f"dl_audio:{token}",
                )
            ]
        ]
    )


def shazam_download_keyboard(lang: str, token: str) -> InlineKeyboardMarkup:
    """Button attached to Shazam results to download the full track."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "download_music_btn"),
                    callback_data=f"shazam_dl:{token}",
                )
            ]
        ]
    )


def search_results_keyboard(
    results: List[MusicSearchResult],
    token: str,
    page: int = 0,
    page_size: int = 10,
) -> InlineKeyboardMarkup:
    """Numbered 5+5 inline grid (1..10) + pagination & close row matching @TinglaBot."""
    start = page * page_size
    page_items = results[start : start + page_size]

    rows: List[List[InlineKeyboardButton]] = []
    current_row: List[InlineKeyboardButton] = []
    for idx, item in enumerate(page_items, start=1):
        current_row.append(
            InlineKeyboardButton(
                text=str(idx),
                callback_data=f"pick_track:{item.video_id}",
            )
        )
        if len(current_row) == 5:
            rows.append(current_row)
            current_row = []
    if current_row:
        rows.append(current_row)

    rows.append(
        [
            InlineKeyboardButton(text="⬅️", callback_data=f"search_page:{token}:{page - 1}"),
            InlineKeyboardButton(text="❌", callback_data="search_close"),
            InlineKeyboardButton(text="➡️", callback_data=f"search_page:{token}:{page + 1}"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
