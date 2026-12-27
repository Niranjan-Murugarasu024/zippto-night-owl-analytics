"""
Phase 3: Unit Economics & Financial Bridge Analysis
Calculates GMV -> Refunds -> Net GMV -> Discounts -> Net Revenue -> Rider/Packaging/Night Store Costs -> Contribution Margin
across Night vs Day, City, Hour, Hour Band, Week, Store, and Experiment Group.
Saves outputs/04_unit_economics_report.md and data/analytical/unit_economics_tables.json.
"""

import json
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r"e:\Accio")
PROC_DIR = ROOT / "data" / "processed"
ANA_DIR = ROOT / "data" / "analytical"
OUT_DIR = ROOT / "outputs"
ANA_DIR.mkdir(parents=True, exist_ok=True)


def agg_metrics(df: pd.DataFrame, fixed_night_cost: float = 0.0) -> dict:
    n = len(df)
    gmv = float(df["gmv"].sum())
    refunds = float(df["refund_amount"].sum())
    net_gmv = float(df["net_gmv"].sum())
    discount = float(df["discount"].sum())
    delivery_fee = float(df["delivery_fee"].sum())
    net_rev = float(df["net_revenue"].sum())
    rider_cost = float(df["rider_cost_per_order"].sum())
    pkg_cost = float(df["packaging_cost"].sum())
    var_cm = float(df["variable_contribution_margin"].sum())
    total_cm = var_cm - fixed_night_cost
    return {
        "orders": int(n),
        "gmv": gmv,
        "refunds": refunds,
        "net_gmv": net_gmv,
        "discount": discount,
        "delivery_fee": delivery_fee,
        "net_revenue": net_rev,
        "rider_cost": rider_cost,
        "packaging_cost": pkg_cost,
        "night_store_cost": fixed_night_cost,
        "variable_cm": var_cm,
        "total_cm": total_cm,
        "cm_per_order": total_cm / n if n > 0 else 0.0,
        "cm_pct_of_net_rev": (total_cm / net_rev * 100.0) if net_rev != 0 else 0.0,
        "cm_pct_of_net_gmv": (total_cm / net_gmv * 100.0) if net_gmv != 0 else 0.0,
        "aov": gmv / n if n > 0 else 0.0,
        "refund_rate_pct": (refunds / gmv * 100.0) if gmv > 0 else 0.0,
        "on_time_pct": float(df["is_on_time"].mean() * 100.0) if n > 0 else 0.0,
    }


def hour_band(h: int) -> str:
    if 0 <= h < 4:
        return "00-03"
    if 4 <= h < 6:
        return "04-05"
    if 6 <= h < 10:
        return "06-09"
    if 10 <= h < 14:
        return "10-13"
    if 14 <= h < 18:
        return "14-17"
    if 18 <= h < 22:
        return "18-21"
    return "22-23"


def main():
    df = pd.read_parquet(PROC_DIR / "orders_delivered_cleaned.parquet")
    store_nights = pd.read_parquet(PROC_DIR / "store_nights.parquet")

    since = df[df["since_launch"]].copy()
    since["hour_band"] = since["hour_ist"].apply(hour_band)

    total_night_store_cost = float(store_nights["night_store_cost"].sum())

    # 1. Night vs Day (since launch)
    night_df = since[since["is_night"]]
    day_df = since[~since["is_night"]]
    night_vs_day = {
        "Night": agg_metrics(night_df, fixed_night_cost=total_night_store_cost),
        "Day": agg_metrics(day_df, fixed_night_cost=0.0),
        "All_Since_Launch": agg_metrics(since, fixed_night_cost=total_night_store_cost),
    }

    # 2. Night by City (including full store-night fixed cost per city)
    city_night_costs = store_nights.groupby("city")["night_store_cost"].sum().to_dict()
    night_by_city = {}
    for city, g in night_df.groupby("city"):
        night_by_city[city] = agg_metrics(g, fixed_night_cost=float(city_night_costs.get(city, 0.0)))

    # 3. Overall (Night + Day) by City since launch
    all_by_city = {}
    for city, g in since.groupby("city"):
        all_by_city[city] = agg_metrics(g, fixed_night_cost=float(city_night_costs.get(city, 0.0)))

    # 4. By Hour (0-23) since launch
    # Note: Night store cost (00-04) is ₹2,300 per store-night across the 4-hour window (₹575/hr if allocated by hour, or shown at aggregate night level)
    by_hour = []
    for h, g in since.groupby("hour_ist"):
        # Allocate 1/4 of night store cost per night hour for hourly diagnostic view
        fc = (total_night_store_cost / 4.0) if h < 4 else 0.0
        m = agg_metrics(g, fixed_night_cost=fc)
        m["hour_ist"] = int(h)
        by_hour.append(m)

    # 5. By Hour Band since launch (7 bands: 00-03, 04-05, 06-09, 10-13, 14-17, 18-21, 22-23)
    band_order = ["00-03", "04-05", "06-09", "10-13", "14-17", "18-21", "22-23"]
    by_band = []
    for band in band_order:
        g = since[since["hour_band"] == band]
        fc = total_night_store_cost if band == "00-03" else 0.0
        m = agg_metrics(g, fixed_night_cost=fc)
        m["hour_band"] = band
        by_band.append(m)

    # 5b. By Hour Band x City since launch
    by_band_city = []
    for band in band_order:
        for city in sorted(since["city"].unique()):
            g = since[(since["hour_band"] == band) & (since["city"] == city)]
            fc = float(city_night_costs.get(city, 0.0)) if band == "00-03" else 0.0
            m = agg_metrics(g, fixed_night_cost=fc)
            m["hour_band"] = band
            m["city"] = city
            by_band_city.append(m)

    # 6. Night by Week (Weeks 9-16)
    night_cost_per_week = total_night_store_cost / 8.0
    night_by_week = []
    for wk, g in night_df.groupby("week_num"):
        m = agg_metrics(g, fixed_night_cost=night_cost_per_week)
        m["week_num"] = int(wk)
        night_by_week.append(m)

    # 7. Night by Store (16 night-enabled stores)
    store_costs = store_nights.groupby("store_id")["night_store_cost"].sum().to_dict()
    night_by_store = []
    for sid, g in night_df.groupby("store_id"):
        m = agg_metrics(g, fixed_night_cost=float(store_costs.get(sid, 0.0)))
        m["store_id"] = sid
        m["city"] = g["city"].iloc[0]
        night_by_store.append(m)
    night_by_store = sorted(night_by_store, key=lambda x: x["cm_per_order"])

    # 8. Night by Experiment Group
    # Note: Fixed store-night costs are shared infrastructure; we report variable CM per order by group and note fixed cost allocation
    night_by_exp = {}
    for grp, g in night_df.groupby("experiment_group"):
        night_by_exp[grp] = agg_metrics(g, fixed_night_cost=0.0)

    results = {
        "night_vs_day": night_vs_day,
        "night_by_city": night_by_city,
        "all_by_city": all_by_city,
        "by_hour": by_hour,
        "by_hour_band": by_band,
        "by_hour_band_city": by_band_city,
        "night_by_week": night_by_week,
        "night_by_store": night_by_store,
        "night_by_exp_variable_only": night_by_exp,
    }
    (ANA_DIR / "unit_economics_tables.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # Generate Markdown Report
    nd = night_vs_day["Night"]
    dd = night_vs_day["Day"]
    lines = [
        "# 04. Unit Economics & Financial Bridge Report",
        "",
        "## 1. Financial Metric Definitions (`cost_sheet.json` & `cost_rider_by_hour.csv`)",
        "",
        "- **GMV:** Gross Merchandise Value of delivered orders (`gmv`).",
        "- **Refunds:** Sum of absolute refunded GMV (`refund_amount`) linked 1:1 from `REFUNDED` rows.",
        "- **Net GMV:** `GMV - Refunds`.",
        "- **Discounts:** Promotional subsidies (`discount`, e.g., `SAVE15`, `NIGHT15`).",
        "- **Net Revenue After Discounts:** `0.22 × (Net GMV - Discounts) + Delivery Fee` (22% gross margin on net goods after discounts, plus delivery fee).",
        "- **Rider Cost:** Hour-specific cost per order (`₹58` for 00:00–03:59 IST; `₹42` for 04:00–05:59 and 22:00–23:59 IST; `₹34` for 06:00–21:59 IST).",
        "- **Packaging Cost:** `₹7.00` per delivered order.",
        "- **Night Store Operating Cost:** `₹2,300.00` per night-enabled store per night (`16 stores × 56 nights = 896 store-nights = ₹2,060,800.00`). Zero store-nights had zero orders.",
        "- **Contribution Margin (CM):** `Net Revenue - Rider Cost - Packaging Cost - Night Store Cost`.",
        "",
        "---",
        "",
        "## 2. Night vs. Day Unit Economics (Since Launch: Weeks 9–16)",
        "",
        "| Metric | Night (00:00–04:00 IST) | Day (04:00–24:00 IST) | Difference (Night − Day) |",
        "|---|---:|---:|---:|",
        f"| Delivered Orders | {nd['orders']:,} | {dd['orders']:,} | — |",
        f"| Gross GMV (₹) | ₹{nd['gmv']:,.2f} | ₹{dd['gmv']:,.2f} | — |",
        f"| Refunds (₹) | ₹{nd['refunds']:,.2f} | ₹{dd['refunds']:,.2f} | — |",
        f"| Net GMV (₹) | ₹{nd['net_gmv']:,.2f} | ₹{dd['net_gmv']:,.2f} | — |",
        f"| AOV (GMV / Order) | ₹{nd['aov']:,.2f} | ₹{dd['aov']:,.2f} | ₹{nd['aov'] - dd['aov']:+,.2f} |",
        f"| Discounts (₹) | ₹{nd['discount']:,.2f} | ₹{dd['discount']:,.2f} | — |",
        f"| Delivery Fee Collected (₹) | ₹{nd['delivery_fee']:,.2f} | ₹{dd['delivery_fee']:,.2f} | — |",
        f"| Net Revenue (₹) | ₹{nd['net_revenue']:,.2f} | ₹{dd['net_revenue']:,.2f} | — |",
        f"| Rider Cost (₹) | ₹{nd['rider_cost']:,.2f} | ₹{dd['rider_cost']:,.2f} | — |",
        f"| Packaging Cost (₹) | ₹{nd['packaging_cost']:,.2f} | ₹{dd['packaging_cost']:,.2f} | — |",
        f"| Night Store Operating Cost (₹) | ₹{nd['night_store_cost']:,.2f} | ₹0.00 | — |",
        f"| **Total Contribution Margin (₹)** | **₹{nd['total_cm']:,.2f}** | **₹{dd['total_cm']:,.2f}** | — |",
        f"| **CM per Order (₹)** | **₹{nd['cm_per_order']:,.2f}** | **₹{dd['cm_per_order']:,.2f}** | **₹{nd['cm_per_order'] - dd['cm_per_order']:+,.2f}** |",
        f"| CM % of Net Revenue | {nd['cm_pct_of_net_rev']:.2f}% | {dd['cm_pct_of_net_rev']:.2f}% | {nd['cm_pct_of_net_rev'] - dd['cm_pct_of_net_rev']:+.2f} pp |",
        f"| Refund Rate (% of GMV) | {nd['refund_rate_pct']:.2f}% | {dd['refund_rate_pct']:.2f}% | {nd['refund_rate_pct'] - dd['refund_rate_pct']:+.2f} pp |",
        f"| On-Time Delivery % | {nd['on_time_pct']:.2f}% | {dd['on_time_pct']:.2f}% | {nd['on_time_pct'] - dd['on_time_pct']:+.2f} pp |",
        "",
        f"> **Key Finding:** Night orders are **severely contribution-margin negative** at **₹{nd['cm_per_order']:,.2f}/order** (total 8-week loss of **₹{nd['total_cm']:,.2f}**), whereas Day orders are **strongly profitable** at **₹{dd['cm_per_order']:,.2f}/order** (total 8-week profit of **₹{dd['total_cm']:,.2f}**).",
        "",
        "---",
        "",
        "## 3. Night Unit Economics by City (Since Launch)",
        "",
        "| City | Night Orders | Net GMV (₹) | Net Revenue (₹) | Variable Costs (₹) | Store-Night Fixed Cost (₹) | Total Night CM (₹) | **CM / Night Order (₹)** |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for city, m in sorted(night_by_city.items(), key=lambda x: x[1]["cm_per_order"], reverse=True):
        var_costs = m["rider_cost"] + m["packaging_cost"]
        lines.append(
            f"| {city} | {m['orders']:,} | ₹{m['net_gmv']:,.2f} | ₹{m['net_revenue']:,.2f} | "
            f"₹{var_costs:,.2f} | ₹{m['night_store_cost']:,.2f} | ₹{m['total_cm']:,.2f} | **₹{m['cm_per_order']:,.2f}** |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 3b. Complete Hourly Contribution Analysis (Since Launch: Weeks 9–16)",
        "",
        "Fixed night store operating costs (`₹2,060,800.00` across `896` store-nights) are allocated **strictly to `00–03`** at the store-night level without duplication.",
        "",
        "| Hour Band (IST) | Orders | AOV (₹) | Net Revenue (₹) | Rider Cost (₹) | Packaging (₹) | Store Costs (₹) | **CM / Order (₹)** |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for m in by_band:
        sc_str = f"₹{m['night_store_cost']:,.2f}" if m["night_store_cost"] > 0 else "—"
        lines.append(
            f"| {m['hour_band']} | {m['orders']:,} | ₹{m['aov']:,.2f} | ₹{m['net_revenue']:,.2f} | "
            f"₹{m['rider_cost']:,.2f} | ₹{m['packaging_cost']:,.2f} | {sc_str} | **₹{m['cm_per_order']:,.2f}** |"
        )

    lines.extend([
        "",
        "### CM per Order by Hour Band and City (₹)",
        "",
        "| Hour Band (IST) | Bengaluru | Mumbai | Gurugram | Hyderabad |",
        "|---|---:|---:|---:|---:|",
    ])
    bc_df = pd.DataFrame(by_band_city).pivot(index="hour_band", columns="city", values="cm_per_order")
    for band in band_order:
        lines.append(
            f"| {band} | ₹{bc_df.loc[band, 'Bengaluru']:,.2f} | ₹{bc_df.loc[band, 'Mumbai']:,.2f} | "
            f"₹{bc_df.loc[band, 'Gurugram']:,.2f} | ₹{bc_df.loc[band, 'Hyderabad']:,.2f} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 4. Night Unit Economics by Week (Weeks 9–16)",
        "",
        "| Week | Night Orders | AOV (₹) | Net Revenue (₹) | Total Night CM (₹) | CM / Night Order (₹) |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for m in night_by_week:
        lines.append(
            f"| Week {m['week_num']} | {m['orders']:,} | ₹{m['aov']:,.2f} | ₹{m['net_revenue']:,.2f} | "
            f"₹{m['total_cm']:,.2f} | ₹{m['cm_per_order']:,.2f} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 5. Night Unit Economics by Store (All 16 Night-Enabled Stores)",
        "",
        "| Store ID | City | Night Orders | Net Revenue (₹) | Store-Night Cost (₹) | Total CM (₹) | CM / Order (₹) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ])
    for m in night_by_store:
        lines.append(
            f"| `{m['store_id']}` | {m['city']} | {m['orders']:,} | ₹{m['net_revenue']:,.2f} | "
            f"₹{m['night_store_cost']:,.2f} | ₹{m['total_cm']:,.2f} | ₹{m['cm_per_order']:,.2f} |"
        )

    (OUT_DIR / "04_unit_economics_report.md").write_text("\n".join(lines), encoding="utf-8")
    print("Unit economics complete. Night CM/order:", round(nd["cm_per_order"], 2), "Day CM/order:", round(dd["cm_per_order"], 2))


if __name__ == "__main__":
    main()
