from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Clan, MonthlyWinner, Season, SeasonSnapshot, Task, Transaction, User, UserTask
from app.redis_client import CacheStore

TG_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,64}$")
TG_URL_RE = re.compile(
    r"^(?:https?://)?(?:t\.me|telegram\.me)/(\+?[a-zA-Z0-9_-]{3,64})(?:/.*|\?.*)?$",
    re.IGNORECASE,
)

DAILY_REWARDS = [500, 1000, 2000, 3500, 5000, 7500, 10000]

LEAGUES = [
    {"id": "bronze", "min_balance": 0, "name_ru": "Бронза", "name_uz": "Bronza", "icon": "🥉"},
    {"id": "silver", "min_balance": 10_000, "name_ru": "Серебро", "name_uz": "Kumush", "icon": "🥈"},
    {"id": "gold", "min_balance": 100_000, "name_ru": "Золото", "name_uz": "Oltin", "icon": "🥇"},
    {"id": "platinum", "min_balance": 500_000, "name_ru": "Платина", "name_uz": "Platina", "icon": "💎"},
    {
        "id": "legend",
        "min_balance": 2_000_000,
        "name_ru": "Легенда Venstogram",
        "name_uz": "Venstogram Afsonasi",
        "icon": "👑",
    },
]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def get_league(balance: int, lang: str = "ru") -> dict:
    current = LEAGUES[0]
    next_league = None
    for idx, league in enumerate(LEAGUES):
        if balance >= league["min_balance"]:
            current = league
            next_league = LEAGUES[idx + 1] if idx + 1 < len(LEAGUES) else None
    return {
        "id": current["id"],
        "name": current["name_uz"] if lang == "uz" else current["name_ru"],
        "icon": current["icon"],
        "min_balance": current["min_balance"],
        "next_min_balance": next_league["min_balance"] if next_league else None,
        "next_name": (
            (next_league["name_uz"] if lang == "uz" else next_league["name_ru"])
            if next_league
            else None
        ),
    }


def sync_user_energy(user: User, now: Optional[datetime] = None) -> float:
    """Recalculate user energy based on elapsed time since last_energy_at."""
    now = now or utcnow()
    last = ensure_aware(user.last_energy_at) or now
    elapsed = max(0.0, (now - last).total_seconds())
    regenerated = elapsed * float(user.energy_regen_per_sec)
    user.energy = min(float(user.max_energy), float(user.energy) + regenerated)
    user.last_energy_at = now
    return user.energy


async def get_or_create_active_season(db: AsyncSession) -> Season:
    res = await db.execute(
        select(Season).where(Season.is_active.is_(True)).order_by(Season.number.desc())
    )
    season = res.scalars().first()
    if season is None:
        now = utcnow()
        season = Season(
            number=1,
            name="Сезон 1",
            starts_at=now,
            ends_at=now + timedelta(days=30),
            is_active=True,
        )
        db.add(season)
        await db.commit()
        await db.refresh(season)
    return season


async def ensure_default_tasks(db: AsyncSession) -> None:
    settings = get_settings()
    legacy_renames = {
        "venstogram_link": "venstogrambot_reg",
        "venstogram_first_post": "instagram_active",
        "venstogram_social": "venstogrambot_activity",
    }
    desired = [
        {
            "code": "venstogrambot_reg",
            "title_ru": "Зарегистрироваться и быть активным в боте @venstogrambot",
            "title_uz": "@venstogrambot botida ro'yxatdan o'tish va faol bo'lish",
            "description_ru": "Активируйте @venstogrambot в Telegram, чтобы получить бонус + множитель x1.25 и участие в розыгрыше подарков",
            "description_uz": "Bonus + x1.25 ko'paytirgich va sovg'alar o'yinida qatnashish uchun Telegramda @venstogrambot ni faollashtiring",
            "category": "venstogram",
            "check_type": "venstogrambot_reg",
            "reward_points": 15000,
            "multiplier_bonus": 0.25,
            "target_url": settings.VENSTOGRAM_BOT_URL,
            "target_chat_id": None,
            "hold_hours": 0,
            "sort_order": 1,
        },
        {
            "code": "tg_channel_sub",
            "title_ru": "Подписаться и быть активным на Telegram-канале Venstogram",
            "title_uz": "Venstogram Telegram kanaliga obuna bo'lish va faol bo'lish",
            "description_ru": "Подпишитесь на канал и не выходите 3 дня — после проверки через 3 дня начислится награда",
            "description_uz": "Kanalga obuna bo'ling va 3 kun chiqmang — 3 kundan keyin mukofot beriladi",
            "category": "telegram",
            "check_type": "telegram_sub",
            "reward_points": 5000,
            "multiplier_bonus": 0.0,
            "target_url": settings.OFFICIAL_CHANNEL_URL,
            "target_chat_id": settings.OFFICIAL_CHANNEL_ID,
            "hold_hours": 72,
            "sort_order": 2,
        },
        {
            "code": "instagram_active",
            "title_ru": "Подписаться и проявить активность в нашем Instagram",
            "title_uz": "Instagram sahifamizga obuna bo'lish va faol bo'lish",
            "description_ru": "Подпишитесь на наш Instagram и не отписывайтесь 3 дня, чтобы забрать награду",
            "description_uz": "Instagram sahifamizga obuna bo'ling va mukofotni olish uchun 3 kun obunada qoling",
            "category": "instagram",
            "check_type": "instagram_active",
            "reward_points": 5000,
            "multiplier_bonus": 0.0,
            "target_url": settings.INSTAGRAM_URL,
            "target_chat_id": None,
            "hold_hours": 72,
            "sort_order": 3,
        },
        {
            "code": "venstogrambot_activity",
            "title_ru": "Быть активным в @venstogrambot, на канале и в Instagram",
            "title_uz": "@venstogrambot, kanal va Instagramda faol bo'lish",
            "description_ru": "Поддерживайте активность на всех 3 площадках и наберите 1 000 000 Venstocoin за месяц",
            "description_uz": "Barcha 3 platformada faol bo'ling va bir oyda 1 000 000 Venstocoin to'plang",
            "category": "venstogram",
            "check_type": "url_click",
            "reward_points": 4000,
            "multiplier_bonus": 0.0,
            "target_url": settings.VENSTOGRAM_BOT_URL,
            "target_chat_id": None,
            "hold_hours": 0,
            "sort_order": 4,
        },
    ]

    existing_res = await db.execute(select(Task))
    existing_by_code = {t.code: t for t in existing_res.scalars().all()}

    if not existing_by_code:
        db.add_all([Task(**item) for item in desired])
        await db.commit()
        return

    # Migrate legacy default task codes if present
    changed = False
    for old_code, new_code in legacy_renames.items():
        if old_code in existing_by_code and new_code not in existing_by_code:
            task = existing_by_code.pop(old_code)
            task.code = new_code
            existing_by_code[new_code] = task
            changed = True

    for item in desired:
        t = existing_by_code.get(item["code"])
        if t is None:
            db.add(Task(**item))
            changed = True
        elif item["code"] in {"venstogrambot_reg", "tg_channel_sub", "instagram_active", "venstogrambot_activity"}:
            # Keep default definitions synced unless admin manually disabled
            for key in (
                "title_ru",
                "title_uz",
                "description_ru",
                "description_uz",
                "category",
                "check_type",
                "target_url",
                "target_chat_id",
                "hold_hours",
                "sort_order",
            ):
                if getattr(t, key) != item[key]:
                    setattr(t, key, item[key])
                    changed = True

    if changed:
        await db.commit()


def normalize_telegram_link(raw: Optional[str]) -> Optional[str]:
    """Validate and normalize a Telegram contact link (@username or https://t.me/...)."""
    if not raw:
        return None
    val = raw.strip()
    if not val:
        return None

    if val.lower().startswith("tg://user?id="):
        uid = val.split("=", 1)[1].strip()
        if uid.isdigit():
            return f"tg://user?id={uid}"
        raise ValueError("Некорректный Telegram-линк (ожидается @username или https://t.me/username)")

    m = TG_URL_RE.match(val)
    if m:
        slug = m.group(1)
        return f"https://t.me/{slug}"

    clean = val.lstrip("@").strip()
    if TG_USERNAME_RE.match(clean):
        return f"https://t.me/{clean}"

    raise ValueError("Некорректный Telegram-линк. Укажите @username или https://t.me/username")


def resolve_user_contact_url(user: User) -> str:
    """Return the best clickable Telegram link to contact the user."""
    if user.telegram_link:
        return user.telegram_link
    if user.username:
        return f"https://t.me/{user.username.lstrip('@')}"
    return f"tg://user?id={user.telegram_id}"


def calculate_user_chances(
    user: User,
    bot_active: bool,
    channel_active: bool,
    instagram_active: bool,
    goal: int,
) -> int:
    """Compute monthly giveaway chances from activity on all 3 platforms and season points."""
    has_any_activity = (
        user.season_balance > 0
        or bot_active
        or channel_active
        or instagram_active
        or bool(user.telegram_link)
    )
    if not has_any_activity:
        return 0

    chances = 1
    chances += int(max(0, user.season_balance) // 50_000)
    if bot_active:
        chances += 10
    if channel_active:
        chances += 10
    if instagram_active:
        chances += 10
    if bot_active and channel_active and instagram_active:
        chances += 20
    if user.season_balance >= goal:
        chances += 30
    if user.telegram_link:
        chances += 5
    return chances


async def get_gift_draw_status(db: AsyncSession, user: User) -> dict:
    """Evaluate monthly 1,000,000 VSC + 3-platform activity eligibility for Venstogram gifts."""
    settings = get_settings()
    goal = settings.MONTHLY_GIFT_GOAL

    res = await db.execute(
        select(Task.code)
        .join(UserTask, UserTask.task_id == Task.id)
        .where(UserTask.user_id == user.id, UserTask.status == "claimed")
    )
    completed_codes = {row[0] for row in res.all()}

    bot_active = ("venstogrambot_reg" in completed_codes) or bool(user.venstogram_verified)
    channel_active = "tg_channel_sub" in completed_codes
    instagram_active = "instagram_active" in completed_codes
    goal_reached = user.season_balance >= goal
    progress_pct = min(100.0, round((user.season_balance / max(1, goal)) * 100.0, 1))
    chances = calculate_user_chances(user, bot_active, channel_active, instagram_active, goal)

    return {
        "goal": goal,
        "season_balance": user.season_balance,
        "progress_pct": progress_pct,
        "bot_active": bot_active,
        "channel_active": channel_active,
        "instagram_active": instagram_active,
        "goal_reached": goal_reached,
        "eligible": bot_active and channel_active and instagram_active and goal_reached,
        "chances": chances,
        "has_telegram_link": bool(user.telegram_link),
        "telegram_link": user.telegram_link,
        "venstogrambot_url": settings.VENSTOGRAM_BOT_URL,
        "channel_url": settings.OFFICIAL_CHANNEL_URL,
        "instagram_url": settings.INSTAGRAM_URL,
    }


async def register_or_touch_user(
    db: AsyncSession,
    telegram_id: int,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
    referrer_tg_id: Optional[int] = None,
    from_webapp: bool = False,
) -> tuple[User, bool]:
    """Fetch existing user or create new user with optional referral attachment."""
    res = await db.execute(select(User).where(User.telegram_id == telegram_id))
    user = res.scalar_one_or_none()
    now = utcnow()
    created = False

    if user is None:
        created = True
        settings = get_settings()
        valid_referrer_id: Optional[int] = None

        if referrer_tg_id and referrer_tg_id != telegram_id:
            ref_res = await db.execute(select(User).where(User.telegram_id == referrer_tg_id))
            referrer = ref_res.scalar_one_or_none()
            if referrer is not None:
                valid_referrer_id = referrer.telegram_id

        user = User(
            telegram_id=telegram_id,
            username=username,
            display_name=first_name,
            energy=float(settings.DEFAULT_MAX_ENERGY),
            max_energy=settings.DEFAULT_MAX_ENERGY,
            energy_regen_per_sec=settings.DEFAULT_ENERGY_REGEN_PER_SEC,
            tap_power=settings.DEFAULT_TAP_POWER,
            mining_multiplier=1.0,
            last_energy_at=now,
            last_active_at=now,
            referrer_id=valid_referrer_id,
        )
        db.add(user)
        await db.flush()

        if valid_referrer_id is not None:
            season = await get_or_create_active_season(db)
            bonus = settings.REFERRAL_SIGNUP_BONUS
            user.balance += bonus
            user.season_balance += bonus
            db.add(
                Transaction(
                    user_id=user.id,
                    season_id=season.id,
                    amount=bonus,
                    tx_type="referral_welcome",
                    meta=f"referrer:{valid_referrer_id}",
                )
            )
            ref_res = await db.execute(select(User).where(User.telegram_id == valid_referrer_id))
            referrer = ref_res.scalar_one_or_none()
            if referrer is not None:
                referrer.balance += bonus
                referrer.season_balance += bonus
                referrer.referral_earnings += bonus
                user.contributed_to_referrer += bonus
                db.add(
                    Transaction(
                        user_id=referrer.id,
                        season_id=season.id,
                        amount=bonus,
                        tx_type="referral_signup",
                        meta=f"invited:{telegram_id}",
                    )
                )
        await db.commit()
        await db.refresh(user)
    else:
        changed = False
        if username and user.username != username:
            user.username = username
            changed = True
        if from_webapp:
            user.last_active_at = now
            user.last_fomo_stage = 0
            user.fomo_unanswered_count = 0
            changed = True
        if changed:
            await db.commit()
            await db.refresh(user)

    return user, created


class AntiCheatRejected(ValueError):
    """Raised when a tap batch fails speed or energy validation."""


async def process_tap_batch(
    db: AsyncSession,
    cache: CacheStore,
    user: User,
    taps: int,
    client_timestamp_ms: Optional[int] = None,
) -> dict:
    """Validate and apply a batch of taps with energy + speed + 10% referral bonus."""
    settings = get_settings()
    now = utcnow()

    if taps <= 0:
        raise AntiCheatRejected("Tap count must be positive")
    if taps > settings.MAX_TAPS_PER_BATCH:
        raise AntiCheatRejected("Batch exceeds maximum allowed tap count")

    # 1. Speed validation against elapsed time since last tap batch
    last_tap = ensure_aware(user.last_tap_at)
    if last_tap is not None:
        elapsed_since_last = max(0.05, (now - last_tap).total_seconds())
        # Allow a 1.5s jitter/network buffer for batched multitouch bursts
        max_allowed_for_interval = int((elapsed_since_last + 1.5) * settings.MAX_TAPS_PER_SECOND)
        if taps > max_allowed_for_interval:
            raise AntiCheatRejected("Tap rate exceeds human speed limit")

    # 2. Redis rolling 10-second window cap (prevents rapid parallel batch spam)
    window_key = f"tap_rate:{user.telegram_id}"
    rolling_taps = await cache.incr_with_ttl(window_key, taps, ttl_seconds=10)
    if rolling_taps > int(settings.MAX_TAPS_PER_SECOND * 10) + 25:
        raise AntiCheatRejected("Rolling tap rate limit exceeded")

    # 3. Sync energy and validate against available energy
    sync_user_energy(user, now)
    energy_cost_per_tap = max(1, int(user.tap_power))
    max_possible_taps = int(user.energy // energy_cost_per_tap)

    if max_possible_taps <= 0:
        raise AntiCheatRejected("Not enough energy")
    if taps > max_possible_taps + 5:
        raise AntiCheatRejected("Submitted taps exceed available energy")

    accepted_taps = min(taps, max_possible_taps)
    energy_spent = accepted_taps * energy_cost_per_tap
    points_per_tap = max(1, round(user.tap_power * user.mining_multiplier))
    earned = accepted_taps * points_per_tap

    season = await get_or_create_active_season(db)

    user.energy = max(0.0, float(user.energy) - energy_spent)
    user.balance += earned
    user.season_balance += earned
    user.total_taps += accepted_taps
    user.last_tap_at = now
    user.last_active_at = now
    user.last_fomo_stage = 0
    user.fomo_unanswered_count = 0

    db.add(
        Transaction(
            user_id=user.id,
            season_id=season.id,
            amount=earned,
            tx_type="tap_batch",
            meta=f"taps:{accepted_taps}",
        )
    )

    # 4. 10% passive referral income without deducting from the tapping friend
    ref_bonus = 0
    if user.referrer_id:
        ref_bonus = int(earned * settings.REFERRAL_TAP_PERCENT)
        if ref_bonus > 0:
            ref_res = await db.execute(select(User).where(User.telegram_id == user.referrer_id))
            referrer = ref_res.scalar_one_or_none()
            if referrer is not None:
                referrer.balance += ref_bonus
                referrer.season_balance += ref_bonus
                referrer.referral_earnings += ref_bonus
                user.contributed_to_referrer += ref_bonus

    await db.commit()
    await db.refresh(user)

    # Invalidate cached leaderboard rank summary lightly
    await cache.set(f"user_energy:{user.telegram_id}", str(int(user.energy)), ex=60)

    return {
        "accepted_taps": accepted_taps,
        "earned": earned,
        "referral_bonus_sent": ref_bonus,
        "balance": user.balance,
        "season_balance": user.season_balance,
        "energy": int(user.energy),
        "max_energy": user.max_energy,
        "tap_power": points_per_tap,
    }


def get_daily_streak_status(user: User, now: Optional[datetime] = None) -> dict:
    now = now or utcnow()
    last_claim = ensure_aware(user.last_daily_claim_at)
    can_claim = True
    effective_streak = user.daily_streak

    if last_claim is not None:
        today = now.date()
        last_date = last_claim.date()
        diff_days = (today - last_date).days
        if diff_days == 0:
            can_claim = False
        elif diff_days > 1:
            effective_streak = 0

    next_day = (effective_streak % 7) + 1 if can_claim else effective_streak
    reward_today = DAILY_REWARDS[(next_day - 1) % 7] if can_claim else 0

    return {
        "streak": effective_streak,
        "can_claim": can_claim,
        "next_day": next_day,
        "reward_today": reward_today,
        "rewards": DAILY_REWARDS,
    }


async def claim_daily_reward(db: AsyncSession, user: User) -> dict:
    now = utcnow()
    status = get_daily_streak_status(user, now)
    if not status["can_claim"]:
        raise ValueError("Daily reward already claimed today")

    new_streak = (status["streak"] % 7) + 1
    reward = DAILY_REWARDS[new_streak - 1]
    season = await get_or_create_active_season(db)

    user.daily_streak = new_streak
    user.last_daily_claim_at = now
    user.balance += reward
    user.season_balance += reward
    user.last_active_at = now

    db.add(
        Transaction(
            user_id=user.id,
            season_id=season.id,
            amount=reward,
            tx_type="daily_streak",
            meta=f"day:{new_streak}",
        )
    )
    await db.commit()
    await db.refresh(user)

    return {
        "claimed_day": new_streak,
        "reward": reward,
        "balance": user.balance,
        "season_balance": user.season_balance,
        "streak_status": get_daily_streak_status(user, now),
    }


async def create_season_snapshot(db: AsyncSession, season: Season) -> int:
    """Capture ranked balance snapshot for all onboarded/active users."""
    res = await db.execute(
        select(User).order_by(User.season_balance.desc(), User.balance.desc(), User.id.asc())
    )
    users = res.scalars().all()

    # Clear existing snapshots for this season if re-taking
    existing = await db.execute(
        select(SeasonSnapshot).where(SeasonSnapshot.season_id == season.id)
    )
    for item in existing.scalars().all():
        await db.delete(item)
    await db.flush()

    count = 0
    for idx, user in enumerate(users, start=1):
        db.add(
            SeasonSnapshot(
                season_id=season.id,
                telegram_id=user.telegram_id,
                display_name=user.display_name or user.username,
                venstogram_username=user.venstogram_username,
                total_balance=user.balance,
                season_balance=user.season_balance,
                rank=idx,
            )
        )
        count += 1
    await db.commit()
    return count


async def get_giveaway_candidates(
    db: AsyncSession,
    only_eligible: bool = False,
) -> list[dict]:
    """Return all active candidates with their monthly giveaway chances and contact links."""
    settings = get_settings()
    goal = settings.MONTHLY_GIFT_GOAL

    users_res = await db.execute(select(User))
    users = users_res.scalars().all()

    claimed_res = await db.execute(
        select(UserTask.user_id, Task.code)
        .join(Task, Task.id == UserTask.task_id)
        .where(UserTask.status == "claimed")
    )
    codes_by_uid: dict[int, set[str]] = {}
    for uid, code in claimed_res.all():
        codes_by_uid.setdefault(uid, set()).add(code)

    candidates: list[dict] = []
    for u in users:
        codes = codes_by_uid.get(u.id, set())
        bot_active = ("venstogrambot_reg" in codes) or bool(u.venstogram_verified)
        channel_active = "tg_channel_sub" in codes
        instagram_active = "instagram_active" in codes
        goal_reached = u.season_balance >= goal
        eligible = bot_active and channel_active and instagram_active and goal_reached
        if only_eligible and not eligible:
            continue

        chances = calculate_user_chances(u, bot_active, channel_active, instagram_active, goal)
        if chances <= 0:
            continue

        candidates.append(
            {
                "user_id": u.id,
                "telegram_id": u.telegram_id,
                "display_name": u.display_name or u.username or f"User #{u.telegram_id}",
                "username": u.username,
                "telegram_link": u.telegram_link,
                "contact_url": resolve_user_contact_url(u),
                "instagram_username": u.instagram_username,
                "venstogram_username": u.venstogram_username,
                "season_balance": u.season_balance,
                "balance": u.balance,
                "bot_active": bot_active,
                "channel_active": channel_active,
                "instagram_active": instagram_active,
                "goal_reached": goal_reached,
                "eligible": eligible,
                "chances": chances,
            }
        )

    candidates.sort(
        key=lambda c: (
            1 if c["eligible"] else 0,
            c["chances"],
            c["season_balance"],
            c["balance"],
        ),
        reverse=True,
    )
    return candidates


async def draw_monthly_winner(
    db: AsyncSession,
    prize_name: str,
    only_eligible: bool = False,
    month_key: Optional[str] = None,
    specific_telegram_id: Optional[int] = None,
) -> MonthlyWinner:
    """Select a monthly giveaway winner weighted by chances (or specific candidate)."""
    candidates = await get_giveaway_candidates(db, only_eligible=only_eligible)
    if not candidates:
        raise ValueError(
            "Нет подходящих участников для розыгрыша. Убедитесь, что есть активные пользователи."
        )

    chosen: Optional[dict] = None
    if specific_telegram_id is not None:
        for cand in candidates:
            if cand["telegram_id"] == specific_telegram_id:
                chosen = cand
                break
        if chosen is None:
            raise ValueError("Выбранный участник не найден среди кандидатов розыгрыша")
    else:
        weights = [max(1, int(c["chances"])) for c in candidates]
        chosen = secrets.SystemRandom().choices(candidates, weights=weights, k=1)[0]

    season = await get_or_create_active_season(db)
    now = utcnow()
    resolved_month = (month_key or now.strftime("%Y-%m")).strip()

    winner = MonthlyWinner(
        season_id=season.id,
        month_key=resolved_month,
        user_id=chosen["user_id"],
        telegram_id=chosen["telegram_id"],
        display_name=chosen["display_name"],
        telegram_link=chosen["telegram_link"] or chosen["contact_url"],
        telegram_username=chosen["username"],
        instagram_username=chosen["instagram_username"],
        venstogram_username=chosen["venstogram_username"],
        season_balance=chosen["season_balance"],
        chances=chosen["chances"],
        prize_name=prize_name.strip() or "Деньги / Крутой бокс от Venstogram",
        notified=False,
        created_at=now,
    )
    db.add(winner)
    await db.commit()
    await db.refresh(winner)
    return winner


async def get_user_clan_summary(db: AsyncSession, user: User) -> Optional[dict]:
    if not user.clan_id:
        return None
    clan_res = await db.execute(select(Clan).where(Clan.id == user.clan_id))
    clan = clan_res.scalar_one_or_none()
    if clan is None:
        return None
    agg_res = await db.execute(
        select(
            func.count(User.id),
            func.coalesce(func.sum(User.balance), 0),
            func.coalesce(func.sum(User.season_balance), 0),
        ).where(User.clan_id == clan.id)
    )
    members_count, total_bal, season_bal = agg_res.one()
    return {
        "id": clan.id,
        "name": clan.name,
        "tag": clan.tag,
        "description": clan.description,
        "owner_telegram_id": clan.owner_telegram_id,
        "members_count": int(members_count),
        "total_balance": int(total_bal),
        "season_balance": int(season_bal),
    }


async def list_clans(db: AsyncSession, current_user: User) -> list[dict]:
    clans_res = await db.execute(select(Clan))
    clans = clans_res.scalars().all()
    if not clans:
        return []

    agg_res = await db.execute(
        select(
            User.clan_id,
            func.count(User.id),
            func.coalesce(func.sum(User.balance), 0),
            func.coalesce(func.sum(User.season_balance), 0),
        )
        .where(User.clan_id.is_not(None))
        .group_by(User.clan_id)
    )
    stats_by_clan = {
        int(cid): (int(cnt), int(tot), int(seas))
        for cid, cnt, tot, seas in agg_res.all()
        if cid is not None
    }

    rows = []
    for c in clans:
        cnt, tot, seas = stats_by_clan.get(c.id, (0, 0, 0))
        rows.append(
            {
                "id": c.id,
                "name": c.name,
                "tag": c.tag,
                "description": c.description,
                "owner_telegram_id": c.owner_telegram_id,
                "members_count": cnt,
                "total_balance": tot,
                "season_balance": seas,
                "is_member": current_user.clan_id == c.id,
                "is_owner": current_user.telegram_id == c.owner_telegram_id,
            }
        )
    rows.sort(key=lambda r: (r["total_balance"], r["season_balance"], r["members_count"]), reverse=True)
    for idx, r in enumerate(rows, start=1):
        r["rank"] = idx
    return rows


async def get_clan_details(db: AsyncSession, clan_id: int, lang: str = "ru") -> dict:
    clan_res = await db.execute(select(Clan).where(Clan.id == clan_id))
    clan = clan_res.scalar_one_or_none()
    if clan is None:
        raise ValueError("Клан не найден")

    mem_res = await db.execute(
        select(User)
        .where(User.clan_id == clan.id)
        .order_by(User.balance.desc(), User.season_balance.desc(), User.id.asc())
    )
    members = mem_res.scalars().all()
    total_bal = sum(m.balance for m in members)
    season_bal = sum(m.season_balance for m in members)

    return {
        "id": clan.id,
        "name": clan.name,
        "tag": clan.tag,
        "description": clan.description,
        "owner_telegram_id": clan.owner_telegram_id,
        "members_count": len(members),
        "total_balance": total_bal,
        "season_balance": season_bal,
        "members": [
            {
                "rank": idx,
                "telegram_id": m.telegram_id,
                "display_name": m.display_name or m.username or f"User #{m.telegram_id}",
                "balance": m.balance,
                "season_balance": m.season_balance,
                "league": get_league(m.balance, lang),
                "is_owner": m.telegram_id == clan.owner_telegram_id,
            }
            for idx, m in enumerate(members, start=1)
        ],
    }


async def create_clan(
    db: AsyncSession,
    user: User,
    name: str,
    tag: Optional[str] = None,
    description: str = "",
) -> Clan:
    clean_name = " ".join(name.strip().split())
    if len(clean_name) < 2:
        raise ValueError("Название клана должно быть не короче 2 символов")

    clean_tag = (tag or "").strip().upper()[:12] or None
    existing = await db.execute(select(Clan).where(func.lower(Clan.name) == clean_name.lower()))
    if existing.scalar_one_or_none() is not None:
        raise ValueError("Клан с таким названием уже существует")

    clan = Clan(
        name=clean_name[:60],
        tag=clean_tag,
        description=description.strip()[:240],
        owner_telegram_id=user.telegram_id,
    )
    db.add(clan)
    await db.flush()
    user.clan_id = clan.id
    await db.commit()
    await db.refresh(clan)
    return clan


async def join_clan(db: AsyncSession, user: User, clan_id: int) -> Clan:
    clan_res = await db.execute(select(Clan).where(Clan.id == clan_id))
    clan = clan_res.scalar_one_or_none()
    if clan is None:
        raise ValueError("Клан не найден")
    user.clan_id = clan.id
    await db.commit()
    await db.refresh(user)
    return clan


async def leave_clan(db: AsyncSession, user: User) -> None:
    user.clan_id = None
    await db.commit()
    await db.refresh(user)
