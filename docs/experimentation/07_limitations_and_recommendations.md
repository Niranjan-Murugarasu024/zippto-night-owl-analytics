# 07. Limitations & Recommendations

- **Limitations**: Fixed store-night costs (`₹2,060,800`) are store-night grain and cannot be randomized at user level; `W9`–`W16` attenuation is exploratory; `statsmodels` was not installed so clustered OLS was implemented directly in `numpy`/`scipy`.
- **Recommendation**: Do **not** roll out unconditional free delivery at night under current unit economics — it increases order volume (`+14.85%`) primarily through repeat ordering while eroding variable contribution margin (`-₹268,664` night variable CM) on top of fixed store-night losses (`-₹714,893` portfolio night operational CM).
