import { useState } from 'react';

import { formatINR } from '../../utils/format.js';
import ChartTooltip from './ChartTooltip.jsx';
import { INK_SECONDARY, SERIES } from './chartTheme.js';
import TableView from './TableView.jsx';

/** Horizontal bars, largest spend first, with a dashed tick at each category's budget. */
export default function CategoryChart({ categories }) {
  const [tip, setTip] = useState(null);
  const scaleMax = Math.max(...categories.map((row) => Math.max(Number(row.total), Number(row.budget ?? 0))), 1);
  const hasBudgets = categories.some((row) => row.budget !== null);
  const pct = (value) => `${(Number(value) / scaleMax) * 100}%`;

  function show(event, row) {
    const container = event.currentTarget.closest('[data-chart]').getBoundingClientRect();
    const target = event.currentTarget.getBoundingClientRect();
    setTip({
      x: Math.min(Math.max(target.left - container.left + target.width / 2, 100), container.width - 100),
      y: target.top - container.top,
      content: (
        <>
          <p className="text-sm font-semibold text-white">{formatINR(row.total)}</p>
          <p>
            {row.category_name} · {row.percent}% of the month · {row.count} expense{row.count === 1 ? '' : 's'}
          </p>
          {row.budget !== null && (
            <p className="mt-1">
              Budget {formatINR(row.budget)} ·{' '}
              {row.over_budget ? `${formatINR(-Number(row.remaining))} over` : `${formatINR(row.remaining)} left`}
            </p>
          )}
        </>
      ),
    });
  }

  return (
    <div>
      {hasBudgets && (
        <div className="mb-3 flex gap-4 text-xs text-slate-400" aria-hidden="true">
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-3 rounded-r-[2px]" style={{ background: SERIES }} />
            Spent
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-3 border-l-[1.5px] border-dashed" style={{ borderColor: INK_SECONDARY }} />
            Budget
          </span>
        </div>
      )}
      <div data-chart className="relative" onPointerLeave={() => setTip(null)}>
      <ul className="space-y-1">
        {categories.map((row) => (
          <li
            key={row.category_id}
            tabIndex={0}
            aria-label={`${row.category_name}: ${formatINR(row.total)}, ${row.percent}% of the month${
              row.budget !== null ? `, budget ${formatINR(row.budget)}${row.over_budget ? ', over budget' : ''}` : ''
            }`}
            className="grid grid-cols-[minmax(0,8.5rem)_1fr_5.5rem] items-center gap-3 rounded-lg px-1 py-1.5 outline-none hover:bg-white/[0.03] focus-visible:ring-2 focus-visible:ring-emerald-400/50 sm:grid-cols-[minmax(0,11rem)_1fr_6.5rem]"
            onPointerEnter={(event) => show(event, row)}
            onFocus={(event) => show(event, row)}
            onBlur={() => setTip(null)}
          >
            <span className="min-w-0 text-sm text-slate-200">
              <span className="block truncate">{row.category_name}</span>
              {row.over_budget && (
                <span className="flex items-center gap-1 text-xs text-slate-400">
                  <svg viewBox="0 0 16 16" className="h-3 w-3 shrink-0" fill="#dc3c3d" aria-hidden="true">
                    <path d="M8 1.5 15 14H1L8 1.5Zm-.75 4.5v4h1.5V6h-1.5Zm0 5v1.5h1.5V11h-1.5Z" />
                  </svg>
                  Over budget
                </span>
              )}
            </span>
            <span className="relative h-5">
              {Number(row.total) > 0 && (
                <span
                  className="absolute left-0 top-1/2 h-3 -translate-y-1/2 rounded-r-[4px]"
                  style={{ width: pct(row.total), background: SERIES }}
                />
              )}
              {row.budget !== null && (
                <span
                  className="absolute top-0 h-5 border-l-[1.5px] border-dashed"
                  style={{ left: pct(row.budget), borderColor: INK_SECONDARY }}
                />
              )}
            </span>
            <span className="text-right text-sm font-medium tabular-nums text-slate-200">{formatINR(row.total)}</span>
          </li>
        ))}
      </ul>
      <ChartTooltip tip={tip} />
      </div>
      <TableView
        caption="Spending by category"
        columns={[
          { key: 'name', label: 'Category' },
          { key: 'total', label: 'Spent', numeric: true },
          { key: 'percent', label: 'Share', numeric: true },
          { key: 'budget', label: 'Budget', numeric: true },
          { key: 'remaining', label: 'Left', numeric: true },
        ]}
        rows={categories.map((row) => ({
          key: row.category_id,
          name: row.category_name,
          total: formatINR(row.total),
          percent: `${row.percent}%`,
          budget: row.budget !== null ? formatINR(row.budget) : '—',
          remaining: row.budget !== null ? formatINR(row.remaining) : '—',
        }))}
      />
    </div>
  );
}
