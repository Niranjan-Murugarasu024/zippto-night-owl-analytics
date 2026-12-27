"""
Configuration constants for Stage 5 Experiment Analysis.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ExperimentConfig:
    treatment_label: str = "free_delivery"
    control_label: str = "control"
    alpha: float = 0.05
    smd_diagnostic_threshold: float = 0.10
    n_bootstrap: int = 10000
    n_permutations: int = 10000
    random_seed: int = 42
    expected_weeks: tuple[int, ...] = (9, 10, 11, 12, 13, 14, 15, 16)
    launch_date_str: str = "2026-09-28"
