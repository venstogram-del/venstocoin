from __future__ import annotations

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.bot import get_bot, get_bot_username
from app.config import get_settings
from app.database import get_db
from app.models import MonthlyWinner, Task, Transaction, User, UserTask
from app.redis_client import CacheStore, get_cache
from app.security import TelegramWebAppUser, get_current_tg_user
from app.services.game_logic import (
    LEAGUES,
    AntiCheatRejected,
    claim_daily_reward,
    create_clan,
    ensure_aware,
    get_clan_details,
    get_daily_streak_status,
    get_gift_draw_status,
    get_league,
    get_or_create_active_season,
    get_user_clan_summary,
    join_clan,
    leave_clan,
    list_clans,
    normalize_telegram_link,
    process_tap_batch,
    register_or_touch_user,
    sync_user_energy,
    utcnow,
)
from app.services.venstogram import (
    VenstogramVerificationError,
    link_venstogram_account,
    verify_task_completion,
)

router = APIRouter(prefix="/api", tags=["webapp"])


class OnboardingRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=40)
    language: str = Field(pattern="^(ru|uz)$")
    telegram_link: Optional[str] = Field(default=None, max_length=160)


class TelegramLinkRequest(BaseModel):
    telegram_link: str = Field(min_length=2, max_length=160)


class TapBatchRequest(BaseModel):
    taps: int = Field(ge=1, le=200)
    timestamp: Optional[int] = None


class VenstogramLinkRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    link_token: Optional[str] = Field(default=None, max_length=128)


class TaskClaimRequest(BaseModel):
    instagram_username: Optional[str] = Field(default=None, max_length=64)


class ClanCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    tag: Optional[str] = Field(default=None, max_length=16)
    description: str = Field(default="", max_length=240)


async def _serialize_user_state(db: AsyncSession, user: User) -> dict:
    sync_user_energy(user)
    await db.commit()
    await db.refresh(user)

    season = await get_or_create_active_season(db)
    settings = get_settings()
    lang = user.language or "ru"
    league = get_league(user.balance, lang)
    points_per_tap = max(1, round(user.tap_power * user.mining_multiplier))
    daily_status = get_daily_streak_status(user)

    latest_win_res = await db.execute(
        select(MonthlyWinner).order_by(MonthlyWinner.created_at.desc()).limit(1)
    )
    latest_win = latest_win_res.scalar_one_or_none()

    return {
        "user": {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "display_name": user.display_name,
            "telegram_link": user.telegram_link,
            "instagram_username": user.instagram_username,
            "is_admin": user.telegram_id in settings.admin_id_set,
            "language": lang,
            "onboarded": user.onboarded,
            "balance": user.balance,
            "season_balance": user.season_balance,
            "total_taps": user.total_taps,
            "energy": int(user.energy),
            "max_energy": user.max_energy,
            "energy_regen_per_sec": user.energy_regen_per_sec,
            "tap_power": points_per_tap,
            "mining_multiplier": round(user.mining_multiplier, 2),
            "venstogram_username": user.venstogram_username,
            "venstogram_verified": user.venstogram_verified,
            "referral_earnings": user.referral_earnings,
            "league": league,
        },
        "season": {
            "id": season.id,
            "number": season.number,
            "name": season.name,
            "starts_at": season.starts_at.isoformat() if season.starts_at else None,
            "ends_at": season.ends_at.isoformat() if season.ends_at else None,
        },
        "daily_streak": daily_status,
        "gift_draw": await get_gift_draw_status(db, user),
        "clan": await get_user_clan_summary(db, user),
        "latest_winner": (
            {
                "display_name": latest_win.display_name,
                "prize_name": latest_win.prize_name,
                "month_key": latest_win.month_key,
                "chances": latest_win.chances,
                "created_at": latest_win.created_at.isoformat(),
            }
            if latest_win
            else None
        ),
    }


@router.post("/auth")
async def auth_webapp(
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    return await _serialize_user_state(db, user)


@router.post("/onboarding")
async def complete_onboarding(
    payload: OnboardingRequest,
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    clean_name = " ".join(payload.display_name.strip().split())
    if not clean_name:
        raise HTTPException(status_code=400, detail="Display name cannot be empty")

    user.display_name = clean_name[:40]
    user.language = payload.language
    if payload.telegram_link is not None and payload.telegram_link.strip():
        try:
            user.telegram_link = normalize_telegram_link(payload.telegram_link)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    user.onboarded = True
    await db.commit()
    await db.refresh(user)
    return await _serialize_user_state(db, user)


@router.post("/profile/telegram-link")
async def save_telegram_link(
    payload: TelegramLinkRequest,
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    try:
        normalized = normalize_telegram_link(payload.telegram_link)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not normalized:
        raise HTTPException(status_code=400, detail="Укажите ваш Telegram-линк")

    user.telegram_link = normalized
    await db.commit()
    await db.refresh(user)
    return {
        "ok": True,
        "telegram_link": user.telegram_link,
        "gift_draw": await get_gift_draw_status(db, user),
    }


@router.get("/state")
async def get_state(
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    return await _serialize_user_state(db, user)


@router.post("/tap")
async def submit_taps(
    payload: TapBatchRequest,
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
    cache: CacheStore = Depends(get_cache),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    try:
        result = await process_tap_batch(
            db=db,
            cache=cache,
            user=user,
            taps=payload.taps,
            client_timestamp_ms=payload.timestamp,
        )
    except AntiCheatRejected as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        ) from exc

    result["league"] = get_league(user.balance, user.language or "ru")
    return result


@router.get("/tasks")
async def list_tasks(
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    tasks_res = await db.execute(
        select(Task).where(Task.is_active.is_(True)).order_by(Task.sort_order.asc(), Task.id.asc())
    )
    tasks = tasks_res.scalars().all()

    done_res = await db.execute(
        select(UserTask).where(UserTask.user_id == user.id)
    )
    user_tasks_by_id = {ut.task_id: ut for ut in done_res.scalars().all()}
    lang = user.language or "ru"
    now = utcnow()

    serialized_tasks = []
    for t in tasks:
        ut = user_tasks_by_id.get(t.id)
        task_status = "available"
        unlock_at_iso = None
        remaining_seconds = 0
        if ut is not None:
            if ut.status == "claimed":
                task_status = "claimed"
            else:
                task_status = "pending"
                unlock_at = ensure_aware(ut.unlock_at)
                if unlock_at is not None:
                    unlock_at_iso = unlock_at.isoformat()
                    remaining_seconds = max(0, int((unlock_at - now).total_seconds()))
        serialized_tasks.append(
            {
                "id": t.id,
                "code": t.code,
                "title": t.title_uz if lang == "uz" else t.title_ru,
                "description": t.description_uz if lang == "uz" else t.description_ru,
                "category": t.category,
                "check_type": t.check_type,
                "reward_points": t.reward_points,
                "multiplier_bonus": t.multiplier_bonus,
                "target_url": t.target_url,
                "hold_hours": t.hold_hours,
                "status": task_status,
                "unlock_at": unlock_at_iso,
                "remaining_seconds": remaining_seconds,
                "completed": task_status == "claimed",
            }
        )

    return {
        "daily_streak": get_daily_streak_status(user),
        "gift_draw": await get_gift_draw_status(db, user),
        "venstogram_linked": user.venstogram_verified,
        "venstogram_username": user.venstogram_username,
        "instagram_username": user.instagram_username,
        "tasks": serialized_tasks,
    }


@router.post("/venstogram/link")
async def link_venstogram(
    payload: VenstogramLinkRequest,
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    try:
        link_info = await link_venstogram_account(
            db=db,
            user=user,
            venstogram_username=payload.username,
            venstogram_token=payload.link_token,
        )
    except VenstogramVerificationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"ok": True, **link_info}


@router.post("/tasks/{task_id}/claim")
async def claim_task(
    task_id: int,
    payload: Optional[TaskClaimRequest] = Body(default=None),
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )

    task_res = await db.execute(select(Task).where(Task.id == task_id, Task.is_active.is_(True)))
    task = task_res.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    if payload and payload.instagram_username:
        user.instagram_username = payload.instagram_username.strip().lstrip("@").lower()
        await db.commit()
        await db.refresh(user)

    existing_res = await db.execute(
        select(UserTask).where(UserTask.user_id == user.id, UserTask.task_id == task.id)
    )
    user_task = existing_res.scalar_one_or_none()
    if user_task is not None and user_task.status == "claimed":
        raise HTTPException(status_code=400, detail="Task already claimed")

    now = utcnow()
    bot = get_bot()

    # Check subscription / conditions right now
    ok, reason = await verify_task_completion(user=user, task=task, bot=bot)
    if not ok:
        # Anti-unsubscribe: if user left during the 3-day hold, reset their progress
        if user_task is not None and user_task.status == "pending":
            await db.delete(user_task)
            await db.commit()
            raise HTTPException(
                status_code=400,
                detail="Вы вышли из канала/группы! Подпишитесь заново — таймер 3 дня сброшен.",
            )
        raise HTTPException(status_code=400, detail=reason)

    # First verification on a task with a hold period (e.g., 72h = 3 days)
    if user_task is None and task.hold_hours > 0:
        unlock_at = now + timedelta(hours=task.hold_hours)
        db.add(
            UserTask(
                user_id=user.id,
                task_id=task.id,
                status="pending",
                reward_claimed=0,
                started_at=now,
                unlock_at=unlock_at,
                completed_at=None,
            )
        )
        await db.commit()
        return {
            "ok": True,
            "status": "pending",
            "hold_hours": task.hold_hours,
            "unlock_at": unlock_at.isoformat(),
            "remaining_seconds": int((unlock_at - now).total_seconds()),
            "balance": user.balance,
            "season_balance": user.season_balance,
            "mining_multiplier": user.mining_multiplier,
            "tap_power": max(1, round(user.tap_power * user.mining_multiplier)),
        }

    # Still within the 3-day hold window
    if user_task is not None and user_task.status == "pending":
        unlock_at = ensure_aware(user_task.unlock_at) or now
        if now < unlock_at:
            rem = int((unlock_at - now).total_seconds())
            hours = rem // 3600
            mins = (rem % 3600) // 60
            raise HTTPException(
                status_code=400,
                detail=f"Не отписывайтесь! Награда откроется через {hours}ч {mins}м",
            )

    season = await get_or_create_active_season(db)
    user.balance += task.reward_points
    user.season_balance += task.reward_points
    if task.multiplier_bonus > 0:
        user.mining_multiplier = round(user.mining_multiplier + task.multiplier_bonus, 2)

    if user_task is None:
        db.add(
            UserTask(
                user_id=user.id,
                task_id=task.id,
                status="claimed",
                reward_claimed=task.reward_points,
                started_at=now,
                unlock_at=now,
                completed_at=now,
            )
        )
    else:
        user_task.status = "claimed"
        user_task.reward_claimed = task.reward_points
        user_task.completed_at = now

    db.add(
        Transaction(
            user_id=user.id,
            season_id=season.id,
            amount=task.reward_points,
            tx_type="task_reward",
            meta=task.code,
        )
    )
    await db.commit()
    await db.refresh(user)

    return {
        "ok": True,
        "status": "claimed",
        "reward_points": task.reward_points,
        "multiplier_bonus": task.multiplier_bonus,
        "balance": user.balance,
        "season_balance": user.season_balance,
        "mining_multiplier": user.mining_multiplier,
        "tap_power": max(1, round(user.tap_power * user.mining_multiplier)),
    }


@router.post("/daily/claim")
async def claim_daily(
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    try:
        return await claim_daily_reward(db, user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/friends")
async def get_friends(
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    bot_username = await get_bot_username()
    referral_link = f"https://t.me/{bot_username}?start=ref_{user.telegram_id}"

    friends_res = await db.execute(
        select(User)
        .where(User.referrer_id == user.telegram_id)
        .order_by(User.contributed_to_referrer.desc(), User.created_at.desc())
    )
    friends = friends_res.scalars().all()
    settings = get_settings()

    return {
        "referral_link": referral_link,
        "signup_bonus": settings.REFERRAL_SIGNUP_BONUS,
        "tap_percent": int(settings.REFERRAL_TAP_PERCENT * 100),
        "total_referral_earnings": user.referral_earnings,
        "friends_count": len(friends),
        "friends": [
            {
                "display_name": f.display_name or f.username or f"User {f.telegram_id}",
                "venstogram_verified": f.venstogram_verified,
                "balance": f.balance,
                "contributed": f.contributed_to_referrer,
                "league": get_league(f.balance, user.language or "ru"),
            }
            for f in friends
        ],
    }


@router.get("/leaderboard")
async def get_leaderboard(
    scope: str = "global",  # "global" | "league"
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
    cache: CacheStore = Depends(get_cache),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    season = await get_or_create_active_season(db)
    lang = user.language or "ru"
    user_league = get_league(user.balance, lang)

    # Filter bounds for league scope
    min_bal = 0
    max_bal: Optional[int] = None
    if scope == "league":
        for idx, lg in enumerate(LEAGUES):
            if lg["id"] == user_league["id"]:
                min_bal = lg["min_balance"]
                max_bal = LEAGUES[idx + 1]["min_balance"] if idx + 1 < len(LEAGUES) else None
                break

    cache_key = f"lb:{season.id}:{scope}:{user_league['id'] if scope == 'league' else 'all'}:{lang}"
    top_players = await cache.get_json(cache_key)

    if top_players is None:
        query = select(User)
        if scope == "league":
            query = query.where(User.balance >= min_bal)
            if max_bal is not None:
                query = query.where(User.balance < max_bal)
        query = query.order_by(User.season_balance.desc(), User.balance.desc(), User.id.asc()).limit(100)
        res = await db.execute(query)
        rows = res.scalars().all()
        top_players = [
            {
                "rank": idx,
                "telegram_id": u.telegram_id,
                "display_name": u.display_name or u.username or f"User #{u.telegram_id}",
                "venstogram_username": u.venstogram_username,
                "venstogram_verified": u.venstogram_verified,
                "season_balance": u.season_balance,
                "balance": u.balance,
                "league": get_league(u.balance, lang),
            }
            for idx, u in enumerate(rows, start=1)
        ]
        await cache.set_json(cache_key, top_players, ex=15)

    # Compute exact rank for current user
    rank_query = select(func.count(User.id)).where(
        (User.season_balance > user.season_balance)
        | ((User.season_balance == user.season_balance) & (User.balance > user.balance))
        | (
            (User.season_balance == user.season_balance)
            & (User.balance == user.balance)
            & (User.id < user.id)
        )
    )
    if scope == "league":
        rank_query = rank_query.where(User.balance >= min_bal)
        if max_bal is not None:
            rank_query = rank_query.where(User.balance < max_bal)

    ahead_count = (await db.execute(rank_query)).scalar_one()
    my_rank = ahead_count + 1

    return {
        "scope": scope,
        "season": {
            "id": season.id,
            "number": season.number,
            "name": season.name,
            "ends_at": season.ends_at.isoformat() if season.ends_at else None,
        },
        "my_rank": my_rank,
        "my_league": user_league,
        "my_season_balance": user.season_balance,
        "players": top_players,
    }


@router.get("/clans")
async def api_list_clans(
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    my_clan = await get_user_clan_summary(db, user)
    clans = await list_clans(db, user)
    return {"my_clan": my_clan, "clans": clans}


@router.get("/clans/{clan_id}")
async def api_get_clan(
    clan_id: int,
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    try:
        return await get_clan_details(db, clan_id, user.language or "ru")
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/clans/create")
async def api_create_clan(
    payload: ClanCreateRequest,
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    try:
        clan = await create_clan(
            db=db,
            user=user,
            name=payload.name,
            tag=payload.tag,
            description=payload.description,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "clan": await get_clan_details(db, clan.id, user.language or "ru")}


@router.post("/clans/{clan_id}/join")
async def api_join_clan(
    clan_id: int,
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    try:
        clan = await join_clan(db, user, clan_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"ok": True, "clan": await get_clan_details(db, clan.id, user.language or "ru")}


@router.post("/clans/leave")
async def api_leave_clan(
    tg_user: TelegramWebAppUser = Depends(get_current_tg_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    user, _ = await register_or_touch_user(
        db=db,
        telegram_id=tg_user.id,
        username=tg_user.username,
        first_name=tg_user.first_name,
        from_webapp=True,
    )
    await leave_clan(db, user)
    return {"ok": True}
