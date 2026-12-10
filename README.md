# MarketIQ

**Turn Your E-Commerce Data Into Business Intelligence.**

MarketIQ is a working academic e-commerce sales intelligence application built with Python and Streamlit. Load a synthetic demo or CSV/XLSX file, inspect its data quality, explicitly process it, explore interactive analytics and LAUC applications, and generate filter-aware PDF and CSV reports. This is an analytics prototype — it is **not** an online store and does not process payments, carts or checkouts.

## Quick start

Python 3.10+ is recommended.

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`). The app initializes with the **MarketIQ synthetic sample** so the dashboard works immediately. No database, API key or account is required.

To run the automated service and Streamlit page smoke tests:

```bash
python -m unittest discover -s tests -v
```

## Demonstration workflow

1. Open **Upload dataset** from the landing page.
2. Choose **Use sample dataset**, or upload a CSV / `.xlsx` workbook.
3. Review detected fields, data types, missing values, duplicates, invalid dates and numeric values. Map unfamiliar headers if needed.
4. Select **CLEAN AND PROCESS DATASET**. The original input remains separate from the cleaned working dataset; the page reports retained, duplicate and excluded rows.
5. Open the dashboard and use the sidebar date, category, city/region and payment filters. Reset the filters at any time.
6. Visit **Mathematical analysis** for the six LAUC modules.
7. Open **Reports & exports**, generate the PDF, and download the report or CSV summaries.

The sample contains **1,261 synthetic source rows**; its current cleaning rules retain **1,253 order lines**. It intentionally includes a small number of duplicates, invalid required values, missing optional values and discount-format examples so the validation workflow can be demonstrated. Sample KPIs are calculated from the CSV at runtime; they are not hard-coded.

## Pages and navigation

The app has ten views: a landing page, upload/setup, overview, sales, products, customers, regions, mathematical analysis, reports and dataset management. Dashboard views share a persistent navigation sidebar, active-dataset header and global filters.

| Specification route | Streamlit route |
|---|---|
| `/` | `/` |
| `/upload` | `/upload` |
| `/app/overview` | `/app-overview` |
| `/app/sales` | `/app-sales` |
| `/app/products` | `/app-products` |
| `/app/customers` | `/app-customers` |
| `/app/regions` | `/app-regions` |
| `/app/math` | `/app-math` |
| `/app/reports` | `/app-reports` |
| `/app/data` | `/app-data` |

Streamlit currently supports only **single-segment page URLs**, not nested route paths. The `app-*` paths are the closest native, working equivalents; all navigation uses Streamlit page links. No reverse-proxy workaround is required to run or demonstrate the application.

## Supported dataset schema

Required fields are **Order ID**, **Order Date**, **Product Name**, **Quantity** and **Unit Price**. Category, discount, customer, location, payment and refund fields are optional. Common aliases such as `order_number`, `date`, `product`, `qty`, `price`, `customer_id`, `city` and `payment_method` are recognized automatically. The upload page also offers manual schema mapping.

| MarketIQ field | Purpose | Required |
|---|---|---:|
| Order ID | Distinct order counts; multiple product lines can share an ID | Yes |
| Order Date | Daily/monthly trends and time analysis | Yes |
| Product Name | Product ranking | Yes |
| Quantity | Unit counts and line revenue | Yes |
| Unit Price | Gross sales | Yes |
| Category | Category comparisons | Optional |
| Discount Rate | Discount calculations; accepts decimal, percent-string or percent-point form | Optional |
| Discount Amount | Direct per-line discount amount, used in preference to Discount Rate if both exist | Optional |
| Customer ID | Aggregated, anonymized customer analysis | Optional |
| City / Region | Regional filters and comparisons | Optional |
| Payment Method | Global filter | Optional |
| Refund Amount | Per-line refund subtraction from net sales | Optional |

CSV and `.xlsx` files up to **25 MB** and **200,000 rows** are supported. Excel files are read with `openpyxl`; macros and embedded formulas are not executed. Empty, corrupt, unsupported and incompatible files receive clear errors.

## Data validation and cleaning rules

- The original source DataFrame is kept separately from the cleaned active dataset in Streamlit session memory. Uploaded data is not written to disk or a database.
- Exact duplicate rows across recognized MarketIQ fields are removed during processing. Repeated Order IDs are retained because they can represent different product lines in the same order.
- Rows missing Order ID, Order Date, Product Name, a positive numeric Quantity or a non-negative numeric Unit Price are excluded after the row-level reason/counts are shown. Invalid numeric text is not silently coerced to zero.
- A discount rate of `0.10`, `10` or `10%` is normalized to decimal `0.10`; numeric values greater than 1 and up to 100 are treated as percentage points. Negative rates and values above 100 are flagged. A generic `Discount` header is left for the user to map to **Discount Rate** or **Discount Amount**.
- If a direct Discount Amount field is present and has valid values, it takes precedence over Discount Rate. Missing/invalid optional discount and refund values are flagged and treated as zero for the affected line calculations; the processing notes make this assumption visible. Missing discount fields are reported as unavailable rather than as a real zero discount.
- Refund amounts are subtracted only when a usable Refund Amount field is supplied. Tax, cancelled orders and return policies are outside the analysis unless represented by source data.
- Unrecognized columns remain in the original in-memory upload and are excluded from analytics. Customer IDs are masked in previews, omitted from the cleaned CSV export and never shown in customer tables or the PDF.
- Optional missing fields do not block analytics. Dependent pages explain when their source field is unavailable.

## Calculation definitions

All calculations are based on valid line records in the active, filtered dataset.

- **Gross sales** = `Σ(Quantity × Unit Price)`
- **Discount amount** = `Σ(Quantity × Unit Price × Discount Rate)` or the supplied direct discount amount
- **Net sales** = `Gross sales − Discount amount`
- **Net revenue** = `Net sales − refunds`, if a Refund Amount field is usable
- **Unique orders** = count of distinct Order ID values, not row count
- **Units sold** = `Σ Quantity`
- **Average order value** = `Net revenue ÷ unique orders`
- **Average selling price** = `Net revenue ÷ units sold`
- **Category contribution** = `Category net revenue ÷ filtered total net revenue × 100`
- **Period growth** = `(current − previous) ÷ previous × 100`; percentage growth is N/A for a zero or unavailable baseline
- **Cumulative revenue** = running sum of daily/monthly revenue
- **Rate of change** = `Δ revenue ÷ Δ time`, with units shown as INR per month for consecutive monthly buckets

The mathematics page documents its sample-variance denominator, matrix dimensions and price-vector assumption. Matrix revenue uses the product-by-month quantity matrix multiplied by a quantity-weighted base-price vector; it represents gross sales before discounts and can differ from line-by-line gross revenue if a product's unit price varies. Correlation is not causation. Regression describes the observed period and is not a guaranteed forecast. The cumulative chart is a discrete running sum, distinct from continuous integration.

## Reports and exports

The PDF report is built in memory with ReportLab and includes dataset/filter details, data-quality and cleaning notes, calculated KPIs, vector charts, top products, data-derived insights, mathematical results, conclusion and limitations. A bundled DejaVu Sans font (license included under `assets/fonts/`) supports the INR symbol and mathematical characters in the PDF.

Exports include:

- Filter-aware PDF report.
- Filtered/cleaned CSV (Customer ID omitted for privacy).
- KPI summary CSV.

Chart-image export is intentionally omitted; the PDF includes printable vector charts and interactive Plotly visualizations remain available in the app.

## Project structure

```text
app.py                         Streamlit entry point and page registry
pages/                         Streamlit route wrappers
web/                            Vercel-ready React/Vite browser application
web/src/                        Browser-side data, calculations, views and exports
web/package.json                Frontend dependencies and build/test scripts
web/tests/                      Frontend calculation and render smoke tests
marketiq/pages/                 Ten modular Streamlit view renderers
marketiq/components/            Theme, navigation, KPI, chart and table components
marketiq/services/              Loading, cleaning, calculations, math, insights and PDF services
data/sample_dataset.csv         Synthetic demo data only
assets/fonts/                   Bundled PDF font and license
requirements.txt                Python/Streamlit runtime dependencies
tests/                          Streamlit service and page smoke tests
```

## Vercel-compatible web build

The `web/` directory contains a Vercel-compatible React/Vite version of MarketIQ. It runs its analytics in the browser and does not require a server API, database, or environment variables. The original Python/Streamlit app remains at the repository root for local use and Streamlit-compatible hosting; Vercel must build from `web/`, not the repository root (the root `app.py` is a Streamlit script, not a Vercel Python function).

```bash
npm --prefix web ci
npm --prefix web test
npm --prefix web run build
```

For Vercel, set the project root directory to **`web`** and use the Vite framework. `web/vercel.json` declares the build command and output directory. Uploaded data stays in the visitor's browser memory and is not sent to a MarketIQ backend.

## Privacy, scope and limitations

- There are no user accounts, authentication, cloud database, Supabase integration, permanent upload storage or enterprise-security claims in this first version.
- `.streamlit/config.toml` disables Streamlit CORS/XSRF checks so the academic preview can be embedded on Arena. Treat this as a local/demo configuration only; do not expose it on a public network without restoring appropriate protections and configuring trusted origins.
- Uploaded files live only in the current Streamlit session. Reset the dataset or end the session to clear the active in-memory data.
- Customer analysis is aggregated; personal customer identifiers are masked in the UI and excluded from reports/exports.
- Location maps, theme switching, chart-image downloads, forecasting and shopping/payment flows are not implemented. A labelled regional bar chart is used instead of a map because arbitrary city values cannot always be mapped reliably.
- The default currency is INR; no currency conversion, tax inference or external data enrichment is performed.
- Student, institution and faculty details are editable placeholders on the landing page. Replace them with approved project information before presenting.
