"""CLI benchmark runner for slot-strategy-sim."""

from __future__ import annotations

import argparse
import json
from sim.engine import SimulationConfig, run_benchmark_matrix


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Monte Carlo slot strategy benchmarks.")
    parser.add_argument("--sessions", type=int, default=10_000)
    parser.add_argument("--bankroll", type=float, default=500.0)
    parser.add_argument("--bet", type=float, default=2.0)
    parser.add_argument("--spins", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--json", dest="json_out", type=str, default="")
    args = parser.parse_args()

    cfg = SimulationConfig(
        starting_bankroll=args.bankroll,
        base_bet=args.bet,
        max_spins=args.spins,
        num_sessions=args.sessions,
        seed=args.seed,
    )
    results = run_benchmark_matrix(cfg)

    header = (
        f"| Machine | Strategy | Ruin % | Profit % | Mean $ | Median $ | P90 $ | P99 $ | "
        f"Avg Spins | Max DD % | Skew | Realized RTP |"
    )
    sep = "|" + "---|" * 12
    print(header)
    print(sep)
    for r in results:
        print(
            f"| {r.machine_key} | {r.strategy_key} | {r.ruin_probability*100:.2f}% | "
            f"{r.profit_probability*100:.2f}% | ${r.mean_ending_bankroll:.2f} | "
            f"${r.median_ending_bankroll:.2f} | ${r.p90_ending_bankroll:.2f} | "
            f"${r.p99_ending_bankroll:.2f} | {r.mean_spins:.1f} | "
            f"{r.mean_max_drawdown_pct*100:.1f}% | {r.ending_skewness:.2f} | "
            f"{r.realized_rtp*100:.2f}% |"
        )

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump([r.to_dict() for r in results], f, indent=2)


if __name__ == "__main__":
    main()
