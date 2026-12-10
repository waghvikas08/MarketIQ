from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from io import BytesIO
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.graphics.shapes import Drawing, Line, Rect, String

from marketiq.components.formatting import format_currency, format_number, format_percent
from marketiq.services.calculations import (
    calculate_kpis,
    category_summary,
    format_date_range,
    product_summary,
    time_series,
)
from marketiq.services.math_analysis import (
    cumulative_revenue,
    descriptive_statistics,
    monthly_regression,
    pearson_correlation,
    product_month_matrix,
    rate_of_change,
)

NAVY = colors.HexColor("#14243A")
BLUE = colors.HexColor("#2563EB")
TEAL = colors.HexColor("#0F766E")
MUTED = colors.HexColor("#64748B")
PALE = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#DCE4EE")
FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"


def _register_fonts() -> None:
    if "MarketIQSans" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("MarketIQSans", str(FONT_DIR / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("MarketIQSans-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))


def _styles():
    _register_fonts()
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("MarketIQTitle", parent=base["Title"], fontName="MarketIQSans-Bold", fontSize=22, leading=27, textColor=NAVY, spaceAfter=5),
        "subtitle": ParagraphStyle("MarketIQSubtitle", parent=base["Normal"], fontName="MarketIQSans", fontSize=9, leading=14, textColor=MUTED),
        "h1": ParagraphStyle("MarketIQH1", parent=base["Heading1"], fontName="MarketIQSans-Bold", fontSize=15, leading=20, textColor=NAVY, spaceBefore=8, spaceAfter=7, keepWithNext=True),
        "h2": ParagraphStyle("MarketIQH2", parent=base["Heading2"], fontName="MarketIQSans-Bold", fontSize=10.5, leading=14, textColor=NAVY, spaceBefore=7, spaceAfter=5, keepWithNext=True),
        "body": ParagraphStyle("MarketIQBody", parent=base["BodyText"], fontName="MarketIQSans", fontSize=8.7, leading=13, textColor=colors.HexColor("#334155"), spaceAfter=5),
        "small": ParagraphStyle("MarketIQSmall", parent=base["BodyText"], fontName="MarketIQSans", fontSize=7.5, leading=10.5, textColor=MUTED, spaceAfter=3),
        "formula": ParagraphStyle("MarketIQFormula", parent=base["BodyText"], fontName="MarketIQSans", fontSize=8.5, leading=12, textColor=NAVY, leftIndent=7, rightIndent=7, borderColor=BORDER, borderWidth=.5, borderPadding=6, backColor=PALE, spaceBefore=3, spaceAfter=6),
    }


def _paragraph(text: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text)).replace("\n", "<br/>"), style)


def _table(rows, widths, *, header=True, font_size=8, alignments=None):
    table = Table(rows, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), .35, BORDER),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("FONTNAME", (0, 0), (-1, -1), "MarketIQSans"),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#334155")), 
    ]
    if header:
        commands.extend([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "MarketIQSans-Bold"),
        ])
        if len(rows) > 1:
            commands.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]))
    if alignments:
        for index, alignment in enumerate(alignments):
            commands.append(("ALIGN", (index, 0), (index, -1), alignment))
    table.setStyle(TableStyle(commands))
    return table


def _bar_drawing(summary: pd.DataFrame, label_column: str, value_column: str, title: str, width: float = 500, height: float = 205) -> Drawing:
    drawing = Drawing(width, height)
    drawing.add(String(0, height - 15, title, fontName="MarketIQSans-Bold", fontSize=10, fillColor=NAVY))
    if summary.empty or label_column not in summary or value_column not in summary:
        drawing.add(String(12, height / 2, "No data available for this chart.", fontName="MarketIQSans", fontSize=8, fillColor=MUTED))
        return drawing
    data = summary.sort_values(value_column, ascending=False).head(6).copy()
    maximum = max(float(data[value_column].max()), 1.0)
    left = 130
    right = width - 70
    top = height - 34
    row_height = min(24, (height - 52) / max(len(data), 1))
    bar_height = min(12, row_height * .58)
    drawing.add(Line(left, 22, left, top, strokeColor=BORDER, strokeWidth=.7))
    for index, (_, row) in enumerate(data.iterrows()):
        y = top - (index + 1) * row_height + (row_height - bar_height) / 2
        label = str(row[label_column])[:20]
        value = float(row[value_column])
        bar_width = max(1, (right - left) * value / maximum)
        drawing.add(String(0, y + 1, label, fontName="MarketIQSans", fontSize=7.3, fillColor=NAVY))
        drawing.add(Rect(left, y, bar_width, bar_height, fillColor=BLUE, strokeColor=None, rx=3, ry=3))
        drawing.add(String(min(left + bar_width + 5, width - 66), y + 2, format_currency(value), fontName="MarketIQSans", fontSize=7, fillColor=MUTED))
    return drawing


def _line_drawing(series: pd.DataFrame, title: str, width: float = 500, height: float = 205) -> Drawing:
    drawing = Drawing(width, height)
    drawing.add(String(0, height - 15, title, fontName="MarketIQSans-Bold", fontSize=10, fillColor=NAVY))
    if series.empty or "Net Revenue" not in series:
        drawing.add(String(12, height / 2, "No dated revenue observations are available.", fontName="MarketIQSans", fontSize=8, fillColor=MUTED))
        return drawing
    data = series.tail(12).copy().reset_index(drop=True)
    values = pd.to_numeric(data["Net Revenue"], errors="coerce").fillna(0).to_numpy(dtype=float)
    if len(values) == 0:
        return drawing
    left, right, bottom, top = 50, width - 15, 34, height - 36
    low, high = float(values.min()), float(values.max())
    span = high - low if high != low else max(abs(high), 1.0)
    drawing.add(Line(left, bottom, right, bottom, strokeColor=BORDER, strokeWidth=.8))
    drawing.add(Line(left, bottom, left, top, strokeColor=BORDER, strokeWidth=.8))
    points = []
    for index, value in enumerate(values):
        x = left + ((right - left) * index / max(len(values) - 1, 1))
        y = bottom + ((top - bottom) * (value - low) / span)
        points.append((x, y))
    for first, second in zip(points, points[1:]):
        drawing.add(Line(first[0], first[1], second[0], second[1], strokeColor=BLUE, strokeWidth=2))
    for x, y in points:
        drawing.add(Rect(x - 2.3, y - 2.3, 4.6, 4.6, fillColor=BLUE, strokeColor=colors.white, strokeWidth=.5))
    for index in {0, len(data) // 2, len(data) - 1}:
        label = pd.Timestamp(data.iloc[index]["Order Date"]).strftime("%b %y")
        x = points[index][0]
        drawing.add(String(x - 13, 19, label, fontName="MarketIQSans", fontSize=6.8, fillColor=MUTED))
    drawing.add(String(0, top - 2, format_currency(high), fontName="MarketIQSans", fontSize=6.8, fillColor=MUTED))
    drawing.add(String(0, bottom, format_currency(low), fontName="MarketIQSans", fontSize=6.8, fillColor=MUTED))
    return drawing


def _footer(canvas, doc):
    canvas.saveState()
    width, _ = A4
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(.5)
    canvas.line(doc.leftMargin, 15 * mm, width - doc.rightMargin, 15 * mm)
    canvas.setFont("MarketIQSans", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, 10 * mm, "MarketIQ · Academic e-commerce analytics prototype")
    canvas.drawRightString(width - doc.rightMargin, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf_report(
    *,
    dataset_name: str,
    dataset_source: str,
    frame: pd.DataFrame,
    processing_report: dict,
    filters: dict,
    insights: list[str],
) -> bytes:
    """Generate a readable, filter-aware PDF report with computed chart drawings."""
    if frame.empty:
        raise ValueError("The current filter scope has no records. Adjust filters before generating a report.")
    data = frame.copy()
    kpis = calculate_kpis(data, discount_available=processing_report.get("discount_available"))
    categories = category_summary(data)
    products = product_summary(data)
    monthly = time_series(data, "MS")
    style = _styles()
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=17 * mm,
        leftMargin=17 * mm,
        topMargin=16 * mm,
        bottomMargin=21 * mm,
        title="MarketIQ Analytics Report",
        author="MarketIQ",
        subject="E-commerce sales intelligence report",
    )
    story = []
    story.append(Paragraph("MarketIQ", style["title"]))
    story.append(Paragraph("E-Commerce Sales Intelligence Report", style["h1"]))
    story.append(_paragraph("Turn Your E-Commerce Data Into Business Intelligence.", style["subtitle"]))
    story.append(Spacer(1, 7))
    story.append(_table([
        ["Dataset", "Source", "Report generated", "Date scope"],
        [dataset_name, dataset_source, datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC"), format_date_range(filters.get("date_range"))],
        ["Filtered records", format_number(len(data)), "Unique orders", format_number(kpis["unique_orders"])],
    ], [105, 92, 115, 150], font_size=7.8))
    story.append(Spacer(1, 10))
    story.append(_paragraph(
        "This report is calculated from the active, cleaned dataset and the global filters shown above. Customer identifiers are not included; customer analysis is aggregated.",
        style["body"],
    ))

    story.append(Paragraph("1. Dataset and data-quality summary", style["h1"]))
    quality_rows = [
        ["Measure", "Result", "Measure", "Result"],
        ["Uploaded rows", format_number(processing_report.get("input_rows", len(data))), "Retained rows", format_number(processing_report.get("retained_rows", len(data)))],
        ["Exact duplicates removed", format_number(processing_report.get("duplicates_removed", 0)), "Rows excluded", format_number(processing_report.get("excluded_rows", 0))],
        ["Missing values (source)", format_number(processing_report.get("missing_total", 0)), "Flagged rows", format_number(processing_report.get("flagged_rows", 0))],
        ["Invalid dates", format_number(processing_report.get("invalid_dates", 0)), "Invalid quantities", format_number(processing_report.get("invalid_quantities", 0))],
        ["Invalid unit prices", format_number(processing_report.get("invalid_prices", 0)), "Invalid discount rates", format_number(processing_report.get("invalid_discount_rates", 0))],
    ]
    story.append(_table(quality_rows, [130, 80, 130, 80], font_size=7.7))
    for note in processing_report.get("cleaning_notes", [])[:5]:
        story.append(_paragraph("• " + note, style["small"]))

    story.append(Paragraph("2. KPI summary", style["h1"]))
    discount_display = format_currency(kpis["discount_amount"]) if kpis["discount_available"] else "Not provided"
    kpi_rows = [
        ["Metric", "Calculated result", "Definition"],
        ["Gross sales", format_currency(kpis["gross_sales"]), "Σ (Quantity × Unit Price)"],
        ["Discount amount", discount_display, "Σ line-level discounts; source-field rule noted above"],
        ["Net sales", format_currency(kpis["net_sales"]), "Gross sales − discounts"],
        ["Net revenue", format_currency(kpis["net_revenue"]), "Net sales − refunds, when supplied"],
        ["Unique orders", format_number(kpis["unique_orders"]), "Distinct Order ID values"],
        ["Units sold", format_number(kpis["units_sold"], 1), "Σ Quantity"],
        ["Average order value", format_currency(kpis["average_order_value"]), "Net revenue ÷ unique orders"],
        ["Average selling price", format_currency(kpis["average_selling_price"]), "Net revenue ÷ units sold"],
    ]
    story.append(_table(kpi_rows, [115, 100, 205], font_size=7.8))

    story.append(Paragraph("3. Sales and product analysis", style["h1"]))
    if not monthly.empty:
        story.append(_line_drawing(monthly, "Monthly net revenue (INR)"))
        story.append(Spacer(1, 5))
    if not categories.empty:
        story.append(_bar_drawing(categories, "Category", "Net_Revenue", "Net revenue by category (INR)"))
        story.append(Spacer(1, 7))
    if not products.empty:
        story.append(Paragraph("Top products by net revenue", style["h2"]))
        product_rows = [["Product", "Category", "Units sold", "Net revenue", "Share"]]
        for _, row in products.head(8).iterrows():
            product_rows.append([
                str(row["Product Name"])[:34],
                str(row.get("Category", "Not provided"))[:22] if pd.notna(row.get("Category")) else "Not provided",
                format_number(row["Units_Sold"], 1),
                format_currency(row["Net_Revenue"]),
                format_percent(row["Contribution (%)"], 1),
            ])
        story.append(_table(product_rows, [125, 95, 55, 88, 62], font_size=7.3))

    story.append(Paragraph("4. Mathematical methods and results", style["h1"]))
    stats_source = pd.to_numeric(data.get("Line Net Revenue", pd.Series(dtype=float)), errors="coerce")
    stats = descriptive_statistics(stats_source)
    stat_rows = [
        ["Descriptive statistic", "Result", "Method"],
        ["Mean line net revenue", format_currency(stats["mean"], 2), "Arithmetic mean"],
        ["Median line net revenue", format_currency(stats["median"], 2), "Middle observation"],
        ["Mode", ", ".join(format_currency(value, 2) for value in stats["mode"]) or "No repeated value", "Most frequent exact value(s)"],
        ["Minimum / maximum", f"{format_currency(stats['min'], 2)} / {format_currency(stats['max'], 2)}", "Observed values"],
        ["Range", format_currency(stats["range"], 2), "Maximum − minimum"],
        ["Sample variance / SD", f"{format_currency(stats['variance'], 2)} / {format_currency(stats['std_dev'], 2)}", "Sample formula, n − 1"],
    ]
    story.append(_table(stat_rows, [130, 120, 175], font_size=7.4))
    story.append(_paragraph("Formula: x̄ = Σx/n; s² = Σ(x − x̄)²/(n − 1); s = √s². The series is line net revenue from the active filter scope.", style["formula"]))

    matrix = product_month_matrix(data)
    if matrix["dimensions"] != (0, 0):
        story.append(_paragraph(
            f"Matrix application: Q has {matrix['dimensions'][0]} product rows × {matrix['dimensions'][1]} month columns; "
            f"Qᵀ × p dimensions: {matrix['multiplication_dimensions']}. The price vector uses the quantity-weighted average unit price for each product in the selected scope. This produces gross revenue by month before discounts.",
            style["body"],
        ))
        if not matrix["revenue_by_month"].empty:
            matrix_rows = [["Month", "Matrix gross revenue"]]
            for _, row in matrix["revenue_by_month"].tail(6).iterrows():
                matrix_rows.append([str(row["Month"]), format_currency(row["Gross Revenue (Qᵀ × p)"], 2)])
            story.append(_table(matrix_rows, [140, 150], font_size=7.4))

    numeric_candidates = [column for column in ["Discount Rate", "Unit Price", "Quantity", "Line Gross Sales", "Line Net Revenue"] if column in data]
    correlation = None
    if len(numeric_candidates) >= 2:
        xcol = "Discount Rate" if "Discount Rate" in numeric_candidates else "Unit Price"
        ycol = "Quantity" if "Quantity" in numeric_candidates and xcol != "Quantity" else numeric_candidates[-1]
        if xcol != ycol:
            correlation = pearson_correlation(data, xcol, ycol)
    if correlation and correlation.get("available"):
        story.append(_paragraph(
            f"Pearson correlation: r({correlation['x_column']}, {correlation['y_column']}) = {correlation['coefficient']:.3f} across {correlation['observations']:,} paired observations. "
            "This describes association only; correlation does not prove causation.",
            style["body"],
        ))
    else:
        story.append(_paragraph("Correlation: not calculated because the selected variables do not have enough valid, varying observations.", style["body"]))

    regression = monthly_regression(data)
    if regression.get("available"):
        story.append(_paragraph(
            f"Linear regression on observed monthly net revenue: {regression['equation']}; slope {format_currency(regression['slope'], 2)} per month; "
            f"intercept {format_currency(regression['intercept'], 2)}; R² {regression['r_squared']:.3f}. This is an observed trend summary, not a guaranteed forecast.",
            style["body"],
        ))
    else:
        story.append(_paragraph("Linear regression: " + regression.get("reason", "insufficient monthly observations."), style["body"]))

    changes = rate_of_change(data)
    valid_changes = changes.dropna(subset=["Rate (₹ / month)"])
    if not valid_changes.empty:
        latest = valid_changes.iloc[-1]
        story.append(_paragraph(
            f"Discrete rate of change: most recent month-to-month change was {format_currency(latest['Rate (₹ / month)'], 2)} per month. "
            "For consecutive monthly buckets, Δt = 1 month and rate = Δrevenue/Δt.",
            style["body"],
        ))
    cumulative = cumulative_revenue(data)
    if not cumulative.empty:
        story.append(_paragraph(
            f"Cumulative sales: running sum over the selected monthly buckets = {format_currency(cumulative['Cumulative Revenue'].iloc[-1], 2)}. "
            "This discrete sum is distinct from continuous integration, which would represent area under a revenue-rate curve.",
            style["body"],
        ))

    story.append(Paragraph("5. Key insights and conclusion", style["h1"]))
    for insight in insights[:5]:
        story.append(_paragraph("• " + insight, style["body"]))
    story.append(_paragraph(
        "Conclusion: the report summarizes the selected dataset and filter scope using transparent arithmetic, descriptive statistics and trend analysis. "
        "Results should be interpreted in the context of data quality and coverage.",
        style["body"],
    ))
    story.append(Paragraph("Limitations", style["h2"]))
    limitations = [
        "Sample data is synthetic and is labelled as such; uploaded data remains in the active browser session only and is not stored by MarketIQ.",
        "Customer values are aggregated. Correlation indicates association, not causation; regression describes the observed period and is not a guaranteed prediction.",
        "Tax, cancellations, returns and refunds are outside the calculations unless an explicit Refund Amount field was supplied. Missing or invalid optional discount/refund values are reported and handled according to the cleaning notes.",
        "Currency is displayed as INR; MarketIQ does not perform currency conversion or verify the source dataset.",
    ]
    for limitation in limitations:
        story.append(_paragraph("• " + limitation, style["small"]))

    document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
