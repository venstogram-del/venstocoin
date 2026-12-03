from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from datetime import timedelta
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

os.environ["BOT_MODE"] = "disabled"
os.environ["VENSTOGRAM_MOCK_MODE"] = "true"
os.environ["ADMIN_SECRET"] = "test-admin-secret"
os.environ["BOT_TOKEN"] = "123456:TEST_BOT_TOKEN_FOR_HMAC"

from app.config import get_settings
from app.database import Base, get_engine, get_session_factory, reset_engine
from app.main import app
from app.models import User
from app.redis_client import reset_cache
from app.services.game_logic import utcnow
from app.services.notifications import run_fomo_sweep


def build_signed_init_data(
    tg_id: int,
    bot_token: str,
    username: str = "tester",
    first_name: str = "Test",
    auth_date: int | None = None,
) -> str:
    auth_ts = auth_date if auth_date is not None else int(time.time())
    user_payload = json.dumps(
        {"id": tg_id, "username": username, "first_name": first_name},
        separators=(",", ":"),
    )
    fields = {
        "auth_date": str(auth_ts),
        "query_id": "AAEAAAE",
        "user": user_payload,
    }
    data_check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    sig = hmac.new(secret_key, data_check.encode(), hashlib.sha256).hexdigest()
    fields["hash"] = sig
    return urlencode(fields)


@pytest.fixture
def client(tmp_path):
    db_file = tmp_path / "test_venstocoin.db"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    get_settings.cache_clear()

    import asyncio

    asyncio.run(reset_engine())
    asyncio.run(reset_cache())

    with TestClient(app) as tc:
        yield tc

    asyncio.run(reset_engine())
    asyncio.run(reset_cache())


def test_init_data_hmac_validation(client: TestClient):
    token = get_settings().BOT_TOKEN
    valid = build_signed_init_data(1001, token)
    resp = client.post("/api/auth", headers={"X-Telegram-Init-Data": valid})
    assert resp.status_code == 200
    assert resp.json()["user"]["telegram_id"] == 1001

    tampered = valid + "tamper"
    bad_resp = client.post("/api/auth", headers={"X-Telegram-Init-Data": tampered})
    assert bad_resp.status_code == 401


def test_onboarding_and_tap_batch_anticheat(client: TestClient):
    token = get_settings().BOT_TOKEN
    headers = {"X-Telegram-Init-Data": build_signed_init_data(2001, token)}

    auth = client.post("/api/auth", headers=headers).json()
    assert auth["user"]["onboarded"] is False

    onb = client.post(
        "/api/onboarding",
        headers=headers,
        json={"display_name": "Алишер", "language": "ru"},
    )
    assert onb.status_code == 200
    assert onb.json()["user"]["onboarded"] is True
    assert onb.json()["user"]["display_name"] == "Алишер"

    # Valid batch
    tap_ok = client.post("/api/tap", headers=headers, json={"taps": 20})
    assert tap_ok.status_code == 200
    assert tap_ok.json()["accepted_taps"] == 20
    assert tap_ok.json()["balance"] == 20
    assert tap_ok.json()["energy"] <= 980

    # Immediate autoclicker burst (100 taps immediately after previous batch) -> rejected
    tap_cheat = client.post("/api/tap", headers=headers, json={"taps": 100})
    assert tap_cheat.status_code == 429


def test_referral_10_percent_and_venstogram_1to1(client: TestClient):
    import asyncio

    from app.services.game_logic import register_or_touch_user

    async def seed_referral():
        factory = get_session_factory()
        async with factory() as db:
            await register_or_touch_user(db, telegram_id=3001, username="referrer", first_name="Ref")
            await register_or_touch_user(
                db, telegram_id=3002, username="friend", first_name="Friend", referrer_tg_id=3001
            )

    asyncio.run(seed_referral())

    token = get_settings().BOT_TOKEN
    h_ref = {"X-Telegram-Init-Data": build_signed_init_data(3001, token)}
    h_friend = {"X-Telegram-Init-Data": build_signed_init_data(3002, token)}

    # Friend taps 20 -> friend gets 20, referrer gets +2 (10%) without deducting from friend
    tap = client.post("/api/tap", headers=h_friend, json={"taps": 20})
    assert tap.status_code == 200
    assert tap.json()["earned"] == 20
    assert tap.json()["referral_bonus_sent"] == 2

    ref_state = client.get("/api/state", headers=h_ref).json()
    assert ref_state["user"]["balance"] == 3500 + 2

    # 1-to-1 venstogram binding protection
    link1 = client.post(
        "/api/venstogram/link",
        headers=h_ref,
        json={"username": "alisher_vg"},
    )
    assert link1.status_code == 200

    link2 = client.post(
        "/api/venstogram/link",
        headers=h_friend,
        json={"username": "alisher_vg"},
    )
    assert link2.status_code == 400


def test_daily_streak_and_admin_season_snapshot(client: TestClient):
    token = get_settings().BOT_TOKEN
    headers = {"X-Telegram-Init-Data": build_signed_init_data(4001, token)}
    client.post("/api/auth", headers=headers)

    claim1 = client.post("/api/daily/claim", headers=headers)
    assert claim1.status_code == 200
    assert claim1.json()["reward"] == 500

    claim_dup = client.post("/api/daily/claim", headers=headers)
    assert claim_dup.status_code == 400

    admin_headers = {"X-Admin-Secret": "test-admin-secret"}
    stats = client.get("/api/admin/stats", headers=admin_headers)
    assert stats.status_code == 200
    assert stats.json()["total_users"] >= 1

    new_season = client.post(
        "/api/admin/seasons/new",
        headers=admin_headers,
        json={"name": "Сезон 2", "duration_days": 30, "reset_season_balances": True},
    )
    assert new_season.status_code == 200
    assert new_season.json()["previous_season_snapshot_count"] >= 1
    assert new_season.json()["new_season"]["number"] == 2


def test_fomo_3_strike_pause_and_season_reset(client: TestClient):
    import asyncio
    from sqlalchemy import select

    class DummyBot:
        def __init__(self):
            self.sent = []

        async def send_message(self, chat_id, text, reply_markup=None):
            self.sent.append((chat_id, text))

    token = get_settings().BOT_TOKEN
    headers = {"X-Telegram-Init-Data": build_signed_init_data(5001, token)}
    client.post(
        "/api/onboarding",
        headers=headers,
        json={"display_name": "Тимур", "language": "ru"},
    )

    dummy_bot = DummyBot()

    async def simulate_inactivity_and_sweep(days_ago: int):
        factory = get_session_factory()
        async with factory() as db:
            res = await db.execute(select(User).where(User.telegram_id == 5001))
            user = res.scalar_one()
            user.last_active_at = utcnow() - timedelta(days=days_ago)
            await db.commit()
            return await run_fomo_sweep(db, dummy_bot)

    assert asyncio.run(simulate_inactivity_and_sweep(1)) == 1  # 24h
    assert asyncio.run(simulate_inactivity_and_sweep(3)) == 1  # 3d
    assert asyncio.run(simulate_inactivity_and_sweep(7)) == 1  # 7d -> 3 unanswered -> paused
    assert len(dummy_bot.sent) == 3
    assert "Тимур" in dummy_bot.sent[0][1]

    # Should stay paused even if triggered again in same season
    assert asyncio.run(simulate_inactivity_and_sweep(10)) == 0
    assert len(dummy_bot.sent) == 3


def test_gift_goal_1m_and_three_platforms(client: TestClient, monkeypatch):
    import asyncio
    from types import SimpleNamespace
    from sqlalchemy import select
    from app.models import UserTask
    from app.api import routes_webapp

    class FakeBot:
        async def get_chat_member(self, chat_id, user_id):
            return SimpleNamespace(status="member")

    monkeypatch.setattr(routes_webapp, "get_bot", lambda: FakeBot())

    token = get_settings().BOT_TOKEN
    headers = {"X-Telegram-Init-Data": build_signed_init_data(6001, token)}
    client.post("/api/auth", headers=headers)

    tasks_resp = client.get("/api/tasks", headers=headers)
    assert tasks_resp.status_code == 200
    data = tasks_resp.json()
    codes = {t["code"] for t in data["tasks"]}
    assert {"venstogrambot_reg", "tg_channel_sub", "instagram_active"}.issubset(codes)
    assert data["gift_draw"]["goal"] == 1_000_000
    assert data["gift_draw"]["eligible"] is False

    # Start / claim the 3 platform tasks (IG requires instagram_username)
    for t in data["tasks"]:
        if t["code"] == "venstogrambot_reg":
            r = client.post(f"/api/tasks/{t['id']}/claim", headers=headers)
            assert r.status_code == 200
            assert r.json()["status"] == "claimed"
        elif t["code"] == "tg_channel_sub":
            r = client.post(f"/api/tasks/{t['id']}/claim", headers=headers)
            assert r.status_code == 200
            assert r.json()["status"] == "pending"
        elif t["code"] == "instagram_active":
            r = client.post(
                f"/api/tasks/{t['id']}/claim",
                headers=headers,
                json={"instagram_username": "alisher_ig"},
            )
            assert r.status_code == 200
            assert r.json()["status"] == "pending"

    # Simulate 3 days passing & final claims + 1,000,000 season balance
    async def unlock_and_reach_goal():
        factory = get_session_factory()
        async with factory() as db:
            res = await db.execute(select(User).where(User.telegram_id == 6001))
            user = res.scalar_one()
            user.season_balance = 1_000_000
            ut_res = await db.execute(select(UserTask).where(UserTask.user_id == user.id))
            for ut in ut_res.scalars().all():
                if ut.status == "pending":
                    ut.unlock_at = utcnow() - timedelta(minutes=1)
            await db.commit()

    asyncio.run(unlock_and_reach_goal())

    for t in data["tasks"]:
        if t["code"] in {"tg_channel_sub", "instagram_active"}:
            r = client.post(f"/api/tasks/{t['id']}/claim", headers=headers)
            assert r.status_code == 200
            assert r.json()["status"] == "claimed"

    state_resp = client.get("/api/state", headers=headers).json()
    assert state_resp["gift_draw"]["bot_active"] is True
    assert state_resp["gift_draw"]["channel_active"] is True
    assert state_resp["gift_draw"]["instagram_active"] is True
    assert state_resp["gift_draw"]["goal_reached"] is True
    assert state_resp["gift_draw"]["eligible"] is True


def test_admin_add_group_and_3_day_anti_unsubscribe(client: TestClient, monkeypatch):
    import asyncio
    from types import SimpleNamespace
    from sqlalchemy import select
    from app.models import UserTask
    from app.api import routes_webapp

    admin_headers = {"X-Admin-Secret": "test-admin-secret"}
    created = client.post(
        "/api/admin/tasks",
        headers=admin_headers,
        json={
            "title_ru": "Подпишись на партнёрскую группу",
            "target_url": "https://t.me/partner_group_uz",
            "check_type": "telegram_sub",
            "reward_points": 5000,
            "hold_hours": 72,
        },
    )
    assert created.status_code == 200
    assert created.json()["target_chat_id"] == "@partner_group_uz"
    task_id = created.json()["id"]

    member_state = {"status": "left"}

    class FakeBot:
        async def get_chat_member(self, chat_id, user_id):
            assert chat_id == "@partner_group_uz"
            return SimpleNamespace(status=member_state["status"])

    monkeypatch.setattr(routes_webapp, "get_bot", lambda: FakeBot())

    token = get_settings().BOT_TOKEN
    headers = {"X-Telegram-Init-Data": build_signed_init_data(7001, token)}
    client.post("/api/auth", headers=headers)

    # Not subscribed -> rejected
    r1 = client.post(f"/api/tasks/{task_id}/claim", headers=headers)
    assert r1.status_code == 400

    # Subscribed -> starts 3-day hold
    member_state["status"] = "member"
    r2 = client.post(f"/api/tasks/{task_id}/claim", headers=headers)
    assert r2.status_code == 200
    assert r2.json()["status"] == "pending"
    assert r2.json()["hold_hours"] == 72

    # Trying to claim immediately -> rejected
    r_early = client.post(f"/api/tasks/{task_id}/claim", headers=headers)
    assert r_early.status_code == 400

    # Fast-forward 3 days, but user unsubscribed -> rejected & pending timer reset!
    async def fast_forward():
        factory = get_session_factory()
        async with factory() as db:
            ut_res = await db.execute(select(UserTask).where(UserTask.task_id == task_id))
            for ut in ut_res.scalars().all():
                ut.unlock_at = utcnow() - timedelta(minutes=1)
            await db.commit()

    asyncio.run(fast_forward())
    member_state["status"] = "left"
    r_unsub = client.post(f"/api/tasks/{task_id}/claim", headers=headers)
    assert r_unsub.status_code == 400

    # Must re-subscribe and start 3-day hold again
    member_state["status"] = "member"
    r_restart = client.post(f"/api/tasks/{task_id}/claim", headers=headers)
    assert r_restart.status_code == 200
    assert r_restart.json()["status"] == "pending"

    asyncio.run(fast_forward())
    r_final = client.post(f"/api/tasks/{task_id}/claim", headers=headers)
    assert r_final.status_code == 200
    assert r_final.json()["status"] == "claimed"
    assert r_final.json()["reward_points"] == 5000


def test_telegram_link_inapp_admin_and_monthly_giveaway_draw(client: TestClient, monkeypatch):
    import asyncio
    from types import SimpleNamespace
    from app.api import routes_admin
    from app.bot.bot import build_admin_webapp_button, build_start_text

    os.environ["ADMIN_IDS"] = "9001"
    get_settings.cache_clear()

    token = get_settings().BOT_TOKEN
    admin_headers = {"X-Telegram-Init-Data": build_signed_init_data(9001, token, username="founder_admin")}
    user_headers = {"X-Telegram-Init-Data": build_signed_init_data(9002, token, username="lucky_user")}

    # Admin auth inside APP returns is_admin=True and can access /api/admin/* via initData
    admin_auth = client.post("/api/auth", headers=admin_headers)
    assert admin_auth.status_code == 200
    assert admin_auth.json()["user"]["is_admin"] is True

    admin_stats = client.get("/api/admin/stats", headers=admin_headers)
    assert admin_stats.status_code == 200

    # Regular user is not admin
    user_auth = client.post("/api/auth", headers=user_headers)
    assert user_auth.status_code == 200
    assert user_auth.json()["user"]["is_admin"] is False
    assert client.get("/api/admin/stats", headers=user_headers).status_code == 403

    # User completes onboarding with Telegram link
    onb = client.post(
        "/api/onboarding",
        headers=user_headers,
        json={"display_name": "Сардор", "language": "ru", "telegram_link": "@sardor_tg"},
    )
    assert onb.status_code == 200
    assert onb.json()["user"]["telegram_link"] == "https://t.me/sardor_tg"
    assert onb.json()["gift_draw"]["chances"] >= 1

    # Update Telegram link via dedicated endpoint
    upd_link = client.post(
        "/api/profile/telegram-link",
        headers=user_headers,
        json={"telegram_link": "https://t.me/sardor_vip"},
    )
    assert upd_link.status_code == 200
    assert upd_link.json()["telegram_link"] == "https://t.me/sardor_vip"

    # Give user high season balance to increase chances
    async def boost_user():
        from sqlalchemy import select

        factory = get_session_factory()
        async with factory() as db:
            res = await db.execute(select(User).where(User.telegram_id == 9002))
            u = res.scalar_one()
            u.season_balance = 1_200_000
            u.venstogram_verified = True
            await db.commit()

    asyncio.run(boost_user())

    # Admin fetches giveaway candidates inside APP
    cand_resp = client.get("/api/admin/giveaway/candidates", headers=admin_headers)
    assert cand_resp.status_code == 200
    cands = cand_resp.json()["candidates"]
    assert len(cands) >= 1
    top_cand = next(c for c in cands if c["telegram_id"] == 9002)
    assert top_cand["chances"] > 30
    assert top_cand["telegram_link"] == "https://t.me/sardor_vip"

    # Mock bot notification on winner draw
    notified_msgs = []

    class FakeBot:
        async def send_message(self, chat_id, text, reply_markup=None):
            notified_msgs.append((chat_id, text))

    monkeypatch.setattr(routes_admin, "get_bot", lambda: FakeBot())

    draw_resp = client.post(
        "/api/admin/giveaway/draw",
        headers=admin_headers,
        json={
            "prize_name": "AirPods Pro + Крутой бокс",
            "only_eligible": False,
            "notify_winner": True,
            "specific_telegram_id": 9002,
        },
    )
    assert draw_resp.status_code == 200
    winner = draw_resp.json()["winner"]
    assert winner["telegram_id"] == 9002
    assert winner["telegram_link"] == "https://t.me/sardor_vip"
    assert winner["notified"] is True
    assert len(notified_msgs) == 1
    assert "AirPods Pro" in notified_msgs[0][1]

    winners_list = client.get("/api/admin/giveaway/winners", headers=admin_headers)
    assert winners_list.status_code == 200
    assert len(winners_list.json()) == 1

    # Verify bot /start text and /admin deep-link into APP
    start_txt = build_start_text("ru", has_tg_link=False, saved_link=None)
    assert "AirPods" in start_txt
    assert "телефонов" in start_txt
    assert "крутой бокс от нашего Venstogram" in start_txt
    assert "ДЕНЬГИ" in start_txt
    assert "3 500" in start_txt
    assert "Telegram-линк" in start_txt

    admin_kb = build_admin_webapp_button()
    assert admin_kb.inline_keyboard[0][0].web_app.url.endswith("/?tab=admin")


def test_clans_unlimited_coins_and_render_external_url(client: TestClient, monkeypatch):
    import asyncio
    from sqlalchemy import select

    token = get_settings().BOT_TOKEN
    h1 = {"X-Telegram-Init-Data": build_signed_init_data(8001, token, username="leader")}
    h2 = {"X-Telegram-Init-Data": build_signed_init_data(8002, token, username="member")}

    client.post("/api/auth", headers=h1)
    client.post("/api/auth", headers=h2)

    # Give unlimited coins (> 5 billion) to test no artificial cap
    async def set_huge_balances():
        factory = get_session_factory()
        async with factory() as db:
            u1 = (await db.execute(select(User).where(User.telegram_id == 8001))).scalar_one()
            u2 = (await db.execute(select(User).where(User.telegram_id == 8002))).scalar_one()
            u1.balance = 5_000_000_000
            u1.season_balance = 5_000_000_000
            u2.balance = 2_500_000_000
            u2.season_balance = 2_500_000_000
            await db.commit()

    asyncio.run(set_huge_balances())

    # User 1 creates a clan
    create_resp = client.post(
        "/api/clans/create",
        headers=h1,
        json={"name": "Vensto Legends", "tag": "VL", "description": "Топ клан"},
    )
    assert create_resp.status_code == 200
    clan_id = create_resp.json()["clan"]["id"]
    assert create_resp.json()["clan"]["total_balance"] == 5_000_000_000

    # User 2 joins the clan
    join_resp = client.post(f"/api/clans/{clan_id}/join", headers=h2)
    assert join_resp.status_code == 200
    assert join_resp.json()["clan"]["members_count"] == 2
    assert join_resp.json()["clan"]["total_balance"] == 7_500_000_000
    assert [m["telegram_id"] for m in join_resp.json()["clan"]["members"]] == [8001, 8002]

    # Clans list shows ranked clans
    list_resp = client.get("/api/clans", headers=h2)
    assert list_resp.status_code == 200
    assert list_resp.json()["my_clan"]["id"] == clan_id
    assert list_resp.json()["clans"][0]["total_balance"] == 7_500_000_000

    # User 2 leaves clan
    leave_resp = client.post("/api/clans/leave", headers=h2)
    assert leave_resp.status_code == 200
    assert client.get("/api/clans", headers=h2).json()["my_clan"] is None

    # Render RENDER_EXTERNAL_URL fallback
    monkeypatch.setenv("WEBAPP_URL", "https://your-app.onrender.com")
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://venstocoin-app.onrender.com/")
    get_settings.cache_clear()
    assert get_settings().normalized_webapp_url == "https://venstocoin-app.onrender.com"
    get_settings.cache_clear()



