import logging
import time
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

logger = logging.getLogger("tinglabot.middleware")


class LoggingMiddleware(BaseMiddleware):
    """Log incoming user updates and handler execution time."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        user_id = user.id if user else "unknown"
        event_desc = type(event).__name__

        if isinstance(event, Message):
            event_desc = f"Message({event.content_type})"
        elif isinstance(event, CallbackQuery):
            event_desc = f"Callback({event.data})"

        start = time.perf_counter()
        try:
            return await handler(event, data)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info("user=%s event=%s took=%.1fms", user_id, event_desc, elapsed_ms)
