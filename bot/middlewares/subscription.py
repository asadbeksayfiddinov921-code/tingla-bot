from typing import Any, Awaitable, Callable, Dict, List, Tuple
from aiogram import BaseMiddleware, Bot
from aiogram.enums import ChatMemberStatus
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, TelegramObject

from bot.database import Database
from bot.locales import t

ALLOWED_STATUSES = {
    ChatMemberStatus.CREATOR,
    ChatMemberStatus.ADMINISTRATOR,
    ChatMemberStatus.MEMBER,
}


def parse_channel_entry(entry: str) -> Tuple[str, str]:
    """
    Parse a channel config entry into (chat_id_or_username, join_url).
    Supports:
      - `@channel_username`
      - `https://t.me/channel_username`
      - `-1001234567890|https://t.me/+invite_link`
    """
    raw = entry.strip()
    if "|" in raw:
        chat_id, url = raw.split("|", 1)
        return chat_id.strip(), url.strip()

    if raw.startswith(("https://t.me/", "http://t.me/")):
        slug = raw.rstrip("/").split("/")[-1]
        if slug.startswith("+"):
            # Invite-only link without numeric chat_id; URL is valid, membership check skipped
            return "", raw
        return f"@{slug}", raw

    handle = raw.lstrip("@")
    url = f"https://t.me/{handle}" if not raw.startswith("-") else "https://t.me"
    chat_id = raw if raw.startswith(("@", "-")) else f"@{raw}"
    return chat_id, url


class SubscriptionMiddleware(BaseMiddleware):
    """Verify user membership in required channels before handling private-chat requests."""

    def __init__(self, db: Database, default_channels: List[str] | None = None) -> None:
        self.db = db
        self.default_channels = default_channels or []

    async def get_channels(self) -> List[str]:
        return await self.db.get_required_channels(self.default_channels)

    async def is_subscribed(self, bot: Bot, user_id: int) -> bool:
        channels = await self.get_channels()
        for entry in channels:
            chat_id, _ = parse_channel_entry(entry)
            if not chat_id:
                continue
            try:
                member = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
                if member.status not in ALLOWED_STATUSES:
                    return False
            except Exception:
                continue
        return True

    @staticmethod
    def build_sub_keyboard(lang: str, channels: List[str]) -> InlineKeyboardMarkup:
        buttons = []
        for idx, entry in enumerate(channels, start=1):
            chat_id, url = parse_channel_entry(entry)
            label = f"📢 {chat_id}" if chat_id else f"📢 Kanal #{idx}"
            buttons.append([InlineKeyboardButton(text=label, url=url)])
        buttons.append(
            [InlineKeyboardButton(text=t(lang, "check_sub_btn"), callback_data="check_sub")]
        )
        return InlineKeyboardMarkup(inline_keyboard=buttons)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None or data.get("is_admin"):
            return await handler(event, data)

        # Allow registration FSM messages and /start + check_sub to pass through
        state = data.get("state")
        if state is not None:
            current_state = await state.get_state()
            if current_state and current_state.startswith("RegistrationStates:"):
                return await handler(event, data)

        if isinstance(event, Message):
            if event.chat.type != "private":
                return await handler(event, data)
            if event.text and event.text.startswith("/start"):
                return await handler(event, data)
        if isinstance(event, CallbackQuery) and event.data == "check_sub":
            return await handler(event, data)

        channels = await self.get_channels()
        if not channels:
            return await handler(event, data)

        bot: Bot = data["bot"]
        if await self.is_subscribed(bot, user.id):
            return await handler(event, data)

        lang = data.get("lang", "uz")
        keyboard = self.build_sub_keyboard(lang, channels)
        if isinstance(event, Message):
            await event.answer(t(lang, "must_subscribe"), reply_markup=keyboard)
        elif isinstance(event, CallbackQuery):
            await event.message.answer(t(lang, "must_subscribe"), reply_markup=keyboard)
            await event.answer()
        return None
