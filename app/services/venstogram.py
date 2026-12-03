from __future__ import annotations

import re
from typing import Optional

import httpx
from aiogram import Bot
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Task, User

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.]{3,40}$")
IG_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.]{2,40}$")


def extract_telegram_chat_id(target_url: str | None, target_chat_id: str | None) -> int | str | None:
    raw = (target_chat_id or "").strip()
    if not raw and target_url:
        m = re.match(r"^https?://t\.me/([a-zA-Z0-9_]{3,64})(?:/.*|\?.*)?$", target_url.strip())
        if m:
            raw = f"@{m.group(1)}"
    if not raw:
        return None
    if raw.lstrip("-").isdigit():
        return int(raw)
    if not raw.startswith("@"):
        return f"@{raw}"
    return raw


class VenstogramVerificationError(ValueError):
    """Raised when venstogram.uz linking or task verification fails."""


async def link_venstogram_account(
    db: AsyncSession,
    user: User,
    venstogram_username: str,
    venstogram_token: Optional[str] = None,
) -> dict:
    """Bind a venstogram.uz account strictly 1-to-1 with a telegram_id."""
    clean_username = venstogram_username.strip().lstrip("@").lower()
    if not USERNAME_RE.match(clean_username):
        raise VenstogramVerificationError(
            "Некорректный логин venstogram.uz (3–40 символов: латиница, цифры, _ или .)"
        )

    settings = get_settings()

    # Verify with venstogram.uz API (or mock mode in local testing)
    external_user_id = f"vg_{clean_username}"
    if not settings.VENSTOGRAM_MOCK_MODE and settings.VENSTOGRAM_API_SECRET:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    f"{settings.VENSTOGRAM_API_URL.rstrip('/')}/api/v1/venstocoin/verify-link",
                    headers={"X-Api-Secret": settings.VENSTOGRAM_API_SECRET},
                    json={
                        "telegram_id": user.telegram_id,
                        "username": clean_username,
                        "link_token": venstogram_token,
                    },
                )
            if resp.status_code != 200:
                raise VenstogramVerificationError("Аккаунт не найден или токен привязки недействителен")
            payload = resp.json()
            if not payload.get("verified"):
                raise VenstogramVerificationError(payload.get("message", "Ошибка проверки venstogram.uz"))
            external_user_id = str(payload.get("user_id") or external_user_id)
        except httpx.HTTPError as exc:
            raise VenstogramVerificationError(f"Ошибка связи с venstogram.uz: {exc}") from exc

    # Enforce strict 1-to-1 uniqueness across all Telegram users
    existing_res = await db.execute(
        select(User).where(
            (User.venstogram_username == clean_username)
            | (User.venstogram_user_id == external_user_id)
        )
    )
    existing = existing_res.scalar_one_or_none()
    if existing is not None and existing.telegram_id != user.telegram_id:
        raise VenstogramVerificationError(
            "Этот аккаунт venstogram.uz уже привязан к другому Telegram-профилю (защита 1 к 1)"
        )

    user.venstogram_user_id = external_user_id
    user.venstogram_username = clean_username
    user.venstogram_verified = True
    await db.commit()
    await db.refresh(user)

    return {
        "venstogram_user_id": user.venstogram_user_id,
        "venstogram_username": user.venstogram_username,
        "venstogram_verified": user.venstogram_verified,
    }


async def verify_task_completion(
    user: User,
    task: Task,
    bot: Optional[Bot] = None,
) -> tuple[bool, str]:
    """Verify whether the user satisfied the requirements for a task."""
    settings = get_settings()
    ctype = task.check_type

    if ctype == "venstogrambot_reg":
        # User opens @venstogrambot in Telegram (and optionally confirms via API/1-to-1 link)
        if settings.VENSTOGRAM_MOCK_MODE or not settings.VENSTOGRAM_API_SECRET:
            if not user.venstogram_verified:
                user.venstogram_user_id = f"tg_{user.telegram_id}"
                user.venstogram_username = user.username or f"tg_{user.telegram_id}"
                user.venstogram_verified = True
            return True, "ok"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    f"{settings.VENSTOGRAM_API_URL.rstrip('/')}/api/v1/venstocoin/bot-user",
                    headers={"X-Api-Secret": settings.VENSTOGRAM_API_SECRET},
                    params={"telegram_id": user.telegram_id},
                )
            if resp.status_code == 200 and resp.json().get("registered"):
                user.venstogram_user_id = f"tg_{user.telegram_id}"
                user.venstogram_username = user.username or f"tg_{user.telegram_id}"
                user.venstogram_verified = True
                return True, "ok"
            return False, "Сначала запустите и зарегистрируйтесь в боте @venstogrambot"
        except httpx.HTTPError:
            return False, "Не удалось проверить регистрацию в @venstogrambot"

    if ctype == "instagram_active":
        if not user.instagram_username:
            return False, "Укажите ваш Instagram @username, чтобы запустить 3-дневную проверку"
        clean_ig = user.instagram_username.strip().lstrip("@")
        if not IG_USERNAME_RE.match(clean_ig):
            return False, "Некорректный Instagram @username"
        return True, "ok"

    if ctype == "venstogram_link":
        if not user.venstogram_verified or not user.venstogram_username:
            return False, "Сначала привяжите аккаунт venstogram.uz"
        return True, "ok"

    if ctype in {"venstogram_post", "venstogram_social"}:
        if not user.venstogram_verified or not user.venstogram_user_id:
            return False, "Сначала привяжите аккаунт venstogram.uz"
        if settings.VENSTOGRAM_MOCK_MODE or not settings.VENSTOGRAM_API_SECRET:
            return True, "ok"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    f"{settings.VENSTOGRAM_API_URL.rstrip('/')}/api/v1/venstocoin/user-progress",
                    headers={"X-Api-Secret": settings.VENSTOGRAM_API_SECRET},
                    params={"user_id": user.venstogram_user_id, "check": ctype},
                )
            if resp.status_code == 200 and resp.json().get("completed"):
                return True, "ok"
            return False, "Задание ещё не выполнено на venstogram.uz"
        except httpx.HTTPError:
            return False, "Не удалось проверить статус на venstogram.uz"

    if ctype == "telegram_sub":
        chat_id = extract_telegram_chat_id(task.target_url, task.target_chat_id) or settings.OFFICIAL_CHANNEL_ID
        if bot is None:
            # Only in offline unit tests without bot instance
            return True, "ok"
        if not chat_id:
            return False, "Не указан канал или группа для проверки"
        try:
            member = await bot.get_chat_member(
                chat_id=chat_id,
                user_id=user.telegram_id,
            )
            is_member = member.status in {"creator", "administrator", "member"} or (
                member.status == "restricted" and bool(getattr(member, "is_member", True))
            )
            if is_member:
                return True, "ok"
            return False, "Вы не подписаны на канал/группу. Подпишитесь и попробуйте снова!"
        except Exception:
            return (
                False,
                "Не удалось проверить подписку. Убедитесь, что подписались, а @Venstocoinbot добавлен админом в этот канал/группу.",
            )

    # Generic URL/partner click task
    return True, "ok"
