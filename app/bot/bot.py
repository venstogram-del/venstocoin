from __future__ import annotations

import logging
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.filters.command import CommandObject
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)
from sqlalchemy import select

from app.config import get_settings
from app.database import get_session_factory
from app.models import User
from app.services.game_logic import normalize_telegram_link, register_or_touch_user
from app.services.notifications import build_webapp_keyboard

logger = logging.getLogger(__name__)

router = Router()

_bot_instance: Optional[Bot] = None
_dp_instance: Optional[Dispatcher] = None
_cached_bot_username: Optional[str] = None


def parse_referrer_id(args: Optional[str]) -> Optional[int]:
    if not args:
        return None
    arg = args.strip()
    if arg.startswith("ref_"):
        raw = arg[4:].strip()
        if raw.isdigit():
            return int(raw)
    elif arg.isdigit():
        return int(arg)
    return None


def build_start_keyboard(
    lang: str,
    tg_username: Optional[str],
    has_tg_link: bool,
    is_admin: bool,
) -> InlineKeyboardMarkup:
    settings = get_settings()
    btn_text = "🚀 Venstocoin'ni ishga tushirish" if lang == "uz" else "🚀 Запустить Venstocoin"
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text=btn_text,
                web_app=WebAppInfo(url=settings.normalized_webapp_url),
            )
        ]
    ]
    if not has_tg_link and tg_username:
        use_text = (
            f"✅ @{tg_username} havolasini saqlash"
            if lang == "uz"
            else f"✅ Использовать мой @{tg_username}"
        )
        rows.append([InlineKeyboardButton(text=use_text, callback_data="use_my_tg_link")])
    if is_admin:
        rows.append(
            [
                InlineKeyboardButton(
                    text="⚙️ Админ-панель (в APP)",
                    web_app=WebAppInfo(url=f"{settings.normalized_webapp_url}/?tab=admin"),
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_start_text(lang: str, has_tg_link: bool, saved_link: Optional[str]) -> str:
    if lang == "uz":
        base = (
            "🎁 <b>Har oy bizda katta sovg'alar va PUL o'yini!</b>\n"
            "Siz <b>AirPods'dan tortib telefonlargacha</b> sovg'alar, "
            "<b>bizning Venstogram'dan zo'r boks</b> va <b>haqiqiy PUL</b> yutib olishingiz mumkin!\n\n"
            "🔥 <b>Har oy nima qilish kerak?</b>\n"
            "• Bizning botimizda (<b>@venstogrambot</b> va Mini App) faol bo'lish\n"
            "• Bizning <b>Telegram-kanalimizda</b> faol bo'lish\n"
            "• Bizning <b>Instagram-profilimizda</b> faol bo'lish\n"
            "• Do'stlarni taklif qiling — har bir do'st uchun <b>+3 500 VenstoCoin</b>, tangalar limiti cheklanmagan!\n"
            "• Ilova ichida <b>klanlar</b> oching va kim qancha tanga ishlaganini kuzating!\n\n"
            "🏆 Har oy faol ishtirokchilar orasida eng ko'p imkoniyat to'plagan g'olib aniqlanadi.\n"
            "<b>Asoschining o'zi sizga yozadi, qo'ng'iroq qiladi, siz bilan uchrashadi va "
            "sovg'alar, pul hamda zo'r boksni shaxsan topshiradi!</b>"
        )
        if not has_tg_link:
            base += (
                "\n\n📩 <b>Aloqa uchun Telegram-linkingizni yuboring</b> "
                "(masalan <code>@username</code> yoki <code>https://t.me/username</code>) — "
                "g'olib bo'lsangiz darhol bog'lanishimiz uchun shu yerga yozib yuboring!"
            )
        else:
            base += f"\n\n✅ Sizning Telegram-linkingiz saqlangan: <code>{saved_link}</code>"
        return base

    base = (
        "🎁 <b>Каждый месяц у нас розыгрыши!</b>\n"
        "Вы можете получить крутые подарки — <b>от AirPods до телефонов</b>, "
        "<b>крутой бокс от нашего Venstogram</b>, а также выиграть <b>реальные ДЕНЬГИ</b>!\n\n"
        "🔥 <b>Что нужно делать каждый месяц?</b>\n"
        "• Быть активным в нашем боте (<b>@venstogrambot</b> и в этом Mini App)\n"
        "• Быть активным в нашем <b>Telegram-канале</b>\n"
        "• Быть активным в нашем <b>Instagram-профиле</b>\n"
        "• Приглашайте друзей — за каждого приведённого друга вы получите <b>+3 500 VenstoCoin</b>, а лимит монет не ограничен!\n"
        "• Открывайте <b>кланы</b> внутри приложения и соревнуйтесь, кто сколько монет заработал!\n\n"
        "🏆 Каждый месяц бот выбирает победителя среди активных участников с наибольшими шансами.\n"
        "<b>Основатель сам вам напишет, сам позвонит, встретится с вами и "
        "лично подарит подарки, деньги и крутой бокс!</b>"
    )
    if not has_tg_link:
        base += (
            "\n\n📩 <b>Укажите ваш Telegram-линк для связи</b> "
            "(например <code>@username</code> или <code>https://t.me/username</code>) — "
            "просто отправьте его сюда сообщением, чтобы в случае победы мы смогли с вами связаться!"
        )
    else:
        base += f"\n\n✅ Ваш Telegram-линк сохранён: <code>{saved_link}</code>"
    return base


@router.message(CommandStart())
async def handle_start(message: Message, command: CommandObject) -> None:
    if message.from_user is None:
        return

    referrer_tg_id = parse_referrer_id(command.args)
    factory = get_session_factory()
    async with factory() as db:
        user, _ = await register_or_touch_user(
            db=db,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
            referrer_tg_id=referrer_tg_id,
            from_webapp=False,
        )
        lang = user.language or "ru"
        saved_link = user.telegram_link

    settings = get_settings()
    is_admin = message.from_user.id in settings.admin_id_set
    text = build_start_text(lang, bool(saved_link), saved_link)

    await message.answer(
        text=text,
        reply_markup=build_start_keyboard(
            lang=lang,
            tg_username=message.from_user.username,
            has_tg_link=bool(saved_link),
            is_admin=is_admin,
        ),
    )


@router.callback_query(F.data == "use_my_tg_link")
async def handle_use_my_tg_link(callback: CallbackQuery) -> None:
    if callback.from_user is None:
        return
    if not callback.from_user.username:
        await callback.answer("У вас не задан @username в Telegram — отправьте ссылку сообщением.", show_alert=True)
        return

    normalized = normalize_telegram_link(callback.from_user.username)
    factory = get_session_factory()
    async with factory() as db:
        user, _ = await register_or_touch_user(
            db=db,
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            first_name=callback.from_user.first_name,
            from_webapp=False,
        )
        user.telegram_link = normalized
        await db.commit()
        lang = user.language or "ru"

    await callback.answer("✅ Telegram-линк сохранён!")
    if callback.message:
        msg_text = (
            f"✅ Sizning Telegram-linkingiz saqlandi: <code>{normalized}</code>\n"
            "Endi Mini App'ga kiring va oylik sovg'alar o'yinida imkoniyat to'plang!"
            if lang == "uz"
            else f"✅ Ваш Telegram-линк сохранён: <code>{normalized}</code>\n"
            "Теперь заходите в Mini App, проявляйте активность и собирайте шансы на ежемесячные подарки!"
        )
        await callback.message.answer(msg_text, reply_markup=build_webapp_keyboard(lang))


@router.message(F.text & ~F.text.startswith("/"))
async def handle_telegram_link_message(message: Message) -> None:
    if message.from_user is None or not message.text:
        return

    factory = get_session_factory()
    async with factory() as db:
        res = await db.execute(select(User).where(User.telegram_id == message.from_user.id))
        user = res.scalar_one_or_none()
        if user is None:
            user, _ = await register_or_touch_user(
                db=db,
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                from_webapp=False,
            )
        lang = user.language or "ru"

        try:
            normalized = normalize_telegram_link(message.text)
        except ValueError:
            normalized = None

        if normalized:
            user.telegram_link = normalized
            await db.commit()
            reply = (
                f"✅ Sizning Telegram-linkingiz saqlandi: <code>{normalized}</code>\n"
                "Endi Mini App'ga kiring — g'olib bo'lsangiz asoschining o'zi siz bilan bog'lanadi!"
                if lang == "uz"
                else f"✅ Ваш Telegram-линк сохранён: <code>{normalized}</code>\n"
                "Теперь открывайте приложение и участвуйте в ежемесячном розыгрыше — "
                "в случае победы основатель свяжется с вами по этому контакту!"
            )
            await message.answer(reply, reply_markup=build_webapp_keyboard(lang))
            return

        if not user.telegram_link:
            hint = (
                "📩 Iltimos, Telegram-linkingizni <code>@username</code> yoki <code>https://t.me/username</code> "
                "ko'rinishida yuboring, yoki ilovani oching:"
                if lang == "uz"
                else "📩 Отправьте ваш Telegram-линк в формате <code>@username</code> или "
                "<code>https://t.me/username</code>, чтобы мы могли связаться с вами при победе, "
                "или сразу откройте приложение:"
            )
            await message.answer(hint, reply_markup=build_webapp_keyboard(lang))


@router.message(Command("admin"))
async def handle_admin_command(message: Message) -> None:
    if message.from_user is None:
        return
    settings = get_settings()
    if message.from_user.id not in settings.admin_id_set:
        return
    await message.answer(
        text=(
            "⚙️ <b>Админ-панель Venstocoin</b>\n"
            "Открывается прямо внутри APP: розыгрыш победителя месяца, каналы, задания и сезоны:"
        ),
        reply_markup=build_admin_webapp_button(),
    )


def get_bot() -> Optional[Bot]:
    global _bot_instance
    settings = get_settings()
    if not settings.BOT_TOKEN:
        return None
    if _bot_instance is None:
        _bot_instance = Bot(
            token=settings.BOT_TOKEN,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
    return _bot_instance


def get_dispatcher() -> Dispatcher:
    global _dp_instance
    if _dp_instance is None:
        _dp_instance = Dispatcher()
        _dp_instance.include_router(router)
    return _dp_instance


async def get_bot_username() -> str:
    global _cached_bot_username
    if _cached_bot_username:
        return _cached_bot_username
    bot = get_bot()
    if bot is None:
        return "venstocoin_bot"
    try:
        me = await bot.get_me()
        if me.username:
            _cached_bot_username = me.username
            return _cached_bot_username
    except Exception as exc:
        logger.warning("Failed to fetch bot username: %s", exc)
    return "venstocoin_bot"


def build_admin_webapp_button() -> InlineKeyboardMarkup:
    settings = get_settings()
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⚙️ Открыть Админ-панель в APP",
                    web_app=WebAppInfo(url=f"{settings.normalized_webapp_url}/?tab=admin"),
                )
            ]
        ]
    )
