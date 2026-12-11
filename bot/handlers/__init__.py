from aiogram import Dispatcher

from bot.handlers.admin import router as admin_router
from bot.handlers.downloader import router as downloader_router
from bot.handlers.music_search import router as music_search_router
from bot.handlers.shazam import router as shazam_router
from bot.handlers.start import router as start_router


def register_routers(dp: Dispatcher) -> None:
    """Attach all routers to the root Dispatcher in priority order."""
    dp.include_routers(
        start_router,
        admin_router,
        downloader_router,
        shazam_router,
        music_search_router,
    )


__all__ = ["register_routers"]
