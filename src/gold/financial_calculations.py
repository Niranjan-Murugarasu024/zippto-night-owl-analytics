"""
Verified order-level financial calculation functions for Stage 3 Gold.
"""

import pandas as pd


def compute_net_gmv(gmv: pd.Series, refund_amount: pd.Series) -> pd.Series:
    """Net GMV = GMV - Refund Amount."""
    return (gmv - refund_amount).astype("float64")


def compute_net_revenue(
    net_gmv: pd.Series,
    discount: pd.Series,
    delivery_fee: pd.Series,
    gross_margin_rate: float,
) -> pd.Series:
    """Net Revenue = gross_margin_rate * (Net GMV - Discount) + Delivery Fee."""
    return (gross_margin_rate * (net_gmv - discount) + delivery_fee).astype("float64")


def compute_variable_cm(
    net_revenue: pd.Series,
    rider_cost: pd.Series,
    packaging_cost: pd.Series,
) -> pd.Series:
    """Variable Contribution Margin = Net Revenue - Rider Cost - Packaging Cost."""
    return (net_revenue - rider_cost - packaging_cost).astype("float64")
