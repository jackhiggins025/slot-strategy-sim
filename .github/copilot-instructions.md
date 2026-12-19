# GitHub Copilot Instructions — slot-strategy-sim

## Project Overview
`slot-strategy-sim` is a quantitative Monte Carlo slot machine betting strategy simulator with:
- A vectorized NumPy Python engine (`sim/machines.py`, `sim/strategies.py`, `sim/engine.py`, `sim/cli.py`)
- A pytest test suite (`tests/test_engine.py`)
- A zero-build, static interactive web simulator in `docs/` (`index.html`, `styles.css`, `app.js`) deployed via GitHub Pages.

## Mathematical & Data Integrity Rules
1. **Exact RTP Calibration**: Every `SlotMachine` preset and custom paytable must satisfy `sum(t.probability for t in tiers) == 1.0` and `sum(t.multiplier * t.probability) == target_rtp` within `1e-9`.
2. **Real Citations Only**: Empirical RTP anchors come from Connecticut DCP (`data.ct.gov/d/i6ts-ib7c`, `imqd-at3c`) and PGCB FY2025-26 Interactive Slots. Never fabricate par-sheet citations; clearly label multiplier distributions as mathematical models.
3. **Vectorized Simulation**: Keep `sim/engine.py` vectorized across sessions in NumPy so 10,000-session benchmarks run in < 1 second per machine/strategy pair.
4. **Python / Web Parity**: When adding a new strategy or machine preset, keep parameters and logic consistent between `sim/` and `docs/app.js`.

## Verification Commands
- Run tests: `pytest -v`
- Run 10k benchmark: `python -m sim.cli --sessions 10000 --bankroll 500 --bet 2 --spins 500`
