"""Quantitative Slot Machine Betting Strategy Simulator."""

from sim.machines import MACHINES, PaytableTier, SlotMachine, build_custom_machine
from sim.strategies import STRATEGIES, StrategySpec, get_strategy
from sim.engine import SimulationConfig, SimulationSummary, run_simulation, run_benchmark_matrix

__all__ = [
    "MACHINES",
    "PaytableTier",
    "SlotMachine",
    "build_custom_machine",
    "STRATEGIES",
    "StrategySpec",
    "get_strategy",
    "SimulationConfig",
    "SimulationSummary",
    "run_simulation",
    "run_benchmark_matrix",
]
