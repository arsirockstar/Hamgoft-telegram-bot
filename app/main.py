from fastapi import FastAPI, Request, HTTPException
from aiogram import Bot, Dispatcher
from aiogram.types import Update
from aiogram.client.default import DefaultBotProperties
from . import config
from .handlers import router as main_router

bot = Bot(token=config.TELEGRAM_BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher()
dp.include_router(main_router)

app = FastAPI(title="Hamgoft Telegram Bot")

@app.on_event("startup")
async def on_startup():
    if not config.TELEGRAM_BOT_TOKEN or not config.WEBHOOK_BASE:
        raise RuntimeError("TELEGRAM_BOT_TOKEN/WEBHOOK_BASE not set")
    await bot.delete_webhook(drop_pending_updates=True)
    await bot.set_webhook(url=f"{config.WEBHOOK_BASE}/webhook/telegram")

@app.post("/webhook/telegram")
async def telegram_webhook(request: Request):
    try:
        data = await request.json()
        update = Update.model_validate(data)
    except Exception:
        raise HTTPException(400, "Invalid update")

    await dp.feed_update(bot, update)
    return {"ok": True}

@app.get("/")
async def health():
    return {"ok": True}