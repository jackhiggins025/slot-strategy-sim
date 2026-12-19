"""Vectorized NumPy Monte Carlo simulation engine for slot betting strategies."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import numpy as np

from sim.machines import SlotMachine, MACHINES
from sim.strategies import StrategySpec, STRATEGIES, get_strategy


@dataclass(frozen=True)
class SimulationConfig:
    starting_bankroll: float = 500.0
    base_bet: float = 2.0
    max_spins: int = 500
    num_sessions: int = 10_000
    seed: int = 42

    def __post_init__(self) -> None:
        if self.starting_bankroll <= 0:
            raise ValueError("starting_bankroll must be positive")
        if self.base_bet <= 0:
            raise ValueError("base_bet must be positive")
        if self.base_bet > self.starting_bankroll:
            raise ValueError("base_bet cannot exceed starting_bankroll")
        if self.max_spins < 1:
            raise ValueError("max_spins must be >= 1")
        if self.num_sessions < 1:
            raise ValueError("num_sessions must be >= 1")


@dataclass(frozen=True)
class SimulationSummary:
    machine_key: str
    machine_name: str
    strategy_key: str
    strategy_name: str
    num_sessions: int
    starting_bankroll: float
    base_bet: float
    max_spins: int
    theoretical_rtp: float
    realized_rtp: float
    ruin_probability: float
    profit_probability: float
    double_up_probability: float
    mean_ending_bankroll: float
    median_ending_bankroll: float
    p10_ending_bankroll: float
    p25_ending_bankroll: float
    p75_ending_bankroll: float
    p90_ending_bankroll: float
    p99_ending_bankroll: float
    ending_std_dev: float
    ending_variance: float
    ending_skewness: float
    mean_spins: float
    median_spins: float
    mean_max_drawdown_pct: float
    p95_max_drawdown_pct: float
    mean_total_wagered: float

    def to_dict(self) -> dict:
        return asdict(self)


def _sample_skewness(x: np.ndarray) -> float:
    sd = float(np.std(x, ddof=0))
    if sd < 1e-12:
        return 0.0
    mu = float(np.mean(x))
    return float(np.mean(((x - mu) / sd) ** 3))


def run_simulation(
    machine: SlotMachine,
    strategy: str | StrategySpec,
    config: SimulationConfig | None = None,
    record_trajectories: int = 0,
) -> tuple[SimulationSummary, np.ndarray | None]:
    """Run vectorized Monte Carlo sessions across all sessions simultaneously.

    Returns (SimulationSummary, optional_trajectories_array_of_shape_(record_trajectories, max_spins+1)).
    """
    cfg = config or SimulationConfig()
    spec = get_strategy(strategy) if isinstance(strategy, str) else strategy
    rng = np.random.default_rng(cfg.seed)

    n = cfg.num_sessions
    start_br = float(cfg.starting_bankroll)
    base_bet = float(cfg.base_bet)
    max_spins = cfg.max_spins
    skey = spec.key

    bankroll = np.full(n, start_br, dtype=np.float64)
    peak_bankroll = np.full(n, start_br, dtype=np.float64)
    max_drawdown = np.zeros(n, dtype=np.float64)
    spins_played = np.zeros(n, dtype=np.int32)
    total_wagered = np.zeros(n, dtype=np.float64)
    total_returned = np.zeros(n, dtype=np.float64)
    active = np.ones(n, dtype=bool)
    ruined = np.zeros(n, dtype=bool)

    # Strategy state arrays
    current_bet = np.full(n, base_bet, dtype=np.float64)
    win_streak = np.zeros(n, dtype=np.int32)
    bonuses_hit = np.zeros(n, dtype=np.int32)
    ladder_floor = np.full(n, start_br * spec.stop_loss_frac, dtype=np.float64)
    ladder_target = start_br * spec.stop_win_mult
    bonus_floor = start_br * spec.bonus_hunt_stop_loss
    max_bet_cap = base_bet * spec.max_bet_mult
    min_bet_floor = min(spec.min_bet, base_bet)

    cdf, mults, bonus_flags = machine.arrays()

    trajectories: np.ndarray | None = None
    k_rec = min(max(0, record_trajectories), n)
    if k_rec > 0:
        trajectories = np.empty((k_rec, max_spins + 1), dtype=np.float64)
        trajectories[:, 0] = start_br

    for step in range(max_spins):
        active_idx = np.flatnonzero(active)
        if active_idx.size == 0:
            if trajectories is not None:
                trajectories[:, step + 1 :] = bankroll[:k_rec, None]
            break

        br_a = bankroll[active_idx]

        # Determine wager for active sessions
        if skey == "pct_bankroll":
            wager = np.clip(br_a * spec.bankroll_pct, min_bet_floor, max_bet_cap)
            wager = np.minimum(wager, br_a)
        else:
            wager = np.minimum(current_bet[active_idx], br_a)

        # Check ruin (cannot place minimum meaningful wager)
        min_needed = min_bet_floor if skey == "pct_bankroll" else min(0.01, base_bet)
        can_spin = br_a >= min_needed
        if not np.all(can_spin):
            ruin_idx = active_idx[~can_spin]
            ruined[ruin_idx] = True
            active[ruin_idx] = False
            active_idx = active_idx[can_spin]
            if active_idx.size == 0:
                if trajectories is not None:
                    trajectories[:, step + 1 :] = bankroll[:k_rec, None]
                break
            br_a = bankroll[active_idx]
            wager = wager[can_spin]

        # Sample spin outcomes
        u = rng.random(size=active_idx.size)
        tier_idx = np.searchsorted(cdf, u, side="right")
        tier_idx = np.minimum(tier_idx, mults.size - 1)
        m = mults[tier_idx]
        is_bonus = bonus_flags[tier_idx]

        payout = wager * m
        new_br = br_a - wager + payout

        bankroll[active_idx] = new_br
        spins_played[active_idx] += 1
        total_wagered[active_idx] += wager
        total_returned[active_idx] += payout

        # Update peak & max drawdown
        pk = np.maximum(peak_bankroll[active_idx], new_br)
        peak_bankroll[active_idx] = pk
        dd = np.where(pk > 0, (pk - new_br) / pk, 0.0)
        max_drawdown[active_idx] = np.maximum(max_drawdown[active_idx], dd)

        # Check immediate ruin after spin
        just_ruined = new_br < min_needed
        if np.any(just_ruined):
            r_idx = active_idx[just_ruined]
            bankroll[r_idx] = np.maximum(bankroll[r_idx], 0.0)
            ruined[r_idx] = True
            active[r_idx] = False

        # Update strategy state for still-alive sessions
        won_spin = m >= 1.0
        if skey == "martingale":
            next_bet = np.where(won_spin, base_bet, np.minimum(wager * 2.0, max_bet_cap))
            current_bet[active_idx] = next_bet
        elif skey == "paroli":
            new_streak = np.where(won_spin, win_streak[active_idx] + 1, 0)
            reset = new_streak >= spec.paroli_max_streak
            next_bet = np.where(
                won_spin & (~reset),
                np.minimum(wager * 2.0, max_bet_cap),
                base_bet,
            )
            win_streak[active_idx] = np.where(reset, 0, new_streak)
            current_bet[active_idx] = next_bet
        elif skey == "ladder":
            # Ratchet trailing stop-loss floor upward as milestones are hit
            fl = ladder_floor[active_idx]
            fl = np.where(new_br >= start_br * 1.25, np.maximum(fl, start_br * 1.00), fl)
            fl = np.where(new_br >= start_br * 1.50, np.maximum(fl, start_br * 1.20), fl)
            fl = np.where(new_br >= start_br * 1.75, np.maximum(fl, start_br * 1.45), fl)
            ladder_floor[active_idx] = fl
            stop_now = (new_br >= ladder_target) | (new_br <= fl)
            if np.any(stop_now):
                active[active_idx[stop_now]] = False
        elif skey == "bonus_hunt":
            big_or_bonus = is_bonus | (m >= 20.0)
            b_cnt = bonuses_hit[active_idx] + big_or_bonus.astype(np.int32)
            bonuses_hit[active_idx] = b_cnt
            # Cash out if target bonuses reached AND session is in profit, OR stop-loss hit
            stop_now = ((b_cnt >= spec.bonus_hunt_target_bonuses) & (new_br > start_br)) | (
                new_br <= bonus_floor
            )
            if np.any(stop_now):
                active[active_idx[stop_now]] = False

        if trajectories is not None:
            trajectories[:, step + 1] = bankroll[:k_rec]

    tot_w = float(np.sum(total_wagered))
    tot_r = float(np.sum(total_returned))
    realized_rtp = (tot_r / tot_w) if tot_w > 0 else 0.0

    p10, p25, p50, p75, p90, p99 = np.percentile(bankroll, [10, 25, 50, 75, 90, 99])

    summary = SimulationSummary(
        machine_key=machine.key,
        machine_name=machine.name,
        strategy_key=spec.key,
        strategy_name=spec.name,
        num_sessions=n,
        starting_bankroll=start_br,
        base_bet=base_bet,
        max_spins=max_spins,
        theoretical_rtp=machine.theoretical_rtp,
        realized_rtp=realized_rtp,
        ruin_probability=float(np.mean(ruined)),
        profit_probability=float(np.mean(bankroll > start_br)),
        double_up_probability=float(np.mean(bankroll >= start_br * 2.0)),
        mean_ending_bankroll=float(np.mean(bankroll)),
        median_ending_bankroll=float(p50),
        p10_ending_bankroll=float(p10),
        p25_ending_bankroll=float(p25),
        p75_ending_bankroll=float(p75),
        p90_ending_bankroll=float(p90),
        p99_ending_bankroll=float(p99),
        ending_std_dev=float(np.std(bankroll, ddof=0)),
        ending_variance=float(np.var(bankroll, ddof=0)),
        ending_skewness=_sample_skewness(bankroll),
        mean_spins=float(np.mean(spins_played)),
        median_spins=float(np.median(spins_played)),
        mean_max_drawdown_pct=float(np.mean(max_drawdown)),
        p95_max_drawdown_pct=float(np.percentile(max_drawdown, 95)),
        mean_total_wagered=float(np.mean(total_wagered)),
    )
    return summary, trajectories


def run_benchmark_matrix(
    config: SimulationConfig | None = None,
) -> list[SimulationSummary]:
    """Run all 4 preset machines x all 6 strategies."""
    cfg = config or SimulationConfig()
    results: list[SimulationSummary] = []
    for m_idx, machine in enumerate(MACHINES.values()):
        for s_idx, spec in enumerate(STRATEGIES.values()):
            run_cfg = SimulationConfig(
                starting_bankroll=cfg.starting_bankroll,
                base_bet=cfg.base_bet,
                max_spins=cfg.max_spins,
                num_sessions=cfg.num_sessions,
                seed=cfg.seed + m_idx * 100 + s_idx,
            )
            summary, _ = run_simulation(machine, spec, run_cfg)
            results.append(summary)
    return results
