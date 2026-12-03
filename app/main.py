from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from aiogram.types import Update
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes_admin import router as admin_router
from app.api.routes_webapp import router as webapp_router
from app.bot.bot import get_bot, get_dispatcher
from app.config import get_settings
from app.database import Base, ensure_schema_columns, get_engine, get_session_factory
from app.redis_client import reset_cache
from app.services.game_logic import ensure_default_tasks, get_or_create_active_season
from app.services.notifications import fomo_scheduler_loop

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
STATIC_DIR = WEB_DIR / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await ensure_schema_columns(engine)

    factory = get_session_factory()
    async with factory() as db:
        await get_or_create_active_season(db)
        await ensure_default_tasks(db)

    bot = get_bot()
    dp = get_dispatcher()
    polling_task: asyncio.Task | None = None
    fomo_stop_event = asyncio.Event()
    fomo_task: asyncio.Task | None = None

    if bot is not None:
        if settings.BOT_MODE == "webhook" and settings.normalized_webapp_url.startswith("https://"):
            webhook_url = f"{settings.normalized_webapp_url}/bot/webhook"
            try:
                await bot.set_webhook(
                    url=webhook_url,
                    secret_token=settings.WEBHOOK_SECRET,
                    drop_pending_updates=True,
                )
                logger.info("Telegram webhook configured: %s", webhook_url)
            except Exception as exc:
                logger.warning("Failed to set Telegram webhook: %s", exc)
        elif settings.BOT_MODE == "polling":
            try:
                await bot.delete_webhook(drop_pending_updates=False)
            except Exception:
                pass
            polling_task = asyncio.create_task(
                dp.start_polling(bot, handle_signals=False),
                name="aiogram-polling",
            )
            logger.info("Telegram bot polling started")

        fomo_task = asyncio.create_task(
            fomo_scheduler_loop(bot, fomo_stop_event),
            name="fomo-scheduler",
        )

    yield

    fomo_stop_event.set()
    if fomo_task is not None:
        fomo_task.cancel()
        try:
            await fomo_task
        except asyncio.CancelledError:
            pass

    if polling_task is not None:
        polling_task.cancel()
        try:
            await polling_task
        except asyncio.CancelledError:
            pass

    if bot is not None:
        await bot.session.close()
    await reset_cache()


app = FastAPI(title="Venstocoin API & Mini App", lifespan=lifespan)

app.include_router(webapp_router)
app.include_router(admin_router)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "venstocoin"}


@app.post("/bot/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict:
    settings = get_settings()
    if settings.WEBHOOK_SECRET and x_telegram_bot_api_secret_token != settings.WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Invalid webhook secret")

    bot = get_bot()
    if bot is None:
        raise HTTPException(status_code=503, detail="Bot disabled")

    dp = get_dispatcher()
    data = await request.json()
    update = Update.model_validate(data, context={"bot": bot})
    await dp.feed_update(bot=bot, update=update)
    return {"ok": True}


@app.get("/")
async def serve_webapp() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/admin")
async def serve_admin() -> FileResponse:
    return FileResponse(WEB_DIR / "admin.html")
