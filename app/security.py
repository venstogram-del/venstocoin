import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Optional
from urllib.parse import parse_qsl

from fastapi import Header, HTTPException, status

from app.config import get_settings


@dataclass
class TelegramWebAppUser:
    id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    language_code: Optional[str] = None


def validate_telegram_init_data(
    init_data: str,
    bot_token: str,
    max_age_seconds: int = 86400,
) -> TelegramWebAppUser:
    """Validate Telegram Mini App initData using HMAC-SHA256 per Telegram spec."""
    if not init_data or not bot_token:
        raise ValueError("Missing initData or bot token")

    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise ValueError("Missing hash in initData")

    auth_date_raw = pairs.get("auth_date")
    if not auth_date_raw or not auth_date_raw.isdigit():
        raise ValueError("Missing or invalid auth_date")
    auth_date = int(auth_date_raw)
    if max_age_seconds > 0 and (time.time() - auth_date) > max_age_seconds:
        raise ValueError("initData expired")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(
        key=b"WebAppData",
        msg=bot_token.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()
    expected_hash = hmac.new(
        key=secret_key,
        msg=data_check_string.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected_hash, received_hash):
        raise ValueError("Invalid initData signature")

    user_json = pairs.get("user")
    if not user_json:
        raise ValueError("Missing user payload in initData")
    user_data = json.loads(user_json)
    return TelegramWebAppUser(
        id=int(user_data["id"]),
        username=user_data.get("username"),
        first_name=user_data.get("first_name"),
        last_name=user_data.get("last_name"),
        language_code=user_data.get("language_code"),
    )


async def get_current_tg_user(
    x_telegram_init_data: Optional[str] = Header(default=None, alias="X-Telegram-Init-Data"),
    x_dev_telegram_id: Optional[str] = Header(default=None, alias="X-Dev-Telegram-Id"),
) -> TelegramWebAppUser:
    """FastAPI dependency that verifies Telegram WebApp initData."""
    settings = get_settings()

    if x_telegram_init_data:
        try:
            return validate_telegram_init_data(
                x_telegram_init_data,
                settings.BOT_TOKEN,
                settings.INIT_DATA_MAX_AGE_SECONDS,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid Telegram initData: {exc}",
            ) from exc

    if settings.DEV_ALLOW_UNSAFE_INIT_DATA and x_dev_telegram_id and x_dev_telegram_id.isdigit():
        return TelegramWebAppUser(
            id=int(x_dev_telegram_id),
            username=f"dev_{x_dev_telegram_id}",
            first_name="DevUser",
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Telegram initData required",
    )


async def require_admin(
    x_admin_secret: Optional[str] = Header(default=None, alias="X-Admin-Secret"),
    x_telegram_init_data: Optional[str] = Header(default=None, alias="X-Telegram-Init-Data"),
    x_dev_telegram_id: Optional[str] = Header(default=None, alias="X-Dev-Telegram-Id"),
) -> dict[str, str | int]:
    """FastAPI dependency allowing admin access via secret header or verified admin Telegram ID."""
    settings = get_settings()

    if x_admin_secret and settings.ADMIN_SECRET and hmac.compare_digest(
        x_admin_secret, settings.ADMIN_SECRET
    ):
        return {"role": "secret"}

    if x_telegram_init_data:
        try:
            tg_user = validate_telegram_init_data(
                x_telegram_init_data,
                settings.BOT_TOKEN,
                settings.INIT_DATA_MAX_AGE_SECONDS,
            )
            if tg_user.id in settings.admin_id_set:
                return {"role": "telegram", "telegram_id": tg_user.id}
        except Exception:
            pass

    if (
        settings.DEV_ALLOW_UNSAFE_INIT_DATA
        and x_dev_telegram_id
        and x_dev_telegram_id.isdigit()
        and int(x_dev_telegram_id) in settings.admin_id_set
    ):
        return {"role": "dev_telegram", "telegram_id": int(x_dev_telegram_id)}

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Admin access denied",
    )
