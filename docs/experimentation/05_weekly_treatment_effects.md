# 05. Weekly Treatment Effects (Exploratory, W9–W16)

From `weekly_experiment_results.csv` and `weekly_interaction_results.csv`:
- **W9**: `+0.0290` (`+36.57%`) -> **W10**: `+0.0214` (`+27.19%`) -> **W11–W15**: `+0.0061` to `+0.0114` (`+7.47%` to `+14.42%`) -> **W16**: `-0.00002` (`-0.03%`, 95% CI `[-0.0063, +0.0063]`).
- User-clustered OLS `treatment * week` joint Wald test: `chi2 = 67.26`, `df = 7`, `p < 0.001` (`42,000` user clusters).
- **Interpretation**: Exploratory evidence shows the treatment effect attenuated over the 8-week window, though observational decay cannot by itself isolate novelty vs. seasonality or saturation.
