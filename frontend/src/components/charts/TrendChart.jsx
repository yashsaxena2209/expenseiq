import { useState } from 'react';

import { useElementWidth } from '../../hooks/useElementWidth.js';
import { formatINR, formatINRTick, formatMonth, formatShortMonth } from '../../utils/format.js';
import ChartTooltip from './ChartTooltip.jsx';
import { BASELINE, GRID, INK_PRIMARY, INK_SECONDARY, SERIES, niceScale } from './chartTheme.js';
import TableView from './TableView.jsx';

const HEIGHT = 220;
const MARGIN = { top: 24, right: 8, bottom: 28, left: 60 };

/** Column with a 4px rounded data-end and a square base. */
function columnPath(x, y, width, height) {
  const r = Math.min(4, height, width / 2);
  return `M${x},${y + height}V${y + r}Q${x},${y} ${x + r},${y}H${x + width - r}Q${x + width},${y} ${x + width},${y + r}V${y + height}Z`;
}

/** Monthly totals as columns; the selected month is in full colour and labelled. Click a month to select it. */
export default function TrendChart({ trend, selected, onSelect }) {
  const [ref, width] = useElementWidth();
  const [hovered, setHovered] = useState(null);
  const values = trend.map((row) => Number(row.total));
  const { max, ticks } = niceScale(Math.max(...values, 0));
  const plotWidth = Math.max(width - MARGIN.left - MARGIN.right, 0);
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
  const band = trend.length ? plotWidth / trend.length : 0;
  const barWidth = Math.min(24, band * 0.6);
  const y = (value) => MARGIN.top + plotHeight - (value / max) * plotHeight;
  const empty = values.every((value) => value === 0);

  const tip =
    hovered === null
      ? null
      : {
          x: MARGIN.left + band * hovered + band / 2,
          y: y(values[hovered]),
          content: (
            <>
              <p className="text-sm font-semibold text-white">{formatINR(trend[hovered].total)}</p>
              <p>
                {formatMonth(trend[hovered].month)} · {trend[hovered].count} expense{trend[hovered].count === 1 ? '' : 's'}
              </p>
            </>
          ),
        };

  return (
    <div className="min-w-0">
      <div ref={ref} className="relative w-full min-w-0" onPointerLeave={() => setHovered(null)}>
        {width > 0 && (
          <svg width={width} height={HEIGHT} className="block" role="group" aria-label="Monthly spending">
            {ticks.map((tick) => (
              <g key={tick}>
                <line x1={MARGIN.left} x2={width - MARGIN.right} y1={y(tick)} y2={y(tick)} stroke={tick === 0 ? BASELINE : GRID} strokeWidth="1" shapeRendering="crispEdges" />
                <text x={MARGIN.left - 8} y={y(tick)} dy="0.32em" textAnchor="end" fontSize="11" fill={INK_SECONDARY} style={{ fontVariantNumeric: 'tabular-nums' }}>
                  {formatINRTick(tick)}
                </text>
              </g>
            ))}
            {trend.map((row, index) => {
              const value = values[index];
              const centre = MARGIN.left + band * index + band / 2;
              const isSelected = row.month === selected;
              const top = y(value);
              const height = MARGIN.top + plotHeight - top;
              return (
                <g
                  key={row.month}
                  tabIndex={0}
                  role="button"
                  aria-pressed={isSelected}
                  aria-label={`${formatMonth(row.month)}: ${formatINR(row.total)}, ${row.count} expenses. Show this month.`}
                  className="cursor-pointer outline-none focus-visible:[&>rect:first-child]:stroke-emerald-300"
                  onPointerEnter={() => setHovered(index)}
                  onFocus={() => setHovered(index)}
                  onBlur={() => setHovered(null)}
                  onClick={() => onSelect(row.month)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' || event.key === ' ') {
                      event.preventDefault();
                      onSelect(row.month);
                    }
                  }}
                >
                  {/* Hit target: the whole band, not just the painted column. */}
                  <rect x={centre - band / 2} y={MARGIN.top} width={band} height={plotHeight + MARGIN.bottom} fill="transparent" stroke="transparent" strokeWidth="1.5" rx="6" />
                  {value > 0 && (
                    <path
                      d={columnPath(centre - barWidth / 2, top, barWidth, height)}
                      fill={SERIES}
                      opacity={isSelected || hovered === index ? 1 : 0.45}
                    />
                  )}
                  {isSelected && value > 0 && (
                    <text x={centre} y={top - 8} textAnchor="middle" fontSize="11" fontWeight="600" fill={INK_PRIMARY}>
                      {formatINRTick(value)}
                    </text>
                  )}
                  <text
                    x={centre}
                    y={HEIGHT - 8}
                    textAnchor="middle"
                    fontSize="11"
                    fill={isSelected ? INK_PRIMARY : INK_SECONDARY}
                    fontWeight={isSelected ? 600 : 400}
                  >
                    {formatShortMonth(row.month)}
                  </text>
                </g>
              );
            })}
          </svg>
        )}
        {empty && width > 0 && (
          <p className="pointer-events-none absolute inset-x-0 top-20 text-center text-sm text-slate-500">No spending in this period yet.</p>
        )}
        <ChartTooltip tip={tip} />
      </div>
      <TableView
        caption="Monthly spending"
        columns={[
          { key: 'month', label: 'Month' },
          { key: 'total', label: 'Spent', numeric: true },
          { key: 'count', label: 'Expenses', numeric: true },
        ]}
        rows={trend.map((row) => ({ key: row.month, month: formatMonth(row.month), total: formatINR(row.total), count: row.count }))}
      />
    </div>
  );
}
