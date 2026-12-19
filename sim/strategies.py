"""Slot machine betting strategies for vectorized Monte Carlo simulation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StrategySpec:
    """Metadata and default parameters for a betting strategy."""

    key: str
    name: str
    short_description: str
    # Strategy hyperparameters
    max_bet_mult: float = 64.0          # Cap for progression strategies (Martingale/Paroli)
    paroli_max_streak: int = 3          # Max consecutive doublings in Reverse Martingale
    stop_win_mult: float = 2.0          # Stop-win target as multiple of starting bankroll (Ladder)
    stop_loss_frac: float = 0.50        # Initial stop-loss floor as fraction of starting bankroll
    bankroll_pct: float = 0.02          # Wager fraction for Bankroll-% Scaled
    min_bet: float = 0.50               # Floor wager for Bankroll-% Scaled
    bonus_hunt_target_bonuses: int = 1  # Number of bonus hits before cashing out (if profitable)
    bonus_hunt_stop_loss: float = 0.40  # Stop-loss floor fraction for Bonus-Hunt


STRATEGIES: dict[str, StrategySpec] = {
    "flat": StrategySpec(
        key="flat",
        name="Flat Bet",
        short_description="Constant base wager every spin until max spins or ruin.",
    ),
    "martingale": StrategySpec(
        key="martingale",
        name="Martingale",
        short_description="Double wager after every losing spin (mult < 1x), reset to base bet on win, capped at 64x base bet.",
        max_bet_mult=64.0,
    ),
    "paroli": StrategySpec(
        key="paroli",
        name="Reverse Martingale (Paroli)",
        short_description="Double wager after wins (mult >= 1x) up to a 3-win streak, then pocket gains and reset.",
        max_bet_mult=8.0,
        paroli_max_streak=3,
    ),
    "ladder": StrategySpec(
        key="ladder",
        name="Ladder Stop-Win / Stop-Loss",
        short_description="Trailing profit-lock ladder: ratchets stop-loss floor upward at +25%, +50%, +75% profit; exits at +100% or floor.",
        stop_win_mult=2.0,
        stop_loss_frac=0.50,
    ),
    "pct_bankroll": StrategySpec(
        key="pct_bankroll",
        name="Bankroll-% Scaled",
        short_description="Wager 2% of current bankroll each spin (clamped to min $0.50 / max 25x base), scaling down in drawdowns.",
        bankroll_pct=0.02,
        min_bet=0.50,
        max_bet_mult=25.0,
    ),
    "bonus_hunt": StrategySpec(
        key="bonus_hunt",
        name="Bonus-Hunt Hit-and-Run",
        short_description="Bet flat until triggering a bonus feature (or >=20x hit) and finishing ahead of start, or hitting a 40% stop-loss.",
        bonus_hunt_target_bonuses=1,
        bonus_hunt_stop_loss=0.40,
    ),
}


def get_strategy(key: str) -> StrategySpec:
    if key not in STRATEGIES:
        raise KeyError(f"Unknown strategy '{key}'. Available: {sorted(STRATEGIES)}")
    return STRATEGIES[key]
