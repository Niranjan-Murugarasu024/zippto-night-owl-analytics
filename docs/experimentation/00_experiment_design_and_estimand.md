# 00. Experiment Design & Estimand

- **Treatment**: `free_delivery` (`n = 21,098`) | **Control**: `control` (`n = 20,902`) | **Total**: `42,000` assigned users.
- **Analysis Unit**: Individual assigned customer (`customer_id`).
- **Estimand**: Intention-to-Treat (ITT) average treatment effect across all 42,000 assigned users, retaining zero-order users.
- **Observation Window**: Post-assignment `W9`–`W16` (`2026-09-28 00:00:00+05:30` to `2026-11-22 23:59:59+05:30`); Night is `00:00–03:59 IST`, Day is `04:00–23:59 IST`.
- **Reproducibility**: `python -m src.experiment_analysis.run_stage5 --root E:\Accio` (`seed = 42`, `10,000` bootstrap & permutation replications).
