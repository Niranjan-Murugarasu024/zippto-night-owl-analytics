"""Zippto Night Owl — Public-Deployment-Ready Interactive Streamlit Dashboard."""
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent / "data"

BG_CANVAS = "#171717"
BG_SIDEBAR = "#1F1F1F"
BG_CARD = "#292929"
BG_CHART = "#262626"
BG_TABLE_HEADER = "#333333"
BG_TABLE_BODY = "#242424"
BORDER = "#3A3A3A"
ACCENT_CORAL = "#F04455"
ACCENT_PINK = "#EFA5A8"
ACCENT_GREEN = "#2E9E5B"
TEXT_PRIMARY = "#F5F1EC"
TEXT_SECONDARY = "#A5A5A5"

st.set_page_config(
    page_title="Zippto Night Owl — Analytics Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    f"""
    <style>
    /* Global dark shell & eliminate white Streamlit top header */
    .stApp {{
        background-color: {BG_CANVAS};
        color: {TEXT_PRIMARY};
        font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    }}
    header[data-testid="stHeader"] {{
        background: transparent !important;
        border-bottom: 1px solid transparent !important;
        height: 2.2rem !important;
        pointer-events: none;
    }}
    header[data-testid="stHeader"] button,
    header[data-testid="stHeader"] a {{
        pointer-events: auto;
    }}
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    .stDeployButton {{
        display: none !important;
    }}
    .block-container,
    [data-testid="stAppViewBlockContainer"],
    [data-testid="stMainBlockContainer"] {{
        padding-top: 2.5rem !important;
        padding-bottom: 1.25rem !important;
        padding-left: 1.75rem !important;
        padding-right: 1.75rem !important;
        max-width: 100% !important;
    }}

    /* Sidebar dark styling & high-contrast navigation/filters */
    section[data-testid="stSidebar"] {{
        background-color: {BG_SIDEBAR} !important;
        border-right: 1px solid {BORDER} !important;
    }}
    section[data-testid="stSidebar"] .block-container {{
        padding-top: 1.1rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
    }}
    .brand-title {{
        font-family: Georgia, serif;
        font-size: 1.45rem;
        font-weight: 700;
        color: {TEXT_PRIMARY};
        line-height: 1.15;
        margin-bottom: 0.25rem;
    }}
    .brand-accent {{
        height: 3px;
        background: {ACCENT_CORAL};
        margin: 0.35rem 0 0.65rem 0;
        border-radius: 2px;
    }}
    .sidebar-section-label {{
        font-family: "Segoe UI", sans-serif;
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {ACCENT_PINK};
        margin: 0.35rem 0 0.25rem 0;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label {{
        padding: 0.24rem 0.45rem !important;
        border-radius: 6px;
        transition: background-color 0.15s ease;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{
        background-color: #2B2B2B !important;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label p {{
        font-size: 0.92rem !important;
        color: {TEXT_SECONDARY} !important;
        font-weight: 500 !important;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {{
        background-color: rgba(240, 68, 85, 0.14) !important;
        border-left: 3px solid {ACCENT_CORAL} !important;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {{
        color: {TEXT_PRIMARY} !important;
        font-weight: 600 !important;
    }}
    section[data-testid="stSidebar"] label[data-testid="stWidgetLabel"] p {{
        color: {TEXT_PRIMARY} !important;
        font-size: 0.86rem !important;
        font-weight: 600 !important;
    }}
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {{
        background-color: {BG_CHART} !important;
        border-color: {BORDER} !important;
        color: {TEXT_PRIMARY} !important;
    }}
    section[data-testid="stSidebar"] span[data-baseweb="tag"] {{
        background-color: {ACCENT_CORAL} !important;
        color: #FFFFFF !important;
    }}
    section[data-testid="stSidebar"] button[kind="secondary"] {{
        background-color: {BG_CARD} !important;
        color: {TEXT_PRIMARY} !important;
        border: 1px solid {BORDER} !important;
    }}
    section[data-testid="stSidebar"] button[kind="secondary"]:hover {{
        border-color: {ACCENT_CORAL} !important;
        color: {ACCENT_PINK} !important;
    }}

    /* Headings, KPI cards, summary cards & section headers */
    .page-heading {{
        font-family: Georgia, serif;
        font-size: 1.6rem;
        font-weight: 700;
        line-height: 1.25;
        color: {TEXT_PRIMARY};
        margin: 0 0 0.75rem 0;
    }}
    .section-heading {{
        font-family: "Segoe UI", sans-serif;
        font-size: 0.96rem;
        font-weight: 600;
        color: {TEXT_PRIMARY};
        margin: 0.35rem 0 0.4rem 0;
    }}
    .kpi-card {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 0.8rem 0.95rem;
        min-height: 104px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }}
    .kpi-title {{
        font-size: 0.84rem;
        font-weight: 600;
        color: {TEXT_SECONDARY};
        line-height: 1.2;
    }}
    .kpi-value {{
        font-size: 1.55rem;
        font-weight: 700;
        color: {TEXT_PRIMARY};
        line-height: 1.2;
        margin: 0.2rem 0;
    }}
    .kpi-sub {{
        font-size: 0.76rem;
        color: {TEXT_SECONDARY};
        line-height: 1.2;
    }}
    .insight-banner {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-left: 4px solid {ACCENT_CORAL};
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin: 0.75rem 0 0.9rem 0;
        font-size: 0.94rem;
        line-height: 1.45;
        color: {TEXT_PRIMARY};
    }}
    .summary-card {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 0.9rem 1.05rem;
        min-height: 122px;
        font-size: 0.9rem;
        line-height: 1.5;
        color: {TEXT_PRIMARY};
    }}
    .recon-card {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 0.9rem 1.05rem;
        min-height: 138px;
        font-size: 0.88rem;
        line-height: 1.48;
        color: {TEXT_PRIMARY};
    }}
    .summary-title {{
        font-size: 0.96rem;
        font-weight: 600;
        color: {ACCENT_PINK};
        margin-bottom: 0.4rem;
    }}
    .footer-note {{
        background-color: {BG_CARD};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 0.75rem 1rem;
        font-size: 0.84rem;
        line-height: 1.45;
        color: {TEXT_SECONDARY};
        margin-top: 0.85rem;
    }}
    div[data-testid="stPlotlyChart"] {{
        background-color: {BG_CHART};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 0.25rem;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_datasets() -> Dict[str, pd.DataFrame]:
    files = {
        "orders_cube": "orders_cube.csv",
        "snc_city": "store_night_costs_city.csv",
        "store_night": "store_night_summary.csv",
        "city_canc_ref": "city_cancelled_refunds.csv",
        "s5_primary": "primary_metric_result.csv",
        "s5_secondary": "secondary_metrics_report.csv",
        "s5_economic": "economic_impact_report.csv",
        "s5_weekly": "weekly_experiment_results.csv",
        "meta": "portfolio_metadata.csv",
    }
    return {k: pd.read_csv(DATA_DIR / fname) for k, fname in files.items()}


def fmt_inr(val: float, decimals: int = 2) -> str:
    sign = "-" if val < 0 else ""
    v = abs(val)
    if v >= 1_000_000:
        return f"{sign}₹{v / 1_000_000:,.{decimals}f}M"
    if v >= 1_000 and decimals == 0:
        return f"{sign}₹{v:,.0f}"
    return f"{sign}₹{v:,.{decimals}f}"


def fmt_num(val: float, decimals: int = 0) -> str:
    return f"{val:,.{decimals}f}"


def render_page_heading(title: str) -> None:
    st.markdown(f'<div class="page-heading">{title}</div>', unsafe_allow_html=True)


def render_section_heading(title: str) -> None:
    st.markdown(f'<div class="section-heading">{title}</div>', unsafe_allow_html=True)


def render_kpi_row(cards: List[Tuple[str, str, str]]) -> None:
    cols = st.columns(len(cards), gap="small")
    for col, (title, value, sub) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-title">{title}</div>
                    <div class="kpi-value">{value}</div>
                    <div class="kpi-sub">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_styled_table(
    df: pd.DataFrame,
    right_align_cols: Optional[Sequence[str]] = None,
    height: Optional[int] = None,
) -> None:
    right_cols = [c for c in (right_align_cols or []) if c in df.columns]
    left_cols = [c for c in df.columns if c not in right_cols]
    styler = (
        df.style.set_properties(**{
            "background-color": BG_TABLE_BODY,
            "color": TEXT_PRIMARY,
            "border-color": BORDER,
            "font-family": "Segoe UI, sans-serif",
            "font-size": "13px",
        })
        .set_table_styles([
            {"selector": "th", "props": [("background-color", BG_TABLE_HEADER), ("color", TEXT_PRIMARY), ("font-weight", "600"), ("border-color", BORDER)]},
            {"selector": "td", "props": [("border-color", BORDER)]},
        ])
    )
    if right_cols:
        styler = styler.set_properties(subset=right_cols, **{"text-align": "right"})
    if left_cols:
        styler = styler.set_properties(subset=left_cols, **{"text-align": "left"})
    kwargs = {"width": "stretch", "hide_index": True}
    if height is not None:
        kwargs["height"] = height
    st.dataframe(styler, **kwargs)


def style_fig(fig: go.Figure, title: str, height: int = 330, margin: Optional[Dict[str, int]] = None) -> go.Figure:
    fig.update_layout(
        title=dict(text=f"<b>{title}</b>", font=dict(family="Segoe UI", size=14, color=TEXT_PRIMARY), x=0.015),
        paper_bgcolor=BG_CHART,
        plot_bgcolor=BG_CHART,
        font=dict(family="Segoe UI", size=11.5, color=TEXT_PRIMARY),
        height=height,
        margin=margin or dict(l=46, r=28, t=50, b=38),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT_PRIMARY, size=11), orientation="h", y=1.11, x=0),
        hoverlabel=dict(bgcolor=BG_CARD, bordercolor=BORDER, font=dict(color=TEXT_PRIMARY, family="Segoe UI", size=12)),
    )
    fig.update_xaxes(gridcolor=BORDER, zerolinecolor=BORDER, tickfont=dict(color=TEXT_PRIMARY, size=11))
    fig.update_yaxes(gridcolor=BORDER, zerolinecolor=BORDER, tickfont=dict(color="#B5B5B5", size=11))
    return fig


def render_plotly(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True})


def filter_cube(
    cube: pd.DataFrame,
    cities: List[str],
    day_parts: List[str],
    weeks: List[str],
    since_launch_only: Optional[bool] = None,
) -> pd.DataFrame:
    df = cube[cube["city"].isin(cities) & cube["day_part"].isin(day_parts) & cube["week_label"].isin(weeks)]
    if since_launch_only is True:
        df = df[df["is_since_launch"]]
    elif since_launch_only is False:
        df = df[~df["is_since_launch"]]
    return df


def page_executive_overview(data: Dict[str, pd.DataFrame], cities: List[str], day_parts: List[str], weeks: List[str]) -> None:
    render_page_heading("1. Executive Overview")
    cube = data["orders_cube"]
    all_df = filter_cube(cube, cities, day_parts, weeks)
    sl_df = filter_cube(cube, cities, day_parts, weeks, since_launch_only=True)
    sl_all_dp = filter_cube(cube, cities, ["Day", "Night"], weeks, since_launch_only=True)
    sl_night = sl_all_dp[sl_all_dp["day_part"] == "Night"]

    snc_sel = data["snc_city"][data["snc_city"]["city"].isin(cities)]["fixed_store_night_cost"].sum()
    night_op_cm = float(sl_night["variable_cm"].sum() - snc_sel) if "Night" in day_parts else 0.0
    night_orders = int(sl_night["delivered_orders"].sum())
    sl_total_orders = int(sl_all_dp["delivered_orders"].sum())
    night_share = (night_orders / sl_total_orders * 100.0) if sl_total_orders else 0.0

    render_kpi_row([
        ("Delivered Orders", fmt_num(all_df["delivered_orders"].sum()), "All Dates (16W Default)"),
        ("Net Revenue", fmt_inr(all_df["net_revenue"].sum()), "All Dates (16W Default)"),
        ("Variable CM", fmt_inr(all_df["variable_cm"].sum()), "All Dates (16W Default)"),
        ("Night Operational CM", fmt_inr(night_op_cm, 2) if abs(night_op_cm) < 1_000_000 else fmt_inr(night_op_cm), "Since Launch (Portfolio)"),
        ("Night Order Share", f"{night_share:.4f}%", "Since Launch"),
    ])

    night_cmo = (night_op_cm / night_orders) if night_orders else 0.0
    sl_day = sl_all_dp[sl_all_dp["day_part"] == "Day"]
    day_cmo = (sl_day["variable_cm"].sum() / sl_day["delivered_orders"].sum()) if len(sl_day) and sl_day["delivered_orders"].sum() else 0.0
    st.markdown(
        f'<div class="insight-banner">Night orders represent <b>{night_share:.2f}%</b> of since-launch delivered volume ({night_orders:,} / {sl_total_orders:,}). '
        f'Night Operational CM: <b>₹{night_op_cm:,.2f}</b> | Night CM/order: <b>₹{night_cmo:,.2f}</b> | Day CM/order: <b>+₹{day_cmo:,.2f}</b>.</div>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([0.58, 0.42], gap="medium")
    with c1:
        wk = all_df.groupby(["week_number", "week_label"], as_index=False).agg(delivered_orders=("delivered_orders", "sum"), net_revenue=("net_revenue", "sum")).sort_values("week_number")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=wk["week_label"], y=wk["delivered_orders"], name="Delivered Orders", marker_color=ACCENT_CORAL))
        fig.add_trace(go.Scatter(x=wk["week_label"], y=wk["net_revenue"], name="Net Revenue", yaxis="y2", mode="lines+markers", line=dict(color=ACCENT_PINK, width=2.5)))
        style_fig(fig, "Weekly Orders & Net Revenue Trend (W1–W16)", margin=dict(l=48, r=52, t=54, b=36))
        fig.update_layout(yaxis2=dict(overlaying="y", side="right", tickfont=dict(color="#C0C0C0", size=11), showgrid=False, tickprefix="₹"))
        render_plotly(fig)
    with c2:
        cg = sl_df.groupby("city", as_index=False).agg(net_gmv=("net_gmv", "sum"), variable_cm=("variable_cm", "sum")).sort_values("net_gmv", ascending=True)
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(y=cg["city"], x=cg["net_gmv"], name="Net GMV", orientation="h", marker_color=ACCENT_CORAL))
        fig2.add_trace(go.Bar(y=cg["city"], x=cg["variable_cm"], name="Variable CM", orientation="h", marker_color=ACCENT_PINK))
        style_fig(fig2, "City Net GMV & Variable CM (Since Launch)", margin=dict(l=84, r=28, t=54, b=36))
        render_plotly(fig2)

    st.write("")
    b1, b2 = st.columns([0.60, 0.40], gap="medium")
    with b1:
        dp = sl_df.groupby("day_part", as_index=False).agg(orders=("delivered_orders", "sum"), gmv=("gmv", "sum"), on_time=("on_time_orders", "sum"), refunded=("refunded_orders", "sum"))
        dp["Delivered Orders"] = dp["orders"].map(lambda v: f"{int(v):,}")
        dp["AOV"] = (dp["gmv"] / dp["orders"]).map(lambda v: f"₹{v:,.2f}")
        dp["On-Time Rate"] = (dp["on_time"] / dp["orders"] * 100).map(lambda v: f"{v:.2f}%")
        dp["Refund Rate"] = (dp["refunded"] / dp["orders"] * 100).map(lambda v: f"{v:.2f}%")
        dp_tbl = dp.rename(columns={"day_part": "Day Part"})[["Day Part", "Delivered Orders", "AOV", "On-Time Rate", "Refund Rate"]]
        render_section_heading("Day vs Night Profitability (Since Launch)")
        render_styled_table(dp_tbl, right_align_cols=["Delivered Orders", "AOV", "On-Time Rate", "Refund Rate"])
    with b2:
        nc = sl_night.groupby("city", as_index=False).agg(orders=("delivered_orders", "sum"), var_cm=("variable_cm", "sum")).merge(data["snc_city"], on="city", how="left")
        nc["cm_per_order"] = (nc["var_cm"] - nc["fixed_store_night_cost"]) / nc["orders"]
        nc = nc.sort_values("cm_per_order", ascending=True)
        min_cm = float(nc["cm_per_order"].min()) if len(nc) else -60.0
        fig3 = px.bar(nc, y="city", x="cm_per_order", orientation="h", text=nc["cm_per_order"].map(lambda v: f"₹{v:,.2f}"), color_discrete_sequence=[ACCENT_CORAL])
        style_fig(fig3, "Night CM per Order by City (Worst to Best)", height=265, margin=dict(l=84, r=24, t=48, b=32))
        fig3.update_traces(textposition="outside", cliponaxis=False)
        fig3.update_xaxes(range=[min_cm * 1.30, 0])
        render_plotly(fig3)


def page_night_owl_operations(data: Dict[str, pd.DataFrame], cities: List[str], weeks: List[str]) -> None:
    render_page_heading("2. Night Owl Operations")
    sl_all = filter_cube(data["orders_cube"], cities, ["Day", "Night"], weeks, since_launch_only=True)
    sl_night = sl_all[sl_all["day_part"] == "Night"]

    n_orders = int(sl_night["delivered_orders"].sum())
    tot_orders = int(sl_all["delivered_orders"].sum())
    n_share = (n_orders / tot_orders * 100) if tot_orders else 0.0
    n_aov = (sl_night["gmv"].sum() / n_orders) if n_orders else 0.0
    n_sla = (sl_night["on_time_orders"].sum() / n_orders * 100) if n_orders else 0.0
    n_ref = (sl_night["refunded_orders"].sum() / n_orders * 100) if n_orders else 0.0

    render_kpi_row([
        ("Night Orders", f"{n_orders:,}", "Since Launch"),
        ("Night Order Share", f"{n_share:.4f}%", "Since Launch"),
        ("Night AOV", f"₹{n_aov:,.2f}", "Since Launch"),
        ("Night On-Time Rate", f"{n_sla:.2f}%", "Since Launch"),
        ("Night Refund Rate", f"{n_ref:.2f}%", "Since Launch"),
    ])

    hours = pd.DataFrame({"hour": list(range(24)), "hour_label": [f"{h:02d}:00" for h in range(24)]})
    hr = hours.merge(
        sl_all.groupby("hour", as_index=False).agg(orders=("delivered_orders", "sum"), on_time=("on_time_orders", "sum"), gmv=("gmv", "sum")),
        on="hour", how="left",
    ).fillna(0)
    hr["on_time_rate"] = hr.apply(lambda r: (r["on_time"] / r["orders"] * 100) if r["orders"] > 0 else None, axis=1)
    hr["period"] = hr["hour"].map(lambda h: "Night" if h < 4 else "Day")

    st.write("")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig = px.bar(hr, x="hour", y="orders", color="period", color_discrete_map={"Night": ACCENT_CORAL, "Day": ACCENT_PINK})
        style_fig(fig, "Delivered Orders by Hour (IST, 00–23)", height=330)
        fig.update_xaxes(dtick=2, title_text="Hour (IST)")
        fig.update_yaxes(title_text="Orders")
        render_plotly(fig)
    with c2:
        fig2 = px.line(hr, x="hour", y="on_time_rate", markers=True, color_discrete_sequence=[ACCENT_PINK])
        fig2.add_hline(y=80.31, line_dash="dash", line_color=ACCENT_CORAL, annotation_text="Night Benchmark: 80.31%", annotation_font_color=TEXT_PRIMARY)
        style_fig(fig2, "On-Time Rate by Hour (IST, 00–23)", height=330)
        fig2.update_xaxes(dtick=2, title_text="Hour (IST)")
        fig2.update_yaxes(range=[0, 105], ticksuffix="%", title_text="On-Time %")
        render_plotly(fig2)

    st.write("")
    b1, b2 = st.columns([0.45, 0.55], gap="medium")
    with b1:
        city_all = filter_cube(data["orders_cube"], cities, ["Day", "Night"], weeks).groupby("city", as_index=False).agg(delivered=("delivered_orders", "sum"))
        city_tbl = city_all.merge(data["city_canc_ref"], on="city", how="left").fillna(0)
        city_tbl["Delivered Orders"] = city_tbl["delivered"].map(lambda v: f"{int(v):,}")
        city_tbl["Cancelled Orders"] = city_tbl["cancelled_orders"].map(lambda v: f"{int(v):,}")
        city_tbl["Refund Transactions"] = city_tbl["refund_transactions"].map(lambda v: f"{int(v):,}")
        render_section_heading("Delivered, Cancelled & Refunded by City (All-Period)")
        render_styled_table(
            city_tbl[["city", "Delivered Orders", "Cancelled Orders", "Refund Transactions"]].rename(columns={"city": "City"}),
            right_align_cols=["Delivered Orders", "Cancelled Orders", "Refund Transactions"],
        )
    with b2:
        hr_tbl = hr.copy()
        hr_tbl["Delivered Orders"] = hr_tbl["orders"].map(lambda v: f"{int(v):,}")
        hr_tbl["AOV"] = hr_tbl.apply(lambda r: f"₹{r['gmv']/r['orders']:,.2f}" if r["orders"] > 0 else "—", axis=1)
        hr_tbl["On-Time Rate"] = hr_tbl["on_time_rate"].map(lambda v: f"{v:.2f}%" if pd.notna(v) else "—")
        render_section_heading("Hourly Operations Summary (Since Launch)")
        render_styled_table(
            hr_tbl[["hour_label", "period", "Delivered Orders", "AOV", "On-Time Rate"]].rename(columns={"hour_label": "Hour (IST)", "period": "Period"}),
            right_align_cols=["Delivered Orders", "AOV", "On-Time Rate"],
            height=290,
        )


def page_city_store_performance(data: Dict[str, pd.DataFrame], cities: List[str], weeks: List[str]) -> None:
    render_page_heading("3. City & Store Performance")
    meta = data["meta"].iloc[0]
    sl_night = filter_cube(data["orders_cube"], cities, ["Night"], weeks, since_launch_only=True)
    city_p = (
        sl_night.groupby("city", as_index=False)
        .agg(orders=("delivered_orders", "sum"), net_gmv=("net_gmv", "sum"), var_cm=("variable_cm", "sum"))
        .merge(data["snc_city"], on="city", how="left")
    )
    city_p["loaded_cm"] = city_p["var_cm"] - city_p["fixed_store_night_cost"]
    city_p["cm_per_order"] = city_p["loaded_cm"] / city_p["orders"]
    total_loaded_cmo = (city_p["loaded_cm"].sum() / city_p["orders"].sum()) if city_p["orders"].sum() else 0.0

    render_kpi_row([
        ("Total Cities", str(len(cities)), "Active Markets"),
        ("Active Stores", str(int(meta["active_stores"])), "All-Period Portfolio"),
        ("Night-Enabled Stores", str(int(meta["night_enabled_stores"])), "16 of 28 Active Stores"),
        ("Night CM / Order (Loaded)", f"₹{total_loaded_cmo:,.2f}", "Since Launch"),
    ])

    sl_all = filter_cube(data["orders_cube"], cities, ["Day", "Night"], weeks, since_launch_only=True)
    cgmv = sl_all.groupby("city", as_index=False).agg(net_gmv=("net_gmv", "sum")).sort_values("net_gmv", ascending=True)
    max_gmv = float(cgmv["net_gmv"].max()) if len(cgmv) else 1.0

    st.write("")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        fig = px.bar(cgmv, y="city", x="net_gmv", orientation="h", text=cgmv["net_gmv"].map(lambda v: fmt_inr(v)), color_discrete_sequence=[ACCENT_PINK])
        style_fig(fig, "City Net GMV Ranking (Since Launch)", height=310, margin=dict(l=88, r=72, t=50, b=36))
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_xaxes(range=[0, max_gmv * 1.25], tickprefix="₹")
        render_plotly(fig)
    with c2:
        cp_sorted = city_p.sort_values("cm_per_order", ascending=True)
        min_cm = float(cp_sorted["cm_per_order"].min()) if len(cp_sorted) else -60.0
        fig2 = px.bar(cp_sorted, y="city", x="cm_per_order", orientation="h", text=cp_sorted["cm_per_order"].map(lambda v: f"₹{v:,.2f}"), color_discrete_sequence=[ACCENT_CORAL])
        style_fig(fig2, "City Night CM per Order (Worst to Best)", height=310, margin=dict(l=88, r=28, t=50, b=36))
        fig2.update_traces(textposition="outside", cliponaxis=False)
        fig2.update_xaxes(range=[min_cm * 1.32, 0], tickprefix="₹")
        render_plotly(fig2)

    st.write("")
    b1, b2 = st.columns([0.58, 0.42], gap="medium")
    with b1:
        ctbl = cp_sorted.copy()
        ctbl["Night Orders"] = ctbl["orders"].map(lambda v: f"{int(v):,}")
        ctbl["Variable CM"] = ctbl["var_cm"].map(lambda v: f"₹{v:,.2f}")
        ctbl["Fixed Cost"] = ctbl["fixed_store_night_cost"].map(lambda v: f"₹{v:,.2f}")
        ctbl["Loaded CM"] = ctbl["loaded_cm"].map(lambda v: f"₹{v:,.2f}")
        ctbl["CM / Order"] = ctbl["cm_per_order"].map(lambda v: f"₹{v:,.2f}")
        render_section_heading("City Profitability & Store-Night Costs")
        render_styled_table(
            ctbl[["city", "Night Orders", "Variable CM", "Fixed Cost", "Loaded CM", "CM / Order"]].rename(columns={"city": "City"}),
            right_align_cols=["Night Orders", "Variable CM", "Fixed Cost", "Loaded CM", "CM / Order"],
        )
    with b2:
        st_df = data["store_night"][data["store_night"]["city"].isin(cities)].sort_values("night_variable_cm", ascending=False).copy()
        st_df["Night Orders"] = st_df["night_orders"].map(lambda v: f"{int(v):,}")
        st_df["Variable CM"] = st_df["night_variable_cm"].map(lambda v: f"₹{v:,.2f}")
        render_section_heading("Store Night Volume & Variable CM (Before Fixed Costs)")
        render_styled_table(
            st_df[["store_id", "city", "Night Orders", "Variable CM"]].rename(columns={"store_id": "Store ID", "city": "City"}),
            right_align_cols=["Night Orders", "Variable CM"],
            height=290,
        )


def page_profitability_unit_economics(data: Dict[str, pd.DataFrame], cities: List[str], day_parts: List[str], weeks: List[str]) -> None:
    render_page_heading("4. Profitability & Unit Economics")
    sl = filter_cube(data["orders_cube"], cities, day_parts, weeks, since_launch_only=True)
    fixed_night = float(data["snc_city"][data["snc_city"]["city"].isin(cities)]["fixed_store_night_cost"].sum()) if "Night" in day_parts else 0.0
    var_cm = float(sl["variable_cm"].sum())
    op_cm = var_cm - fixed_night

    render_kpi_row([
        ("Net Revenue", fmt_inr(sl["net_revenue"].sum()), "Since Launch"),
        ("Rider Cost", fmt_inr(sl["rider_cost"].sum()), "Since Launch"),
        ("Packaging Cost", fmt_inr(sl["packaging_cost"].sum()), "Since Launch"),
        ("Variable CM", fmt_inr(var_cm), "Since Launch"),
        ("Fixed Night Cost", fmt_inr(fixed_night), "Night Store-Nights"),
        ("Operational CM", fmt_inr(op_cm), "Day + Night | 16W"),
    ])

    st.write("")
    left, right = st.columns([0.48, 0.52], gap="medium")
    with left:
        bridge = sl.groupby("day_part", as_index=False).agg(gmv=("gmv", "sum"), refunds=("refunded_gmv", "sum"), net_gmv=("net_gmv", "sum"), net_rev=("net_revenue", "sum"))
        tot = pd.DataFrame([{"day_part": "Total", "gmv": bridge["gmv"].sum(), "refunds": bridge["refunds"].sum(), "net_gmv": bridge["net_gmv"].sum(), "net_rev": bridge["net_rev"].sum()}])
        bridge = pd.concat([bridge, tot], ignore_index=True)
        for col in ["gmv", "refunds", "net_gmv", "net_rev"]:
            bridge[col] = bridge[col].map(lambda v: fmt_inr(v, 2))
        render_section_heading("GMV-to-Net-Revenue Reconciliation (Since Launch)")
        render_styled_table(
            bridge.rename(columns={"day_part": "Period", "gmv": "GMV", "refunds": "Refunds", "net_gmv": "Net GMV", "net_rev": "Net Revenue"}),
            right_align_cols=["GMV", "Refunds", "Net GMV", "Net Revenue"],
        )

        per_o = sl.groupby("day_part", as_index=False).agg(orders=("delivered_orders", "sum"), gmv=("gmv", "sum"), net_rev=("net_revenue", "sum"), var_cm=("variable_cm", "sum"))
        per_o_tot = pd.DataFrame([{"day_part": "Total", "orders": per_o["orders"].sum(), "gmv": per_o["gmv"].sum(), "net_rev": per_o["net_rev"].sum(), "var_cm": per_o["var_cm"].sum()}])
        per_o = pd.concat([per_o, per_o_tot], ignore_index=True)
        per_o["AOV"] = (per_o["gmv"] / per_o["orders"]).map(lambda v: f"₹{v:,.2f}")
        per_o["Net Rev./Order"] = (per_o["net_rev"] / per_o["orders"]).map(lambda v: f"₹{v:,.2f}")
        per_o["Var. CM/Order"] = (per_o["var_cm"] / per_o["orders"]).map(lambda v: f"₹{v:,.2f}")
        render_section_heading("Per-Order Economics (Since Launch)")
        render_styled_table(
            per_o[["day_part", "AOV", "Net Rev./Order", "Var. CM/Order"]].rename(columns={"day_part": "Period"}),
            right_align_cols=["AOV", "Net Rev./Order", "Var. CM/Order"],
        )

        comp_rows = [
            {"Component": "Rider Cost", "Amount": float(sl["rider_cost"].sum())},
            {"Component": "Packaging Cost", "Amount": float(sl["packaging_cost"].sum())},
        ]
        if fixed_night > 0:
            comp_rows.append({"Component": "Fixed Night Store Cost", "Amount": fixed_night})
        comp_df = pd.DataFrame(comp_rows)
        donut = px.pie(comp_df, names="Component", values="Amount", hole=0.55, color="Component",
                       color_discrete_map={"Rider Cost": ACCENT_CORAL, "Packaging Cost": ACCENT_PINK, "Fixed Night Store Cost": ACCENT_GREEN})
        style_fig(donut, f"Portfolio Operating Cost Composition ({fmt_inr(comp_df['Amount'].sum())})", height=280, margin=dict(l=20, r=20, t=54, b=20))
        render_plotly(donut)

    with right:
        cb = sl.groupby("day_part", as_index=False).agg(Rider=("rider_cost", "sum"), Packaging=("packaging_cost", "sum"))
        cb["Fixed Store Cost"] = cb["day_part"].map(lambda d: fixed_night if d == "Night" else 0.0)
        fig_cb = go.Figure()
        for name, col_hex in [("Rider", ACCENT_CORAL), ("Packaging", ACCENT_PINK), ("Fixed Store Cost", ACCENT_GREEN)]:
            fig_cb.add_trace(go.Bar(y=cb["day_part"], x=cb[name], name=name, orientation="h", marker_color=col_hex))
        style_fig(fig_cb, "Cost Breakdown (Since Launch)", height=310, margin=dict(l=64, r=28, t=54, b=36))
        fig_cb.update_layout(barmode="group")
        fig_cb.update_xaxes(tickprefix="₹")
        render_plotly(fig_cb)

        st.write("")
        ref_tbl = data["city_canc_ref"][data["city_canc_ref"]["city"].isin(cities)].copy()
        ref_tot = pd.DataFrame([{"city": "Total", "refund_transactions": ref_tbl["refund_transactions"].sum(), "refund_amount": ref_tbl["refund_amount"].sum()}])
        ref_tbl = pd.concat([ref_tbl[["city", "refund_transactions", "refund_amount"]], ref_tot], ignore_index=True)
        ref_tbl["Refund Transactions"] = ref_tbl["refund_transactions"].map(lambda v: f"{int(v):,}")
        ref_tbl["Refund-Date Amount"] = ref_tbl["refund_amount"].map(lambda v: f"₹{v:,.2f}")
        render_section_heading("Refund Attribution by City (All-Period: 10,005 | ₹3,374,553.45)")
        render_styled_table(
            ref_tbl[["city", "Refund Transactions", "Refund-Date Amount"]].rename(columns={"city": "City"}),
            right_align_cols=["Refund Transactions", "Refund-Date Amount"],
        )


def page_free_delivery_experiment(data: Dict[str, pd.DataFrame], exp_groups: List[str], exp_weeks: List[str]) -> None:
    render_page_heading("5. Free Delivery Experiment (Full ITT Population)")
    p = data["s5_primary"].iloc[0]

    render_kpi_row([
        ("Treatment Users", f"{int(p['treatment_users']):,}", "ITT Free Delivery"),
        ("Control Users", f"{int(p['control_users']):,}", "ITT Control"),
        ("Treatment Orders/User", f"{p['treatment_mean']:.4f}", "Post-Assignment"),
        ("Control Orders/User", f"{p['control_mean']:.4f}", "Post-Assignment"),
        ("Relative Lift", f"+{p['relative_lift_pct']:.2f}%", "Stage 5 | p < 0.001"),
    ])

    st.write("")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        st.markdown(
            f'<div class="summary-card"><div class="summary-title">DEMAND IMPACT — +{p["relative_lift_pct"]:.2f}% Relative Lift</div>'
            f'ITT N = <b>{int(p["treatment_users"] + p["control_users"]):,}</b> | ATE: <b>+{p["ate_absolute_diff"]:.4f}</b> night orders/user<br>'
            f'95% CI for ATE: [{p["bootstrap_abs_ci_low"]:.4f}, {p["bootstrap_abs_ci_high"]:.4f}]<br>'
            f'Welch p &lt; 0.001 | Statistically significant demand lift</div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            '<div class="summary-card"><div class="summary-title">ECONOMIC IMPACT (Full Experiment Population)</div>'
            'Night Variable CM/User: <b>-₹12.73</b> | Total Variable CM/User: <b>-₹7.75</b><br>'
            'Incremental Net Revenue/User: <b>-₹0.11</b><br>'
            'Conclusion: Demand lift did not translate into positive incremental contribution.</div>',
            unsafe_allow_html=True,
        )

    st.write("")
    arm_df = pd.DataFrame([
        {"Arm": "Control", "Assigned Users": f"{int(p['control_users']):,}", "Night Orders": f"{int(p['control_night_orders']):,}", "Orders/User": f"{p['control_mean']:.4f}"},
        {"Arm": "Free Delivery", "Assigned Users": f"{int(p['treatment_users']):,}", "Night Orders": f"{int(p['treatment_night_orders']):,}", "Orders/User": f"{p['treatment_mean']:.4f}"},
        {"Arm": "Total", "Assigned Users": f"{int(p['control_users'] + p['treatment_users']):,}", "Night Orders": f"{int(p['control_night_orders'] + p['treatment_night_orders']):,}", "Orders/User": "—"},
    ])
    if len(exp_groups) == 1:
        arm_df = arm_df[arm_df["Arm"].isin(exp_groups)]

    m1, m2 = st.columns([0.42, 0.58], gap="medium")
    with m1:
        render_section_heading("Treatment vs Control — ITT Comparison")
        render_styled_table(arm_df, right_align_cols=["Assigned Users", "Night Orders", "Orders/User"])
    with m2:
        wk = data["s5_weekly"][data["s5_weekly"]["week_label"].isin(exp_weeks)].sort_values("week_number")
        fig = go.Figure()
        if "Free Delivery" in exp_groups:
            fig.add_trace(go.Scatter(x=wk["week_label"], y=wk["treat_night_orders_per_user"], name="Free Delivery", mode="lines+markers", line=dict(color=ACCENT_CORAL, width=2.5)))
        if "Control" in exp_groups:
            fig.add_trace(go.Scatter(x=wk["week_label"], y=wk["control_night_orders_per_user"], name="Control", mode="lines+markers", line=dict(color=ACCENT_PINK, width=2.5)))
        style_fig(fig, "Weekly Night Orders / User (W9–W16)", height=275)
        render_plotly(fig)

    st.write("")
    b1, b2 = st.columns([0.58, 0.42], gap="medium")
    with b1:
        sec = data["s5_secondary"].copy()
        sec["Effect"] = sec["absolute_diff"].map(lambda v: f"{v:+.4f}")
        sec["95% CI"] = sec.apply(lambda r: f"[{r['ci_low']:.4f}, {r['ci_high']:.4f}]", axis=1)
        sec["Holm-Adjusted p"] = sec["holm_adjusted_p_value"].map(lambda v: f"{v:.4g}")
        render_section_heading("Stage 5 Secondary Results (Holm-Adjusted)")
        render_styled_table(
            sec[["metric", "Effect", "95% CI", "Holm-Adjusted p"]].rename(columns={"metric": "Metric Name"}),
            right_align_cols=["Effect", "95% CI", "Holm-Adjusted p"],
            height=290,
        )
    with b2:
        econ = data["s5_economic"].copy()
        econ["Impact/User"] = econ["per_user_ate"].map(lambda v: f"₹{v:,.2f}")
        econ["Estimated Total Impact"] = econ["estimated_treatment_population_impact"].map(lambda v: f"₹{v:,.2f}")
        render_section_heading("Stage 5 Incremental Economic Impact (ITT)")
        render_styled_table(
            econ[["metric_label", "Impact/User", "Estimated Total Impact"]].rename(columns={"metric_label": "Metric"}),
            right_align_cols=["Impact/User", "Estimated Total Impact"],
            height=290,
        )


def page_quality_methodology(data: Dict[str, pd.DataFrame], cities: List[str]) -> None:
    render_page_heading("6. Quality & Methodology")
    meta = data["meta"].iloc[0]

    render_kpi_row([
        ("Source Tables", str(int(meta["source_tables"])), "Gold & Prep Layers"),
        ("Delivered Orders", f"{int(data['orders_cube']['delivered_orders'].sum()):,}", "All-Period | 16 Weeks"),
        ("Refund Transactions", f"{int(meta['linked_refund_records']):,}", "Linked Refunds | All-Period"),
        ("Duplicates Removed", f"{int(meta['duplicates_removed']):,}", "Silver Deduplication"),
        ("Tests Passed", str(int(meta["automated_tests_passed"])), "Latest Pytest Run"),
    ])

    st.write("")
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        st.markdown(
            '<div class="recon-card"><div class="summary-title">Population Reconciliation</div>'
            'All-Period Delivered Orders: <b>316,981</b> (100.0%)<br>'
            'Pre-Launch (&lt; 28 Sep 2026): <b>143,255</b> (45.2%)<br>'
            'Since Launch (&ge; 28 Sep 2026): <b>173,726</b> (54.8%)</div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="recon-card"><div class="summary-title">Data Processing Reconciliation</div>'
            f'Bronze: <b>{int(meta["bronze_orders_rows"]):,}</b> &minus; Duplicates: <b>{int(meta["duplicates_removed"]):,}</b> = Retained: <b>{int(meta["retained_silver_records"]):,}</b><br>'
            f'Silver Base: <b>{int(meta["silver_base_orders"]):,}</b> + Refunds: <b>{int(meta["linked_refund_records"]):,}</b> (₹{meta["all_period_refund_amount"]:,.2f})<br>'
            f'Grain: Processing records &amp; linked refunds, not unique delivered orders.</div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'<div class="recon-card"><div class="summary-title">Experiment Population Integrity (Full ITT)</div>'
            f'ITT Users: <b>{int(meta["itt_assigned_users"]):,}</b> | Zero Delivered: <b>{int(meta["zero_delivered_users"]):,}</b><br>'
            f'No Delivered or Cancelled Orders: <b>{int(meta["zero_any_order_users"]):,}</b> | Cancelled-Only: <b>{int(meta["cancelled_only_users"]):,}</b><br>'
            f'148 users had cancelled-only activity (4,420 &minus; 4,272 = 148).</div>',
            unsafe_allow_html=True,
        )

    st.write("")
    b1, b2 = st.columns([0.58, 0.42], gap="medium")
    with b1:
        sub = data["orders_cube"][data["orders_cube"]["city"].isin(cities)]
        city_rec = sub.groupby("city", as_index=False).agg(all_period=("delivered_orders", "sum"))
        pre = sub[~sub["is_since_launch"]].groupby("city", as_index=False).agg(pre_launch=("delivered_orders", "sum"))
        sl = sub[sub["is_since_launch"]].groupby("city", as_index=False).agg(since_launch=("delivered_orders", "sum"))
        city_rec = city_rec.merge(pre, on="city", how="left").merge(sl, on="city", how="left").fillna(0)
        tot = pd.DataFrame([{"city": "Total", "all_period": city_rec["all_period"].sum(), "pre_launch": city_rec["pre_launch"].sum(), "since_launch": city_rec["since_launch"].sum()}])
        city_rec = pd.concat([city_rec, tot], ignore_index=True)
        for col in ["all_period", "pre_launch", "since_launch"]:
            city_rec[col] = city_rec[col].map(lambda v: f"{int(v):,}")
        render_section_heading("Fact & Population Reconciliation")
        render_styled_table(
            city_rec.rename(columns={"city": "City", "all_period": "All-Period", "pre_launch": "Pre-Launch", "since_launch": "Since Launch"}),
            right_align_cols=["All-Period", "Pre-Launch", "Since Launch"],
        )
    with b2:
        wk = data["s5_weekly"].sort_values("week_number")[["week_label", "treat_night_orders_per_user", "control_night_orders_per_user"]].copy()
        wk["Free Delivery"] = wk["treat_night_orders_per_user"].map(lambda v: f"{v:.4f}")
        wk["Control"] = wk["control_night_orders_per_user"].map(lambda v: f"{v:.4f}")
        render_section_heading("Stage 5 Weekly Reference (W9–W16 | Full ITT Population)")
        render_styled_table(
            wk[["week_label", "Free Delivery", "Control"]].rename(columns={"week_label": "Week"}),
            right_align_cols=["Free Delivery", "Control"],
        )

    st.markdown(
        '<div class="footer-note"><b>Reporting Population:</b> Pre-Launch before 28 September 2026 | Since Launch on or after 28 September 2026.<br>'
        '<b>Experiment Methodology:</b> Night Orders/User = Post-Assignment Night Delivered Orders / Assigned ITT Users, including zero-order users. Stage 5 reference is independent of City slicer selection.</div>',
        unsafe_allow_html=True,
    )


def reset_sidebar_filters() -> None:
    for key in ("flt_cities", "flt_dayparts", "flt_weeks", "flt_exp_groups", "flt_exp_weeks"):
        st.session_state[key] = []


def render_sidebar_controls(data: Dict[str, pd.DataFrame]) -> Tuple[str, List[str], List[str], List[str], List[str], List[str]]:
    all_cities = sorted(data["orders_cube"]["city"].unique().tolist())
    all_weeks = data["orders_cube"][["week_number", "week_label"]].drop_duplicates().sort_values("week_number")["week_label"].tolist()
    exp_weeks_all = data["s5_weekly"].sort_values("week_number")["week_label"].tolist()

    with st.sidebar:
        st.markdown('<div class="brand-title">ZIPTTO<br>NIGHT OWL</div><div class="brand-accent"></div>', unsafe_allow_html=True)
        st.markdown('<div class="sidebar-section-label">Navigation</div>', unsafe_allow_html=True)
        page = st.radio(
            "Navigation",
            [
                "1. Executive Overview",
                "2. Night Owl Operations",
                "3. City & Store Performance",
                "4. Profitability & Unit Economics",
                "5. Free Delivery Experiment",
                "6. Quality & Methodology",
            ],
            label_visibility="collapsed",
        )
        st.markdown('<div class="sidebar-section-label">Filters (Empty = All)</div>', unsafe_allow_html=True)
        raw_cities = st.multiselect("City", all_cities, placeholder="All Cities", key="flt_cities")
        raw_dayparts = st.multiselect("Day / Night", ["Day", "Night"], placeholder="All Periods", key="flt_dayparts")
        raw_weeks = st.multiselect("Week (W1–W16)", all_weeks, placeholder="All 16 Weeks", key="flt_weeks")
        raw_exp_groups = st.multiselect("Experiment Group", ["Free Delivery", "Control"], placeholder="All Arms", key="flt_exp_groups")
        raw_exp_weeks = st.multiselect("Experiment Week (W9–W16)", exp_weeks_all, placeholder="All Exp Weeks", key="flt_exp_weeks")
        st.button("Reset Filters", on_click=reset_sidebar_filters, width="stretch")

    return (
        page,
        raw_cities or all_cities,
        raw_dayparts or ["Day", "Night"],
        raw_weeks or all_weeks,
        raw_exp_groups or ["Free Delivery", "Control"],
        raw_exp_weeks or exp_weeks_all,
    )


def main() -> None:
    data = load_datasets()
    page, sel_cities, sel_dayparts, sel_weeks, sel_exp_groups, sel_exp_weeks = render_sidebar_controls(data)

    if page.startswith("1."):
        page_executive_overview(data, sel_cities, sel_dayparts, sel_weeks)
    elif page.startswith("2."):
        page_night_owl_operations(data, sel_cities, sel_weeks)
    elif page.startswith("3."):
        page_city_store_performance(data, sel_cities, sel_weeks)
    elif page.startswith("4."):
        page_profitability_unit_economics(data, sel_cities, sel_dayparts, sel_weeks)
    elif page.startswith("5."):
        page_free_delivery_experiment(data, sel_exp_groups, sel_exp_weeks)
    else:
        page_quality_methodology(data, sel_cities)


if __name__ == "__main__":
    main()
