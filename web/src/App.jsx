import React, { useMemo, useRef, useState } from 'react';
import Papa from 'papaparse';
import {
  Activity, BarChart3, Boxes, Calculator, ChevronDown, CircleHelp, Database, FileBarChart2,
  Home, MapPin, Menu, RotateCcw, ShieldCheck, ShoppingBag, Upload, Users, X,
} from 'lucide-react';
import {
  canonicalizeRows, detectMapping, FIELD_DEFS, parseCsvText, processDataset, readUploadFile,
} from './data.js';
import {
  computeMetrics, currency, dimensionSummary, filterRows, number, percent,
} from './analytics.js';
import {
  CustomersView, DataView, HomeView, MathView, OverviewView, ProductsView, RegionsView,
  ReportsView, SalesView,
} from './views.jsx';
import { DataTable, PageHeading, Panel, SelectField } from './ui.jsx';
import sampleCsv from '../../data/sample_dataset.csv?raw';

const NAV_ITEMS = [
  { id: 'home', label: 'Home', icon: Home, group: 'OVERVIEW' },
  { id: 'overview', label: 'Dashboard', icon: BarChart3, group: 'OVERVIEW' },
  { id: 'sales', label: 'Sales', icon: Activity, group: 'ANALYTICS' },
  { id: 'products', label: 'Products', icon: Boxes, group: 'ANALYTICS' },
  { id: 'customers', label: 'Customers', icon: Users, group: 'ANALYTICS' },
  { id: 'regions', label: 'Regions', icon: MapPin, group: 'ANALYTICS' },
  { id: 'math', label: 'Math analysis', icon: Calculator, group: 'ANALYTICS' },
  { id: 'reports', label: 'Reports & exports', icon: FileBarChart2, group: 'TOOLS' },
  { id: 'data', label: 'Dataset manager', icon: Database, group: 'TOOLS' },
  { id: 'upload', label: 'Upload dataset', icon: Upload, group: 'TOOLS' },
];
const ANALYTIC_PAGES = new Set(['overview', 'sales', 'products', 'customers', 'regions', 'math', 'reports']);
const SAMPLE_ROWS = parseCsvText(sampleCsv);
const SAMPLE_DATA = processDataset(SAMPLE_ROWS);

function formatDateRange(start, end) {
  if (!start && !end) return 'All dates';
  const options = { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' };
  const date = (value) => value ? new Date(`${value}T00:00:00Z`).toLocaleDateString('en-IN', options) : '…';
  return `${date(start)} – ${date(end)}`;
}

function Sidebar({ page, setPage, mobileOpen, closeMobile }) {
  const groups = [...new Set(NAV_ITEMS.map((item) => item.group))];
  return <>
    {mobileOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={closeMobile} />}
    <aside className={`sidebar ${mobileOpen ? 'sidebar-open' : ''}`}>
      <div className="brand"><span className="brand-mark">M</span><div><strong>MarketIQ</strong><small>SALES INTELLIGENCE</small></div><button className="mobile-close" onClick={closeMobile} aria-label="Close navigation"><X size={18} /></button></div>
      <div className="sidebar-dataset"><span className="dataset-live-dot" /> <span>LOCAL WORKSPACE</span><ChevronDown size={14} /></div>
      <nav aria-label="Main navigation">
        {groups.map((group) => <div className="nav-group" key={group}><div className="nav-caption">{group}</div>{NAV_ITEMS.filter((item) => item.group === group).map(({ id, label, icon: Icon }) => <button key={id} className={`nav-item ${page === id ? 'nav-active' : ''}`} onClick={() => { setPage(id); closeMobile(); }}><Icon size={17} strokeWidth={page === id ? 2.2 : 1.8} /><span>{label}</span>{id === 'upload' && <span className="nav-new">NEW</span>}</button>)}</div>)}
      </nav>
      <div className="sidebar-bottom"><div className="sidebar-status"><span className="status-dot teal-dot" /><span>Browser-only processing</span></div><div className="sidebar-foot">MarketIQ · Academic analytics<br />INR · No account required</div></div>
    </aside>
  </>;
}

function FilterBar({ rows, filters, setFilters, onReset }) {
  const categories = [...new Set(rows.map((row) => row.category).filter(Boolean))].sort();
  const regions = [...new Set(rows.flatMap((row) => [row.region, row.city]).filter((value) => value && value !== 'Not provided'))].sort();
  const paymentMethods = [...new Set(rows.map((row) => row.paymentMethod).filter((value) => value && value !== 'Not provided'))].sort();
  const patch = (key, value) => setFilters((previous) => ({ ...previous, [key]: value }));
  return <div className="filter-bar">
    <div className="filter-heading"><span className="filter-icon"><Activity size={15} /></span><div><strong>Global filters</strong><small>Applied to all analytics</small></div></div>
    <label className="date-filter"><span>From</span><input type="date" value={filters.startDate} onChange={(event) => patch('startDate', event.target.value)} /></label>
    <label className="date-filter"><span>To</span><input type="date" value={filters.endDate} onChange={(event) => patch('endDate', event.target.value)} /></label>
    <SelectField label="Category" value={filters.category} onChange={(value) => patch('category', value)} options={['All', ...categories]} />
    <SelectField label="City / region" value={filters.region} onChange={(value) => patch('region', value)} options={['All', ...regions]} />
    <SelectField label="Payment" value={filters.payment} onChange={(value) => patch('payment', value)} options={['All', ...paymentMethods]} />
    <button className="reset-filter" onClick={onReset} title="Reset filters"><RotateCcw size={15} /><span>Reset</span></button>
  </div>;
}

function UploadView({ staged, setStaged, onLoadSample, onProcess }) {
  const inputRef = useRef(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [dragging, setDragging] = useState(false);
  const handleFile = async (file) => {
    if (!file) return;
    setError('');
    if (file.size > 25 * 1024 * 1024) {
      setError('This file is larger than 25 MB. Choose a smaller file.');
      return;
    }
    setBusy(true);
    try {
      const rawRows = await readUploadFile(file);
      if (rawRows.length > 200000) throw new Error('This file has more than 200,000 data rows. Reduce it before uploading.');
      const headers = Object.keys(rawRows[0] || {});
      setStaged({ rawRows, name: file.name, source: 'Uploaded file', mapping: detectMapping(headers), size: file.size });
    } catch (exception) {
      setStaged(null);
      setError(exception.message || 'The file could not be read.');
    } finally {
      setBusy(false);
    }
  };
  const stagedMapping = staged?.mapping || {};
  let canonical = null;
  let mappingError = '';
  let processedPreview = null;
  if (staged) {
    try { canonical = canonicalizeRows(staged.rawRows, stagedMapping); }
    catch (exception) { mappingError = exception.message; }
    if (!mappingError && canonical && canonical.missingRequired.length === 0) {
      try { processedPreview = processDataset(staged.rawRows, stagedMapping); }
      catch (exception) { mappingError = exception.message; }
    }
  }
  const mapping = canonical?.mapping || stagedMapping;
  const requiredMissing = canonical?.missingRequired || FIELD_DEFS.filter((field) => field.required && !mapping[field.key]).map((field) => field.key);
  const usedForOther = (fieldKey) => new Set(Object.entries(mapping).filter(([key]) => key !== fieldKey).map(([, header]) => header));
  const updateMapping = (fieldKey, source) => setStaged((previous) => ({ ...previous, mapping: { ...previous.mapping, [fieldKey]: source || undefined } }));
  const visibleOptional = FIELD_DEFS.filter((field) => !field.required && (!mapping[field.key] || staged?.rawRows?.some((row) => row[mapping[field.key]] === undefined)));
  const previewRows = canonical?.rows.slice(0, 7) || [];
  const displayValue = (field, row) => {
    if (field.key === 'customerId' && row[field.key]) return 'Customer · masked';
    return row[field.key] == null || String(row[field.key]).trim() === '' ? '—' : String(row[field.key]);
  };
  const columns = FIELD_DEFS.filter((field) => field.required || mapping[field.key]).slice(0, 7);

  return <>
    <PageHeading eyebrow="DATA SETUP · STEP 1" title="Upload & validate" description="Choose a CSV or XLSX file, map unfamiliar headers and review data quality before processing." />
    <div className="upload-layout">
      <div className="upload-main">
        <div className={`drop-zone ${dragging ? 'drop-zone-active' : ''}`} onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); handleFile(event.dataTransfer.files[0]); }}>
          <input ref={inputRef} type="file" accept=".csv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" hidden onChange={(event) => handleFile(event.target.files?.[0])} />
          <div className="drop-icon"><Upload size={22} /></div><strong>{busy ? 'Reading your file…' : 'Drop your dataset here'}</strong><span>CSV or Excel workbook (.xlsx) · up to 25 MB · 200,000 rows</span>
          <button className="btn btn-primary" disabled={busy} onClick={() => inputRef.current?.click()}>{busy ? 'Please wait…' : 'Browse files'}</button>
          {error && <div className="inline-error">{error}</div>}
        </div>
        <div className="or-divider"><span>OR START WITH THE DEMO</span></div>
        <div className="sample-callout"><div className="sample-icon"><Database size={19} /></div><div><strong>MarketIQ synthetic sample</strong><span>1,261 sample rows with realistic quality examples. No real customer data.</span></div><button className="btn btn-outline btn-small" onClick={onLoadSample}>Use sample</button></div>
      </div>
      <aside className="upload-aside"><div className="aside-icon"><ShieldCheck size={21} /></div><h3>Your file stays local</h3><p>Upload parsing, cleaning and analysis run in this browser. MarketIQ does not send the file to an app server.</p><div className="aside-rule" /><strong>Required fields</strong><ul><li>Order ID</li><li>Order Date</li><li>Product Name</li><li>Quantity</li><li>Unit Price</li></ul><small>Optional fields unlock more analysis. Missing optional values are reported and never silently invented.</small></aside>
    </div>

    {staged && <div className="staged-section">
      <PageHeading eyebrow="SOURCE REVIEW" title={staged.name} description={`${number(staged.rawRows.length)} rows · ${number(staged.headers?.length || Object.keys(staged.rawRows[0] || {}).length)} columns · source retained separately in memory`} action={<button className="text-button" onClick={() => setStaged(null)}>Clear upload <X size={15} /></button>} />
      <Panel title="Map source headers" subtitle="Required fields must map to distinct columns. Generic “Discount” is not assumed to be an amount or a rate.">
        <div className="mapping-grid">{FIELD_DEFS.filter((field) => field.required).map((field) => <label className="field" key={field.key}><span>{field.label} <b className="required-marker">Required</b></span><select value={stagedMapping[field.key] || ''} onChange={(event) => updateMapping(field.key, event.target.value)}><option value="">Choose a source column</option>{Object.keys(staged.rawRows[0] || {}).map((header) => <option key={header} value={header} disabled={usedForOther(field.key).has(header)}>{header}</option>)}</select></label>)}</div>
        <details className="optional-mapping"><summary>Optional field mapping <span>Category, discounts, customer, location, payment and refunds</span></summary><div className="mapping-grid optional-grid">{FIELD_DEFS.filter((field) => !field.required).map((field) => <label className="field" key={field.key}><span>{field.label}</span><select value={stagedMapping[field.key] || ''} onChange={(event) => updateMapping(field.key, event.target.value)}><option value="">Not mapped</option>{Object.keys(staged.rawRows[0] || {}).map((header) => <option key={header} value={header} disabled={usedForOther(field.key).has(header)}>{header}</option>)}</select></label>)}</div><p className="field-help">Map a generic Discount column only when you know whether it contains a rate (for example 10%) or a direct amount.</p></details>
        {mappingError && <div className="inline-error">{mappingError}</div>}
        {requiredMissing.length > 0 && <div className="inline-warning">Still required: {requiredMissing.map((key) => FIELD_DEFS.find((field) => field.key === key)?.label || key).join(', ')}</div>}
        {processedPreview && <div className="quality-strip"><span><strong>{number(processedPreview.report.inputRows)}</strong> source rows</span><span><strong>{number(processedPreview.report.retainedRows)}</strong> retained</span><span><strong>{number(processedPreview.report.duplicatesRemoved)}</strong> duplicates removed</span><span><strong>{number(processedPreview.report.excludedRows)}</strong> excluded</span><span><strong>{number(processedPreview.report.flaggedRows)}</strong> flagged</span></div>}
        <div className="preview-label">Recognized preview · Customer IDs are masked</div>
        {previewRows.length ? <DataTable columns={columns.map((field) => ({ key: field.key, label: field.label }))} rows={previewRows.map((row, index) => ({ ...row, id: index, customerId: row.customerId ? 'Customer · masked' : '—' }))} /> : <p className="muted-copy">Map all required headers to preview recognized fields.</p>}
        <div className="process-row"><span>Source upload stays unchanged; the processed dataset is a separate in-memory copy.</span><button className="btn btn-primary" disabled={!processedPreview || !!mappingError || requiredMissing.length > 0} onClick={() => onProcess({ ...processedPreview, name: staged.name, source: staged.source, size: staged.size })}>Clean & process <ChevronDown size={16} className="rotate-minus" /></button></div>
      </Panel>
    </div>}
  </>;
}

function downloadBlob(content, filename, type) {
  const blob = content instanceof Blob ? content : new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

function cleanedExport(rows) {
  return rows.map((row) => ({
    'Order ID': row.orderId,
    'Order Date': row.orderDate,
    'Product Name': row.productName,
    Category: row.category,
    Quantity: row.quantity,
    'Unit Price': row.unitPrice,
    'Gross Sales': row.gross,
    Discount: row.discount,
    'Net Sales': row.netSales,
    Refund: row.refundAmount,
    'Net Revenue': row.netRevenue,
    City: row.city,
    Region: row.region,
    'Payment Method': row.paymentMethod,
  }));
}

function exportCsv(rows) {
  downloadBlob(Papa.unparse(cleanedExport(rows)), 'MarketIQ_filtered_cleaned_data.csv', 'text/csv;charset=utf-8');
}

function exportKpis(rows, datasetName) {
  const metrics = computeMetrics(rows);
  const rowsOut = [
    { Metric: 'Dataset', Value: datasetName },
    { Metric: 'Filtered order lines', Value: metrics.lines },
    { Metric: 'Gross sales (INR)', Value: metrics.gross.toFixed(2) },
    { Metric: 'Discounts (INR)', Value: metrics.discounts.toFixed(2) },
    { Metric: 'Net sales (INR)', Value: metrics.netSales.toFixed(2) },
    { Metric: 'Refunds (INR)', Value: metrics.refunds.toFixed(2) },
    { Metric: 'Net revenue (INR)', Value: metrics.netRevenue.toFixed(2) },
    { Metric: 'Unique orders', Value: metrics.orders },
    { Metric: 'Units sold', Value: metrics.units },
    { Metric: 'Average order value (INR)', Value: metrics.averageOrderValue?.toFixed(2) ?? 'N/A' },
  ];
  downloadBlob(Papa.unparse(rowsOut), 'MarketIQ_kpi_summary.csv', 'text/csv;charset=utf-8');
}

async function exportPdf(rows, data, filters) {
  const { jsPDF } = await import('jspdf');
  const doc = new jsPDF({ unit: 'pt', format: 'a4' });
  const metrics = computeMetrics(rows);
  const margin = 42;
  const contentWidth = 511;
  let y = 132;
  const money = (value) => `INR ${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(Number(value || 0))}`;
  const ensureSpace = (height) => {
    if (y + height <= 780) return;
    doc.addPage();
    y = 52;
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(10);
    doc.setTextColor(35, 107, 99);
    doc.text('MARKETIQ  /  SALES PERFORMANCE REPORT · CONTINUED', margin, y);
    y += 22;
  };
  const section = (title) => {
    ensureSpace(30);
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(13);
    doc.setTextColor(31, 58, 74);
    doc.text(title, margin, y + 12);
    y += 21;
  };
  const table = (headers, body, widths) => {
    const rowPadding = 5;
    const headerHeight = 23;
    ensureSpace(headerHeight + 12);
    doc.setFillColor(35, 107, 99);
    doc.rect(margin, y, contentWidth, headerHeight, 'F');
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(8);
    doc.setTextColor(255, 255, 255);
    let x = margin;
    headers.forEach((header, index) => {
      const alignRight = index > 0;
      doc.text(String(header), alignRight ? x + widths[index] - rowPadding : x + rowPadding, y + 15, { align: alignRight ? 'right' : 'left' });
      x += widths[index];
    });
    y += headerHeight;
    body.forEach((row, rowIndex) => {
      const lines = row.map((value, index) => doc.splitTextToSize(String(value ?? '—'), Math.max(25, widths[index] - rowPadding * 2)));
      const height = Math.max(19, Math.max(...lines.map((cell) => cell.length)) * 10 + 8);
      ensureSpace(height);
      if (rowIndex % 2 === 0) {
        doc.setFillColor(247, 249, 250);
        doc.rect(margin, y, contentWidth, height, 'F');
      }
      doc.setDrawColor(231, 235, 238);
      doc.line(margin, y + height, margin + contentWidth, y + height);
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(54, 73, 88);
      x = margin;
      row.forEach((value, index) => {
        const textY = y + 12;
        const alignRight = index > 0;
        doc.text(lines[index], alignRight ? x + widths[index] - rowPadding : x + rowPadding, textY, { align: alignRight ? 'right' : 'left' });
        x += widths[index];
      });
      y += height;
    });
    y += 11;
  };

  doc.setFillColor(16, 36, 56);
  doc.rect(0, 0, 595, 110, 'F');
  doc.setTextColor(255, 255, 255);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(10);
  doc.text('MARKETIQ  /  E-COMMERCE INTELLIGENCE', margin, 34);
  doc.setFontSize(23);
  doc.text('Sales performance report', margin, 66);
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(9);
  doc.text(`${data.name}  ·  ${formatDateRange(filters.startDate, filters.endDate)}`, margin, 89);
  doc.setTextColor(34, 49, 63);

  section('Key performance indicators');
  table(['KPI', 'Value'], [
    ['Gross sales', money(metrics.gross)], ['Discounts', money(metrics.discounts)],
    ['Net sales', money(metrics.netSales)], ['Refunds', money(metrics.refunds)],
    ['Net revenue', money(metrics.netRevenue)], ['Unique orders', number(metrics.orders)],
    ['Units sold', number(metrics.units)], ['Average order value', metrics.averageOrderValue == null ? 'N/A' : money(metrics.averageOrderValue)],
    ['Average selling price', metrics.averageSellingPrice == null ? 'N/A' : money(metrics.averageSellingPrice)],
  ], [340, 171]);

  section('Monthly revenue');
  table(['Month', 'Orders', 'Units', 'Net revenue'], aggregateRowsByMonth(rows).slice(-18).map((item) => [item.month, number(item.orders), number(item.units), money(item.netRevenue)]), [160, 90, 90, 171]);
  section('Top products');
  table(['Product', 'Units', 'Orders', 'Net revenue'], productSummaryForReport(rows).slice(0, 10).map((item) => [item.product, number(item.units), number(item.orders), money(item.netRevenue)]), [211, 80, 80, 140]);
  section('Quality & calculation notes');
  const notes = [
    `Rows: ${data.report.retainedRows} retained; ${data.report.duplicatesRemoved} exact duplicates removed; ${data.report.excludedRows} excluded; ${data.report.flaggedRows} flagged.`,
    'Gross sales = quantity × unit price. Net revenue = gross sales − discount − supplied refunds.',
    'Orders count distinct order IDs. Growth is not calculated against a zero baseline.',
    'Customer identifiers are omitted from this report. Source rows remain separate in this browser session.',
    'This report describes the selected data scope. Correlation is not causation; observed trends are not forecasts.',
  ];
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(9);
  doc.setTextColor(65, 83, 96);
  for (const note of notes) {
    const wrapped = doc.splitTextToSize(`• ${note}`, contentWidth);
    const height = wrapped.length * 13 + 5;
    ensureSpace(height);
    doc.text(wrapped, margin, y + 10);
    y += height;
  }
  const pages = doc.getNumberOfPages();
  for (let page = 1; page <= pages; page += 1) {
    doc.setPage(page);
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(8);
    doc.setTextColor(120, 132, 143);
    doc.text(`MarketIQ · Generated ${new Date().toISOString().slice(0, 10)} · Page ${page} of ${pages}`, margin, 820);
  }
  doc.save('MarketIQ_Report.pdf');
}
function aggregateRowsByMonth(rows) {
  const groups = new Map();
  for (const row of rows) {
    const month = row.orderDate.slice(0, 7);
    if (!groups.has(month)) groups.set(month, { month, netRevenue: 0, units: 0, ordersSet: new Set() });
    const group = groups.get(month); group.netRevenue += row.netRevenue; group.units += row.quantity; group.ordersSet.add(row.orderId);
  }
  return [...groups.values()].sort((a, b) => a.month.localeCompare(b.month)).map(({ ordersSet, ...group }) => ({ ...group, orders: ordersSet.size }));
}

function productSummaryForReport(rows) {
  const groups = new Map();
  for (const row of rows) {
    if (!groups.has(row.productName)) groups.set(row.productName, { product: row.productName, netRevenue: 0, units: 0, orderSet: new Set() });
    const item = groups.get(row.productName); item.netRevenue += row.netRevenue; item.units += row.quantity; item.orderSet.add(row.orderId);
  }
  return [...groups.values()].sort((a, b) => b.netRevenue - a.netRevenue).map(({ orderSet, ...item }) => ({ ...item, orders: orderSet.size }));
}

function App() {
  const [data, setData] = useState(() => ({ ...SAMPLE_DATA, name: 'MarketIQ synthetic sample', source: 'Synthetic sample data' }));
  const [page, setPage] = useState('home');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [staged, setStaged] = useState(null);
  const [filters, setFilters] = useState({ startDate: '', endDate: '', category: 'All', region: 'All', payment: 'All' });
  const filteredRows = useMemo(() => filterRows(data.rows, filters), [data.rows, filters]);
  const metrics = useMemo(() => computeMetrics(filteredRows), [filteredRows]);
  const setCleanedData = (next) => {
    setData(next);
    setStaged(null);
    setFilters({ startDate: '', endDate: '', category: 'All', region: 'All', payment: 'All' });
    setPage('overview');
  };
  const loadSample = () => setCleanedData({ ...SAMPLE_DATA, name: 'MarketIQ synthetic sample', source: 'Synthetic sample data' });
  const resetFilters = () => setFilters({ startDate: '', endDate: '', category: 'All', region: 'All', payment: 'All' });
  const handleProcessUpload = (processed) => setCleanedData(processed);
  const hasCustomerIds = Boolean(data.report.fieldMapping?.customerId);
  const pageLabel = NAV_ITEMS.find((item) => item.id === page)?.label || 'Dashboard';
  const showFilters = ANALYTIC_PAGES.has(page);

  const renderPage = () => {
    if (page === 'home') return <HomeView rows={filteredRows} onNavigate={setPage} onLoadSample={loadSample} onUpload={() => setPage('upload')} />;
    if (page === 'upload') return <UploadView staged={staged} setStaged={setStaged} onLoadSample={loadSample} onProcess={handleProcessUpload} />;
    if (page === 'overview') return <OverviewView rows={filteredRows} onNavigate={setPage} />;
    if (page === 'sales') return <SalesView rows={filteredRows} discountAvailable={data.report.discountAvailable} />;
    if (page === 'products') return <ProductsView rows={filteredRows} />;
    if (page === 'customers') return <CustomersView rows={filteredRows} hasCustomerIds={hasCustomerIds} />;
    if (page === 'regions') return <RegionsView rows={filteredRows} />;
    if (page === 'math') return <MathView rows={filteredRows} />;
    if (page === 'reports') return <ReportsView rows={filteredRows} report={data.report} datasetName={data.name} onPdf={() => exportPdf(filteredRows, data, filters)} onCsv={() => exportCsv(filteredRows)} onSummaryCsv={() => exportKpis(filteredRows, data.name)} />;
    return <DataView data={data} onReset={loadSample} onCsv={() => exportCsv(data.rows)} />;
  };

  return <div className="app-shell">
    <Sidebar page={page} setPage={setPage} mobileOpen={mobileOpen} closeMobile={() => setMobileOpen(false)} />
    <div className="main-column">
      <header className="topbar"><button className="mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu size={20} /></button><div className="breadcrumb"><span>MarketIQ</span><i>/</i><strong>{pageLabel}</strong></div><div className="topbar-actions"><span className="privacy-badge"><ShieldCheck size={14} /> Local processing</span><button className="top-upload" onClick={() => setPage('upload')}><Upload size={15} /> <span>Upload data</span></button><button className="help-button" title="About MarketIQ" onClick={() => setPage('home')}><CircleHelp size={18} /></button></div></header>
      {showFilters && <FilterBar rows={data.rows} filters={filters} setFilters={setFilters} onReset={resetFilters} />}
      <main className={`main-content ${page === 'home' ? 'main-home' : ''}`}>
        {page === 'home' && <div className="data-context"><span className="context-dot" /> Active dataset <strong>{data.name}</strong> <span>·</span> <strong>{number(metrics.lines)}</strong> filtered lines</div>}
        {renderPage()}
        <footer className="page-footer"><span>MarketIQ · Academic sales intelligence</span><span>INR · Derived from active data · Not financial advice</span></footer>
      </main>
    </div>
  </div>;
}

export default App;
