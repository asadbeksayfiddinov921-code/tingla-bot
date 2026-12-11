from typing import Any, Awaitable, Callable, Dict, List
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from bot.database import Database
from bot.locales import t


class UserContextMiddleware(BaseMiddleware):
    """Ensure every user exists in DB, inject `db_user`, `lang`, `is_admin`, and enforce bans/maintenance."""

    def __init__(self, db: Database, admin_ids: List[int] | None = None) -> None:
        self.db = db
        self.env_admin_ids = set(admin_ids or [])

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        db_user = await self.db.upsert_user(
            user_id=user.id,
            username=user.username,
            full_name=user.full_name,
        )
        lang = db_user.get("language", "uz")
        is_admin = (user.id in self.env_admin_ids) or bool(db_user.get("is_admin"))

        data["db_user"] = db_user
        data["lang"] = lang
        data["is_admin"] = is_admin

        if not is_admin and db_user.get("is_banned"):
            if isinstance(event, Message):
                await event.answer(t(lang, "banned"))
            elif isinstance(event, CallbackQuery):
                await event.answer(t(lang, "banned"), show_alert=True)
            return None

        if not is_admin and await self.db.is_maintenance_mode():
            msg = "🛠 Botda texnik ishlar olib borilmoqda. Birozdan so'ng urinib ko'ring."
            if isinstance(event, Message):
                await event.answer(msg)
            elif isinstance(event, CallbackQuery):
                await event.answer(msg, show_alert=True)
            return None

        return await handler(event, data)
