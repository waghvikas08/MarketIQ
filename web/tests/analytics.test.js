import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { computeMetrics, correlation, filterRows, linearRegression, monthlySeries, safeDivide } from '../src/analytics.js';
import { parseCsvText, processDataset } from '../src/data.js';

const projectRoot = resolve(fileURLToPath(new URL('../../', import.meta.url)));
const sampleRows = parseCsvText(readFileSync(resolve(projectRoot, 'data/sample_dataset.csv'), 'utf8'));

test('sample data is labelled and processes into real sales rows', () => {
  const result = processDataset(sampleRows);
  assert.equal(result.report.inputRows, 1261);
  assert.equal(result.report.retainedRows, 1253);
  assert.equal(result.report.duplicatesRemoved, 1);
  assert.equal(result.report.excludedRows, 7);
  assert.equal(result.report.invalid.discountRates, 1);
  assert.equal(result.report.normalizedRates, 2);
  assert.ok(result.report.discountAvailable);
  assert.ok(result.rows.every((row) => row.netRevenue === row.gross - row.discount - row.refundAmount));
});

test('manual schema mapping and direct discounts produce canonical calculations', () => {
  const raw = [
    { txn: 'A-1', when: '2025-01-01', item: 'Widget', qty: '2', each: '₹100', off: '10', paid: 'West' },
    { txn: 'A-1', when: '2025-01-01', item: 'Addon', qty: '1', each: '50', off: '5', paid: 'West' },
  ];
  const processed = processDataset(raw, {
    orderId: 'txn', orderDate: 'when', productName: 'item', quantity: 'qty', unitPrice: 'each',
    discountAmount: 'off', region: 'paid',
  });
  assert.equal(processed.rows.length, 2);
  assert.equal(processed.rows[0].discount, 10);
  assert.equal(processed.rows[0].netRevenue, 190);
  assert.equal(processed.rows[0].region, 'West');
  assert.equal(new Set(processed.rows.map((row) => row.orderId)).size, 1);
});

test('unique orders, safe division, filters and math use the filtered records', () => {
  const processed = processDataset(sampleRows);
  const metrics = computeMetrics(processed.rows);
  assert.equal(metrics.orders, new Set(processed.rows.map((row) => row.orderId)).size);
  assert.equal(safeDivide(5, 0), null);
  const categories = [...new Set(processed.rows.map((row) => row.category))];
  const filtered = filterRows(processed.rows, { category: categories[0] });
  assert.ok(filtered.every((row) => row.category === categories[0]));
  const months = monthlySeries(filtered);
  assert.ok(months.length > 0);
  assert.equal(correlation([1, 2, 3], [2, 4, 6]), 1);
  assert.equal(linearRegression([5, 10, 15]).slope, 5);
});
