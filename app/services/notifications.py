from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_session_factory
from app.models import User
from app.services.game_logic import ensure_aware, get_or_create_active_season, utcnow

logger = logging.getLogger(__name__)


def build_fomo_message(user: User, stage: int) -> str:
    name = user.display_name or user.username or "Друг"
    lang = user.language or "ru"

    if lang == "uz":
        if stage == 1:
            return (
                f"{name}, Venstocoin'dagi energiyangiz to'liq tiklandi ⚡️ "
                "Kundalik bonus kuyib ketmasidan hoziroq oling!"
            )
        if stage == 2:
            return (
                f"Hey, {name}, qayoqqa yo'qolib qoldingiz? Siz dam olayotganingizda boshqa "
                "ishtirokchilar Venstocoin reytingida sizdan o'zib ketishdi va @venstogrambot "
                "hamda 1 000 000 VSC sovg'alar poygasida oldinga chiqmoqda 📈 Orqada qolmang!"
            )
        return (
            f"{name}, Venstocoin'da yuqori mukofotli yangi topshiriq paydo bo'ldi. "
            "Mavsumdagi natijangizni yo'qotmaslik uchun bir daqiqaga kiring 🔥"
        )

    if stage == 1:
        return (
            f"{name}, твоя энергия в Venstocoin полностью восстановилась ⚡️ "
            "Забери дневной бонус, пока не сгорел!"
        )
    if stage == 2:
        return (
            f"Эй, {name}, ты куда пропал? Пока ты отдыхаешь, другие участники уже обогнали тебя "
            "в общем рейтинге Venstocoin и двигаются к 1 000 000 VSC и подаркам от Venstogram 📈 "
            "Залетай, будь активен в @venstogrambot, канале и Instagram!"
        )
    return (
        f"{name}, в Venstocoin появилось новое задание с повышенной наградой. "
        "Зайди на минуту, чтобы не потерять прогресс сезона 🔥"
    )


def build_webapp_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    settings = get_settings()
    btn_text = "🚀 Venstocoin'ni ishga tushirish" if lang == "uz" else "🚀 Запустить Venstocoin"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=btn_text,
                    web_app=WebAppInfo(url=settings.normalized_webapp_url),
                )
            ]
        ]
    )


def build_winner_notification_text(
    display_name: str,
    prize_name: str,
    chances: int,
    lang: str = "ru",
) -> str:
    if lang == "uz":
        return (
            f"🎉 <b>Tabriklaymiz, {display_name}!</b>\n\n"
            f"Siz Venstocoin / Venstogram oylik sovg'alar o'yinida g'olib bo'ldingiz!\n"
            f"🎁 <b>Sovg'a:</b> {prize_name}\n"
            f"⚡ <b>Imkoniyatlaringiz:</b> {chances}\n\n"
            "<b>Asoschining o'zi sizga yozadi, qo'ng'iroq qiladi, siz bilan uchrashadi va "
            "sovg'a hamda zo'r boksni shaxsan topshiradi!</b>"
        )
    return (
        f"🎉 <b>Поздравляем, {display_name}!</b>\n\n"
        f"Вы победили в ежемесячном розыгрыше Venstocoin / Venstogram!\n"
        f"🎁 <b>Ваш приз:</b> {prize_name}\n"
        f"⚡ <b>Ваши шансы в розыгрыше:</b> {chances}\n\n"
        "<b>Основатель сам вам напишет, позвонит, встретится с вами и "
        "лично вручит подарок и крутой бокс!</b>"
    )


async def run_fomo_sweep(db: AsyncSession, bot: Bot | None) -> int:
    """Send 24h / 3d / 7d FOMO retention messages with 3-strike anti-spam pause."""
    if bot is None:
        return 0

    now = utcnow()
    season = await get_or_create_active_season(db)
    res = await db.execute(select(User))
    users = res.scalars().all()
    sent_count = 0

    for user in users:
        # Anti-spam rule: after 3 unanswered notifications, pause until a new season starts
        if user.fomo_unanswered_count >= 3 and user.fomo_paused_season_id == season.id:
            continue

        # Reset pause if a new season has started
        if user.fomo_paused_season_id is not None and user.fomo_paused_season_id != season.id:
            user.fomo_unanswered_count = 0
            user.fomo_paused_season_id = None
            user.last_fomo_stage = 0

        last_active = ensure_aware(user.last_active_at) or now
        inactive_for = now - last_active

        target_stage = 0
        if inactive_for >= timedelta(days=7) and user.last_fomo_stage < 3:
            target_stage = 3
        elif inactive_for >= timedelta(days=3) and user.last_fomo_stage < 2:
            target_stage = 2
        elif inactive_for >= timedelta(hours=24) and user.last_fomo_stage < 1:
            target_stage = 1

        if target_stage == 0:
            continue

        text = build_fomo_message(user, target_stage)
        keyboard = build_webapp_keyboard(user.language or "ru")

        try:
            await bot.send_message(
                chat_id=user.telegram_id,
                text=text,
                reply_markup=keyboard,
            )
            user.last_fomo_stage = target_stage
            user.fomo_unanswered_count += 1
            user.last_fomo_sent_at = now
            if user.fomo_unanswered_count >= 3:
                user.fomo_paused_season_id = season.id
            sent_count += 1
        except Exception as exc:
            logger.debug("FOMO send skipped for %s: %s", user.telegram_id, exc)

    if sent_count > 0 or any(True for _ in users):
        await db.commit()
    return sent_count


async def fomo_scheduler_loop(bot: Bot | None, stop_event: asyncio.Event) -> None:
    settings = get_settings()
    factory = get_session_factory()
    while not stop_event.is_set():
        try:
            async with factory() as db:
                await run_fomo_sweep(db, bot)
        except Exception as exc:
            logger.warning("FOMO sweep failed: %s", exc)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=settings.FOMO_SWEEP_INTERVAL_SECONDS)
        except asyncio.TimeoutError:
            pass
