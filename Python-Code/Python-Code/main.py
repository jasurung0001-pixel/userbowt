import asyncio
import logging
from typing import Any, Awaitable, Callable, Dict

from aiohttp import web
from aiogram import Bot, Dispatcher, BaseMiddleware
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, CallbackQuery, TelegramObject

from config import BOT_TOKEN, OWNER_ID
from database import init_db

# Import routers
from handlers.start import router as start_router
from handlers.account import router as account_router
from handlers.groups import router as groups_router
from handlers.setlist import router as setlist_router
from handlers.spread import router as spread_router
from handlers.settings import router as settings_router
from handlers.stats import router as stats_router

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class OwnerMiddleware(BaseMiddleware):
    """Middleware: hanya owner dan users yang diizinkan yang bisa pakai bot."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = None
        print("MIDDLEWARE CALLED, event type:", type(event))
        if isinstance(event, Message):
            user = event.from_user
        elif isinstance(event, CallbackQuery):
            user = event.from_user
        print("MIDDLEWARE parsed user:", getattr(user, 'id', None))

        if user and user.id != OWNER_ID:
            from database import get_allowed_users
            allowed = await get_allowed_users()
            if user.id not in allowed:
                if isinstance(event, Message):
                    await event.answer("⛔ Kamu tidak punya akses ke bot ini.")
                elif isinstance(event, CallbackQuery):
                    await event.answer("⛔ Tidak punya akses!", show_alert=True)
                return
        return await handler(event, data)


async def health_handler(request):
    return web.Response(text="OK")


async def run_health_server():
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()
    logger.info("Health check server running on port 8080")


async def main():
    # Validasi config
    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN belum diset! Isi di file .env")
        return
    if not OWNER_ID:
        logger.error("❌ OWNER_ID belum diset! Isi di file .env")
        return

    # Init database
    await init_db()
    logger.info("✅ Database ready")

    # Start health check server (satisfies deployment port requirement)
    await run_health_server()

    # Setup bot
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Register middleware (owner-only)
    dp.message.middleware(OwnerMiddleware())
    dp.callback_query.middleware(OwnerMiddleware())

    # Register routers
    dp.include_router(start_router)
    dp.include_router(account_router)
    dp.include_router(groups_router)
    dp.include_router(setlist_router)
    dp.include_router(spread_router)
    dp.include_router(settings_router)
    dp.include_router(stats_router)

    # Start
    logger.info("🚀 Bot JASEB started!")
    try:
        await dp.start_polling(bot, drop_pending_updates=True)
    finally:
        await bot.session.close()


if __name__ == '__main__':
    asyncio.run(main())
