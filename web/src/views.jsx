import React from 'react';
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import {
  Activity, ArrowRight, BarChart3, Boxes, Calculator, ChartNoAxesCombined, CircleDollarSign,
  Download, FileBarChart2, MapPin, ShieldCheck, ShoppingBag, Sparkles, Users,
} from 'lucide-react';
import {
  aggregateBy, computeMetrics, correlation, currency, customerSummary, dailySeries,
  descriptiveStats, dimensionSummary, formatMonth, insightsFor, linearRegression,
  monthlySeries, number, percent, productMonthMatrix, productSummary, rateOfChange,
} from './analytics.js';
import { ChartFrame, DataTable, EmptyState, MetricCard, PageHeading, Panel } from './ui.jsx';

const colors = ['#236B63', '#5B8D80', '#E7A95B', '#7899B6', '#A9C7B6', '#CF8167', '#8493A9', '#D8BC84'];
const chartMargin = { top: 8, right: 8, left: 4, bottom: 0 };
const axisStyle = { fill: '#7D8B99', fontSize: 11 };
const tooltipStyle = { border: '1px solid #E5EAF0', borderRadius: 12, boxShadow: '0 14px 35px rgba(16,36,56,.12)', fontSize: 12 };
const tooltipMoney = (value, name) => [currency(value), name === 'netRevenue' ? 'Net revenue' : name === 'gross' ? 'Gross sales' : name === 'netSales' ? 'Net sales' : name];
const tooltipCount = (value, name) => [number(value), name === 'orders' ? 'Unique orders' : name === 'units' ? 'Units' : name];

export function HomeView({ rows, onNavigate, onLoadSample, onUpload }) {
  const metrics = computeMetrics(rows);
  return <div className="home-page">
    <section className="hero">
      <div className="hero-copy">
        <div className="eyebrow hero-eyebrow"><span className="pulse-dot" /> E-COMMERCE SALES INTELLIGENCE</div>
        <h1>Turn your sales data<br /><span>into a clearer next move.</span></h1>
        <p>Explore revenue, products and customer trends with transparent calculations — all processed privately in your browser.</p>
        <div className="hero-actions">
          <button className="btn btn-primary" onClick={() => onNavigate('overview')}>Explore dashboard <ArrowRight size={17} /></button>
          <button className="btn btn-secondary" onClick={onUpload}>Upload your data</button>
        </div>
        <div className="hero-note"><ShieldCheck size={15} /> Uploaded data stays in this browser session; MarketIQ has no server-side dataset storage.</div>
      </div>
      <div className="hero-visual" aria-hidden="true">
        <div className="visual-label">NET REVENUE · SAMPLE</div>
        <strong>{currency(metrics.netRevenue, true)}</strong>
        <div className="visual-sub">Synthetic demo data · INR</div>
        <div className="mini-bars">{[34, 48, 39, 60, 54, 76, 66, 89, 71, 100, 82, 93].map((height, index) => <i key={index} style={{ height: `${height}%`, opacity: .38 + index * .05 }} />)}</div>
        <div className="visual-footer"><span><span className="legend-dot" /> observed revenue</span><span>Sample only</span></div>
      </div>
      <div className="hero-orb hero-orb-one" /><div className="hero-orb hero-orb-two" />
    </section>

    <div className="section-intro"><div><div className="eyebrow">YOUR WORKSPACE</div><h2>Start with the data you have</h2></div><span>Sample figures are calculated from the bundled synthetic dataset.</span></div>
    <div className="metric-grid four">
      <MetricCard label="Net revenue" value={currency(metrics.netRevenue, true)} helper="After discounts & refunds" icon={CircleDollarSign} tone="teal" />
      <MetricCard label="Unique orders" value={number(metrics.orders)} helper="Distinct order IDs" icon={ShoppingBag} tone="blue" />
      <MetricCard label="Units sold" value={number(metrics.units)} helper="Summed line quantities" icon={Boxes} tone="gold" />
      <MetricCard label="Customers" value={number(metrics.customers)} helper="When customer IDs exist" icon={Users} tone="purple" />
    </div>
    <div className="feature-grid">
      <button className="feature-card" onClick={() => onNavigate('overview')}><span className="feature-icon teal"><ChartNoAxesCombined size={21} /></span><strong>Explore analytics</strong><span>Revenue trends, order volume and filter-aware KPIs.</span><ArrowRight size={16} className="feature-arrow" /></button>
      <button className="feature-card" onClick={onUpload}><span className="feature-icon blue"><Download size={21} /></span><strong>Validate a dataset</strong><span>Map columns and review cleaning before processing.</span><ArrowRight size={16} className="feature-arrow" /></button>
      <button className="feature-card" onClick={() => onNavigate('math')}><span className="feature-icon gold"><Calculator size={21} /></span><strong>Apply the math</strong><span>Statistics, matrix analysis and observed trends.</span><ArrowRight size={16} className="feature-arrow" /></button>
    </div>
    <div className="privacy-strip"><ShieldCheck size={19} /><span><strong>Private by design.</strong> File contents are processed in-memory in your browser and are not uploaded to a MarketIQ backend.</span><span className="privacy-tag">NO SERVER STORAGE</span></div>
  </div>;
}

export function OverviewView({ rows, onNavigate }) {
  const metrics = computeMetrics(rows);
  const monthly = monthlySeries(rows);
  const categories = dimensionSummary(rows, 'category').slice(0, 6);
  const products = productSummary(rows).slice(0, 6);
  const insights = insightsFor(rows).slice(0, 3);
  return <>
    <PageHeading eyebrow="WORKSPACE · OVERVIEW" title="Sales overview" description="A filter-aware snapshot of the orders and revenue in your current dataset." action={<button className="btn btn-outline btn-small" onClick={() => onNavigate('reports')}><FileBarChart2 size={16} /> Create report</button>} />
    <div className="metric-grid four">
      <MetricCard label="Net revenue" value={currency(metrics.netRevenue, true)} helper="Net sales less refunds" icon={CircleDollarSign} tone="teal" />
      <MetricCard label="Unique orders" value={number(metrics.orders)} helper={`${number(metrics.lines)} order lines`} icon={ShoppingBag} tone="blue" />
      <MetricCard label="Units sold" value={number(metrics.units)} helper="Quantity summed across lines" icon={Boxes} tone="gold" />
      <MetricCard label="Average order value" value={metrics.averageOrderValue == null ? 'N/A' : currency(metrics.averageOrderValue, true)} helper="Net revenue ÷ unique orders" icon={Activity} tone="purple" />
    </div>
    <div className="content-grid two-one">
      <Panel title="Revenue over time" subtitle="Monthly net revenue in the filtered period">
        {monthly.length ? <ChartFrame><ResponsiveContainer width="100%" height="100%"><AreaChart data={monthly} margin={chartMargin}><defs><linearGradient id="revFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#236B63" stopOpacity={.2} /><stop offset="100%" stopColor="#236B63" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#EDF1F5" vertical={false} /><XAxis dataKey="label" tick={axisStyle} axisLine={false} tickLine={false} /><YAxis tick={axisStyle} axisLine={false} tickLine={false} tickFormatter={(value) => currency(value, true)} width={78} /><Tooltip contentStyle={tooltipStyle} formatter={tooltipMoney} /><Area type="monotone" dataKey="netRevenue" stroke="#236B63" strokeWidth={2.6} fill="url(#revFill)" activeDot={{ r: 5, strokeWidth: 0 }} /></AreaChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No revenue in this scope" body="Adjust the global filters or process a dataset with valid order dates." />}
      </Panel>
      <Panel title="Category mix" subtitle="Net revenue by category">
        {categories.length ? <ChartFrame><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={categories} dataKey="netRevenue" nameKey="key" innerRadius={68} outerRadius={102} paddingAngle={3} stroke="none">{categories.map((item, index) => <Cell key={item.key} fill={colors[index % colors.length]} />)}</Pie><Tooltip contentStyle={tooltipStyle} formatter={tooltipMoney} /><text x="50%" y="47%" textAnchor="middle" className="donut-total">{currency(metrics.netRevenue, true)}</text><text x="50%" y="56%" textAnchor="middle" className="donut-caption">net revenue</text></PieChart></ResponsiveContainer></ChartFrame> : <EmptyState title="Category unavailable" body="No category values are available in this scope." />}
        <div className="legend-list">{categories.slice(0, 4).map((item, index) => <div key={item.key}><span><i style={{ background: colors[index % colors.length] }} />{item.key}</span><b>{metrics.netRevenue ? percent(item.netRevenue / metrics.netRevenue * 100) : 'N/A'}</b></div>)}</div>
      </Panel>
    </div>
    <div className="content-grid two-one">
      <Panel title="Top products" subtitle="Ranked by net revenue" action={<button className="text-button" onClick={() => onNavigate('products')}>View all <ArrowRight size={14} /></button>}>
        <DataTable columns={[{ key: 'key', label: 'Product' }, { key: 'units', label: 'Units', align: 'right', render: number }, { key: 'orders', label: 'Orders', align: 'right', render: number }, { key: 'netRevenue', label: 'Net revenue', align: 'right', render: currency }]} rows={products} />
      </Panel>
      <Panel title="Data-led signals" subtitle="Observations from the current filter scope">
        <div className="insight-list">{insights.length ? insights.map((item) => <div className="insight-item" key={item.title}><span className="insight-icon"><Sparkles size={15} /></span><div><strong>{item.title}</strong><p>{item.body}</p></div></div>) : <EmptyState title="No insights yet" body="Load or process a dataset to create insights." />}</div>
      </Panel>
    </div>
  </>;
}

export function SalesView({ rows, discountAvailable }) {
  const metrics = computeMetrics(rows);
  const daily = dailySeries(rows);
  const monthly = monthlySeries(rows);
  const categories = dimensionSummary(rows, 'category').slice(0, 8);
  return <>
    <PageHeading eyebrow="WORKSPACE · SALES" title="Sales performance" description="Read the sales curve, order cadence and category contribution without mixing line counts with order counts." />
    <div className="metric-grid four">
      <MetricCard label="Gross sales" value={currency(metrics.gross, true)} helper="Quantity × unit price" icon={CircleDollarSign} tone="teal" />
      <MetricCard label="Discounts" value={!discountAvailable ? 'Unavailable' : currency(metrics.discounts, true)} helper={!discountAvailable || metrics.discountRate == null ? 'No usable discount field' : `${percent(metrics.discountRate)} of gross sales`} icon={Activity} tone="gold" />
      <MetricCard label="Net revenue" value={currency(metrics.netRevenue, true)} helper="Net sales less refunds" icon={ChartNoAxesCombined} tone="blue" />
      <MetricCard label="Average order value" value={metrics.averageOrderValue == null ? 'N/A' : currency(metrics.averageOrderValue, true)} helper="Net revenue ÷ unique orders" icon={ShoppingBag} tone="purple" />
    </div>
    <div className="content-grid two-one">
      <Panel title="Monthly net revenue" subtitle="Revenue is aggregated from valid order lines">
        {monthly.length ? <ChartFrame><ResponsiveContainer width="100%" height="100%"><LineChart data={monthly} margin={chartMargin}><CartesianGrid stroke="#EDF1F5" vertical={false} /><XAxis dataKey="label" tick={axisStyle} axisLine={false} tickLine={false} /><YAxis tick={axisStyle} axisLine={false} tickLine={false} width={78} tickFormatter={(value) => currency(value, true)} /><Tooltip contentStyle={tooltipStyle} formatter={tooltipMoney} /><Line type="monotone" dataKey="netRevenue" stroke="#236B63" strokeWidth={2.5} dot={{ r: 3, fill: '#236B63', strokeWidth: 0 }} activeDot={{ r: 5 }} /></LineChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No monthly data" body="Valid order dates are needed to plot a trend." />}
      </Panel>
      <Panel title="Order volume" subtitle="Distinct order IDs by month">
        {monthly.length ? <ChartFrame><ResponsiveContainer width="100%" height="100%"><BarChart data={monthly} margin={chartMargin}><CartesianGrid stroke="#EDF1F5" vertical={false} /><XAxis dataKey="label" tick={axisStyle} axisLine={false} tickLine={false} /><YAxis tick={axisStyle} axisLine={false} tickLine={false} allowDecimals={false} /><Tooltip contentStyle={tooltipStyle} formatter={tooltipCount} /><Bar dataKey="orders" name="Unique orders" fill="#6E9C8E" radius={[6, 6, 0, 0]} maxBarSize={42} /></BarChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No order data" body="Order IDs and valid dates are needed." />}
      </Panel>
    </div>
    <div className="content-grid two-one">
      <Panel title="Daily sales" subtitle="Each point is the net revenue for that date">
        {daily.length ? <ChartFrame height={280}><ResponsiveContainer width="100%" height="100%"><AreaChart data={daily} margin={chartMargin}><CartesianGrid stroke="#EDF1F5" vertical={false} /><XAxis dataKey="label" tick={axisStyle} axisLine={false} tickLine={false} minTickGap={24} /><YAxis tick={axisStyle} axisLine={false} tickLine={false} width={78} tickFormatter={(value) => currency(value, true)} /><Tooltip contentStyle={tooltipStyle} formatter={tooltipMoney} /><Area type="monotone" dataKey="netRevenue" stroke="#426F99" fill="#DCE8F2" strokeWidth={2} /></AreaChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No daily data" body="Try a wider date range or a different dataset." />}
      </Panel>
      <Panel title="Category contribution" subtitle="Net revenue, descending">
        {categories.length ? <ChartFrame height={280}><ResponsiveContainer width="100%" height="100%"><BarChart data={categories} layout="vertical" margin={{ top: 2, right: 16, left: 6, bottom: 0 }}><CartesianGrid stroke="#EDF1F5" horizontal={false} /><XAxis type="number" tick={axisStyle} axisLine={false} tickLine={false} tickFormatter={(value) => currency(value, true)} /><YAxis type="category" dataKey="key" tick={axisStyle} axisLine={false} tickLine={false} width={105} /><Tooltip contentStyle={tooltipStyle} formatter={tooltipMoney} /><Bar dataKey="netRevenue" fill="#236B63" radius={[0, 6, 6, 0]} maxBarSize={22} /></BarChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No categories" body="Category comparisons need a Category field." />}
      </Panel>
    </div>
    {!rows.length && <EmptyState title="No rows match these filters" body="Reset or widen the date, category, region or payment filters." />}
  </>;
}

export function ProductsView({ rows }) {
  const products = productSummary(rows);
  return <>
    <PageHeading eyebrow="WORKSPACE · PRODUCTS" title="Product intelligence" description="Compare product revenue, units and order reach within the active filter scope." />
    <div className="metric-grid three">
      <MetricCard label="Products" value={number(products.length)} helper="Distinct product names" icon={Boxes} tone="teal" />
      <MetricCard label="Top product" value={products[0]?.key || 'N/A'} helper={products[0] ? currency(products[0].netRevenue, true) + ' net revenue' : 'No products in scope'} icon={ShoppingBag} tone="blue" />
      <MetricCard label="Units per order line" value={rows.length ? number(rows.reduce((sum, row) => sum + row.quantity, 0) / rows.length, 1) : 'N/A'} helper="Average line quantity" icon={Activity} tone="gold" />
    </div>
    <div className="content-grid two-one">
      <Panel title="Top products by net revenue" subtitle="Top 12 in the current scope">
        {products.length ? <ChartFrame height={390}><ResponsiveContainer width="100%" height="100%"><BarChart data={products.slice(0, 12)} layout="vertical" margin={{ top: 2, right: 20, left: 8, bottom: 0 }}><CartesianGrid stroke="#EDF1F5" horizontal={false} /><XAxis type="number" tick={axisStyle} axisLine={false} tickLine={false} tickFormatter={(value) => currency(value, true)} /><YAxis type="category" dataKey="key" tick={axisStyle} axisLine={false} tickLine={false} width={148} /><Tooltip contentStyle={tooltipStyle} formatter={tooltipMoney} /><Bar dataKey="netRevenue" fill="#236B63" radius={[0, 6, 6, 0]} maxBarSize={24} /></BarChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No products in scope" body="Adjust filters or load a dataset with product names." />}
      </Panel>
      <Panel title="Product contribution" subtitle="Top 6 revenue shares">
        {products.length ? <ChartFrame height={300}><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={products.slice(0, 6)} dataKey="netRevenue" nameKey="key" innerRadius={68} outerRadius={102} paddingAngle={3} stroke="none">{products.slice(0, 6).map((item, index) => <Cell key={item.key} fill={colors[index % colors.length]} />)}</Pie><Tooltip contentStyle={tooltipStyle} formatter={tooltipMoney} /></PieChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No contribution data" body="Products will appear when the filtered scope has sales." />}
        <div className="legend-list">{products.slice(0, 5).map((item, index) => <div key={item.key}><span><i style={{ background: colors[index % colors.length] }} />{item.key}</span><b>{currency(item.netRevenue, true)}</b></div>)}</div>
      </Panel>
    </div>
    <Panel title="Product performance table" subtitle="Customer identifiers are not part of this view">
      <DataTable columns={[{ key: 'key', label: 'Product' }, { key: 'units', label: 'Units', align: 'right', render: number }, { key: 'orders', label: 'Orders', align: 'right', render: number }, { key: 'netRevenue', label: 'Net revenue', align: 'right', render: currency }, { key: 'averageOrderValue', label: 'Revenue / order', align: 'right', render: (value) => value == null ? 'N/A' : currency(value) }]} rows={products.slice(0, 30)} />
    </Panel>
  </>;
}

export function CustomersView({ rows, hasCustomerIds }) {
  const customers = hasCustomerIds ? customerSummary(rows) : [];
  const repeatCount = customers.filter((item) => item.repeat).length;
  const repeatRate = customers.length ? repeatCount / customers.length * 100 : null;
  const revenuePerCustomer = customers.length ? customers.reduce((sum, item) => sum + item.revenue, 0) / customers.length : null;
  return <>
    <PageHeading eyebrow="WORKSPACE · CUSTOMERS" title="Customer insights" description="Aggregate customer behavior without displaying source customer identifiers." />
    {!hasCustomerIds ? <EmptyState icon={Users} title="Customer ID is not available" body="This dataset has no mapped Customer ID field. Customer-level metrics are intentionally not inferred." /> : <>
      <div className="metric-grid three">
        <MetricCard label="Identified customers" value={number(customers.length)} helper="Distinct IDs in filtered scope" icon={Users} tone="teal" />
        <MetricCard label="Repeat customers" value={number(repeatCount)} helper={repeatRate == null ? 'No customers in scope' : `${percent(repeatRate)} with 2+ distinct orders`} icon={Activity} tone="blue" />
        <MetricCard label="Revenue / customer" value={revenuePerCustomer == null ? 'N/A' : currency(revenuePerCustomer, true)} helper="Filtered net revenue ÷ customers" icon={CircleDollarSign} tone="gold" />
      </div>
      <div className="content-grid two-one">
        <Panel title="Customer contribution" subtitle="Top 10 anonymous customer labels by net revenue">
          {customers.length ? <ChartFrame height={340}><ResponsiveContainer width="100%" height="100%"><BarChart data={customers.slice(0, 10)} layout="vertical" margin={{ top: 2, right: 16, left: 8, bottom: 0 }}><CartesianGrid stroke="#EDF1F5" horizontal={false} /><XAxis type="number" tick={axisStyle} axisLine={false} tickLine={false} tickFormatter={(value) => currency(value, true)} /><YAxis type="category" dataKey="label" tick={axisStyle} axisLine={false} tickLine={false} width={100} /><Tooltip contentStyle={tooltipStyle} formatter={tooltipMoney} /><Bar dataKey="revenue" fill="#426F99" radius={[0, 6, 6, 0]} maxBarSize={22} /></BarChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No customer records in scope" body="Check the customer field mapping or update global filters." />}
        </Panel>
        <Panel title="Repeat purchase mix" subtitle="Based on distinct order IDs per customer">
          <div className="repeat-summary"><div className="repeat-circle"><strong>{repeatRate == null ? 'N/A' : percent(repeatRate, 0)}</strong><span>repeat rate</span></div><div><div><span className="status-dot teal-dot" /> Repeat buyers <b>{number(repeatCount)}</b></div><div><span className="status-dot gray-dot" /> One-time buyers <b>{number(customers.length - repeatCount)}</b></div></div></div>
          <p className="privacy-note"><ShieldCheck size={14} /> Customer IDs are replaced with temporary labels and are never shown or exported.</p>
        </Panel>
      </div>
      <Panel title="Customer summary" subtitle="Labels are assigned for this view only; no raw IDs appear">
        <DataTable columns={[{ key: 'label', label: 'Anonymous label' }, { key: 'orderCount', label: 'Orders', align: 'right', render: number }, { key: 'units', label: 'Units', align: 'right', render: number }, { key: 'revenue', label: 'Net revenue', align: 'right', render: currency }, { key: 'firstDate', label: 'First observed' }, { key: 'lastDate', label: 'Latest observed' }, { key: 'repeat', label: 'Segment', render: (value) => <span className={`pill ${value ? 'pill-green' : 'pill-muted'}`}>{value ? 'Repeat' : 'One-time'}</span> }]} rows={customers.slice(0, 40)} />
      </Panel>
    </>}
  </>;
}

export function RegionsView({ rows }) {
  const regions = dimensionSummary(rows, 'region');
  const cities = dimensionSummary(rows, 'city').slice(0, 12);
  const best = regions[0];
  return <>
    <PageHeading eyebrow="WORKSPACE · REGIONS" title="Regional performance" description="Compare location totals from the supplied City and Region fields. No location is inferred or geocoded." />
    <div className="metric-grid three">
      <MetricCard label="Regions in scope" value={number(regions.filter((row) => row.key !== 'Not provided').length)} helper="Distinct mapped region values" icon={MapPin} tone="teal" />
      <MetricCard label="Leading region" value={best?.key || 'N/A'} helper={best ? `${currency(best.netRevenue, true)} net revenue` : 'No region data'} icon={ChartNoAxesCombined} tone="blue" />
      <MetricCard label="Cities represented" value={number(dimensionSummary(rows, 'city').filter((row) => row.key !== 'Not provided').length)} helper="Distinct city values" icon={MapPin} tone="gold" />
    </div>
    <div className="content-grid two-one">
      <Panel title="Net revenue by region" subtitle="Sorted by observed revenue; locations are not map-enriched">
        {regions.length ? <ChartFrame height={360}><ResponsiveContainer width="100%" height="100%"><BarChart data={regions.slice(0, 12)} layout="vertical" margin={{ top: 2, right: 18, left: 8, bottom: 0 }}><CartesianGrid stroke="#EDF1F5" horizontal={false} /><XAxis type="number" tick={axisStyle} axisLine={false} tickLine={false} tickFormatter={(value) => currency(value, true)} /><YAxis type="category" dataKey="key" tick={axisStyle} axisLine={false} tickLine={false} width={104} /><Tooltip contentStyle={tooltipStyle} formatter={tooltipMoney} /><Bar dataKey="netRevenue" fill="#236B63" radius={[0, 6, 6, 0]} maxBarSize={23} /></BarChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No location records" body="Map Region or City to compare regional performance." />}
      </Panel>
      <Panel title="City leaders" subtitle="Top cities by net revenue">
        <DataTable columns={[{ key: 'key', label: 'City' }, { key: 'orders', label: 'Orders', align: 'right', render: number }, { key: 'netRevenue', label: 'Revenue', align: 'right', render: currency }]} rows={cities} />
      </Panel>
    </div>
    <Panel title="Regional comparison" subtitle="Useful for territory planning, not a geographic forecast">
      <DataTable columns={[{ key: 'key', label: 'Region' }, { key: 'orders', label: 'Orders', align: 'right', render: number }, { key: 'units', label: 'Units', align: 'right', render: number }, { key: 'netRevenue', label: 'Net revenue', align: 'right', render: currency }, { key: 'averageOrderValue', label: 'Revenue / order', align: 'right', render: (value) => value == null ? 'N/A' : currency(value) }]} rows={regions} />
    </Panel>
  </>;
}

export function MathView({ rows }) {
  const months = monthlySeries(rows);
  const matrix = productMonthMatrix(rows, 6);
  const stats = descriptiveStats(months.map((item) => item.netRevenue));
  const corr = correlation(months.map((item) => item.netRevenue), months.map((item) => item.orders));
  const regression = linearRegression(months.map((item) => item.netRevenue));
  const changes = rateOfChange(months);
  let running = 0;
  const cumulative = months.map((point) => ({ ...point, cumulative: (running += point.netRevenue) }));
  const rateRows = changes.map((item) => ({ ...item, label: item.label }));
  return <>
    <PageHeading eyebrow="WORKSPACE · MATHEMATICAL ANALYSIS" title="Math, applied to your data" description="Six transparent LAUC modules — calculated from observed records in the current filter scope." />
    <div className="module-intro"><Calculator size={19} /><span>These are descriptive applications, not guaranteed forecasts. Correlation is not causation; empty or zero baselines are shown as unavailable.</span></div>
    <div className="content-grid two">
      <Panel title="1 · Descriptive statistics" subtitle="Monthly net revenue · sample variance uses n − 1">
        {stats ? <div className="stat-grid">{[
          ['Periods', number(stats.count)], ['Mean', currency(stats.mean, true)], ['Median', currency(stats.median, true)], ['Minimum', currency(stats.min, true)], ['Maximum', currency(stats.max, true)], ['Std. deviation', stats.standardDeviation == null ? 'N/A' : currency(stats.standardDeviation, true)],
        ].map(([label, value]) => <div className="stat-cell" key={label}><span>{label}</span><strong>{value}</strong></div>)}</div> : <EmptyState title="Need at least one observed month" body="Load order lines with valid dates." />}
      </Panel>
      <Panel title="2 · Product × month matrix" subtitle="Quantity matrix multiplied by quantity-weighted product prices estimates gross sales">
        {matrix.months.length && matrix.products.length ? <div className="table-wrap matrix-wrap"><table><thead><tr><th>Product / month</th>{matrix.months.slice(0, 8).map((month) => <th key={month} className="align-right">{formatMonth(month)}</th>)}</tr></thead><tbody>{matrix.products.map((product, index) => <tr key={product}><td>{product}</td>{matrix.months.slice(0, 8).map((month, monthIndex) => <td key={month} className="align-right">{number(matrix.matrix[index][monthIndex])}</td>)}</tr>)}<tr className="matrix-total"><td>Estimated gross</td>{matrix.grossByMonth.slice(0, 8).map((value, index) => <td key={index} className="align-right">{currency(value, true)}</td>)}</tr></tbody></table></div> : <EmptyState title="Matrix unavailable" body="Need product and order-date records to build the matrix." />}
        <p className="footnote">The matrix uses only the top six products and up to eight months shown; totals can differ from line-level gross sales when unit prices vary by month.</p>
      </Panel>
    </div>
    <div className="content-grid three">
      <Panel title="3 · Correlation" subtitle="Monthly revenue vs. distinct orders">
        <div className="math-result">{corr == null ? 'N/A' : corr.toFixed(3)}</div><p className="muted-copy">Pearson r; requires at least two months and non-constant values. Association does not imply causation.</p>
      </Panel>
      <Panel title="4 · Linear regression" subtitle="Observed monthly revenue trend">
        <div className="math-result">{regression ? `${regression.slope >= 0 ? '+' : ''}${currency(regression.slope, true)}` : 'N/A'}</div><p className="muted-copy">Slope per observed month · R² {regression?.rSquared == null ? 'N/A' : regression.rSquared.toFixed(3)}. Not a forecast.</p>
      </Panel>
      <Panel title="5 · Rate of change" subtitle="Month-over-month absolute change">
        {changes.length ? <div className="rate-list">{changes.slice(-4).reverse().map((item) => <div key={item.label}><span>{item.label}</span><strong className={item.delta >= 0 ? 'positive' : 'negative'}>{item.delta >= 0 ? '+' : ''}{currency(item.delta, true)}</strong><small>{item.growth == null ? 'baseline is zero' : percent(item.growth)}</small></div>)}</div> : <EmptyState title="Need two months" body="Rate of change needs at least two observed periods." />}
      </Panel>
    </div>
    <Panel title="6 · Cumulative revenue" subtitle="Discrete running sum of monthly net revenue (not continuous integration)">
      {cumulative.length ? <ChartFrame height={290}><ResponsiveContainer width="100%" height="100%"><AreaChart data={cumulative} margin={chartMargin}><defs><linearGradient id="cumFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#E7A95B" stopOpacity={.25} /><stop offset="100%" stopColor="#E7A95B" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#EDF1F5" vertical={false} /><XAxis dataKey="label" tick={axisStyle} axisLine={false} tickLine={false} /><YAxis tick={axisStyle} axisLine={false} tickLine={false} width={78} tickFormatter={(value) => currency(value, true)} /><Tooltip contentStyle={tooltipStyle} formatter={(value) => [currency(value), 'Cumulative revenue']} /><Area type="monotone" dataKey="cumulative" stroke="#D28A32" fill="url(#cumFill)" strokeWidth={2.4} /></AreaChart></ResponsiveContainer></ChartFrame> : <EmptyState title="No cumulative series" body="Process valid dated sales records to see cumulative revenue." />}
    </Panel>
  </>;
}

export function ReportsView({ rows, report, datasetName, onPdf, onCsv, onSummaryCsv }) {
  const metrics = computeMetrics(rows);
  const insights = insightsFor(rows);
  return <>
    <PageHeading eyebrow="WORKSPACE · REPORTS" title="Reports & exports" description="Create a scoped report from the current filters. Customer IDs are excluded from download files." />
    <div className="metric-grid four">
      <MetricCard label="Filtered lines" value={number(metrics.lines)} helper="Valid order lines" icon={FileBarChart2} tone="teal" />
      <MetricCard label="Net revenue" value={currency(metrics.netRevenue, true)} helper="Current filter scope" icon={CircleDollarSign} tone="blue" />
      <MetricCard label="Unique orders" value={number(metrics.orders)} helper="Distinct order IDs" icon={ShoppingBag} tone="gold" />
      <MetricCard label="Data quality" value={`${number(report?.retainedRows || 0)} retained`} helper={`${number(report?.excludedRows || 0)} excluded · ${number(report?.flaggedRows || 0)} flagged`} icon={ShieldCheck} tone="purple" />
    </div>
    <div className="content-grid two-one">
      <Panel title="Report contents" subtitle="PDF generated in your browser">
        <ul className="report-list"><li>Dataset name, active filter summary and data-quality notes</li><li>Calculated KPIs and formula definitions</li><li>Revenue by month and top-product summary tables</li><li>Data-derived observations and limitations</li><li>Privacy note: no customer IDs included</li></ul>
        <div className="report-actions"><button className="btn btn-primary" onClick={onPdf}><FileBarChart2 size={17} /> Generate PDF</button><button className="btn btn-outline" onClick={onCsv}><Download size={16} /> Cleaned CSV</button><button className="btn btn-outline" onClick={onSummaryCsv}><Download size={16} /> KPI CSV</button></div>
      </Panel>
      <Panel title="Current scope" subtitle="This is the data included in the export">
        <div className="scope-list"><div><span>Dataset</span><strong>{datasetName}</strong></div><div><span>Order lines</span><strong>{number(metrics.lines)}</strong></div><div><span>Net revenue</span><strong>{currency(metrics.netRevenue)}</strong></div><div><span>Orders</span><strong>{number(metrics.orders)}</strong></div><div><span>Customers</span><strong>{number(metrics.customers)} aggregate</strong></div></div>
      </Panel>
    </div>
    <Panel title="Data-led observations" subtitle="Derived from the active filter scope">
      {insights.length ? <div className="insight-grid">{insights.map((item) => <div className="insight-card" key={item.title}><span className="insight-icon"><Sparkles size={15} /></span><div><strong>{item.title}</strong><p>{item.body}</p></div></div>)}</div> : <EmptyState title="No observations yet" body="Load valid records to calculate insights." />}
    </Panel>
  </>;
}

export function DataView({ data, onReset, onCsv }) {
  const report = data.report;
  const qualityRows = [
    { check: 'Source rows', value: number(report.inputRows) },
    { check: 'Retained valid rows', value: number(report.retainedRows) },
    { check: 'Exact duplicates removed', value: number(report.duplicatesRemoved) },
    { check: 'Rows excluded for required fields', value: number(report.excludedRows) },
    { check: 'Rows flagged (unique affected rows)', value: number(report.flaggedRows) },
    { check: 'Missing cells in recognized fields', value: number(report.missingTotal) },
    { check: 'Invalid dates', value: number(report.invalid.dates) },
    { check: 'Invalid quantities', value: number(report.invalid.quantities) },
    { check: 'Invalid prices', value: number(report.invalid.prices) },
    { check: 'Invalid discount values', value: number(report.invalid.discountRates + report.invalid.discountAmounts) },
    { check: 'Invalid refund values', value: number(report.invalid.refundAmounts) },
  ];
  return <>
    <PageHeading eyebrow="WORKSPACE · DATA MANAGEMENT" title="Dataset management" description="Review the active in-memory dataset and its processing summary. Source data stays separate from these cleaned records." action={<button className="btn btn-outline btn-small" onClick={onCsv}><Download size={16} /> Export cleaned CSV</button>} />
    <div className="dataset-banner"><div className="dataset-mark"><ShieldCheck size={20} /></div><div><strong>{data.name}</strong><span>{data.source} · {number(report.inputRows)} source rows · processed in this browser session</span></div><span className="pill pill-green">ACTIVE</span></div>
    <div className="content-grid two-one">
      <Panel title="Cleaning summary" subtitle="Counts reflect the current processing run">
        <DataTable columns={[{ key: 'check', label: 'Check' }, { key: 'value', label: 'Count', align: 'right' }]} rows={qualityRows} />
      </Panel>
      <Panel title="Applied rules" subtitle="Transparent defaults">
        <ul className="rule-list"><li>Exact duplicate recognized records are removed; repeated order IDs remain valid order lines.</li><li>Rows missing required values or with invalid dates, quantities or prices are excluded.</li><li>Blank/invalid optional discounts and refunds are flagged and treated as zero for calculations.</li><li>Direct discount amounts take precedence when valid; otherwise discount rates are used.</li><li>Customer IDs remain in session memory but are hidden from views and excluded from exports.</li></ul>
        <div className="cleaning-method"><span>Discount method</span><strong>{report.discountMethod}</strong></div>
      </Panel>
    </div>
    <div className="content-grid two">
      <Panel title="Mapped source fields" subtitle="Columns used for this active dataset">
        <div className="mapping-list">{Object.entries(report.fieldMapping || {}).map(([key, source]) => <div key={key}><span>{key.replace(/([A-Z])/g, ' $1').replace(/^./, (letter) => letter.toUpperCase())}</span><strong>{source}</strong></div>)}</div>
      </Panel>
      <Panel title="Privacy & session" subtitle="No account or database connection is configured">
        <div className="privacy-panel"><ShieldCheck size={20} /><div><strong>Data stays in this browser session</strong><p>MarketIQ does not upload files to an application backend. Reset the demo or refresh the page to return to the bundled sample.</p></div></div>
        <button className="btn btn-danger-outline" onClick={onReset}>Reset to synthetic sample</button>
      </Panel>
    </div>
  </>;
}
