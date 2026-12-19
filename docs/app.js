/* Slot Machine Betting Strategy Simulator — In-Browser Monte Carlo Engine */

function calibrateTiers(targetRtp, rawWinning) {
  const rawRtp = rawWinning.reduce((acc, t) => acc + t.m * t.p, 0);
  const scale = targetRtp / rawRtp;
  const scaled = rawWinning.map(t => ({ ...t, p: t.p * scale }));
  const hitP = scaled.reduce((acc, t) => acc + t.p, 0);
  const tiers = [{ label: "Miss", m: 0, p: 1 - hitP, bonus: false }, ...scaled];
  let cum = 0;
  const cdf = tiers.map(t => (cum += t.p));
  cdf[cdf.length - 1] = 1.0;

  const rtp = tiers.reduce((acc, t) => acc + t.m * t.p, 0);
  const variance = tiers.reduce((acc, t) => acc + t.p * (t.m - rtp) ** 2, 0);
  const sd = Math.sqrt(variance);
  const bonusFreq = tiers.filter(t => t.bonus).reduce((acc, t) => acc + t.p, 0);
  const maxWin = Math.max(...tiers.map(t => t.m));
  return { tiers, cdf, rtp, hitFreq: hitP, bonusFreq, sd, maxWin };
}

function buildCustomMachine(targetRtp, vol) {
  const v = (vol - 1) / 9;
  const topMult = Math.round(80 * Math.pow(125, v) * 10) / 10;
  const raw = [
    { label: "Mini Line", m: 0.5, p: 0.24 * (1 - 0.65 * v), bonus: false },
    { label: "Push / Even", m: 1.0, p: 0.14 * (1 - 0.55 * v), bonus: false },
    { label: "Small Win", m: 2.5, p: 0.08 * (1 - 0.45 * v), bonus: false },
    { label: "Solid Hit", m: 6.0, p: 0.032 * (1 - 0.30 * v), bonus: false },
    { label: "Big Line", m: 15.0, p: 0.011 * (0.7 + 0.5 * v), bonus: false },
    { label: "Bonus Feature", m: Math.round((25 + 35 * v) * 10) / 10, p: 0.0045 * (0.6 + 0.8 * v), bonus: true },
    { label: "Super Bonus", m: Math.round((80 + 270 * v) * 10) / 10, p: 0.0007 * (0.4 + 1.2 * v), bonus: true },
    { label: "Mega Tail", m: topMult, p: 0.000018 * (0.5 + 1.2 * v), bonus: true },
  ];
  const cal = calibrateTiers(targetRtp, raw);
  return {
    key: "custom",
    name: `Custom (${(targetRtp * 100).toFixed(1)}% RTP, Vol ${vol.toFixed(1)}/10)`,
    shortName: "Custom RTP / Vol",
    volLabel: vol < 3.5 ? "Low" : vol < 6.5 ? "Medium" : vol < 8.5 ? "High" : "Ultra",
    source: "User-configured RTP; mathematical multi-tier paytable model",
    ...cal,
  };
}

const PRESET_MACHINES = {
  low_vol_penny: {
    key: "low_vol_penny",
    name: "Low-Vol Penny (CT Floor Classic)",
    shortName: "Low-Vol Penny (91.6%)",
    volLabel: "Low",
    source: "RTP anchored to CT DCP Foxwoods/Mohegan Sun 2024-25 avg (91.60%); mathematical paytable",
    ...calibrateTiers(0.916, [
      { label: "Mini Line", m: 0.5, p: 0.19, bonus: false },
      { label: "Even Return", m: 1.0, p: 0.13, bonus: false },
      { label: "Small Hit", m: 2.0, p: 0.065, bonus: false },
      { label: "Nice Hit", m: 4.0, p: 0.025, bonus: false },
      { label: "Line Bonus", m: 10.0, p: 0.009, bonus: false },
      { label: "Mini Feature", m: 25.0, p: 0.004, bonus: true },
      { label: "Floor Jackpot", m: 100.0, p: 0.0008, bonus: true },
    ]),
  },
  med_vol_classic: {
    key: "med_vol_classic",
    name: "Medium-Vol Classic (PA Online 3-Reel)",
    shortName: "Med-Vol Classic (94.8%)",
    volLabel: "Medium",
    source: "RTP anchored to PGCB FY25-26 PA Interactive Slots (94.78%); mathematical paytable",
    ...calibrateTiers(0.9478, [
      { label: "Mini Line", m: 0.5, p: 0.13, bonus: false },
      { label: "Even Return", m: 1.0, p: 0.09, bonus: false },
      { label: "Small Win", m: 2.5, p: 0.052, bonus: false },
      { label: "Solid Win", m: 6.0, p: 0.021, bonus: false },
      { label: "Big Line", m: 15.0, p: 0.009, bonus: false },
      { label: "Free Spins Bonus", m: 45.0, p: 0.0045, bonus: true },
      { label: "Super Bonus", m: 150.0, p: 0.0007, bonus: true },
      { label: "Classic Max", m: 500.0, p: 0.00012, bonus: true },
    ]),
  },
  high_vol_bonus: {
    key: "high_vol_bonus",
    name: "High-Vol Bonus Hunter (96% Feature Chaser)",
    shortName: "High-Vol Bonus (96.0%)",
    volLabel: "High",
    source: "RTP 96.00% regulated online video-slot benchmark; mathematical paytable",
    ...calibrateTiers(0.96, [
      { label: "Mini Line", m: 0.4, p: 0.095, bonus: false },
      { label: "Even Return", m: 1.0, p: 0.062, bonus: false },
      { label: "Small Win", m: 2.5, p: 0.036, bonus: false },
      { label: "Medium Hit", m: 7.0, p: 0.015, bonus: false },
      { label: "Big Line", m: 20.0, p: 0.0055, bonus: false },
      { label: "Bonus Round", m: 60.0, p: 0.0052, bonus: true },
      { label: "Super Feature", m: 250.0, p: 0.00075, bonus: true },
      { label: "Grand Bonus", m: 1000.0, p: 0.00009, bonus: true },
      { label: "Max Win", m: 2500.0, p: 0.00002, bonus: true },
    ]),
  },
  ultra_vol_megaways: {
    key: "ultra_vol_megaways",
    name: "Megaways-Style Ultra-Vol (10,000x Tail)",
    shortName: "Megaways Ultra-Vol (96.5%)",
    volLabel: "Ultra",
    source: "RTP 96.50% high-tier online benchmark (cf. CT online 96.53%); extreme-tail model",
    ...calibrateTiers(0.965, [
      { label: "Tumble Dust", m: 0.3, p: 0.085, bonus: false },
      { label: "Even Return", m: 1.0, p: 0.048, bonus: false },
      { label: "Small Cascade", m: 2.5, p: 0.028, bonus: false },
      { label: "Mid Cascade", m: 8.0, p: 0.011, bonus: false },
      { label: "Big Cascade", m: 25.0, p: 0.0038, bonus: false },
      { label: "Megaways Bonus", m: 80.0, p: 0.0032, bonus: true },
      { label: "Super Cascade", m: 400.0, p: 0.00055, bonus: true },
      { label: "Epic Tail", m: 2000.0, p: 0.000075, bonus: true },
      { label: "10,000x Max", m: 10000.0, p: 0.000012, bonus: true },
    ]),
  },
};

const STRATEGIES = [
  { key: "flat", name: "Flat Bet", desc: "Constant base bet every spin." },
  { key: "martingale", name: "Martingale", desc: "Double bet on loss (capped 64x), reset on win." },
  { key: "paroli", name: "Reverse Martingale (Paroli)", desc: "Double on wins up to 3-streak, then reset." },
  { key: "ladder", name: "Ladder Stop-Win / Stop-Loss", desc: "Trailing floor locks profit milestones; exits at +100% or floor." },
  { key: "pct_bankroll", name: "Bankroll-% Scaled (2%)", desc: "Bet 2% of current bankroll (min $0.50, max 25x base)." },
  { key: "bonus_hunt", name: "Bonus-Hunt Hit-and-Run", desc: "Cash out after hitting a bonus in profit, or 40% stop-loss." },
];

function drawTier(machine) {
  const u = Math.random();
  const cdf = machine.cdf;
  for (let i = 0; i < cdf.length; i++) {
    if (u <= cdf[i]) return machine.tiers[i];
  }
  return machine.tiers[machine.tiers.length - 1];
}

function percentile(sorted, p) {
  const idx = (p / 100) * (sorted.length - 1);
  const lo = Math.floor(idx), hi = Math.ceil(idx);
  return lo === hi ? sorted[lo] : sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
}

function simulateStrategy(machine, strategyKey, cfg) {
  const { startBr, baseBet, maxSpins, sessions } = cfg;
  const endings = new Float64Array(sessions);
  const spinsArr = new Int32Array(sessions);
  const maxDds = new Float64Array(sessions);
  let ruinCount = 0, profitCount = 0, totalWagered = 0, totalReturned = 0;

  // Record 25 evenly spaced checkpoints for P10/P50/P90 trajectory bands
  const numPts = 25;
  const stepSize = Math.max(1, Math.floor(maxSpins / numPts));
  const checkpoints = [];
  for (let s = 0; s <= maxSpins; s += stepSize) checkpoints.push(s);
  if (checkpoints[checkpoints.length - 1] !== maxSpins) checkpoints.push(maxSpins);
  const cpData = checkpoints.map(() => new Float64Array(sessions));

  const maxBetCap = strategyKey === "paroli" ? baseBet * 8 : strategyKey === "pct_bankroll" ? baseBet * 25 : baseBet * 64;
  const minBetFloor = Math.min(0.5, baseBet);
  const minNeeded = strategyKey === "pct_bankroll" ? minBetFloor : Math.min(0.01, baseBet);

  for (let i = 0; i < sessions; i++) {
    let br = startBr, peak = startBr, maxDd = 0;
    let curBet = baseBet, winStreak = 0, bonuses = 0;
    let ladderFloor = startBr * 0.5;
    let cpIdx = 0;
    cpData[0][i] = br;
    cpIdx = 1;

    let spins = 0;
    let ruined = false;

    for (let step = 1; step <= maxSpins; step++) {
      if (br < minNeeded) { ruined = true; break; }

      let wager = strategyKey === "pct_bankroll"
        ? Math.min(br, Math.max(minBetFloor, Math.min(maxBetCap, br * 0.02)))
        : Math.min(br, curBet);

      const tier = drawTier(machine);
      const payout = wager * tier.m;
      br = br - wager + payout;
      spins++;
      totalWagered += wager;
      totalReturned += payout;

      if (br > peak) peak = br;
      const dd = peak > 0 ? (peak - br) / peak : 0;
      if (dd > maxDd) maxDd = dd;

      let stop = false;
      if (br < minNeeded) { br = Math.max(0, br); ruined = true; stop = true; }
      else if (strategyKey === "martingale") {
        curBet = tier.m >= 1.0 ? baseBet : Math.min(wager * 2, maxBetCap);
      } else if (strategyKey === "paroli") {
        if (tier.m >= 1.0) {
          winStreak++;
          if (winStreak >= 3) { winStreak = 0; curBet = baseBet; }
          else curBet = Math.min(wager * 2, maxBetCap);
        } else { winStreak = 0; curBet = baseBet; }
      } else if (strategyKey === "ladder") {
        if (br >= startBr * 1.25) ladderFloor = Math.max(ladderFloor, startBr * 1.0);
        if (br >= startBr * 1.50) ladderFloor = Math.max(ladderFloor, startBr * 1.2);
        if (br >= startBr * 1.75) ladderFloor = Math.max(ladderFloor, startBr * 1.45);
        if (br >= startBr * 2.0 || br <= ladderFloor) stop = true;
      } else if (strategyKey === "bonus_hunt") {
        if (tier.bonus || tier.m >= 20) bonuses++;
        if ((bonuses >= 1 && br > startBr) || br <= startBr * 0.4) stop = true;
      }

      while (cpIdx < checkpoints.length && step >= checkpoints[cpIdx]) {
        cpData[cpIdx][i] = br;
        cpIdx++;
      }
      if (stop) break;
    }

    while (cpIdx < checkpoints.length) {
      cpData[cpIdx][i] = br;
      cpIdx++;
    }

    endings[i] = br;
    spinsArr[i] = spins;
    maxDds[i] = maxDd;
    if (ruined) ruinCount++;
    if (br > startBr) profitCount++;
  }

  const sorted = Array.from(endings).sort((a, b) => a - b);
  const mean = sorted.reduce((a, b) => a + b, 0) / sessions;
  const variance = sorted.reduce((a, b) => a + (b - mean) ** 2, 0) / sessions;
  const sd = Math.sqrt(variance);
  const skew = sd > 1e-9 ? sorted.reduce((a, b) => a + ((b - mean) / sd) ** 3, 0) / sessions : 0;
  const avgSpins = spinsArr.reduce((a, b) => a + b, 0) / sessions;
  const avgDd = maxDds.reduce((a, b) => a + b, 0) / sessions;

  const curveP10 = [], curveP50 = [], curveP90 = [];
  for (let c = 0; c < checkpoints.length; c++) {
    const s = Array.from(cpData[c]).sort((a, b) => a - b);
    curveP10.push(percentile(s, 10));
    curveP50.push(percentile(s, 50));
    curveP90.push(percentile(s, 90));
  }

  return {
    strategyKey,
    strategyName: STRATEGIES.find(s => s.key === strategyKey).name,
    ruinPct: (ruinCount / sessions) * 100,
    profitPct: (profitCount / sessions) * 100,
    mean,
    median: percentile(sorted, 50),
    p10: percentile(sorted, 10),
    p90: percentile(sorted, 90),
    p99: percentile(sorted, 99),
    avgSpins,
    avgDdPct: avgDd * 100,
    skew,
    realizedRtp: totalWagered > 0 ? (totalReturned / totalWagered) * 100 : 0,
    endings: sorted,
    checkpoints,
    curveP10,
    curveP50,
    curveP90,
  };
}

// --- UI State & Charts ---
let activeMachineKey = "med_vol_classic";
let curveChart = null, histChart = null, ruinChart = null, liveChart = null;

function getActiveMachine() {
  if (activeMachineKey === "custom") {
    const rtp = Number(document.getElementById("custom-rtp").value) / 100;
    const vol = Number(document.getElementById("custom-vol").value);
    return buildCustomMachine(rtp, vol);
  }
  return PRESET_MACHINES[activeMachineKey];
}

function getConfig() {
  return {
    startBr: Math.max(20, Number(document.getElementById("bankroll").value) || 500),
    baseBet: Math.max(0.25, Number(document.getElementById("base-bet").value) || 2),
    maxSpins: Math.max(20, Number(document.getElementById("max-spins").value) || 500),
    sessions: Number(document.getElementById("num-sessions").value) || 3000,
  };
}

function renderMachineMeta() {
  const m = getActiveMachine();
  document.getElementById("machine-meta").innerHTML = `
    <div><strong>${m.name}</strong></div>
    <div>RTP: <strong>${(m.rtp * 100).toFixed(2)}%</strong></div>
    <div>Hit Freq: <strong>${(m.hitFreq * 100).toFixed(1)}%</strong></div>
    <div>Volatility (SD): <strong>${m.sd.toFixed(2)}x</strong> (${m.volLabel})</div>
    <div>Max Win: <strong>${m.maxWin.toLocaleString()}x</strong></div>
    <div style="flex-basis:100%;font-size:0.78rem">${m.source}</div>
  `;
}

function renderKpiCard(elId, res, accentColor) {
  const ruinColor = res.ruinPct > 40 ? "#f43f5e" : res.ruinPct > 10 ? "#f59e0b" : "#10b981";
  document.getElementById(elId).innerHTML = `
    <div class="kpi-head">
      <div class="kpi-title">${res.strategyName}</div>
      <div class="kpi-sub">Realized RTP: ${res.realizedRtp.toFixed(2)}%</div>
    </div>
    <div class="kpi-grid">
      <div class="kpi-item">
        <span>Ruin Rate</span>
        <strong style="color:${ruinColor}">${res.ruinPct.toFixed(1)}%</strong>
        <div class="gauge-bar"><div class="gauge-fill" style="width:${Math.min(100, res.ruinPct)}%;background:${ruinColor}"></div></div>
      </div>
      <div class="kpi-item">
        <span>Finish in Profit</span>
        <strong style="color:${accentColor}">${res.profitPct.toFixed(1)}%</strong>
        <div class="gauge-bar"><div class="gauge-fill" style="width:${Math.min(100, res.profitPct)}%;background:${accentColor}"></div></div>
      </div>
      <div class="kpi-item">
        <span>Avg Spins (TOD)</span>
        <strong>${res.avgSpins.toFixed(0)}</strong>
      </div>
      <div class="kpi-item">
        <span>Mean Ending</span>
        <strong>$${res.mean.toFixed(2)}</strong>
      </div>
      <div class="kpi-item">
        <span>Median Ending</span>
        <strong>$${res.median.toFixed(2)}</strong>
      </div>
      <div class="kpi-item">
        <span>P90 / P99 Tail</span>
        <strong>$${res.p90.toFixed(0)} / $${res.p99.toFixed(0)}</strong>
      </div>
    </div>
  `;
}

function renderHeadToHead(resA, resB) {
  renderKpiCard("kpi-a", resA, "#10b981");
  renderKpiCard("kpi-b", resB, "#f43f5e");

  // 1. Bankroll Curves
  if (curveChart) curveChart.destroy();
  curveChart = new Chart(document.getElementById("curve-chart"), {
    type: "line",
    data: {
      labels: resA.checkpoints,
      datasets: [
        { label: `${resA.strategyName} (Median)`, data: resA.curveP50, borderColor: "#10b981", backgroundColor: "rgba(16,185,129,0.12)", borderWidth: 2.5, pointRadius: 0, tension: 0.2 },
        { label: `${resA.strategyName} (P90)`, data: resA.curveP90, borderColor: "rgba(16,185,129,0.4)", borderDash: [4, 4], borderWidth: 1.3, pointRadius: 0, tension: 0.2 },
        { label: `${resB.strategyName} (Median)`, data: resB.curveP50, borderColor: "#f43f5e", backgroundColor: "rgba(244,63,94,0.12)", borderWidth: 2.5, pointRadius: 0, tension: 0.2 },
        { label: `${resB.strategyName} (P90)`, data: resB.curveP90, borderColor: "rgba(244,63,94,0.4)", borderDash: [4, 4], borderWidth: 1.3, pointRadius: 0, tension: 0.2 },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: "#cbd5e1", boxWidth: 12, font: { size: 11 } } } },
      scales: {
        x: { title: { display: true, text: "Spin #", color: "#93a4c3" }, ticks: { color: "#93a4c3" }, grid: { color: "rgba(148,163,184,0.08)" } },
        y: { title: { display: true, text: "Bankroll ($)", color: "#93a4c3" }, ticks: { color: "#93a4c3" }, grid: { color: "rgba(148,163,184,0.08)" } },
      },
    },
  });

  // 2. Ending Bankroll Histogram (binned up to 3x startBr + overflow bin)
  const cfg = getConfig();
  const maxBin = cfg.startBr * 2.5;
  const numBins = 16;
  const binW = maxBin / numBins;
  const labels = Array.from({ length: numBins + 1 }, (_, i) =>
    i === numBins ? `$${Math.round(maxBin)}+` : `$${Math.round(i * binW)}`
  );
  const toHist = (arr) => {
    const counts = new Array(numBins + 1).fill(0);
    for (const v of arr) {
      const idx = v >= maxBin ? numBins : Math.min(numBins - 1, Math.floor(v / binW));
      counts[idx]++;
    }
    return counts.map(c => +(c / arr.length * 100).toFixed(2));
  };

  if (histChart) histChart.destroy();
  histChart = new Chart(document.getElementById("hist-chart"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: resA.strategyName, data: toHist(resA.endings), backgroundColor: "rgba(16,185,129,0.65)", borderRadius: 4 },
        { label: resB.strategyName, data: toHist(resB.endings), backgroundColor: "rgba(244,63,94,0.58)", borderRadius: 4 },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: "#cbd5e1", font: { size: 11 } } } },
      scales: {
        x: { ticks: { color: "#93a4c3", maxRotation: 45 }, grid: { display: false } },
        y: { title: { display: true, text: "% of Sessions", color: "#93a4c3" }, ticks: { color: "#93a4c3" }, grid: { color: "rgba(148,163,184,0.08)" } },
      },
    },
  });
}

function renderAllSix(results) {
  if (ruinChart) ruinChart.destroy();
  ruinChart = new Chart(document.getElementById("ruin-chart"), {
    type: "bar",
    data: {
      labels: results.map(r => r.strategyName),
      datasets: [
        { label: "Ruin Rate (%)", data: results.map(r => +r.ruinPct.toFixed(2)), backgroundColor: "rgba(244,63,94,0.75)", borderRadius: 5 },
        { label: "Finish in Profit (%)", data: results.map(r => +r.profitPct.toFixed(2)), backgroundColor: "rgba(16,185,129,0.75)", borderRadius: 5 },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { labels: { color: "#cbd5e1" } } },
      scales: {
        x: { ticks: { color: "#cbd5e1" }, grid: { display: false } },
        y: { max: 100, title: { display: true, text: "% of Sessions", color: "#93a4c3" }, ticks: { color: "#93a4c3" }, grid: { color: "rgba(148,163,184,0.08)" } },
      },
    },
  });

  const tbody = document.querySelector("#bench-table tbody");
  tbody.innerHTML = results.map(r => `
    <tr>
      <td>${r.strategyName}</td>
      <td class="${r.ruinPct > 30 ? "bad" : r.ruinPct < 5 ? "good" : ""}">${r.ruinPct.toFixed(2)}%</td>
      <td class="${r.profitPct > 45 ? "good" : ""}">${r.profitPct.toFixed(2)}%</td>
      <td>$${r.mean.toFixed(2)}</td>
      <td>$${r.median.toFixed(2)}</td>
      <td>$${r.p90.toFixed(2)}</td>
      <td>$${r.p99.toFixed(2)}</td>
      <td>${r.avgSpins.toFixed(1)}</td>
      <td>${r.avgDdPct.toFixed(1)}%</td>
      <td>${r.skew.toFixed(2)}</td>
      <td>${r.realizedRtp.toFixed(2)}%</td>
    </tr>
  `).join("");
}

function runHeadToHeadOnly() {
  const m = getActiveMachine();
  const cfg = getConfig();
  const keyA = document.getElementById("strat-a").value;
  const keyB = document.getElementById("strat-b").value;
  const resA = simulateStrategy(m, keyA, cfg);
  const resB = simulateStrategy(m, keyB, cfg);
  renderHeadToHead(resA, resB);
}

function runAllSixBenchmark() {
  const m = getActiveMachine();
  const cfg = getConfig();
  const all = STRATEGIES.map(s => simulateStrategy(m, s.key, cfg));
  renderAllSix(all);
  const keyA = document.getElementById("strat-a").value;
  const keyB = document.getElementById("strat-b").value;
  renderHeadToHead(all.find(r => r.strategyKey === keyA), all.find(r => r.strategyKey === keyB));
  document.getElementById("bench-status").textContent =
    `${cfg.sessions.toLocaleString()} sessions × ${cfg.maxSpins} spins on ${m.name}`;
}

// --- Live Spin & Test Arcade ---
const SYMBOLS = ["🍒", "🍋", "🔔", "🍀", "⭐", "7️⃣", "💎", "👑"];
const live = { br: 500, startBr: 500, baseBet: 2, curBet: 2, spins: 0, best: 0, winStreak: 0, ladderFloor: 250, history: [500] };

function resetLive() {
  const cfg = getConfig();
  live.br = cfg.startBr;
  live.startBr = cfg.startBr;
  live.baseBet = cfg.baseBet;
  live.curBet = cfg.baseBet;
  live.spins = 0;
  live.best = 0;
  live.winStreak = 0;
  live.ladderFloor = cfg.startBr * 0.5;
  live.history = [cfg.startBr];
  document.getElementById("spin-log").innerHTML = "";
  const banner = document.getElementById("spin-banner");
  banner.className = "spin-banner";
  banner.textContent = "Session reset. Press SPIN to test Strategy A live!";
  updateLiveUI();
}

function updateLiveUI() {
  document.getElementById("live-br").textContent = `$${live.br.toFixed(2)}`;
  document.getElementById("live-bet").textContent = `$${Math.min(live.br, live.curBet).toFixed(2)}`;
  document.getElementById("live-spins").textContent = live.spins;
  document.getElementById("live-best").textContent = `${live.best}x`;

  if (!liveChart) {
    liveChart = new Chart(document.getElementById("live-chart"), {
      type: "line",
      data: {
        labels: live.history.map((_, i) => i),
        datasets: [{ data: live.history, borderColor: "#10b981", backgroundColor: "rgba(16,185,129,0.15)", fill: true, pointRadius: 0, borderWidth: 2, tension: 0.15 }],
      },
      options: {
        responsive: true, maintainAspectRatio: false, animation: false,
        plugins: { legend: { display: false } },
        scales: { x: { display: false }, y: { ticks: { color: "#93a4c3", font: { size: 10 } }, grid: { color: "rgba(148,163,184,0.08)" } } },
      },
    });
  } else {
    liveChart.data.labels = live.history.map((_, i) => i);
    liveChart.data.datasets[0].data = live.history;
    liveChart.update();
  }
}

function doSpins(count) {
  const m = getActiveMachine();
  const skey = document.getElementById("strat-a").value;
  const maxBetCap = skey === "paroli" ? live.baseBet * 8 : skey === "pct_bankroll" ? live.baseBet * 25 : live.baseBet * 64;
  const logEl = document.getElementById("spin-log");
  let lastTier = null, lastWager = 0, lastPayout = 0;

  for (let i = 0; i < count; i++) {
    if (live.br < 0.01) break;
    const wager = skey === "pct_bankroll"
      ? Math.min(live.br, Math.max(0.5, Math.min(maxBetCap, live.br * 0.02)))
      : Math.min(live.br, live.curBet);
    const tier = drawTier(m);
    const payout = wager * tier.m;
    live.br = Math.max(0, live.br - wager + payout);
    live.spins++;
    if (tier.m > live.best) live.best = tier.m;
    live.history.push(+live.br.toFixed(2));

    if (skey === "martingale") live.curBet = tier.m >= 1.0 ? live.baseBet : Math.min(wager * 2, maxBetCap);
    else if (skey === "paroli") {
      if (tier.m >= 1.0) { live.winStreak++; live.curBet = live.winStreak >= 3 ? (live.winStreak = 0, live.baseBet) : Math.min(wager * 2, maxBetCap); }
      else { live.winStreak = 0; live.curBet = live.baseBet; }
    } else if (skey === "pct_bankroll") {
      live.curBet = Math.max(0.5, Math.min(maxBetCap, live.br * 0.02));
    } else {
      live.curBet = live.baseBet;
    }

    lastTier = tier; lastWager = wager; lastPayout = payout;
    if (count === 1 || tier.m >= 2.0 || i === count - 1) {
      const row = document.createElement("div");
      row.className = tier.bonus ? "log-bonus" : tier.m >= 1 ? "log-win" : "";
      row.textContent = `#${live.spins} | Bet $${wager.toFixed(2)} → ${tier.label} (${tier.m}x) | Payout $${payout.toFixed(2)} | BR $${live.br.toFixed(2)}`;
      logEl.prepend(row);
    }
  }

  // Update visual reels
  const pickSym = () => SYMBOLS[Math.floor(Math.random() * SYMBOLS.length)];
  const rEls = [0, 1, 2].map(i => document.getElementById(`reel-${i}`));
  if (lastTier) {
    let syms;
    if (lastTier.bonus) syms = ["👑", "👑", "👑"];
    else if (lastTier.m >= 6) syms = ["💎", "💎", "💎"];
    else if (lastTier.m >= 2) syms = ["7️⃣", "7️⃣", "7️⃣"];
    else if (lastTier.m >= 1) syms = ["🍒", "🍒", pickSym()];
    else syms = [pickSym(), pickSym(), pickSym()];
    if (lastTier.m === 0 && syms[0] === syms[1] && syms[1] === syms[2]) syms[2] = "🍋";
    rEls.forEach((el, idx) => { el.textContent = syms[idx]; });

    const banner = document.getElementById("spin-banner");
    if (live.br < 0.01) {
      banner.className = "spin-banner";
      banner.textContent = "BUST! Bankroll hit $0.00 — Reset to play again.";
    } else if (lastTier.bonus) {
      banner.className = "spin-banner bonus";
      banner.textContent = `BONUS HIT! ${lastTier.label} (${lastTier.m}x) → Won $${lastPayout.toFixed(2)}!`;
    } else if (lastTier.m >= 1) {
      banner.className = "spin-banner win";
      banner.textContent = `${lastTier.label} (${lastTier.m}x) → Won $${lastPayout.toFixed(2)} on $${lastWager.toFixed(2)} bet`;
    } else {
      banner.className = "spin-banner";
      banner.textContent = `${lastTier.label} (${lastTier.m}x) — Next bet: $${Math.min(live.br, live.curBet).toFixed(2)}`;
    }
  }
  updateLiveUI();
}

// --- Init ---
function init() {
  const pillsEl = document.getElementById("machine-pills");
  const allMachineKeys = [...Object.keys(PRESET_MACHINES), "custom"];
  allMachineKeys.forEach(k => {
    const btn = document.createElement("button");
    btn.className = "pill" + (k === activeMachineKey ? " active" : "");
    btn.textContent = k === "custom" ? "Custom RTP / Vol" : PRESET_MACHINES[k].shortName;
    btn.addEventListener("click", () => {
      activeMachineKey = k;
      document.querySelectorAll(".pill").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById("custom-sliders").classList.toggle("hidden", k !== "custom");
      renderMachineMeta();
      runAllSixBenchmark();
    });
    pillsEl.appendChild(btn);
  });

  const selA = document.getElementById("strat-a");
  const selB = document.getElementById("strat-b");
  STRATEGIES.forEach(s => {
    selA.add(new Option(s.name, s.key));
    selB.add(new Option(s.name, s.key));
  });
  selA.value = "flat";
  selB.value = "martingale";

  document.getElementById("custom-rtp").addEventListener("input", e => {
    document.getElementById("custom-rtp-val").textContent = `${Number(e.target.value).toFixed(1)}%`;
    renderMachineMeta();
  });
  document.getElementById("custom-vol").addEventListener("input", e => {
    document.getElementById("custom-vol-val").textContent = `${Number(e.target.value).toFixed(1)} / 10`;
    renderMachineMeta();
  });

  document.getElementById("run-btn").addEventListener("click", runHeadToHeadOnly);
  document.getElementById("run-all-btn").addEventListener("click", runAllSixBenchmark);
  document.getElementById("spin-1").addEventListener("click", () => doSpins(1));
  document.getElementById("spin-25").addEventListener("click", () => doSpins(25));
  document.getElementById("spin-100").addEventListener("click", () => doSpins(100));
  document.getElementById("spin-reset").addEventListener("click", resetLive);

  renderMachineMeta();
  resetLive();
  runAllSixBenchmark();
}

document.addEventListener("DOMContentLoaded", init);
