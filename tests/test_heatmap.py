"""Tests for ruin-probability heatmap and Kelly diagnostic."""

from sim.heatmap import compute_ruin_heatmap, kelly_fraction_slot


def test_kelly_is_zero_for_negative_ev_slots():
    assert kelly_fraction_slot(0.916, 3.6) == 0.0
    assert kelly_fraction_slot(0.965, 800.0) == 0.0
    assert kelly_fraction_slot(1.02, 4.0) > 0.0


def test_ruin_heatmap_dimensions_and_bankroll_monotonicity():
    cells = compute_ruin_heatmap(
        strategy_key="flat",
        target_rtp=0.95,
        bankroll_units_grid=(50, 250),
        volatility_grid=(2.0, 9.0),
        max_spins=250,
        num_sessions=600,
        seed=11,
    )
    assert len(cells) == 4
    by_key = {(c.volatility, c.bankroll_units): c for c in cells}
    # At high volatility (9.0), 250-unit bankroll must have lower ruin than 50-unit bankroll
    assert by_key[(9.0, 250)].ruin_probability <= by_key[(9.0, 50)].ruin_probability
    # Higher volatility at 50 units increases ruin risk vs low volatility
    assert by_key[(9.0, 50)].ruin_probability >= by_key[(2.0, 50)].ruin_probability
