from __future__ import annotations

import pandas as pd

from marketiq.services.calculations import category_summary, period_comparison, product_summary, time_series


def build_insights(frame: pd.DataFrame, filters: dict | None = None, full_frame: pd.DataFrame | None = None) -> list[str]:
    """Create short insights only from the active, filtered records."""
    if frame.empty:
        return ["No records match the selected filters. Reset filters to see the full dataset."]
    insights: list[str] = []
    cats = category_summary(frame)
    if not cats.empty:
        top = cats.sort_values("Net_Revenue", ascending=False).iloc[0]
        if top["Net_Revenue"] > 0:
            insights.append(f"{top['Category']} leads the selected period with {top['Contribution (%)']:.1f}% of net revenue.")
    products = product_summary(frame)
    if not products.empty:
        top_product = products.sort_values("Net_Revenue", ascending=False).iloc[0]
        insights.append(f"{top_product['Product Name']} is the top product by net revenue in the selected scope.")
    monthly = time_series(frame, "MS")
    if len(monthly) > 0:
        best = monthly.loc[monthly["Net Revenue"].idxmax()]
        insights.append(f"{pd.Timestamp(best['Order Date']).strftime('%B %Y')} is the highest-revenue month in the selected scope.")
    if full_frame is not None and filters:
        comparison = period_comparison(full_frame, filters)
        if comparison.get("available") and comparison.get("growth_percent") is not None:
            growth = comparison["growth_percent"]
            direction = "up" if growth > 0 else "down" if growth < 0 else "unchanged"
            insights.append(
                f"Net revenue is {direction} {abs(growth):.1f}% versus the previous equal-length period "
                f"({comparison['previous_start']:%d %b}–{comparison['previous_end']:%d %b})."
            )
    if not insights:
        insights.append("There is not enough category, product or date detail in this scope to produce a ranked insight.")
    return insights[:4]
