/* ============================================================
   GAME STORE — frontend logic
   Backend manzilini shu yerda o'zgartiring (production domeningizga)
   ============================================================ */
const API_BASE = "http://localhost:8000"; // TODO: productionda https://api.yourdomain.uz ga almashtiring

const tg = window.Telegram ? window.Telegram.WebApp : null;
if (tg) {
  tg.ready();
  tg.expand();
  tg.setHeaderColor("#0E1017");
  tg.setBackgroundColor("#0E1017");
}

const INIT_DATA = tg ? tg.initData : "";

const ICONS = {
  coin: "🪙",
  gem: "💎",
  crate: "🔫",
  chip: "🎯",
  ball: "⚽",
  skull: "💀",
};

const state = {
  games: [],
  selectedGame: null,
  products: [],
  cases: [],
  caseFilter: null,
  balance: 0,
  profile: null,
  pendingProduct: null,
  pendingCase: null,
  pendingTopupMethod: null,
};

// ---------- yordamchi: API so'rovlar ----------
async function api(path, options = {}) {
  const res = await fetch(API_BASE + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-Init-Data": INIT_DATA,
      ...(options.headers || {}),
    },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Xatolik yuz berdi");
  }
  return res.json();
}

function toast(msg, type = "") {
  const box = document.getElementById("toastBox");
  const el = document.createElement("div");
  el.className = "toast " + type;
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => el.remove(), 2600);
}

function formatNumber(n) {
  return Number(n).toLocaleString("ru-RU").replace(/,/g, " ");
}

// ---------- navigatsiya ----------
document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

function switchView(view) {
  document.querySelectorAll(".app-view").forEach((v) => v.classList.remove("active"));
  document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
  document.getElementById("view-" + view).classList.add("active");
  document.querySelector(`.nav-btn[data-view="${view}"]`).classList.add("active");

  if (view === "cases" && state.cases.length === 0) loadCases();
  if (view === "profile") loadProfile();
}

// ---------- profil / balans ----------
async function loadProfile() {
  try {
    const me = await api("/api/me");
    state.profile = me;
    state.balance = me.balance;
    updateBalanceUI();

    document.getElementById("profileName").textContent = me.first_name || "Foydalanuvchi";
    document.getElementById("profileUsername").textContent = me.username ? "@" + me.username : "Telegram username yo'q";
    document.getElementById("profileAvatar").textContent = (me.first_name || "U")[0].toUpperCase();
    document.getElementById("profileBalance").textContent = formatNumber(me.balance);

    loadInventory();
  } catch (e) {
    toast(e.message, "error");
  }
}

function updateBalanceUI() {
  document.getElementById("balanceValue").textContent = formatNumber(state.balance);
}

async function loadInventory() {
  try {
    const items = await api("/api/inventory");
    const list = document.getElementById("inventoryList");
    const empty = document.getElementById("inventoryEmpty");
    list.innerHTML = "";
    if (items.length === 0) {
      empty.classList.remove("d-none");
      return;
    }
    empty.classList.add("d-none");
    items.forEach((it) => {
      const row = document.createElement("div");
      row.className = "inv-item";
      row.innerHTML = `
        <div>
          <div class="inv-item-name">${it.name}</div>
          <div class="inv-item-rarity">${it.rarity}</div>
        </div>
        <div class="inv-item-value">${formatNumber(it.value)} so'm</div>`;
      list.appendChild(row);
    });
  } catch (e) {
    toast(e.message, "error");
  }
}

// ---------- menyu: o'yinlar / mahsulotlar ----------
async function loadGames() {
  state.games = await api("/api/games");
  const shelf = document.getElementById("gameShelf");
  shelf.innerHTML = "";
  state.games.forEach((g) => {
    const chip = document.createElement("div");
    chip.className = "game-chip";
    chip.style.setProperty("--chip-color", g.color);
    chip.innerHTML = `
      <div class="game-chip-icon">${ICONS[g.icon] || "🎮"}</div>
      <div class="game-chip-name">${g.name}</div>`;
    chip.addEventListener("click", () => selectGame(g));
    shelf.appendChild(chip);
  });

  buildCaseFilter();
}

async function selectGame(game) {
  state.selectedGame = game;
  document.querySelectorAll(".game-chip").forEach((c, i) => {
    c.classList.toggle("selected", state.games[i].code === game.code);
  });

  const hero = document.getElementById("gameHeader");
  hero.classList.remove("d-none");
  hero.style.setProperty("--chip-color", game.color);
  document.getElementById("gameHeroIcon").textContent = ICONS[game.icon] || "🎮";
  document.getElementById("gameHeroIcon").style.setProperty("--chip-color", game.color);
  document.getElementById("gameHeroName").textContent = game.name;
  document.getElementById("gameHeroCurrency").textContent = "Valyuta: " + game.currency_name;

  document.getElementById("menuEmpty").classList.add("d-none");

  const data = await api(`/api/games/${game.code}/products`);
  state.products = data.products;
  renderProducts();
}

function renderProducts() {
  const grid = document.getElementById("productGrid");
  grid.innerHTML = "";
  state.products.forEach((p) => {
    const col = document.createElement("div");
    col.className = "col-6";
    col.innerHTML = `
      <div class="product-card" style="--chip-color:${state.selectedGame.color}">
        <div class="product-amount">${p.title}</div>
        ${p.bonus_label ? `<span class="product-bonus">${p.bonus_label}</span>` : ""}
        <div class="product-price">${formatNumber(p.price)} so'm</div>
      </div>`;
    col.querySelector(".product-card").addEventListener("click", () => openBuyModal(p));
    grid.appendChild(col);
  });
}

// ---------- xarid modali ----------
function openBuyModal(product) {
  state.pendingProduct = product;
  document.getElementById("buySummary").innerHTML =
    `<b>${product.title}</b> — ${state.selectedGame.name} uchun<br>Narxi: <b>${formatNumber(product.price)} so'm</b>`;
  document.getElementById("playerIdInput").value = "";
  openModal("buyModal");
}

document.getElementById("buyCancel").addEventListener("click", () => closeModal("buyModal"));
document.getElementById("buyConfirm").addEventListener("click", async () => {
  const playerId = document.getElementById("playerIdInput").value.trim();
  if (!playerId) {
    toast("Iltimos, o'yindagi ID raqamingizni kiriting", "error");
    return;
  }
  try {
    const res = await api("/api/orders", {
      method: "POST",
      body: JSON.stringify({ product_id: state.pendingProduct.id, player_id: playerId }),
    });
    state.balance = res.new_balance;
    updateBalanceUI();
    closeModal("buyModal");
    toast(`${res.product.title} muvaffaqiyatli xarid qilindi ✅`, "success");
  } catch (e) {
    toast(e.message, "error");
  }
});

// ---------- caselar ----------
function buildCaseFilter() {
  const filter = document.getElementById("caseFilter");
  filter.innerHTML = "";
  const allChip = document.createElement("div");
  allChip.className = "filter-chip active";
  allChip.textContent = "Barchasi";
  allChip.addEventListener("click", () => {
    state.caseFilter = null;
    setActiveFilterChip(allChip);
    loadCases();
  });
  filter.appendChild(allChip);

  state.games.forEach((g) => {
    const chip = document.createElement("div");
    chip.className = "filter-chip";
    chip.textContent = g.name;
    chip.addEventListener("click", () => {
      state.caseFilter = g.code;
      setActiveFilterChip(chip);
      loadCases();
    });
    filter.appendChild(chip);
  });
}

function setActiveFilterChip(activeEl) {
  document.querySelectorAll(".filter-chip").forEach((c) => c.classList.remove("active"));
  activeEl.classList.add("active");
}

async function loadCases() {
  const query = state.caseFilter ? `?game=${state.caseFilter}` : "";
  state.cases = await api("/api/cases" + query);
  const grid = document.getElementById("caseGrid");
  grid.innerHTML = "";
  state.cases.forEach((c) => {
    const col = document.createElement("div");
    col.className = "col-6";
    col.innerHTML = `
      <div class="case-card" style="--chip-color:${c.game_color}">
        <div class="case-card-icon">📦</div>
        <div class="case-card-name">${c.name}</div>
        <div class="case-card-game">${c.game_name}</div>
        <div class="case-card-price">${formatNumber(c.price)} so'm</div>
      </div>`;
    col.querySelector(".case-card").addEventListener("click", () => openCaseModal(c));
    grid.appendChild(col);
  });
}

async function openCaseModal(c) {
  state.pendingCase = c;
  document.getElementById("caseModalTitle").textContent = c.name;
  document.getElementById("casePriceLabel").textContent = formatNumber(c.price);
  document.getElementById("caseResult").classList.add("d-none");
  document.getElementById("caseOpenBtn").classList.remove("d-none");
  document.getElementById("caseOpenBtn").disabled = false;

  const detail = await api(`/api/cases/${c.id}`);
  renderReel(detail.items);
  openModal("caseModal");
}

// Noyoblik bo'yicha ranglar jadvali
function rarityColor(rarity) {
  const map = {
    Common: "#8B90A6",
    Uncommon: "#4CD964",
    Rare: "#5B8CFF",
    Epic: "#7C5CFF",
    Mythic: "#FF8A3D",
    Legendary: "#F4B740",
    "Mil-Spec": "#5B8CFF",
    Restricted: "#7C5CFF",
    Classified: "#FF5D73",
    Covert: "#FF8A3D",
    Extraordinary: "#F4B740"
  };
  return map[rarity] || "#2A2F42";
}

// Case oynasi ochilganda lentani tayyorlash
function renderReel(possibleItems) {
  const reel = document.getElementById("caseReel");
  reel.style.transition = "none";
  reel.style.transform = "translateX(0)";
  reel.innerHTML = "";

  // Tasodifiy 40 ta itemdan iborat uzun lenta yasaymiz
  const sequence = [];
  for (let i = 0; i < 45; i++) {
    const randomItem = possibleItems[Math.floor(Math.random() * possibleItems.length)];
    sequence.push(randomItem);
  }

  sequence.forEach((it) => {
    const el = document.createElement("div");
    el.className = "reel-item";
    el.textContent = it.name;
    el.style.borderColor = rarityColor(it.rarity);
    reel.appendChild(el);
  });
}

// Case ochish tugmasi
document.getElementById("caseOpenBtn").addEventListener("click", async () => {
  const btn = document.getElementById("caseOpenBtn");
  btn.disabled = true;

  try {
    // Backend API'ga so'rov yuborish (Server orqali tushgan item olinadi)
    const res = await api(`/api/cases/${state.pendingCase.id}/open`, { method: "POST" });
    
    // Balansni yangilash
    if (res.new_balance !== undefined) {
      state.balance = res.new_balance;
      updateBalanceUI();
    }

    // Animatsiyani boshlash
    spinToResult(res.won_item);
  } catch (e) {
    toast(e.message || "Xatolik yuz berdi", "error");
    btn.disabled = false;
  }
});

// Aylanuvchi animatsiya (Roulette Spin)
function spinToResult(wonItem) {
  const reel = document.getElementById("caseReel");
  const itemWidth = 100; // Har bir item kengligi (90px + 10px margin)
  const viewportCenter = document.querySelector(".case-reel-viewport").offsetWidth / 2;

  // Lentanig oxiridagi 5-elementni g'olib (winning card) deb belgilaymiz
  const targetIndex = reel.children.length - 5;
  const targetEl = reel.children[targetIndex];

  // G'olib item ma'lumotlarini elementga yozamiz
  targetEl.textContent = wonItem.name;
  targetEl.style.borderColor = rarityColor(wonItem.rarity);
  targetEl.style.background = "rgba(255, 255, 255, 0.12)";
  targetEl.style.boxShadow = `0 0 15px ${rarityColor(wonItem.rarity)}`;

  // Element markaziga to'g'ri keladigan offset hisoblash + kichik tasodifiy siljish (random offset)
  const randomInnerOffset = Math.floor(Math.random() * 40) - 20; // -20px dan +20px gacha
  const offset = targetEl.offsetLeft + targetEl.offsetWidth / 2 - viewportCenter + randomInnerOffset;

  // Animatsiyani ishga tushirish (Cubic-bezier silliq to'xtash beradi)
  requestAnimationFrame(() => {
    reel.style.transition = "transform 4s cubic-bezier(0.12, 0.8, 0.15, 1)";
    reel.style.transform = `translateX(${-offset}px)`;
  });

  // Animatsiya tugagach yutuqni ko'rsatish
  setTimeout(() => {
    document.getElementById("caseOpenBtn").classList.add("d-none");
    
    const resultBox = document.getElementById("caseResult");
    resultBox.classList.remove("d-none");

    document.getElementById("resultName").textContent = wonItem.name;
    document.getElementById("resultRarity").textContent = wonItem.rarity;
    document.getElementById("resultRarity").style.color = rarityColor(wonItem.rarity);
    
    if (document.getElementById("resultValue")) {
      document.getElementById("resultValue").textContent = formatNumber(wonItem.value);
    }
    
    document.getElementById("resultGlow").style.background = rarityColor(wonItem.rarity);

    toast("Tabriklaymiz! Yutuq inventaringizga qo'shildi 🎉", "success");
  }, 4100);
}

// Modal yopilganda holatni qayta tiklash
document.getElementById("caseCloseBtn").addEventListener("click", () => {
  closeModal("caseModal");

  // Keyingi safar ochish uchun UI'ni dastlabki holatiga qaytarish
  setTimeout(() => {
    document.getElementById("caseResult").classList.add("d-none");
    document.getElementById("caseOpenBtn").classList.remove("d-none");
    document.getElementById("caseOpenBtn").disabled = false;
    
    const reel = document.getElementById("caseReel");
    reel.style.transition = "none";
    reel.style.transform = "translateX(0)";
  }, 300);

  if (typeof loadInventory === "function") {
    loadInventory();
  }
});

// Test (Demo) uchun tasodifiy itemlar ro'yxati
const MOCK_ITEMS = [
  { name: "AK-47 | Redline", rarity: "Classified", value: 120000 },
  { name: "M4A4 | Howl", rarity: "Contraband", value: 2500000 },
  { name: "AWP | Dragon Lore", rarity: "Covert", value: 5000000 },
  { name: "USP-S | Cyrex", rarity: "Restricted", value: 45000 },
  { name: "Glock-18 | Water Elemental", rarity: "Restricted", value: 35000 },
  { name: "P250 | Sand Dune", rarity: "Common", value: 1500 },
  { name: "Desert Eagle | Printstream", rarity: "Classified", value: 300000 },
  { name: "Butterfly Knife | Fade", rarity: "Extraordinary", value: 8000000 }
];

// DEMO Ochish tugmasi hodisasi
document.getElementById("caseDemoBtn").addEventListener("click", () => {
  const openBtn = document.getElementById("caseOpenBtn");
  const demoBtn = document.getElementById("caseDemoBtn");
  
  // Tugmalarni vaqtincha faolsizlantiramiz
  openBtn.disabled = true;
  demoBtn.disabled = true;

  // Lenta uchun mock itemlarni tayyorlaymiz
  renderReel(MOCK_ITEMS);

  // Tasodifiy bitta yutuq tanlaymiz
  const randomWonItem = MOCK_ITEMS[Math.floor(Math.random() * MOCK_ITEMS.length)];

  // Animatsiyani ishga tushiramiz (isDemo = true parametri bilan)
  spinToResult(randomWonItem, true);
});

// Aylanuvchi animatsiya funksiyasi
function spinToResult(wonItem, isDemo = false) {
  const reel = document.getElementById("caseReel");
  const viewportCenter = document.querySelector(".case-reel-viewport").offsetWidth / 2;

  // Lenta oxiridagi 5-elementni g'olib deb belgilaymiz
  const targetIndex = reel.children.length - 5;
  const targetEl = reel.children[targetIndex];

  targetEl.textContent = wonItem.name;
  targetEl.style.borderColor = rarityColor(wonItem.rarity);
  targetEl.style.background = "rgba(255, 255, 255, 0.12)";
  targetEl.style.boxShadow = `0 0 15px ${rarityColor(wonItem.rarity)}`;

  const randomInnerOffset = Math.floor(Math.random() * 40) - 20;
  const offset = targetEl.offsetLeft + targetEl.offsetWidth / 2 - viewportCenter + randomInnerOffset;

  requestAnimationFrame(() => {
    reel.style.transition = "transform 4s cubic-bezier(0.12, 0.8, 0.15, 1)";
    reel.style.transform = `translateX(${-offset}px)`;
  });

  setTimeout(() => {
    // Ikkala tugmani ham yashiramiz
    document.getElementById("caseOpenBtn").classList.add("d-none");
    document.getElementById("caseDemoBtn").classList.add("d-none");
    
    const resultBox = document.getElementById("caseResult");
    resultBox.classList.remove("d-none");

    document.getElementById("resultName").textContent = wonItem.name;
    document.getElementById("resultRarity").textContent = isDemo ? `${wonItem.rarity} (DEMO)` : wonItem.rarity;
    document.getElementById("resultRarity").style.color = rarityColor(wonItem.rarity);
    
    if (document.getElementById("resultValue")) {
      document.getElementById("resultValue").textContent = formatNumber(wonItem.value);
    }
    
    document.getElementById("resultGlow").style.background = rarityColor(wonItem.rarity);

    if (isDemo) {
      toast("🎮 DEMO REJIM: Yutuq inventarga qo'shilmadi", "info");
    } else {
      toast("Tabriklaymiz! Yutuq inventaringizga qo'shildi 🎉", "success");
    }
  }, 4100);
}

// Modal yopilganda tugmalarni tiklash
document.getElementById("caseCloseBtn").addEventListener("click", () => {
  closeModal("caseModal");

  setTimeout(() => {
    document.getElementById("caseResult").classList.add("d-none");
    
    const openBtn = document.getElementById("caseOpenBtn");
    const demoBtn = document.getElementById("caseDemoBtn");
    
    openBtn.classList.remove("d-none");
    demoBtn.classList.remove("d-none");
    
    openBtn.disabled = false;
    demoBtn.disabled = false;
    
    const reel = document.getElementById("caseReel");
    reel.style.transition = "none";
    reel.style.transform = "translateX(0)";
  }, 300);
});

// ---------- top-up (Payme / Uzum) ----------
document.querySelectorAll(".btn-topup").forEach((btn) => {
  btn.addEventListener("click", () => {
    state.pendingTopupMethod = btn.dataset.method;
    document.getElementById("topupTitle").textContent =
      btn.dataset.method === "payme" ? "Payme orqali to'ldirish" : "Uzum Bank orqali to'ldirish";
    document.getElementById("topupAmount").value = "";
    document.querySelectorAll(".quick-amounts button").forEach((b) => b.classList.remove("active"));
    openModal("topupModal");
  });
});

document.querySelectorAll(".quick-amounts button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.getElementById("topupAmount").value = btn.dataset.amt;
    document.querySelectorAll(".quick-amounts button").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
  });
});

document.getElementById("topupCancel").addEventListener("click", () => closeModal("topupModal"));
document.getElementById("topupConfirm").addEventListener("click", async () => {
  const amount = parseInt(document.getElementById("topupAmount").value, 10);
  if (!amount || amount < 1000) {
    toast("Minimal summa 1000 so'm", "error");
    return;
  }
  try {
    const res = await api("/api/topup", {
      method: "POST",
      body: JSON.stringify({ amount, method: state.pendingTopupMethod }),
    });
    closeModal("topupModal");
    // Foydalanuvchini to'lov sahifasiga yo'naltiramiz (Telegram ichida tashqi brauzerda ochiladi)
    if (tg && tg.openLink) {
      tg.openLink(res.pay_url);
    } else {
      window.open(res.pay_url, "_blank");
    }
    toast("To'lov sahifasi ochildi. To'lovdan so'ng balans avtomatik yangilanadi.", "success");
  } catch (e) {
    toast(e.message, "error");
  }
});

// ---------- modal helperlar ----------
function openModal(id) {
  document.getElementById(id).classList.add("open");
}
function closeModal(id) {
  document.getElementById(id).classList.remove("open");
}
document.querySelectorAll(".modal-overlay").forEach((overlay) => {
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) overlay.classList.remove("open");
  });
});

// ---------- ishga tushirish ----------
(async function init() {
  try {
    await loadProfile();
    await loadGames();
  } catch (e) {
    toast(e.message, "error");
  }
})();
