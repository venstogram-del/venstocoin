from __future__ import annotations

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.bot import get_bot
from app.config import get_settings
from app.database import get_db
from app.models import MonthlyWinner, Season, SeasonSnapshot, Task, User, UserTask
from app.security import require_admin
from app.services.game_logic import (
    create_season_snapshot,
    draw_monthly_winner,
    get_giveaway_candidates,
    get_or_create_active_season,
    utcnow,
)
from app.services.notifications import build_webapp_keyboard, build_winner_notification_text

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


class TaskCreateRequest(BaseModel):
    code: Optional[str] = Field(default=None, max_length=64)
    title_ru: str = Field(min_length=2, max_length=200)
    title_uz: Optional[str] = Field(default=None, max_length=200)
    description_ru: str = ""
    description_uz: str = ""
    category: str = "telegram"
    check_type: str = "telegram_sub"
    reward_points: int = Field(ge=0)
    multiplier_bonus: float = Field(default=0.0, ge=0.0, le=10.0)
    target_url: str = "https://t.me/"
    target_chat_id: Optional[str] = Field(default=None, max_length=128)
    hold_hours: int = Field(default=72, ge=0, le=720)
    is_active: bool = True
    sort_order: int = 100


class TaskUpdateRequest(BaseModel):
    title_ru: Optional[str] = None
    title_uz: Optional[str] = None
    description_ru: Optional[str] = None
    description_uz: Optional[str] = None
    reward_points: Optional[int] = Field(default=None, ge=0)
    multiplier_bonus: Optional[float] = Field(default=None, ge=0.0)
    target_url: Optional[str] = None
    target_chat_id: Optional[str] = None
    hold_hours: Optional[int] = Field(default=None, ge=0, le=720)
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class NewSeasonRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    duration_days: int = Field(default=30, ge=1, le=365)
    reset_season_balances: bool = True


class BroadcastRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    only_onboarded: bool = False


class DrawWinnerRequest(BaseModel):
    prize_name: str = Field(
        default="Деньги / Крутой бокс от Venstogram (от AirPods до телефона)",
        min_length=2,
        max_length=200,
    )
    only_eligible: bool = False
    notify_winner: bool = True
    month_key: Optional[str] = Field(default=None, max_length=16)
    specific_telegram_id: Optional[int] = None


@router.get("/stats")
async def admin_stats(db: AsyncSession = Depends(get_db)) -> dict:
    now = utcnow()
    dau_cutoff = now - timedelta(hours=24)

    total_users = (await db.execute(select(func.count(User.id)))).scalar_one()
    dau = (
        await db.execute(select(func.count(User.id)).where(User.last_active_at >= dau_cutoff))
    ).scalar_one()
    total_season_points = (
        await db.execute(select(func.coalesce(func.sum(User.season_balance), 0)))
    ).scalar_one()
    total_all_points = (
        await db.execute(select(func.coalesce(func.sum(User.balance), 0)))
    ).scalar_one()
    venstogram_linked_count = (
        await db.execute(select(func.count(User.id)).where(User.venstogram_verified.is_(True)))
    ).scalar_one()
    tasks_completed = (await db.execute(select(func.count(UserTask.id)))).scalar_one()
    goal = get_settings().MONTHLY_GIFT_GOAL
    gift_goal_users = (
        await db.execute(select(func.count(User.id)).where(User.season_balance >= goal))
    ).scalar_one()
    active_season = await get_or_create_active_season(db)

    return {
        "total_users": total_users,
        "dau_24h": dau,
        "total_season_points": int(total_season_points),
        "total_all_points": int(total_all_points),
        "venstogram_linked_users": venstogram_linked_count,
        "gift_goal_users": gift_goal_users,
        "tasks_completed": tasks_completed,
        "active_season": {
            "id": active_season.id,
            "number": active_season.number,
            "name": active_season.name,
            "starts_at": active_season.starts_at.isoformat(),
            "ends_at": active_season.ends_at.isoformat() if active_season.ends_at else None,
        },
    }


@router.get("/tasks")
async def admin_list_tasks(db: AsyncSession = Depends(get_db)) -> list[dict]:
    res = await db.execute(select(Task).order_by(Task.sort_order.asc(), Task.id.asc()))
    tasks = res.scalars().all()
    out = []
    for t in tasks:
        pending_count = (
            await db.execute(
                select(func.count(UserTask.id)).where(
                    UserTask.task_id == t.id, UserTask.status == "pending"
                )
            )
        ).scalar_one()
        claimed_count = (
            await db.execute(
                select(func.count(UserTask.id)).where(
                    UserTask.task_id == t.id, UserTask.status == "claimed"
                )
            )
        ).scalar_one()
        out.append(
            {
                "id": t.id,
                "code": t.code,
                "title_ru": t.title_ru,
                "title_uz": t.title_uz,
                "description_ru": t.description_ru,
                "description_uz": t.description_uz,
                "category": t.category,
                "check_type": t.check_type,
                "reward_points": t.reward_points,
                "multiplier_bonus": t.multiplier_bonus,
                "target_url": t.target_url,
                "target_chat_id": t.target_chat_id,
                "hold_hours": t.hold_hours,
                "pending_count": pending_count,
                "claimed_count": claimed_count,
                "is_active": t.is_active,
                "sort_order": t.sort_order,
            }
        )
    return out


@router.post("/tasks")
async def admin_create_task(
    payload: TaskCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    from app.services.venstogram import extract_telegram_chat_id
    import uuid

    data = payload.model_dump()
    if not data.get("code"):
        data["code"] = f"task_{uuid.uuid4().hex[:8]}"
    if not data.get("title_uz"):
        data["title_uz"] = data["title_ru"]
    if not data.get("description_uz") and data.get("description_ru"):
        data["description_uz"] = data["description_ru"]

    if data["check_type"] == "telegram_sub" and not data.get("target_chat_id"):
        extracted = extract_telegram_chat_id(data["target_url"], None)
        if extracted is not None:
            data["target_chat_id"] = str(extracted)

    existing = await db.execute(select(Task).where(Task.code == data["code"]))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=400, detail="Task code already exists")

    task = Task(**data)
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return {"ok": True, "id": task.id, "code": task.code, "target_chat_id": task.target_chat_id}


@router.patch("/tasks/{task_id}")
async def admin_update_task(
    task_id: int,
    payload: TaskUpdateRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await db.execute(select(Task).where(Task.id == task_id))
    task = res.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    await db.commit()
    return {"ok": True}


@router.delete("/tasks/{task_id}")
async def admin_delete_task(task_id: int, db: AsyncSession = Depends(get_db)) -> dict:
    res = await db.execute(select(Task).where(Task.id == task_id))
    task = res.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    await db.delete(task)
    await db.commit()
    return {"ok": True}


@router.get("/seasons")
async def admin_list_seasons(db: AsyncSession = Depends(get_db)) -> list[dict]:
    res = await db.execute(select(Season).order_by(Season.number.desc()))
    seasons = res.scalars().all()
    out = []
    for s in seasons:
        snap_count = (
            await db.execute(
                select(func.count(SeasonSnapshot.id)).where(SeasonSnapshot.season_id == s.id)
            )
        ).scalar_one()
        out.append(
            {
                "id": s.id,
                "number": s.number,
                "name": s.name,
                "is_active": s.is_active,
                "starts_at": s.starts_at.isoformat(),
                "ends_at": s.ends_at.isoformat() if s.ends_at else None,
                "snapshot_count": snap_count,
            }
        )
    return out


@router.post("/seasons/snapshot")
async def admin_take_snapshot(db: AsyncSession = Depends(get_db)) -> dict:
    season = await get_or_create_active_season(db)
    captured = await create_season_snapshot(db, season)
    return {"ok": True, "season_id": season.id, "season_number": season.number, "captured": captured}


@router.post("/seasons/new")
async def admin_start_new_season(
    payload: NewSeasonRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    current = await get_or_create_active_season(db)
    captured = await create_season_snapshot(db, current)
    now = utcnow()
    current.is_active = False
    current.ends_at = now

    new_season = Season(
        number=current.number + 1,
        name=payload.name,
        starts_at=now,
        ends_at=now + timedelta(days=payload.duration_days),
        is_active=True,
    )
    db.add(new_season)
    await db.flush()

    if payload.reset_season_balances:
        users_res = await db.execute(select(User))
        for user in users_res.scalars().all():
            user.season_balance = 0
            user.fomo_unanswered_count = 0
            user.fomo_paused_season_id = None
            user.last_fomo_stage = 0

    await db.commit()
    await db.refresh(new_season)
    return {
        "ok": True,
        "previous_season_snapshot_count": captured,
        "new_season": {
            "id": new_season.id,
            "number": new_season.number,
            "name": new_season.name,
        },
    }


@router.get("/seasons/{season_id}/snapshots")
async def admin_get_snapshots(season_id: int, db: AsyncSession = Depends(get_db)) -> list[dict]:
    res = await db.execute(
        select(SeasonSnapshot)
        .where(SeasonSnapshot.season_id == season_id)
        .order_by(SeasonSnapshot.rank.asc())
        .limit(500)
    )
    return [
        {
            "rank": s.rank,
            "telegram_id": s.telegram_id,
            "display_name": s.display_name,
            "venstogram_username": s.venstogram_username,
            "total_balance": s.total_balance,
            "season_balance": s.season_balance,
            "captured_at": s.captured_at.isoformat(),
        }
        for s in res.scalars().all()
    ]


@router.post("/broadcast")
async def admin_broadcast(
    payload: BroadcastRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    bot = get_bot()
    if bot is None:
        raise HTTPException(status_code=503, detail="Bot token is not configured")

    query = select(User)
    if payload.only_onboarded:
        query = query.where(User.onboarded.is_(True))
    res = await db.execute(query)
    users = res.scalars().all()

    sent = 0
    failed = 0
    for user in users:
        try:
            await bot.send_message(
                chat_id=user.telegram_id,
                text=payload.text,
                reply_markup=build_webapp_keyboard(user.language or "ru"),
            )
            sent += 1
        except Exception:
            failed += 1

    return {"ok": True, "total_targets": len(users), "sent": sent, "failed": failed}


def _serialize_winner(w: MonthlyWinner) -> dict:
    contact_url = w.telegram_link or (
        f"https://t.me/{w.telegram_username.lstrip('@')}"
        if w.telegram_username
        else f"tg://user?id={w.telegram_id}"
    )
    return {
        "id": w.id,
        "season_id": w.season_id,
        "month_key": w.month_key,
        "telegram_id": w.telegram_id,
        "display_name": w.display_name,
        "telegram_link": w.telegram_link,
        "telegram_username": w.telegram_username,
        "instagram_username": w.instagram_username,
        "venstogram_username": w.venstogram_username,
        "contact_url": contact_url,
        "season_balance": w.season_balance,
        "chances": w.chances,
        "prize_name": w.prize_name,
        "notified": w.notified,
        "created_at": w.created_at.isoformat(),
    }


@router.get("/giveaway/candidates")
async def admin_giveaway_candidates(
    only_eligible: bool = False,
    db: AsyncSession = Depends(get_db),
) -> dict:
    candidates = await get_giveaway_candidates(db, only_eligible=only_eligible)
    total_chances = sum(c["chances"] for c in candidates)
    eligible_count = sum(1 for c in candidates if c["eligible"])
    return {
        "total_candidates": len(candidates),
        "eligible_count": eligible_count,
        "total_chances": total_chances,
        "candidates": candidates[:200],
    }


@router.get("/giveaway/winners")
async def admin_list_winners(db: AsyncSession = Depends(get_db)) -> list[dict]:
    res = await db.execute(
        select(MonthlyWinner).order_by(MonthlyWinner.created_at.desc()).limit(50)
    )
    return [_serialize_winner(w) for w in res.scalars().all()]


@router.post("/giveaway/draw")
async def admin_draw_winner(
    payload: DrawWinnerRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    try:
        winner = await draw_monthly_winner(
            db=db,
            prize_name=payload.prize_name,
            only_eligible=payload.only_eligible,
            month_key=payload.month_key,
            specific_telegram_id=payload.specific_telegram_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if payload.notify_winner:
        bot = get_bot()
        if bot is not None:
            user_res = await db.execute(select(User).where(User.id == winner.user_id))
            user_obj = user_res.scalar_one_or_none()
            lang = (user_obj.language if user_obj else None) or "ru"
            msg = build_winner_notification_text(
                display_name=winner.display_name or "Участник",
                prize_name=winner.prize_name,
                chances=winner.chances,
                lang=lang,
            )
            try:
                await bot.send_message(
                    chat_id=winner.telegram_id,
                    text=msg,
                    reply_markup=build_webapp_keyboard(lang),
                )
                winner.notified = True
                await db.commit()
                await db.refresh(winner)
            except Exception:
                pass

    return {"ok": True, "winner": _serialize_winner(winner)}


@router.post("/giveaway/winners/{winner_id}/notify")
async def admin_notify_winner(
    winner_id: int,
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await db.execute(select(MonthlyWinner).where(MonthlyWinner.id == winner_id))
    winner = res.scalar_one_or_none()
    if winner is None:
        raise HTTPException(status_code=404, detail="Winner not found")

    bot = get_bot()
    if bot is None:
        raise HTTPException(status_code=503, detail="Bot token is not configured")

    user_res = await db.execute(select(User).where(User.id == winner.user_id))
    user_obj = user_res.scalar_one_or_none()
    lang = (user_obj.language if user_obj else None) or "ru"
    msg = build_winner_notification_text(
        display_name=winner.display_name or "Участник",
        prize_name=winner.prize_name,
        chances=winner.chances,
        lang=lang,
    )
    try:
        await bot.send_message(
            chat_id=winner.telegram_id,
            text=msg,
            reply_markup=build_webapp_keyboard(lang),
        )
        winner.notified = True
        await db.commit()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Не удалось отправить сообщение: {exc}") from exc

    return {"ok": True, "notified": True}
