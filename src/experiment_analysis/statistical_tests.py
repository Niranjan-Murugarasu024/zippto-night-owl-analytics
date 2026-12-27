"""
Core statistical inference primitives for Stage 5 Experiment Analysis.

All resampling and permutation procedures operate at the randomized user level
(never treating repeated orders or user-weeks as independent observations).
"""

from typing import Any, Dict, List, Sequence, Tuple
import numpy as np
import pandas as pd
from scipy import stats


_MIN_PVAL = float(np.finfo(float).tiny)


def safe_pvalue(p: float) -> float:
    """Never report exact zero p-value; floor at machine float tiny."""
    if not np.isfinite(p):
        return 1.0
    return float(max(p, _MIN_PVAL))


def format_pvalue(p: float) -> str:
    if p < 0.001:
        return "p < 0.001"
    return f"p = {p:.4f}"


def welch_ttest(treat: np.ndarray, ctrl: np.ndarray) -> Dict[str, Any]:
    """Two-sided Welch's t-test with Satterthwaite 95% CI."""
    t = np.asarray(treat, dtype=float)
    c = np.asarray(ctrl, dtype=float)
    m_t = float(np.mean(t))
    m_c = float(np.mean(c))
    diff = m_t - m_c
    rel_lift = float((m_t / m_c - 1.0) * 100.0) if m_c != 0.0 else 0.0

    v_t = float(np.var(t, ddof=1))
    v_c = float(np.var(c, ddof=1))
    n_t, n_c = len(t), len(c)
    se = float(np.sqrt(v_t / n_t + v_c / n_c))

    if se == 0.0:
        return {
            "treat_mean": m_t, "control_mean": m_c, "ate": diff, "rel_lift_pct": rel_lift,
            "se": 0.0, "ci_low": diff, "ci_high": diff, "t_stat": 0.0, "p_value": 1.0,
        }

    t_stat, p_val = stats.ttest_ind(t, c, equal_var=False)
    num = (v_t / n_t + v_c / n_c) ** 2
    den = ((v_t / n_t) ** 2) / max(n_t - 1, 1) + ((v_c / n_c) ** 2) / max(n_c - 1, 1)
    df = num / den if den > 0 else max(n_t + n_c - 2, 1)
    t_crit = float(stats.t.ppf(0.975, df=df))

    return {
        "treat_mean": m_t,
        "control_mean": m_c,
        "ate": diff,
        "rel_lift_pct": rel_lift,
        "se": se,
        "ci_low": diff - t_crit * se,
        "ci_high": diff + t_crit * se,
        "t_stat": float(t_stat),
        "p_value": safe_pvalue(float(p_val)),
    }


def two_proportion_ztest(x1: int, n1: int, x2: int, n2: int) -> Dict[str, Any]:
    """Two-sided pooled-SE two-proportion z-test with unpooled Wald 95% CI."""
    p1 = x1 / n1 if n1 > 0 else 0.0
    p2 = x2 / n2 if n2 > 0 else 0.0
    diff = p1 - p2
    rel_lift = ((p1 / p2) - 1.0) * 100.0 if p2 > 0 else 0.0

    p_pool = (x1 + x2) / (n1 + n2) if (n1 + n2) > 0 else 0.0
    se_pool = float(np.sqrt(p_pool * (1.0 - p_pool) * (1.0 / max(n1, 1) + 1.0 / max(n2, 1))))
    z_stat = diff / se_pool if se_pool > 0 else 0.0
    p_val = float(2.0 * (1.0 - stats.norm.cdf(abs(z_stat)))) if se_pool > 0 else 1.0

    se_unpooled = float(np.sqrt(p1 * (1.0 - p1) / max(n1, 1) + p2 * (1.0 - p2) / max(n2, 1)))
    return {
        "treat_rate": float(p1),
        "control_rate": float(p2),
        "ate": float(diff),
        "rel_lift_pct": float(rel_lift),
        "ci_low": float(diff - 1.96 * se_unpooled),
        "ci_high": float(diff + 1.96 * se_unpooled),
        "z_stat": float(z_stat),
        "p_value": safe_pvalue(p_val),
    }


def user_bootstrap_ci(
    treat: np.ndarray,
    ctrl: np.ndarray,
    n_boot: int = 10000,
    seed: int = 42,
    chunk_size: int = 500,
) -> Dict[str, float]:
    """
    Deterministic user-level percentile bootstrap 95% CI for both absolute ATE
    and relative lift (recalculated within every bootstrap sample).
    """
    t = np.asarray(treat, dtype=float)
    c = np.asarray(ctrl, dtype=float)
    n_t, n_c = len(t), len(c)
    rng = np.random.default_rng(seed)

    abs_diffs = np.empty(n_boot, dtype=float)
    rel_lifts = np.empty(n_boot, dtype=float)

    for start in range(0, n_boot, chunk_size):
        k = min(chunk_size, n_boot - start)
        idx_t = rng.integers(0, n_t, size=(k, n_t))
        idx_c = rng.integers(0, n_c, size=(k, n_c))
        bt_means = t[idx_t].mean(axis=1)
        bc_means = c[idx_c].mean(axis=1)
        abs_diffs[start:start + k] = bt_means - bc_means
        with np.errstate(divide="ignore", invalid="ignore"):
            rel = np.where(bc_means != 0.0, (bt_means / bc_means - 1.0) * 100.0, 0.0)
        rel_lifts[start:start + k] = rel

    abs_low, abs_high = np.percentile(abs_diffs, [2.5, 97.5])
    rel_low, rel_high = np.percentile(rel_lifts, [2.5, 97.5])
    return {
        "boot_se": float(np.std(abs_diffs, ddof=1)),
        "abs_ci_low": float(abs_low),
        "abs_ci_high": float(abs_high),
        "rel_ci_low": float(rel_low),
        "rel_ci_high": float(rel_high),
    }


def user_permutation_test(
    treat: np.ndarray,
    ctrl: np.ndarray,
    n_perm: int = 10000,
    seed: int = 42,
) -> float:
    """
    Two-sided user-level randomization/permutation test preserving exact group sizes.
    """
    t = np.asarray(treat, dtype=float)
    c = np.asarray(ctrl, dtype=float)
    n_t = len(t)
    pooled = np.concatenate([t, c])
    n_total = len(pooled)
    total_sum = float(pooled.sum())
    obs_diff = abs(float(t.mean()) - float(c.mean()))

    rng = np.random.default_rng(seed)
    exceed = 0
    for _ in range(n_perm):
        perm_t_idx = rng.choice(n_total, size=n_t, replace=False)
        t_sum = float(pooled[perm_t_idx].sum())
        c_sum = total_sum - t_sum
        diff = abs((t_sum / n_t) - (c_sum / (n_total - n_t)))
        if diff >= obs_diff - 1e-12:
            exceed += 1

    p_val = (exceed + 1) / (n_perm + 1)
    return safe_pvalue(float(p_val))


def user_clustered_ratio_bootstrap(
    t_num: np.ndarray,
    t_den: np.ndarray,
    c_num: np.ndarray,
    c_den: np.ndarray,
    n_boot: int = 10000,
    seed: int = 42,
    chunk_size: int = 500,
) -> Dict[str, Any]:
    """
    User-clustered bootstrap for order-level ratio metrics (e.g., AOV, CM/order).
    Resamples assigned users and recomputes ratio(sum(num)/sum(den)) in each replicate.
    """
    tn = np.asarray(t_num, dtype=float)
    td = np.asarray(t_den, dtype=float)
    cn = np.asarray(c_num, dtype=float)
    cd = np.asarray(c_den, dtype=float)

    m_t = float(tn.sum() / td.sum()) if td.sum() > 0 else 0.0
    m_c = float(cn.sum() / cd.sum()) if cd.sum() > 0 else 0.0
    diff = m_t - m_c
    rel_lift = ((m_t / m_c) - 1.0) * 100.0 if m_c != 0.0 else 0.0

    n_t, n_c = len(tn), len(cn)
    rng = np.random.default_rng(seed)
    boot_diffs = np.empty(n_boot, dtype=float)

    for start in range(0, n_boot, chunk_size):
        k = min(chunk_size, n_boot - start)
        it = rng.integers(0, n_t, size=(k, n_t))
        ic = rng.integers(0, n_c, size=(k, n_c))
        bt_d = np.maximum(td[it].sum(axis=1), 1e-9)
        bc_d = np.maximum(cd[ic].sum(axis=1), 1e-9)
        bt = tn[it].sum(axis=1) / bt_d
        bc = cn[ic].sum(axis=1) / bc_d
        boot_diffs[start:start + k] = bt - bc

    ci_low, ci_high = np.percentile(boot_diffs, [2.5, 97.5])
    se = float(np.std(boot_diffs, ddof=1))
    z = diff / se if se > 0 else 0.0
    p_val = float(2.0 * (1.0 - stats.norm.cdf(abs(z)))) if se > 0 else 1.0

    return {
        "treat_ratio": m_t,
        "control_ratio": m_c,
        "ate": diff,
        "rel_lift_pct": rel_lift,
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
        "p_value": safe_pvalue(p_val),
    }


def holm_bonferroni(p_values: Sequence[float]) -> List[float]:
    """Step-down Holm-Bonferroni multiplicity correction."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        adj = (m - rank) * p
        running_max = max(running_max, adj)
        adjusted[orig_idx] = min(running_max, 1.0)
    return adjusted


def clustered_ols_interaction(
    df_week: pd.DataFrame,
    outcome_col: str,
    treat_col: str = "is_treatment",
    week_col: str = "week_number",
    cluster_col: str = "customer_id",
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    OLS with week fixed effects, treatment indicator, and treatment*week
    interactions with Liang-Zeger user-clustered sandwich standard errors.
    """
    weeks = sorted(df_week[week_col].unique().tolist())
    ref_week = weeks[0]
    other_weeks = weeks[1:]

    col_names = ["intercept", "treatment"]
    X_cols = [
        np.ones(len(df_week), dtype=float),
        df_week[treat_col].to_numpy(dtype=float),
    ]
    for w in other_weeks:
        w_ind = (df_week[week_col] == w).to_numpy(dtype=float)
        X_cols.append(w_ind)
        col_names.append(f"week_{w}")
    for w in other_weeks:
        inter = df_week[treat_col].to_numpy(dtype=float) * (df_week[week_col] == w).to_numpy(dtype=float)
        X_cols.append(inter)
        col_names.append(f"treatment_x_week_{w}")

    X = np.column_stack(X_cols)
    y = df_week[outcome_col].to_numpy(dtype=float)

    n_obs, k_params = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - (X @ beta)

    scores_df = pd.DataFrame(X * resid[:, None])
    cluster_scores = scores_df.groupby(df_week[cluster_col].to_numpy(), sort=False).sum().to_numpy()
    n_clusters = len(cluster_scores)

    meat = cluster_scores.T @ cluster_scores
    dof_scale = (n_clusters / max(n_clusters - 1, 1)) * ((n_obs - 1) / max(n_obs - k_params, 1))
    cov_cluster = dof_scale * (XtX_inv @ meat @ XtX_inv)
    se = np.sqrt(np.maximum(np.diag(cov_cluster), 0.0))

    # Joint Wald test on all treatment*week interaction terms
    inter_indices = [i for i, name in enumerate(col_names) if name.startswith("treatment_x_week_")]
    if inter_indices:
        b_int = beta[inter_indices]
        V_int = cov_cluster[np.ix_(inter_indices, inter_indices)]
        wald_stat = float(b_int.T @ np.linalg.pinv(V_int) @ b_int)
        wald_df = len(inter_indices)
        wald_p = safe_pvalue(float(1.0 - stats.chi2.cdf(wald_stat, df=wald_df)))
    else:
        wald_stat, wald_df, wald_p = 0.0, 0, 1.0

    rows: List[Dict[str, Any]] = []
    for i, name in enumerate(col_names):
        t_val = float(beta[i] / se[i]) if se[i] > 0 else 0.0
        p_val = safe_pvalue(float(2.0 * (1.0 - stats.t.cdf(abs(t_val), df=max(n_clusters - 1, 1)))))
        rows.append(
            {
                "term": name,
                "reference_week": int(ref_week),
                "estimate": float(beta[i]),
                "clustered_se": float(se[i]),
                "ci_low": float(beta[i] - 1.96 * se[i]),
                "ci_high": float(beta[i] + 1.96 * se[i]),
                "t_stat": t_val,
                "p_value": p_val,
            }
        )

    joint_test = {
        "joint_interaction_wald_chi2": wald_stat,
        "df": wald_df,
        "joint_interaction_p_value": wald_p,
        "n_observations": int(n_obs),
        "n_user_clusters": int(n_clusters),
    }
    return rows, joint_test
