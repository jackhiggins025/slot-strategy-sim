"""Ruin-probability heatmap and negative-EV Kelly diagnostic across bankroll ratios & volatility."""

from __future__ import annotations

from dataclasses import dataclass
from sim.machines import build_custom_machine
from sim.engine import SimulationConfig, run_simulation


@dataclass(frozen=True)
class HeatmapCell:
    bankroll_units: int
    volatility: float
    ruin_probability: float
    mean_spins: float
    median_ending_ratio: float


def kelly_fraction_slot(theoretical_rtp: float, variance: float) -> float:
    """Continuous-approximation Kelly fraction f* = edge / variance, clamped at 0 for negative-EV games.

    For any slot machine with RTP < 1.0, edge = RTP - 1 < 0, so the optimal growth-rate
    Kelly fraction is strictly 0.0 (no positive bet size maximizes log-wealth).
    """
    edge = theoretical_rtp - 1.0
    if edge <= 0.0 or variance <= 0.0:
        return 0.0
    return edge / variance


def compute_ruin_heatmap(
    strategy_key: str = "flat",
    target_rtp: float = 0.95,
    bankroll_units_grid: tuple[int, ...] = (50, 100, 250, 500),
    volatility_grid: tuple[float, ...] = (2.0, 5.0, 8.0, 10.0),
    max_spins: int = 500,
    num_sessions: int = 1_500,
    seed: int = 42,
) -> list[HeatmapCell]:
    """Generate a (bankroll_units x volatility) ruin & time-on-device heatmap."""
    cells: list[HeatmapCell] = []
    base_bet = 1.0
    for v_idx, vol in enumerate(volatility_grid):
        machine = build_custom_machine(target_rtp=target_rtp, volatility=vol)
        for u_idx, units in enumerate(bankroll_units_grid):
            cfg = SimulationConfig(
                starting_bankroll=float(units) * base_bet,
                base_bet=base_bet,
                max_spins=max_spins,
                num_sessions=num_sessions,
                seed=seed + v_idx * 50 + u_idx,
            )
            summary, _ = run_simulation(machine, strategy_key, cfg)
            cells.append(
                HeatmapCell(
                    bankroll_units=units,
                    volatility=vol,
                    ruin_probability=summary.ruin_probability,
                    mean_spins=summary.mean_spins,
                    median_ending_ratio=summary.median_ending_bankroll / cfg.starting_bankroll,
                )
            )
    return cells
