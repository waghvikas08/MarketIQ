import React from 'react';
import { ArrowDownRight, ArrowUpRight, Minus } from 'lucide-react';

export function PageHeading({ eyebrow, title, description, action }) {
  return <div className="page-heading">
    <div>
      {eyebrow && <div className="eyebrow">{eyebrow}</div>}
      <h1>{title}</h1>
      {description && <p>{description}</p>}
    </div>
    {action && <div className="heading-action">{action}</div>}
  </div>;
}

export function Panel({ title, subtitle, action, children, className = '' }) {
  return <section className={`panel ${className}`}>
    {(title || subtitle || action) && <div className="panel-heading">
      <div>{title && <h2>{title}</h2>}{subtitle && <p>{subtitle}</p>}</div>
      {action && <div>{action}</div>}
    </div>}
    {children}
  </section>;
}

export function MetricCard({ label, value, helper, icon: Icon, tone = 'blue', change }) {
  const trend = change == null ? null : change > 0 ? 'up' : change < 0 ? 'down' : 'flat';
  const TrendIcon = trend === 'up' ? ArrowUpRight : trend === 'down' ? ArrowDownRight : Minus;
  return <div className={`metric-card metric-${tone}`}>
    <div className="metric-top"><span>{label}</span>{Icon && <span className="metric-icon"><Icon size={18} strokeWidth={2} /></span>}</div>
    <strong>{value}</strong>
    <div className="metric-bottom">{trend && <span className={`trend trend-${trend}`}><TrendIcon size={14} />{Math.abs(change).toFixed(1)}%</span>}{helper && <span>{helper}</span>}</div>
  </div>;
}

export function EmptyState({ icon: Icon, title, body, action }) {
  return <div className="empty-state">
    {Icon && <div className="empty-icon"><Icon size={23} /> </div>}
    <strong>{title}</strong><p>{body}</p>{action}
  </div>;
}

export function DataTable({ columns, rows, empty = 'No records in this scope.' }) {
  if (!rows?.length) return <div className="table-empty">{empty}</div>;
  return <div className="table-wrap"><table>
    <thead><tr>{columns.map((column) => <th key={column.key} className={column.align === 'right' ? 'align-right' : ''}>{column.label}</th>)}</tr></thead>
    <tbody>{rows.map((row, index) => <tr key={row.id ?? row.key ?? row.label ?? index}>
      {columns.map((column) => <td key={column.key} className={column.align === 'right' ? 'align-right' : ''}>{column.render ? column.render(row[column.key], row, index) : (row[column.key] ?? '—')}</td>)}
    </tr>)}</tbody>
  </table></div>;
}

export function ChartFrame({ children, height = 300, empty = false }) {
  return <div className={`chart-frame ${empty ? 'chart-empty' : ''}`} style={{ height }}>{children}</div>;
}

export function SelectField({ label, value, options, onChange, disabled = false }) {
  return <label className="field"><span>{label}</span><select value={value} disabled={disabled} onChange={(event) => onChange(event.target.value)}>
    {options.map((option) => typeof option === 'string'
      ? <option value={option} key={option}>{option}</option>
      : <option value={option.value} key={option.value}>{option.label}</option>)}
  </select></label>;
}
