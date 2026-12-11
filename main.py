import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, ErrorEvent

from bot.config import load_settings
from bot.database import Database
from bot.handlers import register_routers
from bot.middlewares import (
    LoggingMiddleware,
    SubscriptionMiddleware,
    ThrottlingMiddleware,
    UserContextMiddleware,
)
from bot.services import MTProtoUploader, MediaDownloader, ShazamService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("tinglabot")


async def on_startup(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Botni ishga tushirish"),
            BotCommand(command="search", description="Musiqa qidirish"),
            BotCommand(command="lang", description="Tilni o'zgartirish"),
            BotCommand(command="help", description="Yordam"),
        ]
    )
    me = await bot.get_me()
    logger.info("Bot started as @%s (id=%s)", me.username, me.id)


async def on_error(event: ErrorEvent) -> None:
    logger.exception("Unhandled error during update processing: %s", event.exception)


async def main() -> None:
    settings = load_settings()

    db = Database(settings.database_path)
    await db.connect()

    downloader = MediaDownloader(
        download_dir=settings.download_dir,
        max_file_size_mb=settings.effective_max_file_size_mb,
    )
    shazam = ShazamService()
    mtproto = MTProtoUploader(
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        bot_token=settings.bot_token,
        session_dir=settings.database_path.parent,
    )
    await mtproto.start()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    dp = Dispatcher()
    dp["settings"] = settings
    dp["db"] = db
    dp["downloader"] = downloader
    dp["shazam"] = shazam
    dp["mtproto"] = mtproto

    # Register middlewares (outermost -> innermost)
    middlewares = [
        LoggingMiddleware(),
        UserContextMiddleware(db, admin_ids=settings.admin_ids),
        ThrottlingMiddleware(rate_limit=settings.throttle_rate),
        SubscriptionMiddleware(db, default_channels=settings.required_channels),
    ]
    for mw in middlewares:
        dp.message.outer_middleware(mw)
        dp.callback_query.outer_middleware(mw)

    register_routers(dp)
    dp.startup.register(on_startup)
    dp.errors.register(on_error)

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await mtproto.stop()
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
