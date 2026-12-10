from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from marketiq.constants import COLORS
from marketiq.components.formatting import format_compact_currency

CHART_COLORS = ["#2563EB", "#0F766E", "#8B5CF6", "#F59E0B", "#EC4899", "#06B6D4", "#64748B", "#84CC16", "#F97316", "#6366F1"]


def _style(fig, height: int = 340, *, legend: bool = False):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=18, r=22, t=34, b=22),
        font=dict(family="DM Sans, Inter, sans-serif", size=12, color="#475569"),
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="#FFFFFF",
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(bgcolor="#14243A", font=dict(color="#FFFFFF", family="DM Sans, sans-serif")),
    )
    fig.update_xaxes(showline=False, zeroline=False, gridcolor="#EEF2F7", tickfont=dict(color="#64748B"))
    fig.update_yaxes(showline=False, zeroline=False, gridcolor="#EEF2F7", tickfont=dict(color="#64748B"))
    return fig


def revenue_line_chart(series: pd.DataFrame, *, metric: str = "Net Revenue", title: str = "Revenue over time", height: int = 350):
    if series.empty or metric not in series:
        return go.Figure()
    fig = px.line(series, x="Order Date", y=metric, markers=True, color_discrete_sequence=[COLORS["blue"]])
    fig.update_traces(line=dict(width=3), marker=dict(size=7, line=dict(width=1.5, color="white")), fill="tozeroy", fillcolor="rgba(37,99,235,.08)")
    fig.update_layout(title=dict(text=title, x=0.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")))
    fig.update_xaxes(title="Date", tickformat="%b %Y" if len(series) > 35 else "%d %b")
    fig.update_yaxes(title="Revenue (INR)", tickprefix="₹", tickformat="~s")
    return _style(fig, height)


def revenue_bar_chart(summary: pd.DataFrame, *, label_column: str = "Category", value_column: str = "Net_Revenue", title: str = "Revenue by category", height: int = 350, horizontal: bool = False):
    if summary.empty or label_column not in summary or value_column not in summary:
        return go.Figure()
    view = summary.sort_values(value_column, ascending=not horizontal).copy()
    if horizontal:
        fig = px.bar(view, x=value_column, y=label_column, orientation="h", color_discrete_sequence=[COLORS["blue"]], text_auto=".2s")
        fig.update_yaxes(title="", categoryorder="total ascending")
        fig.update_xaxes(title="Net revenue (INR)", tickprefix="₹", tickformat="~s")
    else:
        fig = px.bar(view, x=label_column, y=value_column, color_discrete_sequence=[COLORS["blue"]], text_auto=".2s")
        fig.update_xaxes(title="", tickangle=-20)
        fig.update_yaxes(title="Net revenue (INR)", tickprefix="₹", tickformat="~s")
    fig.update_traces(marker_line_width=0, opacity=.92, textposition="outside", cliponaxis=False)
    fig.update_layout(title=dict(text=title, x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")))
    return _style(fig, height)


def donut_chart(summary: pd.DataFrame, *, label_column: str = "Category", value_column: str = "Net_Revenue", title: str = "Category contribution", height: int = 350):
    if summary.empty or label_column not in summary or value_column not in summary:
        return go.Figure()
    view = summary.loc[summary[value_column].fillna(0).gt(0)].sort_values(value_column, ascending=False).copy()
    if view.empty:
        return go.Figure()
    fig = px.pie(view, names=label_column, values=value_column, hole=.64, color_discrete_sequence=CHART_COLORS)
    fig.update_traces(textposition="outside", textinfo="percent", hole=.64, marker=dict(line=dict(color="white", width=3)),
                      hovertemplate="%{label}<br>Revenue: ₹%{value:,.0f}<br>Share: %{percent}<extra></extra>")
    fig.update_layout(title=dict(text=title, x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")),
                      annotations=[dict(text="Net<br>revenue", x=.5, y=.5, showarrow=False, font=dict(size=12, color="#64748B"))])
    return _style(fig, height, legend=True)


def product_bar_chart(summary: pd.DataFrame, *, value_column: str = "Net_Revenue", title: str = "Top products", limit: int = 10, height: int = 390):
    if summary.empty or value_column not in summary:
        return go.Figure()
    view = summary.nlargest(limit, value_column).sort_values(value_column, ascending=True)
    if view.empty:
        return go.Figure()
    metric_label = "Net revenue (INR)" if value_column == "Net_Revenue" else "Units sold"
    fig = px.bar(view, x=value_column, y="Product Name", orientation="h", color_discrete_sequence=[COLORS["blue"]], text_auto=".2s")
    fig.update_traces(marker_line_width=0, textposition="outside", cliponaxis=False, hovertemplate="%{y}<br>" + metric_label + ": %{x:,.2f}<extra></extra>")
    fig.update_xaxes(title=metric_label, tickprefix="₹" if value_column == "Net_Revenue" else "", tickformat="~s")
    fig.update_yaxes(title="", categoryorder="array", categoryarray=view["Product Name"].tolist())
    fig.update_layout(title=dict(text=title, x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")))
    return _style(fig, height)


def order_volume_chart(series: pd.DataFrame, *, title: str = "Unique orders over time", height: int = 320):
    if series.empty or "Orders" not in series:
        return go.Figure()
    fig = px.bar(series, x="Order Date", y="Orders", color_discrete_sequence=[COLORS["teal"]])
    fig.update_traces(marker_line_width=0, hovertemplate="%{x|%b %Y}<br>Unique orders: %{y:,}<extra></extra>")
    fig.update_xaxes(title="Period", tickformat="%b %Y")
    fig.update_yaxes(title="Unique orders", rangemode="tozero")
    fig.update_layout(title=dict(text=title, x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")))
    return _style(fig, height)


def scatter_chart(frame: pd.DataFrame, x: str, y: str, *, title: str, height: int = 370):
    if frame.empty:
        return go.Figure()
    data = frame[[x, y]].apply(pd.to_numeric, errors="coerce").dropna()
    if data.empty:
        return go.Figure()
    fig = px.scatter(data, x=x, y=y, opacity=.74, color_discrete_sequence=[COLORS["blue"]])
    fig.update_traces(marker=dict(size=9, line=dict(width=1, color="white")), hovertemplate=f"{x}: %{{x:,.3g}}<br>{y}: %{{y:,.3g}}<extra></extra>")
    if len(data) >= 3 and data[x].nunique() > 1:
        slope, intercept = np.polyfit(data[x].to_numpy(dtype=float), data[y].to_numpy(dtype=float), 1)
        xvals = np.linspace(data[x].min(), data[x].max(), 60)
        fig.add_trace(go.Scatter(x=xvals, y=slope*xvals+intercept, mode="lines", name="Linear fit", line=dict(color=COLORS["amber"], width=2, dash="dash")))
    fig.update_layout(title=dict(text=title, x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")), showlegend=len(fig.data) > 1)
    fig.update_xaxes(title=x)
    fig.update_yaxes(title=y)
    return _style(fig, height, legend=len(fig.data) > 1)


def regression_chart(regression: dict, *, height: int = 390):
    if not regression.get("available"):
        return go.Figure()
    data = regression["series"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=data["Order Date"], y=data["Net Revenue"], mode="markers+lines", name="Observed monthly revenue", line=dict(color=COLORS["blue"], width=2), marker=dict(size=7)))
    fig.add_trace(go.Scatter(x=data["Order Date"], y=data["Fitted Revenue"], mode="lines", name="Least-squares trend", line=dict(color=COLORS["amber"], width=2.5, dash="dash")))
    fig.update_layout(title=dict(text="Observed revenue and fitted linear trend", x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")), legend=dict(orientation="h", y=1.03, x=1, xanchor="right"))
    fig.update_xaxes(title="Month", tickformat="%b %Y")
    fig.update_yaxes(title="Net revenue (INR)", tickprefix="₹", tickformat="~s")
    return _style(fig, height, legend=True)


def cumulative_chart(frame: pd.DataFrame, *, height: int = 360):
    if frame.empty:
        return go.Figure()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=frame["Order Date"], y=frame["Net Revenue"], mode="lines+markers", name="Period revenue", line=dict(color=COLORS["blue"], width=2), yaxis="y"))
    fig.add_trace(go.Scatter(x=frame["Order Date"], y=frame["Cumulative Revenue"], mode="lines", name="Cumulative revenue", line=dict(color=COLORS["teal"], width=3), fill="tozeroy", fillcolor="rgba(15,118,110,.08)", yaxis="y2"))
    fig.update_layout(title=dict(text="Revenue and cumulative revenue", x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")),
        yaxis=dict(title="Period revenue (INR)", tickprefix="₹", tickformat="~s", gridcolor="#EEF2F7"),
        yaxis2=dict(title="Cumulative (INR)", tickprefix="₹", tickformat="~s", overlaying="y", side="right", showgrid=False),
        xaxis=dict(title="Month", tickformat="%b %Y"), legend=dict(orientation="h", y=1.03, x=1, xanchor="right"))
    return _style(fig, height, legend=True)


def rate_chart(frame: pd.DataFrame, *, height: int = 340):
    if frame.empty:
        return go.Figure()
    data = frame.dropna(subset=["Rate (₹ / month)"])
    if data.empty:
        return go.Figure()
    colors = [COLORS["teal"] if val >= 0 else COLORS["red"] for val in data["Rate (₹ / month)"]]
    fig = go.Figure(go.Bar(x=data["Month"], y=data["Rate (₹ / month)"], marker_color=colors, hovertemplate="%{x}<br>Rate: ₹%{y:,.0f} per month<extra></extra>"))
    fig.update_layout(title=dict(text="Change in monthly revenue per month", x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")))
    fig.update_xaxes(title="Month")
    fig.update_yaxes(title="Rate (INR / month)", tickprefix="₹", tickformat="~s", zeroline=True, zerolinecolor="#94A3B8")
    return _style(fig, height)


def histogram_chart(frame: pd.DataFrame, value_column: str, *, title: str, currency: bool = True, height: int = 350):
    if frame.empty or value_column not in frame:
        return go.Figure()
    data = pd.to_numeric(frame[value_column], errors="coerce").dropna()
    if data.empty:
        return go.Figure()
    fig = px.histogram(data, x=data, nbins=24, color_discrete_sequence=[COLORS["blue"]])
    fig.update_traces(marker_line_color="white", marker_line_width=1, opacity=.9, hovertemplate="Range: %{x}<br>Frequency: %{y}<extra></extra>")
    fig.update_layout(title=dict(text=title, x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")), bargap=.08)
    fig.update_xaxes(title="Spend per customer (INR)" if currency else value_column, tickprefix="₹" if currency else "", tickformat="~s" if currency else None)
    fig.update_yaxes(title="Customers / observations", rangemode="tozero")
    return _style(fig, height)


def regional_category_chart(frame: pd.DataFrame, *, height: int = 390):
    if frame.empty or "Location" not in frame or "Category" not in frame:
        return go.Figure()
    fig = px.bar(frame, x="Location", y="Net Revenue", color="Category", barmode="group", color_discrete_sequence=CHART_COLORS)
    fig.update_layout(title=dict(text="Net revenue by region and category", x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")))
    fig.update_xaxes(title="City / region", tickangle=-20)
    fig.update_yaxes(title="Net revenue (INR)", tickprefix="₹", tickformat="~s")
    return _style(fig, height, legend=True)


def correlation_heatmap(corr: pd.DataFrame, *, height: int = 350):
    if corr.empty:
        return go.Figure()
    fig = px.imshow(corr, text_auto=".2f", color_continuous_scale=[[0, "#DBEAFE"], [.5, "#FFFFFF"], [1, "#0F766E"]], zmin=-1, zmax=1, aspect="auto")
    fig.update_layout(title=dict(text="Pearson correlation matrix", x=.02, y=.98, font=dict(size=14, color="#14243A", family="Manrope, sans-serif")), coloraxis_colorbar=dict(title="r"))
    return _style(fig, height)
