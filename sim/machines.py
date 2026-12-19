"""Slot machine paytable models anchored to real gaming commission RTP benchmarks.

Empirical RTP anchors (real statutory filings, not invented):
- Connecticut DCP Tribal-State Compact (Foxwoods & Mohegan Sun, 1993-2025,
  data.ct.gov/d/i6ts-ib7c): 2024-2025 land-based slot payout averaged 91.58%-91.60%
  (all-time 91.75%-91.80% across $451.83B cumulative handle).
- Pennsylvania Gaming Control Board FY2025-26 Interactive Gaming Summary:
  realized online Interactive Slots payout was 94.78% ($110.04B won on $116.11B wagered).
- Connecticut DCP Online Casino (Oct 2021-Nov 2026, data.ct.gov/d/imqd-at3c):
  blended online casino payout was 96.53% across $81.89B wagered.

Individual reel/paytable multiplier distributions below are mathematical models
calibrated so E[multiplier] equals each preset's exact target RTP to floating-point
precision.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np


@dataclass(frozen=True)
class PaytableTier:
    """Single discrete outcome tier in a slot machine paytable."""

    label: str
    multiplier: float
    probability: float
    is_bonus: bool = False


@dataclass(frozen=True)
class SlotMachine:
    """Discrete-paytable slot machine with exact analytical moments."""

    key: str
    name: str
    archetype: str
    volatility_label: str
    rtp_source: str
    tiers: tuple[PaytableTier, ...]

    def __post_init__(self) -> None:
        total_p = sum(t.probability for t in self.tiers)
        if not math.isclose(total_p, 1.0, rel_tol=1e-9, abs_tol=1e-9):
            raise ValueError(f"Tier probabilities for {self.key} must sum to 1.0, got {total_p}")
        if any(t.probability < 0 for t in self.tiers):
            raise ValueError(f"Negative probability in {self.key}")
        if any(t.multiplier < 0 for t in self.tiers):
            raise ValueError(f"Negative multiplier in {self.key}")

    @property
    def theoretical_rtp(self) -> float:
        return sum(t.multiplier * t.probability for t in self.tiers)

    @property
    def house_edge(self) -> float:
        return 1.0 - self.theoretical_rtp

    @property
    def hit_frequency(self) -> float:
        return sum(t.probability for t in self.tiers if t.multiplier > 0)

    @property
    def bonus_frequency(self) -> float:
        return sum(t.probability for t in self.tiers if t.is_bonus)

    @property
    def variance(self) -> float:
        mu = self.theoretical_rtp
        return sum(t.probability * (t.multiplier - mu) ** 2 for t in self.tiers)

    @property
    def std_dev(self) -> float:
        return math.sqrt(self.variance)

    @property
    def skewness(self) -> float:
        sd = self.std_dev
        if sd == 0:
            return 0.0
        mu = self.theoretical_rtp
        m3 = sum(t.probability * (t.multiplier - mu) ** 3 for t in self.tiers)
        return m3 / (sd ** 3)

    @property
    def max_win_multiplier(self) -> float:
        return max(t.multiplier for t in self.tiers)

    def arrays(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (cdf, multipliers, is_bonus) numpy arrays for fast sampling."""
        probs = np.array([t.probability for t in self.tiers], dtype=np.float64)
        cdf = np.cumsum(probs)
        cdf[-1] = 1.0
        mults = np.array([t.multiplier for t in self.tiers], dtype=np.float64)
        bonuses = np.array([t.is_bonus for t in self.tiers], dtype=bool)
        return cdf, mults, bonuses

    def sample(
        self, rng: np.random.Generator, size: int | tuple[int, ...]
    ) -> tuple[np.ndarray, np.ndarray]:
        """Vectorized draw returning (multipliers, is_bonus_flags)."""
        cdf, mults, bonuses = self.arrays()
        u = rng.random(size=size)
        idx = np.searchsorted(cdf, u, side="right")
        idx = np.minimum(idx, len(mults) - 1)
        return mults[idx], bonuses[idx]


def _calibrate_tiers(
    target_rtp: float,
    raw_winning_tiers: list[tuple[str, float, float, bool]],
) -> tuple[PaytableTier, ...]:
    """Scale winning-tier probabilities proportionally so E[M] == target_rtp exactly."""
    raw_rtp = sum(m * p for _, m, p, _ in raw_winning_tiers)
    if raw_rtp <= 0:
        raise ValueError("Raw winning tiers must have positive expected value")
    scale = target_rtp / raw_rtp
    scaled = [(lbl, m, p * scale, b) for lbl, m, p, b in raw_winning_tiers]
    hit_p = sum(p for _, _, p, _ in scaled)
    if hit_p >= 1.0:
        raise ValueError(
            f"Calibrated hit probability {hit_p:.4f} >= 1.0 for target_rtp={target_rtp}; "
            "increase payout multipliers or reduce raw probabilities."
        )
    miss_p = 1.0 - hit_p
    tiers = [PaytableTier("Miss", 0.0, miss_p, False)]
    tiers.extend(PaytableTier(lbl, m, p, b) for lbl, m, p, b in scaled)
    return tuple(tiers)


def build_custom_machine(
    target_rtp: float = 0.95,
    volatility: float = 5.0,
    name: str | None = None,
) -> SlotMachine:
    """Build a mathematically valid slot machine for any RTP in [0.80, 0.99] and volatility in [1, 10].

    Higher volatility shifts probability mass from frequent small line hits into
    rarer, larger bonus/jackpot multipliers while holding E[M] == target_rtp exactly.
    """
    if not (0.80 <= target_rtp <= 0.99):
        raise ValueError(f"target_rtp must be in [0.80, 0.99], got {target_rtp}")
    if not (1.0 <= volatility <= 10.0):
        raise ValueError(f"volatility must be in [1.0, 10.0], got {volatility}")

    # Normalize volatility v in [0, 1]
    v = (volatility - 1.0) / 9.0
    # Top multiplier scales smoothly from 80x (v=0) to 10,000x (v=1)
    top_mult = round(80.0 * (125.0 ** v), 1)
    # Small-hit weight shrinks with volatility; tail/bonus weight grows with volatility
    raw = [
        ("Mini Line", 0.5, 0.24 * (1.0 - 0.65 * v), False),
        ("Push / Even", 1.0, 0.14 * (1.0 - 0.55 * v), False),
        ("Small Win", 2.5, 0.08 * (1.0 - 0.45 * v), False),
        ("Solid Hit", 6.0, 0.032 * (1.0 - 0.30 * v), False),
        ("Big Line", 15.0, 0.011 * (0.7 + 0.5 * v), False),
        ("Bonus Feature", round(25.0 + 35.0 * v, 1), 0.0045 * (0.6 + 0.8 * v), True),
        ("Super Bonus", round(80.0 + 270.0 * v, 1), 0.0007 * (0.4 + 1.2 * v), True),
        ("Mega Tail", top_mult, 0.000018 * (0.5 + 1.2 * v), True),
    ]
    tiers = _calibrate_tiers(target_rtp, raw)
    vol_label = (
        "Low" if volatility < 3.5 else "Medium" if volatility < 6.5 else "High" if volatility < 8.5 else "Ultra"
    )
    return SlotMachine(
        key="custom",
        name=name or f"Custom ({target_rtp * 100:.2f}% RTP, Vol {volatility:.1f}/10)",
        archetype="Custom Mathematical Model",
        volatility_label=vol_label,
        rtp_source="User-configured RTP; mathematical multi-tier paytable model",
        tiers=tiers,
    )


MACHINES: dict[str, SlotMachine] = {
    "low_vol_penny": SlotMachine(
        key="low_vol_penny",
        name="Low-Vol Penny (CT Floor Classic)",
        archetype="Low-Vol Penny",
        volatility_label="Low",
        rtp_source=(
            "RTP 91.60% anchored to CT DCP Foxwoods & Mohegan Sun 2024-25 land-based slot average "
            "(91.58%-91.60%, data.ct.gov/d/i6ts-ib7c); paytable is a mathematical model"
        ),
        tiers=_calibrate_tiers(
            0.9160,
            [
                ("Mini Line", 0.5, 0.19, False),
                ("Even Return", 1.0, 0.13, False),
                ("Small Hit", 2.0, 0.065, False),
                ("Nice Hit", 4.0, 0.025, False),
                ("Line Bonus", 10.0, 0.009, False),
                ("Mini Feature", 25.0, 0.004, True),
                ("Floor Jackpot", 100.0, 0.0008, True),
            ],
        ),
    ),
    "med_vol_classic": SlotMachine(
        key="med_vol_classic",
        name="Medium-Vol Classic (PA Online 3-Reel)",
        archetype="Medium-Vol Classic",
        volatility_label="Medium",
        rtp_source=(
            "RTP 94.78% anchored to PGCB FY2025-26 Pennsylvania Interactive Slots realized payout "
            "($110.04B won on $116.11B wagered); paytable is a mathematical model"
        ),
        tiers=_calibrate_tiers(
            0.9478,
            [
                ("Mini Line", 0.5, 0.13, False),
                ("Even Return", 1.0, 0.09, False),
                ("Small Win", 2.5, 0.052, False),
                ("Solid Win", 6.0, 0.021, False),
                ("Big Line", 15.0, 0.009, False),
                ("Free Spins Bonus", 45.0, 0.0045, True),
                ("Super Bonus", 150.0, 0.0007, True),
                ("Classic Max", 500.0, 0.00012, True),
            ],
        ),
    ),
    "high_vol_bonus": SlotMachine(
        key="high_vol_bonus",
        name="High-Vol Bonus Hunter (96% Feature Chaser)",
        archetype="High-Vol Bonus Hunter",
        volatility_label="High",
        rtp_source=(
            "RTP 96.00% standard regulated online video-slot benchmark; "
            "bonus-weighted mathematical paytable model"
        ),
        tiers=_calibrate_tiers(
            0.9600,
            [
                ("Mini Line", 0.4, 0.095, False),
                ("Even Return", 1.0, 0.062, False),
                ("Small Win", 2.5, 0.036, False),
                ("Medium Hit", 7.0, 0.015, False),
                ("Big Line", 20.0, 0.0055, False),
                ("Bonus Round", 60.0, 0.0052, True),
                ("Super Feature", 250.0, 0.00075, True),
                ("Grand Bonus", 1000.0, 0.00009, True),
                ("Max Win", 2500.0, 0.00002, True),
            ],
        ),
    ),
    "ultra_vol_megaways": SlotMachine(
        key="ultra_vol_megaways",
        name="Megaways-Style Ultra-Vol (10,000x Tail)",
        archetype="Megaways-Style Ultra-Vol",
        volatility_label="Ultra",
        rtp_source=(
            "RTP 96.50% high-tier online benchmark (cf. CT DCP online casino 96.53% blended payout, "
            "data.ct.gov/d/imqd-at3c); extreme-tail mathematical paytable model"
        ),
        tiers=_calibrate_tiers(
            0.9650,
            [
                ("Tumble Dust", 0.3, 0.085, False),
                ("Even Return", 1.0, 0.048, False),
                ("Small Cascade", 2.5, 0.028, False),
                ("Mid Cascade", 8.0, 0.011, False),
                ("Big Cascade", 25.0, 0.0038, False),
                ("Megaways Bonus", 80.0, 0.0032, True),
                ("Super Cascade", 400.0, 0.00055, True),
                ("Epic Tail", 2000.0, 0.000075, True),
                ("10,000x Max", 10000.0, 0.000012, True),
            ],
        ),
    ),
}
