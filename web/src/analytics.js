export const currency = (value, compact = false) => {
  const amount = Number(value || 0);
  return new Intl.NumberFormat('en-IN', {
    style: 'currency', currency: 'INR', maximumFractionDigits: 0,
    notation: compact && Math.abs(amount) >= 100000 ? 'compact' : 'standard',
  }).format(amount);
};

export const number = (value, digits = 0) => new Intl.NumberFormat('en-IN', {
  maximumFractionDigits: digits,
}).format(Number(value || 0));

export const percent = (value, digits = 1) => value == null || !Number.isFinite(value)
  ? 'N/A'
  : `${new Intl.NumberFormat('en-IN', { maximumFractionDigits: digits }).format(value)}%`;

export const safeDivide = (numerator, denominator) => denominator ? numerator / denominator : null;

export function filterRows(rows, filters = {}) {
  return rows.filter((row) => {
    if (filters.startDate && row.orderDate < filters.startDate) return false;
    if (filters.endDate && row.orderDate > filters.endDate) return false;
    if (filters.category && filters.category !== 'All' && row.category !== filters.category) return false;
    if (filters.region && filters.region !== 'All' && row.region !== filters.region && row.city !== filters.region) return false;
    if (filters.payment && filters.payment !== 'All' && row.paymentMethod !== filters.payment) return false;
    return true;
  });
}

export function computeMetrics(rows) {
  const gross = rows.reduce((sum, row) => sum + row.gross, 0);
  const discounts = rows.reduce((sum, row) => sum + row.discount, 0);
  const netSales = rows.reduce((sum, row) => sum + row.netSales, 0);
  const refunds = rows.reduce((sum, row) => sum + row.refundAmount, 0);
  const netRevenue = rows.reduce((sum, row) => sum + row.netRevenue, 0);
  const units = rows.reduce((sum, row) => sum + row.quantity, 0);
  const orders = new Set(rows.map((row) => row.orderId)).size;
  const customers = new Set(rows.map((row) => row.customerId).filter(Boolean)).size;
  return {
    gross, discounts, netSales, refunds, netRevenue, units, orders, customers,
    averageOrderValue: safeDivide(netRevenue, orders),
    averageSellingPrice: safeDivide(netRevenue, units),
    discountRate: safeDivide(discounts, gross) == null ? null : safeDivide(discounts, gross) * 100,
    lines: rows.length,
  };
}

export function aggregateBy(rows, keyForRow) {
  const grouped = new Map();
  for (const row of rows) {
    const key = keyForRow(row);
    if (!grouped.has(key)) grouped.set(key, { key, gross: 0, discounts: 0, netSales: 0, refunds: 0, netRevenue: 0, units: 0, orders: new Set(), customers: new Set(), lines: 0 });
    const group = grouped.get(key);
    group.gross += row.gross;
    group.discounts += row.discount;
    group.netSales += row.netSales;
    group.refunds += row.refundAmount;
    group.netRevenue += row.netRevenue;
    group.units += row.quantity;
    group.orders.add(row.orderId);
    if (row.customerId) group.customers.add(row.customerId);
    group.lines += 1;
  }
  return [...grouped.values()].map((group) => ({
    ...group,
    orders: group.orders.size,
    customerCount: group.customers.size,
    averageOrderValue: safeDivide(group.netRevenue, group.orders),
  }));
}

export function monthlySeries(rows) {
  return aggregateBy(rows, (row) => row.orderDate.slice(0, 7))
    .sort((a, b) => a.key.localeCompare(b.key))
    .map((item) => ({ ...item, label: formatMonth(item.key) }));
}

export function dailySeries(rows) {
  return aggregateBy(rows, (row) => row.orderDate)
    .sort((a, b) => a.key.localeCompare(b.key))
    .map((item) => ({ ...item, label: item.key }));
}

export function formatMonth(key) {
  const [year, month] = key.split('-').map(Number);
  return new Date(Date.UTC(year, month - 1, 1)).toLocaleDateString('en-IN', { month: 'short', year: '2-digit', timeZone: 'UTC' });
}

export function dimensionSummary(rows, dimension) {
  return aggregateBy(rows, (row) => row[dimension] || 'Not provided')
    .sort((a, b) => b.netRevenue - a.netRevenue);
}

export function productSummary(rows) {
  return aggregateBy(rows, (row) => row.productName).sort((a, b) => b.netRevenue - a.netRevenue);
}

export function customerSummary(rows) {
  const grouped = new Map();
  for (const row of rows) {
    if (!row.customerId) continue;
    if (!grouped.has(row.customerId)) grouped.set(row.customerId, { customerId: row.customerId, orders: new Set(), revenue: 0, units: 0, firstDate: row.orderDate, lastDate: row.orderDate });
    const customer = grouped.get(row.customerId);
    customer.orders.add(row.orderId);
    customer.revenue += row.netRevenue;
    customer.units += row.quantity;
    if (row.orderDate < customer.firstDate) customer.firstDate = row.orderDate;
    if (row.orderDate > customer.lastDate) customer.lastDate = row.orderDate;
  }
  return [...grouped.values()]
    .map((customer, index) => ({
      label: `Customer ${String(index + 1).padStart(3, '0')}`,
      orderCount: customer.orders.size,
      revenue: customer.revenue,
      units: customer.units,
      firstDate: customer.firstDate,
      lastDate: customer.lastDate,
      repeat: customer.orders.size > 1,
    }))
    .sort((a, b) => b.revenue - a.revenue);
}

export function descriptiveStats(values) {
  const sorted = values.filter(Number.isFinite).sort((a, b) => a - b);
  if (!sorted.length) return null;
  const mean = sorted.reduce((sum, value) => sum + value, 0) / sorted.length;
  const middle = Math.floor(sorted.length / 2);
  const median = sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
  const variance = sorted.length > 1
    ? sorted.reduce((sum, value) => sum + ((value - mean) ** 2), 0) / (sorted.length - 1)
    : null;
  return { count: sorted.length, mean, median, min: sorted[0], max: sorted[sorted.length - 1], variance, standardDeviation: variance == null ? null : Math.sqrt(variance) };
}

export function correlation(xValues, yValues) {
  const pairs = xValues.map((x, index) => [Number(x), Number(yValues[index])]).filter(([x, y]) => Number.isFinite(x) && Number.isFinite(y));
  if (pairs.length < 2) return null;
  const meanX = pairs.reduce((sum, pair) => sum + pair[0], 0) / pairs.length;
  const meanY = pairs.reduce((sum, pair) => sum + pair[1], 0) / pairs.length;
  const numerator = pairs.reduce((sum, [x, y]) => sum + (x - meanX) * (y - meanY), 0);
  const denomX = pairs.reduce((sum, [x]) => sum + ((x - meanX) ** 2), 0);
  const denomY = pairs.reduce((sum, [, y]) => sum + ((y - meanY) ** 2), 0);
  const denominator = Math.sqrt(denomX * denomY);
  return denominator ? numerator / denominator : null;
}

export function linearRegression(values) {
  const pairs = values.map((value, index) => [index, Number(value)]).filter(([, y]) => Number.isFinite(y));
  if (pairs.length < 2) return null;
  const meanX = pairs.reduce((sum, [x]) => sum + x, 0) / pairs.length;
  const meanY = pairs.reduce((sum, [, y]) => sum + y, 0) / pairs.length;
  const slope = pairs.reduce((sum, [x, y]) => sum + (x - meanX) * (y - meanY), 0)
    / pairs.reduce((sum, [x]) => sum + ((x - meanX) ** 2), 0);
  const intercept = meanY - slope * meanX;
  const total = pairs.reduce((sum, [, y]) => sum + ((y - meanY) ** 2), 0);
  const residual = pairs.reduce((sum, [x, y]) => sum + ((y - (intercept + slope * x)) ** 2), 0);
  return { slope, intercept, rSquared: total ? 1 - residual / total : null, points: pairs.length };
}

export function rateOfChange(series) {
  return series.slice(1).map((point, index) => {
    const previous = series[index];
    const delta = point.netRevenue - previous.netRevenue;
    return { label: point.label, delta, growth: previous.netRevenue === 0 ? null : delta / previous.netRevenue * 100 };
  });
}

export function productMonthMatrix(rows, limit = 6) {
  const products = productSummary(rows).slice(0, limit).map((item) => item.key);
  const months = [...new Set(rows.map((row) => row.orderDate.slice(0, 7)))].sort();
  const matrix = products.map((product) => months.map((month) => rows
    .filter((row) => row.productName === product && row.orderDate.startsWith(month))
    .reduce((sum, row) => sum + row.quantity, 0)));
  const weightedPrices = products.map((product) => {
    const matches = rows.filter((row) => row.productName === product);
    const quantity = matches.reduce((sum, row) => sum + row.quantity, 0);
    return quantity ? matches.reduce((sum, row) => sum + row.quantity * row.unitPrice, 0) / quantity : 0;
  });
  const grossByMonth = months.map((_, columnIndex) => matrix.reduce((sum, productRow, rowIndex) => sum + productRow[columnIndex] * weightedPrices[rowIndex], 0));
  return { products, months, matrix, weightedPrices, grossByMonth };
}

export function insightsFor(rows) {
  if (!rows.length) return [];
  const metrics = computeMetrics(rows);
  const products = productSummary(rows);
  const categories = dimensionSummary(rows, 'category');
  const regions = dimensionSummary(rows, 'region');
  const months = monthlySeries(rows);
  const insights = [];
  if (products[0]) insights.push({ title: 'Top product', body: `${products[0].key} leads this scope with ${currency(products[0].netRevenue)} in net revenue.` });
  if (categories[0]) insights.push({ title: 'Leading category', body: `${categories[0].key} contributes ${metrics.netRevenue ? percent(categories[0].netRevenue / metrics.netRevenue * 100) : 'N/A'} of filtered net revenue.` });
  if (regions[0]) insights.push({ title: 'Top region', body: `${regions[0].key} is the largest region by net revenue in this scope.` });
  if (months.length > 1) {
    const best = [...months].sort((a, b) => b.netRevenue - a.netRevenue)[0];
    insights.push({ title: 'Strongest month', body: `${best.label} recorded the highest observed net revenue at ${currency(best.netRevenue)}.` });
  }
  return insights;
}
