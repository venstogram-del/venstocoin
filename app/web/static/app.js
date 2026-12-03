(() => {
  const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
  if (tg) {
    try {
      tg.ready();
      tg.expand();
      if (typeof tg.disableVerticalSwipes === "function") {
        tg.disableVerticalSwipes();
      }
      if (typeof tg.setHeaderColor === "function") tg.setHeaderColor("#0b0e17");
      if (typeof tg.setBackgroundColor === "function") tg.setBackgroundColor("#0b0e17");
    } catch (_) {}
  }

  const I18N = {
    ru: {
      loading: "Загрузка Venstocoin...",
      onb_title: "Добро пожаловать в Venstocoin",
      onb_subtitle: "Введи имя и Telegram-линк для связи — каждый месяц мы разыгрываем деньги, подарки от AirPods до телефонов и крутой бокс от Venstogram!",
      onb_giveaway_pill: "🎁 Розыгрыш каждый месяц: будь активен в боте, на канале и в Instagram — можно выиграть деньги и подарки! +3 500 VSC за друга, лимит монет ∞!",
      onb_placeholder: "Например: Алишер",
      onb_tg_placeholder: "Telegram-линк (@username или https://t.me/...)",
      onb_tg_hint: "📩 Нужен, чтобы основатель мог написать, позвонить и вручить подарок при победе.",
      onb_btn: "Начать майнинг и участвовать",
      balance_label: "Баланс Venstocoin",
      per_tap: "/ тап",
      per_sec: "/сек",
      nav_mining: "Майнинг",
      nav_tasks: "Задания",
      nav_clans: "Кланы",
      nav_friends: "Друзья",
      nav_top: "Топ",
      nav_admin: "Админ",
      clans_title: "🛡️ Кланы",
      clans_subtitle: "Открывайте кланы, объединяйтесь и смотрите, кто сколько монет заработал (лимит монет ∞)",
      clan_create_title: "Создать свой клан",
      clans_rating_title: "Рейтинг кланов (кто сколько заработал)",
      tasks_title: "Задания и бонусы",
      tasks_subtitle: "Будь активен в @venstogrambot, на канале, в Instagram и выигрывай деньги и подарки от Venstogram",
      daily_title: "Ежедневный вход",
      daily_desc: "7 дней подряд до +10 000",
      gift_card_title: "🎁 Ежемесячный розыгрыш: деньги и подарки",
      gift_card_sub: "Будь активен в @venstogrambot, Telegram-канале и Instagram — можно выиграть деньги, подарки от AirPods до телефонов и крутой бокс от нашего Venstogram!",
      gift_ready: "🎉 Все условия выполнены!",
      gift_mini_prefix: "🎁 Цель месяца:",
      chances_label: "шансов",
      your_chances: "⚡ Ваши шансы:",
      missing_tg_link: "📩 Укажите Telegram-линк для связи при победе",
      specify_btn: "Указать",
      edit_tg_link: "📩 Изменить Telegram-линк",
      chk_bot: "Бот @venstogrambot",
      chk_channel: "Telegram-канал",
      chk_instagram: "Instagram",
      chk_goal: "1 000 000 VSC / мес",
      claim: "Забрать",
      claimed_today: "Забрано",
      link_btn: "Привязать",
      linked: "Привязан",
      not_linked: "Аккаунт не привязан",
      go_btn: "Открыть",
      check_btn: "Проверить",
      done_badge: "Выполнено",
      friends_title: "Друзья",
      friends_subtitle: "Приглашай друзей и получай 10% от их майнинга",
      ref_invited: "Приглашено",
      ref_earned: "Доход от друзей",
      invite_btn: "Пригласить друга",
      copy_btn: "Копировать",
      copied: "Ссылка скопирована!",
      scope_global: "Общий топ",
      scope_league: "Моя лига",
      my_rank: "Твоё место:",
      no_friends: "Пока нет приглашённых друзей. Поделись ссылкой!",
      no_players: "Рейтинг пока пуст",
      day_short: "День",
      vg_modal_title: "Ваш Instagram",
      vg_modal_desc: "Укажите ваш @username в Instagram после подписки, чтобы запустить проверку на 3 дня.",
      cancel: "Отмена",
      save: "Подтвердить",
      pending_badge: "⏳ Осталось",
      hold_started: "Подписка подтверждена! Не выходите 3 дня — награда откроется после таймера.",
      claim_ready: "Забрать",
      season_prefix: "Сезон",
    },
    uz: {
      loading: "Venstocoin yuklanmoqda...",
      onb_title: "Venstocoin'ga xush kelibsiz",
      onb_subtitle: "Ismingiz va Telegram-linkingizni kiriting — har oy pul mukofotlari, AirPods'dan telefonlargacha sovg'alar va zo'r boks o'ynaladi!",
      onb_giveaway_pill: "🎁 Har oy o'yin: botda, kanalda va Instagramda faol bo'ling — pul va sovg'alar yuting! Har bir do'st uchun +3 500 VSC, tangalar limiti ∞!",
      onb_placeholder: "Masalan: Alisher",
      onb_tg_placeholder: "Telegram-link (@username yoki https://t.me/...)",
      onb_tg_hint: "📩 G'olib bo'lsangiz asoschi sizga yozishi, qo'ng'iroq qilishi va sovg'ani topshirishi uchun kerak.",
      onb_btn: "Mayningni boshlash va qatnashish",
      balance_label: "Venstocoin balansi",
      per_tap: "/ bosish",
      per_sec: "/sek",
      nav_mining: "Mayning",
      nav_tasks: "Topshiriqlar",
      nav_clans: "Klanlar",
      nav_friends: "Do'stlar",
      nav_top: "Top",
      nav_admin: "Admin",
      clans_title: "🛡️ Klanlar",
      clans_subtitle: "Klanlar oching, birlashing va kim qancha tanga ishlaganini ko'ring (tangalar limiti ∞)",
      clan_create_title: "O'z klaningizni yarating",
      clans_rating_title: "Klanlar reytingi (kim qancha ishlagan)",
      tasks_title: "Topshiriqlar va bonuslar",
      tasks_subtitle: "@venstogrambot, kanal va Instagramda faol bo'ling hamda pul va sovg'alarni yuting",
      daily_title: "Kundalik kirish",
      daily_desc: "Ketma-ket 7 kun +10 000 gacha",
      gift_card_title: "🎁 Oylik o'yin: pul va sovg'alar",
      gift_card_sub: "@venstogrambot, Telegram-kanal va Instagramda faol bo'ling — pul, AirPods'dan telefonlargacha sovg'alar va Venstogram'dan zo'r boks yuting!",
      gift_ready: "🎉 Barcha shartlar bajarildi!",
      gift_mini_prefix: "🎁 Oylik maqsad:",
      chances_label: "imkoniyat",
      your_chances: "⚡ Imkoniyatlaringiz:",
      missing_tg_link: "📩 G'olib bo'lsangiz bog'lanish uchun Telegram-link kiriting",
      specify_btn: "Kiritish",
      edit_tg_link: "📩 Telegram-linkni tahrirlash",
      chk_bot: "@venstogrambot boti",
      chk_channel: "Telegram kanal",
      chk_instagram: "Instagram",
      chk_goal: "1 000 000 VSC / oy",
      claim: "Olish",
      claimed_today: "Olingan",
      link_btn: "Ulash",
      linked: "Ulangan",
      not_linked: "Akkaunt ulanmagan",
      go_btn: "Ochish",
      check_btn: "Tekshirish",
      done_badge: "Bajarildi",
      friends_title: "Do'stlar",
      friends_subtitle: "Do'stlarni taklif qiling va ularning mayningidan 10% oling",
      ref_invited: "Taklif qilingan",
      ref_earned: "Do'stlardan daromad",
      invite_btn: "Do'stni taklif qilish",
      copy_btn: "Nusxalash",
      copied: "Havola nusxalandi!",
      scope_global: "Umumiy top",
      scope_league: "Mening ligam",
      my_rank: "Sizning o'rningiz:",
      no_friends: "Hozircha taklif qilingan do'stlar yo'q.",
      no_players: "Reyting hozircha bo'sh",
      day_short: "Kun",
      vg_modal_title: "Sizning Instagram",
      vg_modal_desc: "Obuna bo'lgandan keyin 3 kunlik tekshiruvni boshlash uchun Instagram @username kiriting.",
      cancel: "Bekor qilish",
      save: "Tasdiqlash",
      pending_badge: "⏳ Qoldi",
      hold_started: "Obuna tasdiqlandi! 3 kun chiqmang — mukofot taymerdan keyin ochiladi.",
      claim_ready: "Olish",
      season_prefix: "Mavsum",
    },
  };

  const state = {
    lang: "ru",
    user: null,
    season: null,
    daily: null,
    giftDraw: null,
    latestWinner: null,
    pendingTaps: 0,
    flushing: false,
    energyFloat: 1000,
    maxEnergy: 1000,
    energyRegen: 1,
    tapPower: 1,
    displayedBalance: 0,
    displayedSeasonBalance: 0,
    lbScope: "global",
    referralLink: "",
    adminSecret: sessionStorage.getItem("vsc_admin_secret") || "",
    initialTabApplied: false,
  };

  const urlParams = new URLSearchParams(window.location.search);
  const devId = urlParams.get("dev_id");
  const initialTab = urlParams.get("tab");

  function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.ru[key] || key;
  }

  function formatNum(num) {
    return Number(num || 0).toLocaleString("ru-RU");
  }

  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => el.classList.add("hidden"), 2800);
  }

  async function api(path, options = {}) {
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    };
    if (tg && tg.initData) {
      headers["X-Telegram-Init-Data"] = tg.initData;
    } else if (devId) {
      headers["X-Dev-Telegram-Id"] = devId;
    }
    const resp = await fetch(path, { ...options, headers });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.detail || "API error");
    }
    return data;
  }

  function applyTranslations() {
    document.getElementById("onb-title").textContent = t("onb_title");
    document.getElementById("onb-subtitle").textContent = t("onb_subtitle");
    document.getElementById("onb-giveaway-pill").textContent = t("onb_giveaway_pill");
    document.getElementById("onb-name-input").placeholder = t("onb_placeholder");
    document.getElementById("onb-tg-link-input").placeholder = t("onb_tg_placeholder");
    document.getElementById("onb-tg-hint").textContent = t("onb_tg_hint");
    document.getElementById("onb-submit-btn").textContent = t("onb_btn");
    document.querySelector('[data-i18n="balance_label"]').textContent = t("balance_label");
    document.querySelector('[data-i18n="nav_mining"]').textContent = t("nav_mining");
    document.querySelector('[data-i18n="nav_tasks"]').textContent = t("nav_tasks");
    document.querySelector('[data-i18n="nav_clans"]').textContent = t("nav_clans");
    document.querySelector('[data-i18n="nav_friends"]').textContent = t("nav_friends");
    document.querySelector('[data-i18n="nav_top"]').textContent = t("nav_top");
    document.querySelector('[data-i18n="nav_admin"]').textContent = t("nav_admin");
    document.querySelector('[data-i18n="clans_title"]').textContent = t("clans_title");
    document.querySelector('[data-i18n="clans_subtitle"]').textContent = t("clans_subtitle");
    document.querySelector('[data-i18n="clan_create_title"]').textContent = t("clan_create_title");
    document.querySelector('[data-i18n="clans_rating_title"]').textContent = t("clans_rating_title");
    document.getElementById("missing-tg-link-text").textContent = t("missing_tg_link");
    document.getElementById("open-tg-link-modal-btn").textContent = t("specify_btn");
    document.querySelector('[data-i18n="tasks_title"]').textContent = t("tasks_title");
    document.querySelector('[data-i18n="tasks_subtitle"]').textContent = t("tasks_subtitle");
    document.querySelector('[data-i18n="daily_title"]').textContent = t("daily_title");
    document.getElementById("daily-streak-desc").textContent = t("daily_desc");
    document.querySelector('[data-i18n="friends_title"]').textContent = t("friends_title");
    document.querySelector('[data-i18n="friends_subtitle"]').textContent = t("friends_subtitle");
    document.querySelector('[data-i18n="ref_invited"]').textContent = t("ref_invited");
    document.querySelector('[data-i18n="ref_earned"]').textContent = t("ref_earned");
    document.getElementById("invite-friend-btn").textContent = t("invite_btn");
    document.getElementById("copy-ref-btn").textContent = t("copy_btn");
    document.getElementById("scope-global-btn").textContent = t("scope_global");
    document.getElementById("scope-league-btn").textContent = t("scope_league");
    document.getElementById("vg-modal-title").textContent = t("vg_modal_title");
    document.getElementById("vg-modal-desc").textContent = t("vg_modal_desc");
    document.getElementById("vg-cancel-btn").textContent = t("cancel");
    document.getElementById("vg-save-btn").textContent = t("save");
  }

  function showScreen(id) {
    document.querySelectorAll(".screen").forEach((s) => s.classList.remove("active"));
    document.getElementById(id).classList.add("active");
  }

  function openGiveawayWelcomeModal() {
    const modal = document.getElementById("giveaway-welcome-modal");
    const chances = (state.giftDraw && state.giftDraw.chances) || 1;
    document.getElementById("gw-chances-badge").textContent = `${t("your_chances")} ${chances}`;
    modal.classList.remove("hidden");
  }

  function closeGiveawayWelcomeModal() {
    document.getElementById("giveaway-welcome-modal").classList.add("hidden");
    if (state.user) {
      localStorage.setItem(`vsc_gw_seen_${state.user.telegram_id}`, "1");
    }
  }

  function hydrateState(payload, options = {}) {
    state.user = payload.user;
    state.season = payload.season;
    state.daily = payload.daily_streak;
    state.giftDraw = payload.gift_draw || state.giftDraw;
    state.latestWinner = payload.latest_winner || null;
    state.lang = payload.user.language || "ru";
    state.energyFloat = payload.user.energy;
    state.maxEnergy = payload.user.max_energy;
    state.energyRegen = payload.user.energy_regen_per_sec;
    state.tapPower = payload.user.tap_power;
    state.displayedBalance = payload.user.balance;
    state.displayedSeasonBalance = payload.user.season_balance || 0;

    applyTranslations();
    renderUserHeader();
    renderBalanceAndEnergy();
    if (state.giftDraw) renderGiftGoal(state.giftDraw);
    renderTelegramLinkBanner();

    const showAdmin = Boolean(payload.user.is_admin || initialTab === "admin" || state.adminSecret);
    const navAdminBtn = document.getElementById("nav-admin-btn");
    const topAdminBtn = document.getElementById("top-admin-btn");
    const bottomNav = document.getElementById("bottom-nav");
    if (showAdmin) {
      navAdminBtn.classList.remove("hidden");
      bottomNav.classList.add("has-admin");
      if (payload.user.is_admin) topAdminBtn.classList.remove("hidden");
    } else {
      navAdminBtn.classList.add("hidden");
      bottomNav.classList.remove("has-admin");
      topAdminBtn.classList.add("hidden");
    }

    if (!payload.user.onboarded && initialTab !== "admin") {
      if (payload.user.display_name) {
        document.getElementById("onb-name-input").value = payload.user.display_name;
      }
      const tgUserFromSdk = tg && tg.initDataUnsafe && tg.initDataUnsafe.user;
      const defaultLink =
        payload.user.telegram_link ||
        (payload.user.username ? `@${payload.user.username}` : "") ||
        (tgUserFromSdk && tgUserFromSdk.username ? `@${tgUserFromSdk.username}` : "");
      if (defaultLink) {
        document.getElementById("onb-tg-link-input").value = defaultLink;
      }
      showScreen("onboarding-screen");
    } else {
      showScreen("main-shell");
      if (initialTab === "admin" && !state.initialTabApplied && showAdmin) {
        state.initialTabApplied = true;
        switchTab("admin");
      } else if (options.justOnboarded || !localStorage.getItem(`vsc_gw_seen_${payload.user.telegram_id}`)) {
        openGiveawayWelcomeModal();
      }
    }
  }

  function renderTelegramLinkBanner() {
    const banner = document.getElementById("missing-tg-link-banner");
    if (!state.user || state.user.telegram_link) {
      banner.classList.add("hidden");
    } else {
      banner.classList.remove("hidden");
    }
  }

  function renderUserHeader() {
    if (!state.user) return;
    const name = state.user.display_name || state.user.username || "Player";
    document.getElementById("user-display-name").textContent = name;
    document.getElementById("user-avatar-letter").textContent = name.charAt(0).toUpperCase();
    document.getElementById("user-league-badge").textContent = `${state.user.league.icon} ${state.user.league.name}`;

    const multEl = document.getElementById("user-multiplier-badge");
    if (state.user.mining_multiplier > 1) {
      multEl.textContent = `x${state.user.mining_multiplier}`;
      multEl.classList.remove("hidden");
    } else {
      multEl.classList.add("hidden");
    }

    if (state.season) {
      document.getElementById("season-pill").textContent = `${t("season_prefix")} ${state.season.number}`;
    }
    document.getElementById("tap-power-label").textContent = `+${state.tapPower} ${t("per_tap")}`;
    document.getElementById("energy-regen-text").textContent = `+${state.energyRegen}${t("per_sec")}`;
  }

  function renderBalanceAndEnergy() {
    const shownBalance = Math.floor(state.displayedBalance + state.pendingTaps * state.tapPower);
    document.getElementById("balance-value").textContent = formatNum(shownBalance);

    const goal = (state.giftDraw && state.giftDraw.goal) || 1000000;
    const chances = (state.giftDraw && state.giftDraw.chances) || 0;
    const shownSeason = Math.floor(state.displayedSeasonBalance + state.pendingTaps * state.tapPower);
    const giftPct = Math.min(100, (shownSeason / Math.max(1, goal)) * 100);
    document.getElementById("gift-mini-text").textContent =
      `${t("gift_mini_prefix")} ${formatNum(shownSeason)} / ${formatNum(goal)} • ⚡ ${chances} ${t("chances_label")}`;
    document.getElementById("gift-mini-fill").style.width = `${giftPct}%`;

    const energyInt = Math.max(0, Math.min(state.maxEnergy, Math.floor(state.energyFloat)));
    document.getElementById("energy-text").textContent = `${energyInt} / ${state.maxEnergy}`;
    const pct = Math.max(0, Math.min(100, (state.energyFloat / state.maxEnergy) * 100));
    document.getElementById("energy-bar-fill").style.width = `${pct}%`;
  }

  function renderGiftGoal(gift) {
    state.giftDraw = gift;
    document.getElementById("gift-card-title").textContent = t("gift_card_title");
    document.getElementById("gift-card-subtitle").textContent = t("gift_card_sub");
    const pill = document.getElementById("gift-status-pill");
    pill.textContent = gift.eligible ? t("gift_ready") : `${gift.progress_pct}%`;
    document.getElementById("gift-progress-fill").style.width = `${gift.progress_pct}%`;
    document.getElementById("gift-chances-text").textContent = `${t("your_chances")} ${gift.chances || 0}`;
    document.getElementById("edit-tg-link-btn").textContent = gift.telegram_link
      ? `📩 ${gift.telegram_link.replace("https://t.me/", "@")}`
      : t("edit_tg_link");

    const items = [
      { ok: gift.bot_active, label: t("chk_bot") },
      { ok: gift.channel_active, label: t("chk_channel") },
      { ok: gift.instagram_active, label: t("chk_instagram") },
      { ok: gift.goal_reached, label: t("chk_goal") },
    ];
    const box = document.getElementById("gift-checklist");
    box.innerHTML = items
      .map((it) => `<div class="gift-check-item ${it.ok ? "ok" : ""}">${it.ok ? "✅" : "⏳"} ${it.label}</div>`)
      .join("");

    const winnerBanner = document.getElementById("latest-winner-banner");
    if (state.latestWinner) {
      winnerBanner.classList.remove("hidden");
      winnerBanner.innerHTML = `🏆 Последний победитель (${escapeHtml(state.latestWinner.month_key)}): <b>${escapeHtml(state.latestWinner.display_name || "Игрок")}</b> — ${escapeHtml(state.latestWinner.prize_name)}`;
    } else {
      winnerBanner.classList.add("hidden");
    }
  }

  // Coin multi-touch + tilt + haptic + floating numbers
  const coinWrap = document.getElementById("coin-wrap");
  const coinArena = document.getElementById("coin-arena");
  const floatingLayer = document.getElementById("floating-layer");

  function spawnFloatingPlus(clientX, clientY, amount) {
    const rect = coinArena.getBoundingClientRect();
    const x = clientX - rect.left;
    const y = clientY - rect.top;
    const node = document.createElement("div");
    node.className = "float-num";
    node.textContent = `+${amount}`;
    node.style.left = `${x}px`;
    node.style.top = `${y}px`;
    floatingLayer.appendChild(node);
    setTimeout(() => node.remove(), 740);
  }

  function tiltCoin(clientX, clientY) {
    const rect = coinWrap.getBoundingClientRect();
    const dx = (clientX - (rect.left + rect.width / 2)) / (rect.width / 2);
    const dy = (clientY - (rect.top + rect.height / 2)) / (rect.height / 2);
    const rx = Math.max(-14, Math.min(14, -dy * 12));
    const ry = Math.max(-14, Math.min(14, dx * 12));
    coinWrap.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg) scale(0.95)`;
    clearTimeout(tiltCoin._resetTimer);
    tiltCoin._resetTimer = setTimeout(() => {
      coinWrap.style.transform = "rotateX(0deg) rotateY(0deg) scale(1)";
    }, 95);
  }

  function handleTapPoint(clientX, clientY) {
    const cost = Math.max(1, state.user ? Math.round(state.tapPower / Math.max(1, state.user.mining_multiplier)) : 1);
    if (state.energyFloat < cost) {
      return;
    }
    state.energyFloat = Math.max(0, state.energyFloat - cost);
    state.pendingTaps += 1;
    renderBalanceAndEnergy();
    tiltCoin(clientX, clientY);
    spawnFloatingPlus(clientX, clientY, state.tapPower);

    if (tg && tg.HapticFeedback) {
      try {
        tg.HapticFeedback.impactOccurred("light");
      } catch (_) {}
    }
  }

  // True multi-touch support via pointerdown (fires per finger!)
  coinWrap.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    handleTapPoint(e.clientX, e.clientY);
  });

  // Batch flush every 2.5 seconds
  async function flushTaps() {
    if (state.flushing || state.pendingTaps <= 0) return;
    const batch = Math.min(state.pendingTaps, 150);
    state.pendingTaps -= batch;
    state.flushing = true;
    try {
      const res = await api("/api/tap", {
        method: "POST",
        body: JSON.stringify({ taps: batch, timestamp: Date.now() }),
      });
      state.displayedBalance = res.balance;
      state.displayedSeasonBalance = res.season_balance;
      state.energyFloat = res.energy;
      state.user.balance = res.balance;
      state.user.season_balance = res.season_balance;
      state.user.league = res.league;
      renderUserHeader();
      renderBalanceAndEnergy();
    } catch (err) {
      // Reconcile from server on rejection
      showToast(err.message);
      try {
        const fresh = await api("/api/state");
        hydrateState(fresh);
      } catch (_) {}
    } finally {
      state.flushing = false;
    }
  }

  setInterval(flushTaps, 2500);

  // Live 1-sec energy regeneration ticker
  setInterval(() => {
    if (!state.user || !state.user.onboarded) return;
    if (state.energyFloat < state.maxEnergy) {
      state.energyFloat = Math.min(state.maxEnergy, state.energyFloat + state.energyRegen);
      renderBalanceAndEnergy();
    }
  }, 1000);

  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") flushTaps();
  });

  // Onboarding language toggle & submit
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".lang-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.lang = btn.dataset.lang;
      applyTranslations();
    });
  });

  document.getElementById("onboarding-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = document.getElementById("onb-name-input").value.trim();
    const tgLink = document.getElementById("onb-tg-link-input").value.trim();
    if (!name || !tgLink) return;
    try {
      const res = await api("/api/onboarding", {
        method: "POST",
        body: JSON.stringify({
          display_name: name,
          language: state.lang,
          telegram_link: tgLink,
        }),
      });
      hydrateState(res, { justOnboarded: true });
    } catch (err) {
      showToast(err.message);
    }
  });

  // Tab Navigation
  async function switchTab(tab) {
    if (tab !== "mining") {
      await flushTaps();
    }
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
    document.getElementById(`tab-${tab}`).classList.add("active");
    const navBtn = document.querySelector(`.nav-btn[data-tab="${tab}"]`);
    if (navBtn) navBtn.classList.add("active");

    if (tab === "tasks") loadTasks();
    if (tab === "clans") loadClans();
    if (tab === "friends") loadFriends();
    if (tab === "top") loadLeaderboard();
    if (tab === "admin") loadInAppAdmin();
  }

  document.getElementById("top-admin-btn").addEventListener("click", () => switchTab("admin"));
  document.getElementById("open-giveaway-info-btn").addEventListener("click", openGiveawayWelcomeModal);
  document.getElementById("gw-start-btn").addEventListener("click", closeGiveawayWelcomeModal);
  document.getElementById("gw-go-tasks-btn").addEventListener("click", () => {
    closeGiveawayWelcomeModal();
    switchTab("tasks");
  });
  document
    .getElementById("giveaway-welcome-modal")
    .querySelector(".modal-backdrop")
    .addEventListener("click", closeGiveawayWelcomeModal);

  // Telegram Link Modal
  const tgLinkModal = document.getElementById("tg-link-modal");
  function openTgLinkModal() {
    document.getElementById("tg-link-input").value = (state.user && state.user.telegram_link) || "";
    tgLinkModal.classList.remove("hidden");
  }
  function closeTgLinkModal() {
    tgLinkModal.classList.add("hidden");
  }
  document.getElementById("open-tg-link-modal-btn").addEventListener("click", openTgLinkModal);
  document.getElementById("edit-tg-link-btn").addEventListener("click", openTgLinkModal);
  document.getElementById("tg-link-cancel-btn").addEventListener("click", closeTgLinkModal);
  tgLinkModal.querySelector(".modal-backdrop").addEventListener("click", closeTgLinkModal);

  document.getElementById("tg-link-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const val = document.getElementById("tg-link-input").value.trim();
    if (!val) return;
    try {
      const res = await api("/api/profile/telegram-link", {
        method: "POST",
        body: JSON.stringify({ telegram_link: val }),
      });
      state.user.telegram_link = res.telegram_link;
      if (res.gift_draw) renderGiftGoal(res.gift_draw);
      renderTelegramLinkBanner();
      renderBalanceAndEnergy();
      closeTgLinkModal();
      showToast(`✅ Telegram-линк сохранён: ${res.telegram_link}`);
    } catch (err) {
      showToast(err.message);
    }
  });

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  function formatRemaining(sec) {
    const d = Math.floor(sec / 86400);
    const h = Math.floor((sec % 86400) / 3600);
    const m = Math.floor((sec % 3600) / 60);
    if (d > 0) return `${d}д ${h}ч`;
    if (h > 0) return `${h}ч ${m}м`;
    return `${m}м`;
  }

  let pendingIgTaskId = null;

  async function submitTaskClaim(taskId, extraBody = null) {
    try {
      const res = await api(`/api/tasks/${taskId}/claim`, {
        method: "POST",
        body: extraBody ? JSON.stringify(extraBody) : undefined,
      });
      if (res.status === "pending") {
        showToast(t("hold_started"));
        loadTasks();
        return;
      }
      state.displayedBalance = res.balance;
      state.displayedSeasonBalance = res.season_balance;
      state.user.balance = res.balance;
      state.user.season_balance = res.season_balance;
      state.user.mining_multiplier = res.mining_multiplier;
      state.tapPower = res.tap_power;
      renderUserHeader();
      renderBalanceAndEnergy();
      showToast(`+${formatNum(res.reward_points)} Venstocoin!`);
      loadTasks();
    } catch (err) {
      showToast(err.message);
      loadTasks();
    }
  }

  // Tasks & Daily Streak
  async function loadTasks() {
    try {
      const data = await api("/api/tasks");
      renderDaily(data.daily_streak);
      if (data.gift_draw) renderGiftGoal(data.gift_draw);

      const list = document.getElementById("tasks-list");
      list.innerHTML = "";
      data.tasks.forEach((task) => {
        const el = document.createElement("div");
        el.className = "task-item";
        const bonusMult = task.multiplier_bonus > 0 ? ` + x${(1 + task.multiplier_bonus).toFixed(2)}` : "";
        const holdNote = task.hold_hours > 0 ? ` • ⏳ ${Math.round(task.hold_hours / 24)}д` : "";
        el.innerHTML = `
          <div class="task-info">
            <div class="task-title">${escapeHtml(task.title)}</div>
            <div class="muted-text small-text">${escapeHtml(task.description)}</div>
            <div class="task-reward">+${formatNum(task.reward_points)} VSC${bonusMult}${holdNote}</div>
          </div>
          <div class="task-actions"></div>
        `;
        const actions = el.querySelector(".task-actions");
        if (task.status === "claimed" || task.completed) {
          actions.innerHTML = `<span class="done-badge">✓ ${t("done_badge")}</span>`;
        } else if (task.status === "pending") {
          if (task.remaining_seconds > 0) {
            const badge = document.createElement("span");
            badge.className = "small-accent-btn";
            badge.textContent = `${t("pending_badge")} ${formatRemaining(task.remaining_seconds)}`;
            const checkBtn = document.createElement("button");
            checkBtn.className = "small-primary-btn";
            checkBtn.textContent = t("check_btn");
            checkBtn.onclick = () => submitTaskClaim(task.id);
            actions.append(badge, checkBtn);
          } else {
            const claimBtn = document.createElement("button");
            claimBtn.className = "small-primary-btn";
            claimBtn.textContent = t("claim_ready");
            claimBtn.onclick = () => submitTaskClaim(task.id);
            actions.append(claimBtn);
          }
        } else {
          const goBtn = document.createElement("button");
          goBtn.className = "small-accent-btn";
          goBtn.textContent = t("go_btn");
          goBtn.onclick = () => {
            if (tg && tg.openLink && !task.target_url.includes("t.me/")) {
              tg.openLink(task.target_url);
            } else if (tg && tg.openTelegramLink && task.target_url.includes("t.me/")) {
              tg.openTelegramLink(task.target_url);
            } else {
              window.open(task.target_url, "_blank");
            }
          };

          const claimBtn = document.createElement("button");
          claimBtn.className = "small-primary-btn";
          claimBtn.textContent = t("check_btn");
          claimBtn.onclick = () => {
            if (task.check_type === "instagram_active" && !data.instagram_username) {
              pendingIgTaskId = task.id;
              openVgModal();
              return;
            }
            submitTaskClaim(task.id);
          };
          actions.append(goBtn, claimBtn);
        }
        list.appendChild(el);
      });
    } catch (err) {
      showToast(err.message);
    }
  }

  function renderDaily(daily) {
    const grid = document.getElementById("daily-days-grid");
    grid.innerHTML = "";
    daily.rewards.forEach((amt, idx) => {
      const dayNum = idx + 1;
      const cell = document.createElement("div");
      let cls = "day-cell";
      if (dayNum <= daily.streak && !daily.can_claim) cls += " done";
      else if (dayNum <= daily.streak) cls += " done";
      if (daily.can_claim && dayNum === daily.next_day) cls += " current";
      cell.className = cls;
      cell.innerHTML = `<div>${t("day_short")} ${dayNum}</div><div class="day-amt">+${amt >= 1000 ? amt / 1000 + "k" : amt}</div>`;
      grid.appendChild(cell);
    });

    const btn = document.getElementById("daily-claim-btn");
    btn.disabled = !daily.can_claim;
    btn.textContent = daily.can_claim ? `${t("claim")} +${formatNum(daily.reward_today)}` : t("claimed_today");
  }

  document.getElementById("daily-claim-btn").addEventListener("click", async () => {
    try {
      const res = await api("/api/daily/claim", { method: "POST" });
      state.displayedBalance = res.balance;
      state.displayedSeasonBalance = res.season_balance;
      state.user.balance = res.balance;
      state.user.season_balance = res.season_balance;
      renderBalanceAndEnergy();
      renderDaily(res.streak_status);
      showToast(`+${formatNum(res.reward)} Venstocoin!`);
    } catch (err) {
      showToast(err.message);
    }
  });

  // Venstogram Modal
  const vgModal = document.getElementById("vg-modal");
  function openVgModal() {
    vgModal.classList.remove("hidden");
  }
  function closeVgModal() {
    vgModal.classList.add("hidden");
  }
  const openVgBtn = document.getElementById("vg-open-modal-btn");
  if (openVgBtn) openVgBtn.addEventListener("click", openVgModal);
  document.getElementById("vg-cancel-btn").addEventListener("click", closeVgModal);
  vgModal.querySelector(".modal-backdrop").addEventListener("click", closeVgModal);

  document.getElementById("vg-link-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const username = document.getElementById("vg-username-input").value.trim();
    if (!username) return;
    closeVgModal();
    if (pendingIgTaskId !== null) {
      const tid = pendingIgTaskId;
      pendingIgTaskId = null;
      await submitTaskClaim(tid, { instagram_username: username });
    }
  });

  // Friends
  async function loadFriends() {
    try {
      const data = await api("/api/friends");
      state.referralLink = data.referral_link;
      document.getElementById("friends-count").textContent = formatNum(data.friends_count);
      document.getElementById("friends-earned").textContent = `+${formatNum(data.total_referral_earnings)}`;

      const list = document.getElementById("friends-list");
      list.innerHTML = "";
      if (!data.friends.length) {
        list.innerHTML = `<div class="card muted-text small-text">${t("no_friends")}</div>`;
        return;
      }
      data.friends.forEach((f) => {
        const el = document.createElement("div");
        el.className = "friend-item";
        el.innerHTML = `
          <div>
            <div class="task-title">${escapeHtml(f.display_name)}</div>
            <div class="muted-text small-text">${f.league.icon} ${escapeHtml(f.league.name)}</div>
          </div>
          <div class="gold-text">+${formatNum(f.contributed)}</div>
        `;
        list.appendChild(el);
      });
    } catch (err) {
      showToast(err.message);
    }
  }

  document.getElementById("invite-friend-btn").addEventListener("click", () => {
    if (!state.referralLink) return;
    const shareText =
      state.lang === "uz"
        ? "Venstocoin'ga qo'shil va +3 500 VenstoCoin bonus ol! 🚀"
        : "Залетай в Venstocoin и получи +3 500 VenstoCoin за каждого друга! 🚀";
    const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(state.referralLink)}&text=${encodeURIComponent(shareText)}`;
    if (tg && tg.openTelegramLink) {
      tg.openTelegramLink(shareUrl);
    } else {
      window.open(shareUrl, "_blank");
    }
  });

  document.getElementById("copy-ref-btn").addEventListener("click", async () => {
    if (!state.referralLink) return;
    try {
      await navigator.clipboard.writeText(state.referralLink);
      showToast(t("copied"));
    } catch (_) {
      showToast(state.referralLink);
    }
  });

  // Leaderboard
  async function loadLeaderboard() {
    try {
      const data = await api(`/api/leaderboard?scope=${state.lbScope}`);
      document.getElementById("top-season-name").textContent = data.season.name;
      updateSeasonTimer(data.season.ends_at);
      document.getElementById("my-rank-text").textContent = `${t("my_rank")} #${data.my_rank}`;
      document.getElementById("my-rank-score").textContent = formatNum(data.my_season_balance);

      const list = document.getElementById("leaderboard-list");
      list.innerHTML = "";
      if (!data.players.length) {
        list.innerHTML = `<div class="card muted-text small-text">${t("no_players")}</div>`;
        return;
      }
      data.players.forEach((p) => {
        const el = document.createElement("div");
        el.className = "lb-item";
        const vgBadge = p.venstogram_verified
          ? `<span class="vg-verified-tag">@${escapeHtml(p.venstogram_username)}</span>`
          : "";
        el.innerHTML = `
          <div class="lb-left">
            <div class="lb-rank ${p.rank <= 3 ? "top-3" : ""}">#${p.rank}</div>
            <div class="task-info">
              <div class="task-title">${escapeHtml(p.display_name)}${vgBadge}</div>
              <div class="muted-text small-text">${p.league.icon} ${escapeHtml(p.league.name)}</div>
            </div>
          </div>
          <div class="gold-text">${formatNum(p.season_balance)}</div>
        `;
        list.appendChild(el);
      });
    } catch (err) {
      showToast(err.message);
    }
  }

  function updateSeasonTimer(endsAtIso) {
    const el = document.getElementById("season-timer-pill");
    if (!endsAtIso) {
      el.textContent = "∞";
      return;
    }
    const diffMs = Math.max(0, new Date(endsAtIso).getTime() - Date.now());
    const days = Math.floor(diffMs / 86400000);
    const hours = Math.floor((diffMs % 86400000) / 3600000);
    el.textContent = `${days}d ${hours}h`;
  }

  document.querySelectorAll(".scope-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".scope-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.lbScope = btn.dataset.scope;
      loadLeaderboard();
    });
  });

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function openExternalTgLink(url) {
    if (!url) return;
    if (tg && tg.openTelegramLink && url.startsWith("https://t.me/")) {
      tg.openTelegramLink(url);
    } else if (tg && tg.openLink && !url.startsWith("tg://")) {
      tg.openLink(url);
    } else {
      window.open(url, "_blank");
    }
  }

  // ===== Clans =====
  const clanModal = document.getElementById("clan-detail-modal");
  function closeClanModal() {
    clanModal.classList.add("hidden");
  }
  document.getElementById("clan-modal-close-btn").addEventListener("click", closeClanModal);
  clanModal.querySelector(".modal-backdrop").addEventListener("click", closeClanModal);

  async function openClanDetails(clanId) {
    try {
      const clan = await api(`/api/clans/${clanId}`);
      const tag = clan.tag ? `[${escapeHtml(clan.tag)}] ` : "";
      document.getElementById("clan-modal-title").textContent = `${tag}${clan.name}`;
      document.getElementById("clan-modal-stats").innerHTML = `
        👥 Участников: <b>${clan.members_count}</b> • 💎 Всего заработано: <b>${formatNum(clan.total_balance)} VSC</b> • 📅 За сезон: <b>${formatNum(clan.season_balance)} VSC</b>
        ${clan.description ? `<div style="margin-top:4px">${escapeHtml(clan.description)}</div>` : ""}
      `;
      const memBox = document.getElementById("clan-modal-members");
      memBox.innerHTML = "";
      if (!clan.members.length) {
        memBox.innerHTML = `<div class="muted-text small-text">В клане пока нет участников.</div>`;
      } else {
        clan.members.forEach((m) => {
          const el = document.createElement("div");
          el.className = "lb-item";
          el.innerHTML = `
            <div class="lb-left">
              <div class="lb-rank ${m.rank <= 3 ? "top-3" : ""}">#${m.rank}</div>
              <div class="task-info">
                <div class="task-title">${escapeHtml(m.display_name)} ${m.is_owner ? "👑" : ""}</div>
                <div class="muted-text small-text">${m.league.icon} ${escapeHtml(m.league.name)} • За сезон: ${formatNum(m.season_balance)}</div>
              </div>
            </div>
            <div class="gold-text">${formatNum(m.balance)} VSC</div>
          `;
          memBox.appendChild(el);
        });
      }
      clanModal.classList.remove("hidden");
    } catch (err) {
      showToast(err.message);
    }
  }

  async function loadClans() {
    try {
      const data = await api("/api/clans");
      const myCard = document.getElementById("my-clan-card");
      const createCard = document.getElementById("create-clan-card");
      if (data.my_clan) {
        myCard.classList.remove("hidden");
        createCard.classList.add("hidden");
        const mc = data.my_clan;
        const tagHtml = mc.tag ? `<span class="clan-tag-pill">[${escapeHtml(mc.tag)}]</span>` : "";
        myCard.innerHTML = `
          <div class="card-top-row">
            <div>
              <div class="card-title">${tagHtml}${escapeHtml(mc.name)}</div>
              <div class="muted-text small-text">👥 Участников: ${mc.members_count} • 💎 Всего заработано: ${formatNum(mc.total_balance)} VSC</div>
              <div class="muted-text small-text">📅 За сезон: ${formatNum(mc.season_balance)} VSC</div>
            </div>
          </div>
          <div class="ref-actions" style="margin-top:10px">
            <button type="button" id="my-clan-members-btn" class="primary-btn">👥 Кто сколько заработал</button>
            <button type="button" id="leave-clan-btn" class="secondary-btn">Выйти</button>
          </div>
        `;
        document.getElementById("my-clan-members-btn").onclick = () => openClanDetails(mc.id);
        document.getElementById("leave-clan-btn").onclick = async () => {
          await api("/api/clans/leave", { method: "POST" });
          showToast("Вы вышли из клана");
          loadClans();
        };
      } else {
        myCard.classList.add("hidden");
        createCard.classList.remove("hidden");
      }

      const list = document.getElementById("clans-list");
      list.innerHTML = "";
      if (!data.clans.length) {
        list.innerHTML = `<div class="card muted-text small-text">Кланов пока нет — создайте первый!</div>`;
        return;
      }
      data.clans.forEach((c) => {
        const el = document.createElement("div");
        el.className = "admin-row-card";
        const tagHtml = c.tag ? `<span class="clan-tag-pill">[${escapeHtml(c.tag)}]</span>` : "";
        el.innerHTML = `
          <div class="admin-row-top">
            <div>
              <div class="task-title">#${c.rank} ${tagHtml}${escapeHtml(c.name)} ${c.is_member ? "✅" : ""}</div>
              <div class="muted-text small-text">👥 ${c.members_count} чел. • 💎 Заработано: ${formatNum(c.total_balance)} VSC • 📅 Сезон: ${formatNum(c.season_balance)}</div>
            </div>
          </div>
          <div class="admin-row-actions">
            <button type="button" class="small-accent-btn view-clan-btn">👥 Участники</button>
            ${c.is_member ? "" : `<button type="button" class="small-primary-btn join-clan-btn">Вступить</button>`}
          </div>
        `;
        el.querySelector(".view-clan-btn").onclick = () => openClanDetails(c.id);
        const joinBtn = el.querySelector(".join-clan-btn");
        if (joinBtn) {
          joinBtn.onclick = async () => {
            try {
              await api(`/api/clans/${c.id}/join`, { method: "POST" });
              showToast(`🛡️ Вы вступили в клан ${c.name}!`);
              loadClans();
            } catch (err) {
              showToast(err.message);
            }
          };
        }
        list.appendChild(el);
      });
    } catch (err) {
      showToast(err.message);
    }
  }

  document.getElementById("create-clan-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = document.getElementById("clan-name-input").value.trim();
    const tag = document.getElementById("clan-tag-input").value.trim();
    const description = document.getElementById("clan-desc-input").value.trim();
    if (!name) return;
    try {
      await api("/api/clans/create", {
        method: "POST",
        body: JSON.stringify({ name, tag: tag || null, description }),
      });
      document.getElementById("clan-name-input").value = "";
      document.getElementById("clan-tag-input").value = "";
      document.getElementById("clan-desc-input").value = "";
      showToast("🛡️ Клан создан!");
      loadClans();
    } catch (err) {
      showToast(err.message);
    }
  });

  // ===== In-App Admin Panel =====
  async function adminApi(path, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (state.adminSecret) headers["X-Admin-Secret"] = state.adminSecret;
    if (tg && tg.initData) headers["X-Telegram-Init-Data"] = tg.initData;
    else if (devId) headers["X-Dev-Telegram-Id"] = devId;
    const resp = await fetch(path, { ...options, headers });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) throw new Error(data.detail || "Admin access denied");
    return data;
  }

  async function loadInAppAdmin() {
    const authBox = document.getElementById("inapp-admin-auth");
    const contentBox = document.getElementById("inapp-admin-content");
    try {
      const stats = await adminApi("/api/admin/stats");
      authBox.classList.add("hidden");
      contentBox.classList.remove("hidden");

      document.getElementById("inapp-admin-stats").innerHTML = `
        <div class="admin-stat-box"><div class="muted-text small-text">Пользователи</div><div class="admin-stat-num">${stats.total_users}</div></div>
        <div class="admin-stat-box"><div class="muted-text small-text">DAU (24ч)</div><div class="admin-stat-num">${stats.dau_24h}</div></div>
        <div class="admin-stat-box"><div class="muted-text small-text">Поинты сезона</div><div class="admin-stat-num">${formatNum(stats.total_season_points)}</div></div>
        <div class="admin-stat-box"><div class="muted-text small-text">Набрали 1M VSC</div><div class="admin-stat-num">${stats.gift_goal_users || 0}</div></div>
      `;
      await Promise.all([loadInAppGiveaway(), loadInAppTasks(), loadInAppSeasons()]);
    } catch (_) {
      authBox.classList.remove("hidden");
      contentBox.classList.add("hidden");
    }
  }

  function renderDrawnWinnerCard(w) {
    const box = document.getElementById("inapp-drawn-winner-box");
    box.classList.remove("hidden");
    box.innerHTML = `
      <div><b>🎉 Выбран победитель месяца!</b></div>
      <div><b>Имя:</b> ${escapeHtml(w.display_name || "Игрок")} (ID: ${w.telegram_id})</div>
      <div><b>Приз:</b> ${escapeHtml(w.prize_name)}</div>
      <div><b>Шансы:</b> ⚡ ${w.chances} • <b>Баллы сезона:</b> ${formatNum(w.season_balance)}</div>
      <div><b>Telegram-линк:</b> ${escapeHtml(w.telegram_link || w.contact_url)}</div>
      ${w.instagram_username ? `<div><b>Instagram:</b> @${escapeHtml(w.instagram_username)}</div>` : ""}
      <div class="admin-row-actions" style="margin-top:8px">
        <button type="button" class="small-primary-btn" id="drawn-contact-btn">📩 Написать победителю</button>
      </div>
    `;
    document.getElementById("drawn-contact-btn").onclick = () => openExternalTgLink(w.contact_url);
  }

  async function loadInAppGiveaway() {
    const onlyEligible = document.getElementById("inapp-only-eligible").checked;
    const [candData, winners] = await Promise.all([
      adminApi(`/api/admin/giveaway/candidates?only_eligible=${onlyEligible}`),
      adminApi("/api/admin/giveaway/winners"),
    ]);

    const candList = document.getElementById("inapp-candidates-list");
    candList.innerHTML = "";
    if (!candData.candidates.length) {
      candList.innerHTML = `<div class="muted-text small-text">Пока нет участников с шансами.</div>`;
    } else {
      candData.candidates.slice(0, 30).forEach((c) => {
        const row = document.createElement("div");
        row.className = "admin-row-card";
        const badges = [
          c.bot_active ? "🤖" : "",
          c.channel_active ? "📣" : "",
          c.instagram_active ? "📸" : "",
          c.goal_reached ? "💎1M" : "",
        ]
          .filter(Boolean)
          .join(" ");
        row.innerHTML = `
          <div class="admin-row-top">
            <div>
              <b>${escapeHtml(c.display_name)}</b> ${badges}<br/>
              <span class="muted-text small-text">⚡ ${c.chances} шансов • ${formatNum(c.season_balance)} VSC${c.instagram_username ? ` • IG @${escapeHtml(c.instagram_username)}` : ""}</span><br/>
              <span class="muted-text small-text">Линк: ${escapeHtml(c.telegram_link || c.contact_url)}</span>
            </div>
          </div>
          <div class="admin-row-actions">
            <button type="button" class="admin-link-btn contact-cand-btn">📩 Написать</button>
            <button type="button" class="small-primary-btn award-cand-btn">🏆 Выбрать победителем</button>
          </div>
        `;
        row.querySelector(".contact-cand-btn").onclick = () => openExternalTgLink(c.contact_url);
        row.querySelector(".award-cand-btn").onclick = async () => {
          const prize = document.getElementById("inapp-prize-input").value.trim() || "Крутой бокс от Venstogram";
          const res = await adminApi("/api/admin/giveaway/draw", {
            method: "POST",
            body: JSON.stringify({
              prize_name: prize,
              only_eligible: false,
              notify_winner: true,
              specific_telegram_id: c.telegram_id,
            }),
          });
          renderDrawnWinnerCard(res.winner);
          showToast("🏆 Победитель выбран!");
          loadInAppGiveaway();
        };
        candList.appendChild(row);
      });
    }

    const winList = document.getElementById("inapp-winners-list");
    winList.innerHTML = "";
    if (!winners.length) {
      winList.innerHTML = `<div class="muted-text small-text">Победители ещё не выбирались.</div>`;
    } else {
      winners.forEach((w) => {
        const row = document.createElement("div");
        row.className = "admin-row-card";
        row.innerHTML = `
          <div>
            <b>${escapeHtml(w.display_name || "Игрок")}</b> <span class="muted-text small-text">(${escapeHtml(w.month_key)})</span><br/>
            <span class="muted-text small-text">🎁 ${escapeHtml(w.prize_name)} • ⚡ ${w.chances} шансов</span><br/>
            <span class="muted-text small-text">📩 ${escapeHtml(w.telegram_link || w.contact_url)}</span>
          </div>
          <div class="admin-row-actions">
            <button type="button" class="admin-link-btn contact-win-btn">📩 Написать</button>
            <button type="button" class="small-accent-btn notify-win-btn">${w.notified ? "✅ Уведомлён" : "🔔 Уведомить ботом"}</button>
          </div>
        `;
        row.querySelector(".contact-win-btn").onclick = () => openExternalTgLink(w.contact_url);
        row.querySelector(".notify-win-btn").onclick = async () => {
          try {
            await adminApi(`/api/admin/giveaway/winners/${w.id}/notify`, { method: "POST" });
            showToast("✅ Уведомление отправлено!");
            loadInAppGiveaway();
          } catch (err) {
            showToast(err.message);
          }
        };
        winList.appendChild(row);
      });
    }
  }

  async function loadInAppTasks() {
    const tasks = await adminApi("/api/admin/tasks");
    const box = document.getElementById("inapp-admin-tasks-list");
    box.innerHTML = "";
    tasks.forEach((tItem) => {
      const row = document.createElement("div");
      row.className = "admin-row-card";
      row.innerHTML = `
        <div>
          <b>${escapeHtml(tItem.title_ru)}</b> <span class="muted-text small-text">(${tItem.check_type} • ${tItem.hold_hours}ч)</span><br/>
          <span class="muted-text small-text">+${formatNum(tItem.reward_points)} VSC • ${tItem.is_active ? "Активно" : "Выкл"} • Забрали: ${tItem.claimed_count || 0}</span>
        </div>
        <div class="admin-row-actions">
          <button type="button" class="small-accent-btn toggle-task-btn">${tItem.is_active ? "Выкл" : "Вкл"}</button>
          <button type="button" class="admin-danger-btn del-task-btn">Удалить</button>
        </div>
      `;
      row.querySelector(".toggle-task-btn").onclick = async () => {
        await adminApi(`/api/admin/tasks/${tItem.id}`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: !tItem.is_active }),
        });
        loadInAppTasks();
      };
      row.querySelector(".del-task-btn").onclick = async () => {
        await adminApi(`/api/admin/tasks/${tItem.id}`, { method: "DELETE" });
        loadInAppTasks();
      };
      box.appendChild(row);
    });
  }

  async function loadInAppSeasons() {
    const seasons = await adminApi("/api/admin/seasons");
    const box = document.getElementById("inapp-seasons-list");
    box.innerHTML = "";
    seasons.forEach((s) => {
      const row = document.createElement("div");
      row.className = "admin-row-card";
      row.innerHTML = `
        <div>
          <b>#${s.number} ${escapeHtml(s.name)}</b> ${s.is_active ? "🟢" : "Завершён"}<br/>
          <span class="muted-text small-text">Снимков: ${s.snapshot_count}</span>
        </div>
      `;
      box.appendChild(row);
    });
  }

  document.getElementById("inapp-admin-login-btn").addEventListener("click", async () => {
    state.adminSecret = document.getElementById("inapp-admin-secret").value.trim();
    sessionStorage.setItem("vsc_admin_secret", state.adminSecret);
    await loadInAppAdmin();
  });

  document.getElementById("inapp-refresh-giveaway-btn").addEventListener("click", () => loadInAppGiveaway());
  document.getElementById("inapp-only-eligible").addEventListener("change", () => loadInAppGiveaway());

  document.getElementById("inapp-draw-winner-btn").addEventListener("click", async () => {
    try {
      const prize = document.getElementById("inapp-prize-input").value.trim() || "Крутой бокс от Venstogram";
      const onlyEligible = document.getElementById("inapp-only-eligible").checked;
      const res = await adminApi("/api/admin/giveaway/draw", {
        method: "POST",
        body: JSON.stringify({ prize_name: prize, only_eligible: onlyEligible, notify_winner: true }),
      });
      renderDrawnWinnerCard(res.winner);
      showToast("🎉 Победитель месяца выбран!");
      loadInAppGiveaway();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("inapp-create-task-btn").addEventListener("click", async () => {
    const titleRu = document.getElementById("inapp-task-title-ru").value.trim();
    const targetUrl = document.getElementById("inapp-task-url").value.trim();
    if (!titleRu || !targetUrl) return showToast("Укажите название и ссылку!");
    const checkType = document.getElementById("inapp-task-check-type").value;
    const category = checkType === "instagram_active" ? "instagram" : checkType === "telegram_sub" ? "telegram" : "partner";
    try {
      await adminApi("/api/admin/tasks", {
        method: "POST",
        body: JSON.stringify({
          title_ru: titleRu,
          title_uz: document.getElementById("inapp-task-title-uz").value.trim() || titleRu,
          category,
          target_url: targetUrl,
          target_chat_id: document.getElementById("inapp-task-chat-id").value.trim() || null,
          reward_points: Number(document.getElementById("inapp-task-reward").value || 5000),
          hold_hours: Number(document.getElementById("inapp-task-hold").value || 0),
          check_type: checkType,
        }),
      });
      document.getElementById("inapp-task-title-ru").value = "";
      document.getElementById("inapp-task-title-uz").value = "";
      document.getElementById("inapp-task-url").value = "";
      document.getElementById("inapp-task-chat-id").value = "";
      showToast("✅ Задание добавлено!");
      loadInAppTasks();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("inapp-snapshot-btn").addEventListener("click", async () => {
    try {
      const res = await adminApi("/api/admin/seasons/snapshot", { method: "POST" });
      showToast(`✅ Snapshot: ${res.captured} пользователей`);
      loadInAppSeasons();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("inapp-start-season-btn").addEventListener("click", async () => {
    const name = document.getElementById("inapp-new-season-name").value.trim();
    const days = Number(document.getElementById("inapp-new-season-days").value || 30);
    if (!name) return showToast("Введите название сезона");
    try {
      await adminApi("/api/admin/seasons/new", {
        method: "POST",
        body: JSON.stringify({ name, duration_days: days, reset_season_balances: true }),
      });
      document.getElementById("inapp-new-season-name").value = "";
      showToast("✅ Новый сезон запущен!");
      loadInAppAdmin();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById("inapp-broadcast-btn").addEventListener("click", async () => {
    const text = document.getElementById("inapp-broadcast-text").value.trim();
    if (!text) return;
    try {
      const res = await adminApi("/api/admin/broadcast", {
        method: "POST",
        body: JSON.stringify({ text }),
      });
      document.getElementById("inapp-broadcast-result").textContent =
        `Отправлено: ${res.sent} / ${res.total_targets} (ошибок: ${res.failed})`;
    } catch (err) {
      showToast(err.message);
    }
  });

  async function init() {
    try {
      const payload = await api("/api/auth", { method: "POST" });
      hydrateState(payload);
    } catch (err) {
      document.getElementById("loading-text").textContent =
        "Откройте приложение внутри Telegram бота Venstocoin (" + err.message + ")";
    }
  }

  init();
})();
