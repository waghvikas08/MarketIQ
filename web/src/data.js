import Papa from 'papaparse';

export const FIELD_DEFS = [
  { key: 'orderId', label: 'Order ID', required: true, aliases: ['order id', 'orderid', 'order number', 'order no', 'invoice number', 'transaction id', 'txn id', 'txn ref', 'order reference', 'sales id'] },
  { key: 'orderDate', label: 'Order Date', required: true, aliases: ['order date', 'date', 'purchase date', 'transaction date', 'order timestamp', 'timestamp'] },
  { key: 'productName', label: 'Product Name', required: true, aliases: ['product name', 'product', 'item', 'item name', 'item label', 'product title', 'sku name'] },
  { key: 'quantity', label: 'Quantity', required: true, aliases: ['quantity', 'qty', 'units', 'qty sold', 'units sold', 'quantity sold'] },
  { key: 'unitPrice', label: 'Unit Price', required: true, aliases: ['unit price', 'unitprice', 'price', 'selling price', 'price per unit', 'each price'] },
  { key: 'category', label: 'Category', required: false, aliases: ['category', 'product category', 'type', 'department'] },
  { key: 'discountRate', label: 'Discount Rate', required: false, aliases: ['discount rate', 'discount percent', 'discount percentage', 'discount_pct', 'discount rate percent'] },
  { key: 'discountAmount', label: 'Discount Amount', required: false, aliases: ['discount amount', 'discount value', 'discount_amt'] },
  { key: 'customerId', label: 'Customer ID', required: false, aliases: ['customer id', 'customerid', 'client id', 'buyer id', 'customer'] },
  { key: 'city', label: 'City', required: false, aliases: ['city', 'town'] },
  { key: 'region', label: 'Region', required: false, aliases: ['region', 'state', 'province', 'state name'] },
  { key: 'paymentMethod', label: 'Payment Method', required: false, aliases: ['payment method', 'payment type', 'payment', 'tender'] },
  { key: 'refundAmount', label: 'Refund Amount', required: false, aliases: ['refund amount', 'refund', 'return amount'] },
];

const REQUIRED_KEYS = FIELD_DEFS.filter((field) => field.required).map((field) => field.key);
const normalizeHeader = (value) => String(value ?? '').toLowerCase().replace(/[^a-z0-9]/g, '');
const asText = (value) => (value == null ? '' : String(value).trim());
const isBlank = (value) => asText(value) === '';

export function parseCsvText(text) {
  const parsed = Papa.parse(text, { header: true, skipEmptyLines: 'greedy', transformHeader: (header) => String(header).replace(/^\uFEFF/, '').trim() });
  if (parsed.errors?.length && !parsed.data?.length) throw new Error(parsed.errors[0].message || 'Could not parse this CSV file.');
  const rows = (parsed.data || []).filter((row) => Object.values(row).some((value) => !isBlank(value)));
  if (!rows.length) throw new Error('The selected file has no data rows.');
  return rows;
}

export async function readUploadFile(file) {
  const lower = file.name.toLowerCase();
  if (lower.endsWith('.csv')) return parseCsvText(await file.text());
  if (lower.endsWith('.xlsx')) {
    const { readSheet } = await import('read-excel-file/browser');
    const grid = await readSheet(file);
    if (!grid || grid.length < 2) throw new Error('The first worksheet has no data rows.');
    const headers = (grid[0] || []).map((value, index) => asText(value) || `Column ${index + 1}`);
    const rows = grid.slice(1).map((values) => Object.fromEntries(headers.map((header, index) => [header, values[index] ?? ''])))
      .filter((record) => Object.values(record).some((value) => !isBlank(value)));
    if (!rows.length) throw new Error('The first worksheet has no data rows.');
    return rows;
  }
  throw new Error('Choose a CSV or .xlsx file.');
}

export function detectMapping(headers) {
  const sourceHeaders = headers.map(String);
  const byNormalized = new Map(sourceHeaders.map((header) => [normalizeHeader(header), header]));
  const used = new Set();
  const mapping = {};
  for (const field of FIELD_DEFS) {
    const candidates = [field.label, ...field.aliases].map(normalizeHeader);
    const source = candidates.map((candidate) => byNormalized.get(candidate)).find((candidate) => candidate && !used.has(candidate));
    if (source) {
      mapping[field.key] = source;
      used.add(source);
    }
  }
  return mapping;
}

export function canonicalizeRows(rawRows, manualMapping = {}) {
  if (!Array.isArray(rawRows) || rawRows.length === 0) throw new Error('No source rows are available.');
  const headers = Object.keys(rawRows[0] || {});
  const mapping = { ...detectMapping(headers) };
  for (const field of FIELD_DEFS) {
    if (!Object.prototype.hasOwnProperty.call(manualMapping, field.key)) continue;
    const selected = manualMapping[field.key];
    if (selected && headers.includes(selected)) mapping[field.key] = selected;
    else delete mapping[field.key];
  }
  const selectedSources = Object.values(mapping);
  if (new Set(selectedSources).size !== selectedSources.length) {
    throw new Error('A source column can only be mapped to one MarketIQ field.');
  }
  const rows = rawRows.map((source) => Object.fromEntries(FIELD_DEFS.map((field) => [field.key, mapping[field.key] ? source[mapping[field.key]] : ''])));
  const missingRequired = FIELD_DEFS.filter((field) => field.required && !mapping[field.key]).map((field) => field.key);
  const mappedSourceSet = new Set(Object.values(mapping));
  const unmappedHeaders = headers.filter((header) => !mappedSourceSet.has(header));
  return { rows, mapping, headers, missingRequired, unmappedHeaders };
}

function parseNumber(value) {
  if (value == null || asText(value) === '') return { value: null, missing: true, invalid: false, explicitPercent: false };
  const original = asText(value);
  const explicitPercent = original.endsWith('%');
  const cleaned = original.replace(/INR|Rs\.?|₹|\$|€|£/gi, '').replace(/,/g, '').replace(/%/g, '').replace(/\s+/g, '');
  const number = Number(cleaned);
  return Number.isFinite(number)
    ? { value: number, missing: false, invalid: false, explicitPercent }
    : { value: null, missing: false, invalid: true, explicitPercent };
}

function parseRate(value) {
  const parsed = parseNumber(value);
  if (parsed.missing || parsed.invalid) return { ...parsed, normalized: false };
  let rate = parsed.explicitPercent ? parsed.value / 100 : parsed.value;
  let normalized = parsed.explicitPercent;
  if (!parsed.explicitPercent && rate > 1 && rate <= 100) {
    rate /= 100;
    normalized = true;
  }
  if (rate < 0 || rate > 1) return { value: null, missing: false, invalid: true, normalized };
  return { value: rate, missing: false, invalid: false, normalized };
}

function parseDate(value) {
  if (value instanceof Date && Number.isFinite(value.getTime())) return value.toISOString().slice(0, 10);
  const text = asText(value);
  if (!text) return null;
  const iso = text.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})/);
  let date;
  if (iso) date = new Date(Date.UTC(Number(iso[1]), Number(iso[2]) - 1, Number(iso[3])));
  else date = new Date(text);
  if (!Number.isFinite(date.getTime())) return null;
  return date.toISOString().slice(0, 10);
}

const uniqueFlag = (set, index) => set.add(index);

export function processDataset(rawRows, manualMapping = {}) {
  const canonical = canonicalizeRows(rawRows, manualMapping);
  if (canonical.missingRequired.length) {
    const missing = canonical.missingRequired.map((key) => FIELD_DEFS.find((field) => field.key === key).label).join(', ');
    throw new Error(`Map the required fields before processing: ${missing}.`);
  }

  const sourceKeys = FIELD_DEFS.filter((field) => canonical.mapping[field.key]).map((field) => field.key);
  const seen = new Set();
  const duplicateIndexes = new Set();
  const excludedIndexes = new Set();
  const optionalFlagIndexes = new Set();
  const validBase = [];
  const exclusionReasons = { orderId: 0, productName: 0, orderDate: 0, quantity: 0, unitPrice: 0 };
  const invalid = { dates: 0, quantities: 0, prices: 0, discountRates: 0, discountAmounts: 0, refundAmounts: 0 };
  const missingOptional = { discountRates: 0, discountAmounts: 0, refundAmounts: 0 };
  const normalizedRates = { count: 0 };
  const missingCellsByField = Object.fromEntries(sourceKeys.map((key) => [key, 0]));

  canonical.rows.forEach((source, index) => {
    const signature = JSON.stringify(sourceKeys.map((key) => asText(source[key])));
    if (seen.has(signature)) {
      uniqueFlag(duplicateIndexes, index);
      return;
    }
    seen.add(signature);

    for (const key of sourceKeys) if (isBlank(source[key])) missingCellsByField[key] += 1;
    const orderId = asText(source.orderId);
    const productName = asText(source.productName);
    const orderDate = parseDate(source.orderDate);
    const quantityParsed = parseNumber(source.quantity);
    const priceParsed = parseNumber(source.unitPrice);
    const quantityInvalid = quantityParsed.invalid || quantityParsed.missing || quantityParsed.value <= 0;
    const priceInvalid = priceParsed.invalid || priceParsed.missing || priceParsed.value < 0;
    const reasons = [
      ['orderId', !orderId],
      ['productName', !productName],
      ['orderDate', !orderDate],
      ['quantity', quantityInvalid],
      ['unitPrice', priceInvalid],
    ];
    let rowInvalid = false;
    for (const [key, condition] of reasons) {
      if (condition) {
        rowInvalid = true;
        exclusionReasons[key] += 1;
      }
    }
    if (quantityParsed.invalid || (!quantityParsed.missing && quantityParsed.value <= 0)) invalid.quantities += 1;
    if (priceParsed.invalid || (priceParsed.value != null && priceParsed.value < 0)) invalid.prices += 1;
    if (!orderDate && !isBlank(source.orderDate)) invalid.dates += 1;
    if (rowInvalid) {
      excludedIndexes.add(index);
      return;
    }

    const gross = quantityParsed.value * priceParsed.value;
    const rate = parseRate(source.discountRate);
    const directDiscount = parseNumber(source.discountAmount);
    const refund = parseNumber(source.refundAmount);
    const invalidRate = !rate.missing && rate.invalid;
    const invalidAmount = directDiscount.invalid || (directDiscount.value != null && (directDiscount.value < 0 || directDiscount.value > gross));
    const invalidRefund = refund.invalid || (refund.value != null && refund.value < 0);
    const rateMissing = Boolean(canonical.mapping.discountRate) && rate.missing;
    const amountMissing = Boolean(canonical.mapping.discountAmount) && directDiscount.missing;
    const refundMissing = Boolean(canonical.mapping.refundAmount) && refund.missing;
    if (invalidRate) invalid.discountRates += 1;
    if (invalidAmount) invalid.discountAmounts += 1;
    if (invalidRefund) invalid.refundAmounts += 1;
    if (rateMissing) missingOptional.discountRates += 1;
    if (amountMissing) missingOptional.discountAmounts += 1;
    if (refundMissing) missingOptional.refundAmounts += 1;
    if (invalidRate || rateMissing || invalidAmount || amountMissing || invalidRefund || refundMissing) optionalFlagIndexes.add(index);
    if (rate.normalized) normalizedRates.count += 1;

    validBase.push({
      sourceIndex: index,
      orderId,
      orderDate,
      productName,
      category: asText(source.category) || 'Uncategorized',
      quantity: quantityParsed.value,
      unitPrice: priceParsed.value,
      discountRate: rate.invalid ? null : rate.value,
      directDiscount: invalidAmount ? null : directDiscount.value,
      refundAmount: invalidRefund ? null : refund.value,
      customerId: asText(source.customerId) || null,
      city: asText(source.city) || 'Not provided',
      region: asText(source.region) || 'Not provided',
      paymentMethod: asText(source.paymentMethod) || 'Not provided',
    });
  });

  const directDiscountAvailable = Boolean(canonical.mapping.discountAmount) && validBase.some((row) => row.directDiscount != null);
  const discountRateAvailable = Boolean(canonical.mapping.discountRate) && validBase.some((row) => row.discountRate != null);
  const refundAvailable = Boolean(canonical.mapping.refundAmount) && validBase.some((row) => row.refundAmount != null);
  const rows = validBase.map((row) => {
    const gross = row.quantity * row.unitPrice;
    const discount = directDiscountAvailable
      ? (row.directDiscount ?? 0)
      : discountRateAvailable
        ? gross * (row.discountRate ?? 0)
        : 0;
    const refundAmount = row.refundAmount ?? 0;
    return {
      ...row,
      gross,
      discount,
      netSales: gross - discount,
      refundAmount,
      netRevenue: gross - discount - refundAmount,
    };
  });

  const flaggedIndexes = new Set([...duplicateIndexes, ...excludedIndexes, ...optionalFlagIndexes]);
  for (const [index, row] of canonical.rows.entries()) {
    if (sourceKeys.some((key) => isBlank(row[key]))) flaggedIndexes.add(index);
  }
  const retained = rows.length;
  if (!retained) throw new Error('No valid rows remain after required-field checks. Review the mapping and flagged rows.');

  const missingTotal = Object.values(missingCellsByField).reduce((sum, count) => sum + count, 0);
  const report = {
    inputRows: canonical.rows.length,
    retainedRows: retained,
    duplicatesRemoved: duplicateIndexes.size,
    excludedRows: excludedIndexes.size,
    flaggedRows: flaggedIndexes.size,
    missingTotal,
    missingByField: missingCellsByField,
    invalid,
    missingOptional,
    normalizedRates: normalizedRates.count,
    discountAvailable: directDiscountAvailable || discountRateAvailable,
    discountMethod: directDiscountAvailable ? 'Direct Discount Amount; missing or invalid amounts count as zero.' : discountRateAvailable ? 'Quantity × Unit Price × Discount Rate; missing or invalid rates count as zero.' : 'No usable discount field; discount is unavailable and treated as zero.',
    refundAvailable,
    exclusionReasons,
    missingRequiredColumns: canonical.missingRequired,
    fieldMapping: canonical.mapping,
    unmappedHeaders: canonical.unmappedHeaders,
    cleanedColumns: ['Order ID', 'Order Date', 'Product Name', 'Category', 'Quantity', 'Unit Price', 'Discount', 'Net Sales', 'Refund', 'Net Revenue'],
  };
  return { rawRows, rows, report, mapping: canonical.mapping, headers: canonical.headers };
}
