# 03. Primary Statistical Analysis

- **Primary Metric**: Post-assignment night delivered orders per assigned user.
- **Treatment (`free_delivery`, `21,098`)**: `0.7467` (`15,754` night orders).
- **Control (`control`, `20,902`)**: `0.6501` (`13,589` night orders).
- **ATE**: `+0.0966` (95% Bootstrap CI `[+0.0671, +0.1265]`, `+14.85%` relative lift, 95% CI `[+10.13%, +19.88%]`).
- **Tests**: Welch's `t = 6.39`, `p < 0.001` (`1.66e-10`); 10,000-rep user permutation `p < 0.001` (`9.999e-05`).
- **Conclusion**: Strong statistical evidence that free delivery increased late-night order frequency.
