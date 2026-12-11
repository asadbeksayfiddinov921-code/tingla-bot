import time
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from bot.locales import t


class ThrottlingMiddleware(BaseMiddleware):
    """Simple in-memory per-user rate limiter to prevent spam (admins are exempt)."""

    def __init__(self, rate_limit: float = 1.5) -> None:
        self.rate_limit = rate_limit
        self._last_seen: Dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None or data.get("is_admin"):
            return await handler(event, data)

        now = time.monotonic()
        last = self._last_seen.get(user.id, 0.0)
        if now - last < self.rate_limit:
            lang = data.get("lang", "uz")
            if isinstance(event, Message):
                await event.answer(t(lang, "throttled"))
            elif isinstance(event, CallbackQuery):
                await event.answer(t(lang, "throttled"), show_alert=False)
            return None

        self._last_seen[user.id] = now
        return await handler(event, data)
