import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router';

import Alert from '../components/Alert.jsx';
import Button from '../components/Button.jsx';
import CategoryChart from '../components/charts/CategoryChart.jsx';
import TrendChart from '../components/charts/TrendChart.jsx';
import PageHeader from '../components/PageHeader.jsx';
import Spinner from '../components/Spinner.jsx';
import { useAuth } from '../hooks/useAuth.jsx';
import { getCategoryBreakdown, getMonthlySummary } from '../services/analytics.js';
import { currentMonthISO, formatDate, formatINR, formatMonth } from '../utils/format.js';
import { isMonth, shiftMonth } from '../utils/months.js';

function Card({ title, children, className = '' }) {
  return (
    <section aria-label={title} className={`min-w-0 rounded-2xl border border-white/10 bg-white/[0.03] p-5 ${className}`}>
      <h2 className="text-sm font-medium text-slate-400">{title}</h2>
      <div className="mt-2">{children}</div>
    </section>
  );
}

function Delta({ summary }) {
  const previous = formatMonth(summary.previous_month.month);
  if (summary.change_percent === null) {
    return <p className="mt-2 text-sm text-slate-400">No spending in {previous} to compare with.</p>;
  }
  const change = summary.change_percent;
  // For spending, up is the direction to watch, so it gets the warm colour.
  const tone = change > 0 ? 'text-rose-300' : change < 0 ? 'text-emerald-300' : 'text-slate-300';
  const arrow = change > 0 ? '▲' : change < 0 ? '▼' : '■';
  return (
    <p className="mt-2 text-sm text-slate-400">
      <span className={`font-semibold ${tone}`}>
        <span aria-hidden="true">{arrow} </span>
        {change > 0 ? 'Up' : change < 0 ? 'Down' : 'No change,'} {Math.abs(change)}%
      </span>{' '}
      vs {previous} ({formatINR(summary.previous_month.total)})
    </p>
  );
}

function BudgetTile({ budget, month }) {
  if (!budget) {
    return (
      <Card title="Budget">
        <p className="text-sm text-slate-400">No budgets for this month.</p>
        <Link to={month === currentMonthISO() ? '/budgets' : `/budgets?month=${month}`} className="mt-2 inline-block text-sm font-semibold text-emerald-300 hover:text-emerald-200">
          Set budgets
        </Link>
      </Card>
    );
  }
  const over = Number(budget.remaining) < 0;
  const percent = budget.percent_used;
  const fill = percent > 100 ? 'bg-rose-400' : percent >= 80 ? 'bg-amber-400' : 'bg-emerald-400';
  return (
    <Card title="Budget used">
      <p className="text-2xl font-semibold text-white">{percent}%</p>
      <div
        role="meter"
        aria-label="Budget used"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.min(percent, 100)}
        aria-valuetext={`${percent}% used`}
        className="mt-2 h-2 overflow-hidden rounded-full bg-white/10"
      >
        <div className={`h-full rounded-full ${fill}`} style={{ width: `${Math.min(percent, 100)}%` }} />
      </div>
      <p className="mt-2 text-xs text-slate-400">
        {over ? `${formatINR(-Number(budget.remaining))} over` : `${formatINR(budget.remaining)} left`} of {formatINR(budget.total)}
        {budget.categories_over > 0 && ` · ${budget.categories_over} categor${budget.categories_over === 1 ? 'y' : 'ies'} over`}
      </p>
    </Card>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const thisMonth = currentMonthISO();
  const requested = params.get('month');
  // Future months have no spending yet, so the dashboard stops at the current month.
  const isFuture = isMonth(requested) && requested > thisMonth; // YYYY-MM strings sort in date order
  const month = isMonth(requested) && !isFuture ? requested : thisMonth;

  // A future month typed into the URL falls back to this month.
  useEffect(() => {
    if (isFuture) setParams({}, { replace: true });
  }, [isFuture, setParams]);

  const [summary, setSummary] = useState(null);
  const [breakdown, setBreakdown] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    setLoading(true);
    setError('');
    Promise.all([getMonthlySummary(month, { months: 6, signal }), getCategoryBreakdown(month, { signal })])
      .then(([summaryData, breakdownData]) => {
        setSummary(summaryData);
        setBreakdown(breakdownData);
        setLoading(false);
      })
      .catch((err) => {
        if (err.name === 'AbortError') return;
        setError(err.message);
        setLoading(false);
      });
    return () => controller.abort();
  }, [month, reloadKey]);

  /** `next` is a month, or a function of the month currently in the URL (so quick repeat clicks never go stale). */
  function selectMonth(next) {
    // Read the live URL: during a pending navigation, both this render's `month` and the params
    // react-router hands an updater can still be the previous month.
    const live = new URLSearchParams(window.location.search).get('month');
    const from = isMonth(live) ? live : thisMonth;
    const wanted = typeof next === 'function' ? next(from) : next;
    const target = wanted > thisMonth ? thisMonth : wanted;
    setParams(target === thisMonth ? {} : { month: target });
  }

  const name = user?.first_name;
  const expensesLink = `/expenses?month=${month}`;

  return (
    <div className="space-y-6">
      <PageHeader
        title={name ? `Welcome, ${name}` : 'Welcome'}
        description="Your spending at a glance. Amounts are in rupees."
        actions={
          <Link
            to="/expenses/new"
            state={{ returnTo: '/expenses' }}
            className="inline-flex items-center justify-center rounded-xl bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-emerald-950 transition hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300"
          >
            + Add expense
          </Link>
        }
      />

      <nav aria-label="Month" className="flex items-center gap-2">
        <Button variant="secondary" onClick={() => selectMonth((from) => shiftMonth(from, -1))} aria-label="Previous month">
          ←
        </Button>
        <p className="min-w-40 text-center font-semibold text-white" aria-live="polite">
          {formatMonth(month)}
        </p>
        <Button
          variant="secondary"
          onClick={() => selectMonth((from) => shiftMonth(from, 1))}
          disabled={month >= thisMonth}
          aria-label="Next month"
          title={month >= thisMonth ? 'You are on the latest month' : undefined}
        >
          →
        </Button>
        {month !== thisMonth && (
          <Button variant="ghost" onClick={() => selectMonth(thisMonth)}>
            This month
          </Button>
        )}
      </nav>

      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={() => setReloadKey((key) => key + 1)}>
            Try again
          </Button>
        </div>
      )}

      {loading && !summary ? (
        <div className="flex justify-center py-16 text-emerald-400">
          <Spinner className="h-7 w-7" label="Loading dashboard" />
        </div>
      ) : (
        summary &&
        breakdown && (
          <div className={`space-y-6 ${loading ? 'opacity-60 transition-opacity' : 'transition-opacity'}`} aria-busy={loading || undefined}>
            <section aria-label="Total spent" className="rounded-2xl border border-white/10 bg-white/[0.03] p-6">
              <h2 className="text-sm font-medium text-slate-400">Spent in {formatMonth(summary.month)}</h2>
              <p className="mt-1 text-5xl font-semibold tracking-tight text-white" data-testid="month-total">
                {formatINR(summary.total)}
              </p>
              <Delta summary={summary} />
            </section>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card title="Expenses">
                <p className="text-2xl font-semibold text-white">{summary.expense_count}</p>
                <Link to={expensesLink} className="mt-2 inline-block text-xs font-semibold text-emerald-300 hover:text-emerald-200">
                  View this month's expenses
                </Link>
              </Card>
              <Card title="Daily average">
                <p className="text-2xl font-semibold text-white">{summary.daily_average === null ? '—' : formatINR(summary.daily_average)}</p>
                <p className="mt-2 text-xs text-slate-400">
                  {summary.daily_average === null ? 'This month has not started yet.' : month === thisMonth ? 'Per day so far this month' : 'Per day across the month'}
                </p>
              </Card>
              <BudgetTile budget={summary.budget} month={month} />
              <Card title="Largest expense">
                {summary.largest_expense ? (
                  <>
                    <p className="text-2xl font-semibold text-white">{formatINR(summary.largest_expense.amount)}</p>
                    <p className="mt-2 truncate text-xs text-slate-400" title={summary.largest_expense.description}>
                      {summary.largest_expense.description} · {summary.largest_expense.category_name} ·{' '}
                      {formatDate(summary.largest_expense.spent_on)}
                    </p>
                  </>
                ) : (
                  <p className="text-sm text-slate-400">No expenses this month.</p>
                )}
              </Card>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <section aria-labelledby="trend-title" className="min-w-0 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                <h2 id="trend-title" className="font-semibold text-white">
                  Monthly spending
                </h2>
                <p className="mb-4 text-xs text-slate-400">Last 6 months to {formatMonth(month)}. Select a month to view it.</p>
                <TrendChart trend={summary.trend} selected={month} onSelect={selectMonth} />
              </section>

              <section aria-labelledby="category-title" className="min-w-0 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                <h2 id="category-title" className="font-semibold text-white">
                  Spending by category
                </h2>
                <p className="mb-4 text-xs text-slate-400">{formatMonth(month)}, largest first.</p>
                {breakdown.categories.length ? (
                  <CategoryChart categories={breakdown.categories} />
                ) : (
                  <p className="py-10 text-center text-sm text-slate-500">
                    No spending or budgets in {formatMonth(month)}.{' '}
                    <Link to="/expenses/new" state={{ returnTo: '/expenses' }} className="font-semibold text-emerald-300 hover:text-emerald-200">
                      Add an expense
                    </Link>
                  </p>
                )}
              </section>
            </div>
          </div>
        )
      )}
    </div>
  );
}
