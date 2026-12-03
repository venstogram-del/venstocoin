from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Season(Base):
    __tablename__ = "seasons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    number: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ends_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Clan(Base):
    __tablename__ = "clans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    tag: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    description: Mapped[str] = mapped_column(String(240), default="")
    owner_telegram_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    members: Mapped[list["User"]] = relationship(back_populates="clan")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    language: Mapped[str] = mapped_column(String(5), default="ru")  # "ru" | "uz"
    onboarded: Mapped[bool] = mapped_column(Boolean, default=False)

    balance: Mapped[int] = mapped_column(BigInteger, default=0, index=True)
    season_balance: Mapped[int] = mapped_column(BigInteger, default=0, index=True)
    total_taps: Mapped[int] = mapped_column(BigInteger, default=0)

    energy: Mapped[float] = mapped_column(Float, default=1000.0)
    max_energy: Mapped[int] = mapped_column(Integer, default=1000)
    energy_regen_per_sec: Mapped[float] = mapped_column(Float, default=1.0)
    tap_power: Mapped[int] = mapped_column(Integer, default=1)
    mining_multiplier: Mapped[float] = mapped_column(Float, default=1.0)
    last_energy_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_tap_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Referrals
    referrer_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="SET NULL"), nullable=True, index=True
    )
    referral_earnings: Mapped[int] = mapped_column(BigInteger, default=0)
    contributed_to_referrer: Mapped[int] = mapped_column(BigInteger, default=0)

    # Clans
    clan_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("clans.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Venstogram.uz 1-to-1 binding (unique across entire platform)
    venstogram_user_id: Mapped[Optional[str]] = mapped_column(
        String(128), unique=True, nullable=True, index=True
    )
    venstogram_username: Mapped[Optional[str]] = mapped_column(
        String(128), unique=True, nullable=True, index=True
    )
    venstogram_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    instagram_username: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    telegram_link: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)

    # Daily streak
    daily_streak: Mapped[int] = mapped_column(Integer, default=0)
    last_daily_claim_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Activity & FOMO retention tracking
    last_active_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    last_fomo_stage: Mapped[int] = mapped_column(Integer, default=0)  # 0=none, 1=24h, 2=3d, 3=7d
    fomo_unanswered_count: Mapped[int] = mapped_column(Integer, default=0)
    fomo_paused_season_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    last_fomo_sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    clan: Mapped[Optional["Clan"]] = relationship(back_populates="members")
    tasks: Mapped[list["UserTask"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    title_ru: Mapped[str] = mapped_column(String(200), nullable=False)
    title_uz: Mapped[str] = mapped_column(String(200), nullable=False)
    description_ru: Mapped[str] = mapped_column(Text, default="")
    description_uz: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(32), default="venstogram")  # venstogram | telegram | partner
    check_type: Mapped[str] = mapped_column(String(32), default="url_click")
    reward_points: Mapped[int] = mapped_column(Integer, default=1000)
    multiplier_bonus: Mapped[float] = mapped_column(Float, default=0.0)
    target_url: Mapped[str] = mapped_column(String(500), default="https://venstogram.uz")
    target_chat_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    hold_hours: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=100)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UserTask(Base):
    __tablename__ = "user_tasks"
    __table_args__ = (UniqueConstraint("user_id", "task_id", name="uq_user_task"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    task_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(20), default="claimed", index=True)  # pending | claimed
    reward_claimed: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    unlock_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=True
    )

    user: Mapped["User"] = relationship(back_populates="tasks")
    task: Mapped["Task"] = relationship()


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    season_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False)
    tx_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    meta: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SeasonSnapshot(Base):
    __tablename__ = "season_snapshots"
    __table_args__ = (UniqueConstraint("season_id", "telegram_id", name="uq_season_snapshot_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    season_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("seasons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    telegram_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    venstogram_username: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    total_balance: Mapped[int] = mapped_column(BigInteger, default=0)
    season_balance: Mapped[int] = mapped_column(BigInteger, default=0)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MonthlyWinner(Base):
    __tablename__ = "monthly_winners"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    season_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("seasons.id", ondelete="CASCADE"), nullable=False, index=True
    )
    month_key: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    telegram_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    telegram_link: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    telegram_username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    instagram_username: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    venstogram_username: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    season_balance: Mapped[int] = mapped_column(BigInteger, default=0)
    chances: Mapped[int] = mapped_column(Integer, default=1)
    prize_name: Mapped[str] = mapped_column(
        String(200),
        default="Деньги / Крутой бокс от Venstogram (от AirPods до телефона)",
    )
    notified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
