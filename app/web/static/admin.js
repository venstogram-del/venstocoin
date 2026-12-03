(() => {
  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  let adminSecret = sessionStorage.getItem("vsc_admin_secret") || "";

  async function adminApi(path, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (adminSecret) headers["X-Admin-Secret"] = adminSecret;
    if (tg && tg.initData) headers["X-Telegram-Init-Data"] = tg.initData;
    const resp = await fetch(path, { ...options, headers });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(data.detail || "Forbidden");
    return data;
  }

  async function loadDashboard() {
    const stats = await adminApi("/api/admin/stats");
    document.getElementById("auth-card").classList.add("hidden");
    document.getElementById("admin-dashboard").classList.remove("hidden");

    document.getElementById("stats-grid").innerHTML = `
      <div class="card"><div class="muted">Всего пользователей</div><div class="stat-num">${stats.total_users}</div></div>
      <div class="card"><div class="muted">DAU (24ч)</div><div class="stat-num">${stats.dau_24h}</div></div>
      <div class="card"><div class="muted">Поинты сезона</div><div class="stat-num">${Number(stats.total_season_points).toLocaleString("ru-RU")}</div></div>
      <div class="card"><div class="muted">Активировали @venstogrambot</div><div class="stat-num">${stats.venstogram_linked_users}</div></div>
      <div class="card"><div class="muted">Набрали 1M VSC (подарки)</div><div class="stat-num">${stats.gift_goal_users || 0}</div></div>
    `;

    await Promise.all([loadGiveaway(), loadTasks(), loadSeasons()]);
  }

  async function loadGiveaway() {
    const onlyEligible = document.getElementById("giveaway-only-eligible").checked;
    const [candData, winners] = await Promise.all([
      adminApi(`/api/admin/giveaway/candidates?only_eligible=${onlyEligible}`),
      adminApi("/api/admin/giveaway/winners"),
    ]);

    const candBox = document.getElementById("giveaway-candidates");
    candBox.innerHTML = !candData.candidates.length
      ? `<div class="muted">Пока нет участников с шансами.</div>`
      : `<table>
          <thead><tr><th>Имя</th><th>Шансы</th><th>Баллы</th><th>Telegram-линк</th><th>IG</th></tr></thead>
          <tbody>
            ${candData.candidates
              .slice(0, 25)
              .map(
                (c) =>
                  `<tr><td>${c.display_name}</td><td>⚡ ${c.chances}</td><td>${c.season_balance}</td><td><a href="${c.contact_url}" target="_blank" style="color:#ffc637">${c.telegram_link || c.contact_url}</a></td><td>${c.instagram_username || "-"}</td></tr>`
              )
              .join("")}
          </tbody>
        </table>`;

    const winBox = document.getElementById("giveaway-winners");
    winBox.innerHTML = !winners.length
      ? `<div class="muted">Победителей ещё нет.</div>`
      : `<div style="margin-top:8px"><b>🏆 История победителей</b></div>` +
        winners
          .map(
            (w) =>
              `<div class="task-row"><div><b>${w.display_name || "Игрок"}</b> (${w.month_key}) — ${w.prize_name}<br/><span class="muted">⚡ ${w.chances} шансов • <a href="${w.contact_url}" target="_blank" style="color:#ffc637">${w.telegram_link || w.contact_url}</a></span></div></div>`
          )
          .join("");
  }

  document.getElementById("giveaway-only-eligible").onchange = () => loadGiveaway();
  document.getElementById("draw-winner-btn").onclick = async () => {
    const prize = document.getElementById("giveaway-prize").value.trim() || "Крутой бокс от Venstogram";
    const onlyEligible = document.getElementById("giveaway-only-eligible").checked;
    const res = await adminApi("/api/admin/giveaway/draw", {
      method: "POST",
      body: JSON.stringify({ prize_name: prize, only_eligible: onlyEligible, notify_winner: true }),
    });
    const w = res.winner;
    document.getElementById("drawn-winner-result").innerHTML = `
      <div class="card" style="border-color:#2ee59d">
        <b>🎉 Выбран победитель:</b> ${w.display_name} (⚡ ${w.chances} шансов)<br/>
        <b>Приз:</b> ${w.prize_name}<br/>
        <b>Связаться:</b> <a href="${w.contact_url}" target="_blank" style="color:#2ee59d">${w.telegram_link || w.contact_url}</a>
      </div>
    `;
    loadGiveaway();
  };

  async function loadTasks() {
    const tasks = await adminApi("/api/admin/tasks");
    const box = document.getElementById("admin-tasks-list");
    box.innerHTML = "";
    tasks.forEach((t) => {
      const row = document.createElement("div");
      row.className = "task-row";
      row.innerHTML = `
        <div>
          <strong>${t.title_ru}</strong> <span class="muted">(${t.check_type} • холд ${t.hold_hours}ч)</span><br/>
          <span class="muted">+${t.reward_points} VSC • ${t.target_url}${t.target_chat_id ? ` • ID: ${t.target_chat_id}` : ""} • Ждут 3д: ${t.pending_count || 0} • Забрали: ${t.claimed_count || 0} • ${t.is_active ? "Активно" : "Отключено"}</span>
        </div>
        <div class="row">
          <button class="secondary toggle-btn">${t.is_active ? "Выкл" : "Вкл"}</button>
          <button class="danger del-btn">Удалить</button>
        </div>
      `;
      row.querySelector(".toggle-btn").onclick = async () => {
        await adminApi(`/api/admin/tasks/${t.id}`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: !t.is_active }),
        });
        loadTasks();
      };
      row.querySelector(".del-btn").onclick = async () => {
        await adminApi(`/api/admin/tasks/${t.id}`, { method: "DELETE" });
        loadTasks();
      };
      box.appendChild(row);
    });
  }

  async function loadSeasons() {
    const seasons = await adminApi("/api/admin/seasons");
    const box = document.getElementById("seasons-list");
    box.innerHTML = "";
    seasons.forEach((s) => {
      const row = document.createElement("div");
      row.className = "task-row";
      row.innerHTML = `
        <div>
          <strong>#${s.number} ${s.name}</strong> ${s.is_active ? "🟢 Активный" : "Завершён"}<br/>
          <span class="muted">Снимков балансов: ${s.snapshot_count}</span>
        </div>
        <button class="secondary view-snap-btn">Смотреть Snapshot</button>
      `;
      row.querySelector(".view-snap-btn").onclick = async () => {
        const snaps = await adminApi(`/api/admin/seasons/${s.id}/snapshots`);
        const snapDiv = document.getElementById("snapshots-view");
        if (!snaps.length) {
          snapDiv.innerHTML = `<div class="muted">Для сезона #${s.number} snapshot ещё не сделан.</div>`;
          return;
        }
        snapDiv.innerHTML = `
          <table>
            <thead><tr><th>#</th><th>Имя</th><th>Telegram ID</th><th>venstogram.uz</th><th>Сезон</th><th>Всего</th></tr></thead>
            <tbody>
              ${snaps
                .map(
                  (x) =>
                    `<tr><td>${x.rank}</td><td>${x.display_name || "-"}</td><td>${x.telegram_id}</td><td>${x.venstogram_username || "-"}</td><td>${x.season_balance}</td><td>${x.total_balance}</td></tr>`
                )
                .join("")}
            </tbody>
          </table>
        `;
      };
      box.appendChild(row);
    });
  }

  document.getElementById("admin-login-btn").onclick = async () => {
    adminSecret = document.getElementById("admin-secret-input").value.trim();
    sessionStorage.setItem("vsc_admin_secret", adminSecret);
    try {
      await loadDashboard();
    } catch (err) {
      alert("Ошибка авторизации: " + err.message);
    }
  };

  document.getElementById("take-snapshot-btn").onclick = async () => {
    const res = await adminApi("/api/admin/seasons/snapshot", { method: "POST" });
    alert(`Snapshot сохранён: ${res.captured} пользователей`);
    loadSeasons();
  };

  document.getElementById("start-season-btn").onclick = async () => {
    const name = document.getElementById("new-season-name").value.trim();
    const duration_days = Number(document.getElementById("new-season-days").value || 30);
    if (!name) return alert("Введите название сезона");
    await adminApi("/api/admin/seasons/new", {
      method: "POST",
      body: JSON.stringify({ name, duration_days, reset_season_balances: true }),
    });
    document.getElementById("new-season-name").value = "";
    loadDashboard();
  };

  document.getElementById("create-task-btn").onclick = async () => {
    const titleRu = document.getElementById("task-title-ru").value.trim();
    const targetUrl = document.getElementById("task-url").value.trim();
    if (!titleRu || !targetUrl) {
      return alert("Укажите название и ссылку на канал/группу!");
    }
    const checkType = document.getElementById("task-check-type").value;
    const category =
      checkType === "instagram_active"
        ? "instagram"
        : checkType === "telegram_sub"
        ? "telegram"
        : "partner";
    const payload = {
      code: document.getElementById("task-code").value.trim() || null,
      title_ru: titleRu,
      title_uz: document.getElementById("task-title-uz").value.trim() || titleRu,
      category,
      reward_points: Number(document.getElementById("task-reward").value || 5000),
      target_url: targetUrl,
      target_chat_id: document.getElementById("task-chat-id").value.trim() || null,
      hold_hours: Number(document.getElementById("task-hold-hours").value || 0),
      check_type: checkType,
    };
    await adminApi("/api/admin/tasks", { method: "POST", body: JSON.stringify(payload) });
    document.getElementById("task-code").value = "";
    document.getElementById("task-title-ru").value = "";
    document.getElementById("task-title-uz").value = "";
    document.getElementById("task-url").value = "";
    document.getElementById("task-chat-id").value = "";
    loadTasks();
  };

  document.getElementById("send-broadcast-btn").onclick = async () => {
    const text = document.getElementById("broadcast-text").value.trim();
    if (!text) return;
    const res = await adminApi("/api/admin/broadcast", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
    document.getElementById("broadcast-result").textContent =
      `Отправлено: ${res.sent} / ${res.total_targets} (ошибок: ${res.failed})`;
  };

  if (adminSecret || (tg && tg.initData)) {
    loadDashboard().catch(() => {});
  }
})();
