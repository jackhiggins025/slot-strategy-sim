"""Pytest suite for slot-strategy-sim."""

import math
import numpy as np
import pytest

from sim.machines import MACHINES, build_custom_machine
from sim.strategies import STRATEGIES, get_strategy
from sim.engine import SimulationConfig, run_simulation, run_benchmark_matrix


def test_all_preset_machines_exact_rtp_and_probabilities():
    expected_rtps = {
        "low_vol_penny": 0.9160,
        "med_vol_classic": 0.9478,
        "high_vol_bonus": 0.9600,
        "ultra_vol_megaways": 0.9650,
    }
    for key, expected in expected_rtps.items():
        m = MACHINES[key]
        assert math.isclose(sum(t.probability for t in m.tiers), 1.0, abs_tol=1e-9)
        assert math.isclose(m.theoretical_rtp, expected, abs_tol=1e-9)
        assert 0.0 < m.hit_frequency < 1.0
        assert m.std_dev > 0.0
        assert m.skewness > 0.0

    # Volatility ordering: low < med < high < ultra
    assert MACHINES["low_vol_penny"].std_dev < MACHINES["med_vol_classic"].std_dev
    assert MACHINES["med_vol_classic"].std_dev < MACHINES["high_vol_bonus"].std_dev
    assert MACHINES["high_vol_bonus"].std_dev < MACHINES["ultra_vol_megaways"].std_dev


@pytest.mark.parametrize("target_rtp", [0.85, 0.92, 0.96, 0.985])
@pytest.mark.parametrize("vol", [1.0, 5.0, 10.0])
def test_custom_machine_calibration(target_rtp: float, vol: float):
    m = build_custom_machine(target_rtp=target_rtp, volatility=vol)
    assert math.isclose(sum(t.probability for t in m.tiers), 1.0, abs_tol=1e-9)
    assert math.isclose(m.theoretical_rtp, target_rtp, abs_tol=1e-9)


def test_custom_machine_volatility_monotonicity():
    low = build_custom_machine(target_rtp=0.95, volatility=1.0)
    mid = build_custom_machine(target_rtp=0.95, volatility=5.5)
    high = build_custom_machine(target_rtp=0.95, volatility=10.0)
    assert low.std_dev < mid.std_dev < high.std_dev


def test_monte_carlo_realized_rtp_converges_to_theoretical():
    machine = MACHINES["low_vol_penny"]
    cfg = SimulationConfig(
        starting_bankroll=1000.0,
        base_bet=1.0,
        max_spins=500,
        num_sessions=4_000,
        seed=123,
    )
    summary, _ = run_simulation(machine, "flat", cfg)
    # 2,000,000 total spins on low-vol machine -> realized RTP should be within 0.5% of theoretical
    assert abs(summary.realized_rtp - machine.theoretical_rtp) < 0.005


def test_all_strategies_run_and_satisfy_invariants():
    machine = MACHINES["med_vol_classic"]
    cfg = SimulationConfig(
        starting_bankroll=500.0,
        base_bet=2.0,
        max_spins=300,
        num_sessions=1_000,
        seed=7,
    )
    for key in STRATEGIES:
        summary, traj = run_simulation(machine, key, cfg, record_trajectories=5)
        assert traj is not None and traj.shape == (5, 301)
        assert 0.0 <= summary.ruin_probability <= 1.0
        assert 0.0 <= summary.profit_probability <= 1.0
        assert 0.0 <= summary.double_up_probability <= 1.0
        assert summary.p10_ending_bankroll <= summary.p25_ending_bankroll
        assert summary.p25_ending_bankroll <= summary.median_ending_bankroll
        assert summary.median_ending_bankroll <= summary.p75_ending_bankroll
        assert summary.p75_ending_bankroll <= summary.p90_ending_bankroll
        assert summary.p90_ending_bankroll <= summary.p99_ending_bankroll
        assert 0.0 <= summary.mean_max_drawdown_pct <= 1.0
        assert 1.0 <= summary.mean_spins <= cfg.max_spins


def test_martingale_increases_ruin_and_wager_vs_flat():
    machine = MACHINES["med_vol_classic"]
    cfg = SimulationConfig(
        starting_bankroll=300.0,
        base_bet=2.0,
        max_spins=400,
        num_sessions=3_000,
        seed=99,
    )
    flat_s, _ = run_simulation(machine, "flat", cfg)
    mart_s, _ = run_simulation(machine, "martingale", cfg)
    assert mart_s.ruin_probability > flat_s.ruin_probability
    assert mart_s.mean_total_wagered > flat_s.mean_total_wagered


def test_ladder_and_bonus_hunt_shorten_time_on_device():
    machine = MACHINES["high_vol_bonus"]
    cfg = SimulationConfig(
        starting_bankroll=500.0,
        base_bet=2.0,
        max_spins=500,
        num_sessions=2_000,
        seed=21,
    )
    flat_s, _ = run_simulation(machine, "flat", cfg)
    ladder_s, _ = run_simulation(machine, "ladder", cfg)
    bonus_s, _ = run_simulation(machine, "bonus_hunt", cfg)
    assert ladder_s.mean_spins < flat_s.mean_spins
    assert bonus_s.mean_spins < flat_s.mean_spins


def test_determinism_with_same_seed():
    cfg = SimulationConfig(starting_bankroll=500.0, base_bet=2.0, max_spins=200, num_sessions=500, seed=777)
    s1, t1 = run_simulation(MACHINES["high_vol_bonus"], "paroli", cfg, record_trajectories=3)
    s2, t2 = run_simulation(MACHINES["high_vol_bonus"], "paroli", cfg, record_trajectories=3)
    assert s1 == s2
    assert t1 is not None and t2 is not None and np.array_equal(t1, t2)


def test_invalid_inputs_raise():
    with pytest.raises(ValueError):
        build_custom_machine(target_rtp=1.05, volatility=5.0)
    with pytest.raises(ValueError):
        SimulationConfig(starting_bankroll=10.0, base_bet=20.0)
    with pytest.raises(KeyError):
        get_strategy("nonexistent")


def test_benchmark_matrix_size():
    cfg = SimulationConfig(starting_bankroll=200.0, base_bet=2.0, max_spins=50, num_sessions=100, seed=1)
    res = run_benchmark_matrix(cfg)
    assert len(res) == len(MACHINES) * len(STRATEGIES)
