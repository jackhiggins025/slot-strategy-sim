# Slot Machine Betting Strategy Simulator

A quantitative Monte Carlo simulation engine (Python + NumPy) and interactive browser lab (`docs/` + Chart.js) that pits **6 betting strategies** against **4 regulator-anchored slot machine archetypes** (plus a custom RTP/volatility generator).

## Live Interactive Simulator (GitHub Pages)
Once GitHub Pages is enabled on `main` (via `.github/workflows/pages.yml`), open:
**`https://jackhiggins025.github.io/slot-strategy-sim/`**

Features:
- Head-to-head strategy comparator with P10/P50/P90 bankroll curves & ending-bankroll histograms
- Full 6-strategy ruin-rate & profit-rate comparison matrix
- Custom RTP (85%–98.5%) & Volatility (1–10) paytable generator
- Live **"Spin & Test"** 3-reel mode with real-time strategy bet sizing

---

## Empirical RTP Anchors & Model Transparency
Machine RTP presets are grounded in real statutory gaming commission filings, while individual multiplier tiers/hit frequencies are **mathematical paytable models** calibrated so `E[Multiplier] == RTP` to `1e-9`:

| Preset | RTP | Volatility | Real Regulator RTP Anchor |
|---|---|---|---|
| **Low-Vol Penny** (*CT Floor Classic*) | **91.60%** | Low (SD ~1.9x, max 100x) | CT DCP Foxwoods & Mohegan Sun 2024–25 land-based slot average (91.58%–91.60%, `data.ct.gov/d/i6ts-ib7c`, $451.83B cumulative handle) |
| **Medium-Vol Classic** (*PA Online 3-Reel*) | **94.78%** | Medium (SD ~4.8x, max 500x) | Pennsylvania Gaming Control Board FY2025–26 Interactive Slots realized payout ($110.04B won on $116.11B wagered) |
| **High-Vol Bonus Hunter** (*96% Feature Chaser*) | **96.00%** | High (SD ~11.5x, max 2,500x) | Standard regulated online video-slot RTP tier (mathematical bonus-heavy model) |
| **Megaways Ultra-Vol** (*10,000x Tail*) | **96.50%** | Ultra (SD ~28x+, max 10,000x) | High-tier online RTP benchmark (cf. CT DCP online casino 96.53% blended payout, `data.ct.gov/d/imqd-at3c`) |

---

## Key Verified Monte Carlo Findings (10,000 Sessions × 500 Spins, $500 Bankroll, $2 Base Bet)

Run with `python -m sim.cli --sessions 10000 --bankroll 500 --bet 2 --spins 500 --seed 42`:

| Machine | Strategy | Ruin % | Profit % | Mean $ | Median $ | P90 $ | P99 $ | Avg Spins | Max DD % | Skew |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Low-Vol Penny (91.60%)** | Flat Bet | 0.00% | 28.27% | $418.16 | $390.00 | $651.10 | $925.00 | 500.0 | 38.6% | 0.85 |
| Low-Vol Penny | Martingale | **93.62%** | 5.92% | $284.26 | $0.00 | $0.00 | $8,094.44 | 114.0 | 97.9% | 7.59 |
| Low-Vol Penny | Paroli | 2.34% | 26.19% | $385.03 | $331.00 | $746.00 | $1,279.05 | 499.0 | 54.4% | 1.34 |
| Low-Vol Penny | Ladder Stop | 0.00% | 25.52% | $420.58 | $384.00 | $640.00 | $956.02 | 468.1 | 36.0% | 1.11 |
| Low-Vol Penny | Bankroll-% (2%) | 0.82% | 8.46% | $227.59 | $82.24 | $432.84 | $2,907.51 | 499.8 | 87.1% | 8.86 |
| Low-Vol Penny | Bonus-Hunt | 0.00% | **63.16%** | $458.73 | $514.00 | $634.00 | $698.00 | 249.1 | 25.4% | -0.46 |
| **Med-Vol Classic (94.78%)** | Flat Bet | 1.76% | 31.36% | $446.05 | $365.00 | $853.00 | $1,687.01 | 499.3 | 51.5% | 1.81 |
| Med-Vol Classic | Martingale | **97.21%** | 2.73% | $400.63 | $0.00 | $0.00 | $12,445.04 | 54.4 | 99.1% | 18.58 |
| Med-Vol Classic | Bonus-Hunt | 0.00% | **64.90%** | $483.64 | $529.00 | $710.00 | $1,434.01 | 212.5 | 31.0% | 1.29 |
| **High-Vol Bonus (96.00%)** | Flat Bet | 19.68% | 30.45% | $462.62 | $262.40 | $993.46 | $3,946.56 | 483.5 | 68.2% | 4.19 |
| High-Vol Bonus | Martingale | **98.55%** | 1.42% | $418.31 | $0.00 | $0.00 | $10,226.48 | 31.9 | 99.5% | 28.11 |
| High-Vol Bonus | Ladder Stop | 0.00% | 24.36% | $480.98 | $249.60 | $1,004.62 | $2,527.41 | 278.5 | 43.7% | 5.24 |
| **Megaways Ultra-Vol (96.50%)** | Flat Bet | 46.23% | 23.55% | $468.14 | $43.00 | $986.26 | $4,733.66 | 445.4 | 81.6% | 9.62 |
| Megaways Ultra-Vol | Martingale | **99.20%** | 0.80% | $441.13 | $0.00 | $0.00 | $0.00 | 22.7 | 99.7% | 27.80 |
| Megaways Ultra-Vol | Bonus-Hunt | 0.00% | 45.94% | $469.33 | $199.80 | $652.00 | $4,224.27 | 155.9 | 40.7% | 17.17 |

### Three Core Quantitative Takeaways
1. **Martingale is catastrophic on slots**: Because slot hit frequencies (18%–42%) are far lower than even-money table games, Martingale hits **93.6%–99.2% ruin** and collapses average time-on-device from ~480 spins down to **23–114 spins**.
2. **The Optional Stopping Illusion (Bonus-Hunt)**: Quitting immediately after a bonus puts you ahead creates a **62%–65% winning-session rate** on Low/Med/High-Vol machines (median > $500), yet **mean ending bankroll remains strictly below $500** ($458–$488) because losing sessions drop all the way to the 40% stop-loss floor.
3. **Volatility vs. Median Tradeoff**: Moving from Low-Vol Penny (91.6% RTP) to Megaways Ultra-Vol (96.5% RTP) raises *mean* ending bankroll on Flat Bet ($418.16 → $468.14) and P99 ($925 → $4,734), while *crashing* the median ending bankroll ($390.00 → $43.00) and pushing ruin from 0% to 46.23%.

---

## Quickstart (Local Python)
```bash
pip install -e ".[dev]"
pytest -v
python -m sim.cli --sessions 10000 --bankroll 500 --bet 2 --spins 500
```
