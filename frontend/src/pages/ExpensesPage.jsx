import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router';

import Alert from '../components/Alert.jsx';
import Button from '../components/Button.jsx';
import EmptyState from '../components/EmptyState.jsx';
import PageHeader from '../components/PageHeader.jsx';
import Spinner from '../components/Spinner.jsx';
import { deleteExpense, listCategories, listExpenses, paymentMethodLabel } from '../services/expenses.js';
import { currentMonthISO, formatDate, formatINR, formatMonth } from '../utils/format.js';

const PAGE_SIZE = 20;
const MONTH_PATTERN = /^\d{4}-(0[1-9]|1[0-2])$/;

const FILTER_CONTROL =
  'mt-1.5 block w-full rounded-xl border border-white/10 bg-slate-900/80 px-3 py-2 text-sm text-white focus:border-emerald-400 focus:outline-none focus:ring-2 focus:ring-emerald-400/30';

const ALL_MONTHS = 'all';

/**
 * `month` defaults to the current month (no `month` param). `?month=all` shows every month;
 * a future or malformed month falls back to the current one. '' means all months.
 */
function readFilters(params, thisMonth) {
  const rawMonth = params.get('month');
  const category = params.get('category') ?? '';
  const page = Number.parseInt(params.get('page') ?? '1', 10);
  let month = thisMonth;
  if (rawMonth === ALL_MONTHS) month = '';
  else if (MONTH_PATTERN.test(rawMonth ?? '') && rawMonth <= thisMonth) month = rawMonth;
  return {
    month,
    category: /^\d+$/.test(category) ? category : '',
    page: Number.isInteger(page) && page > 0 ? page : 1,
  };
}

export default function ExpensesPage() {
  const [params, setParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const thisMonth = currentMonthISO();
  const { month, category, page } = readFilters(params, thisMonth);

  const [categories, setCategories] = useState([]);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState(location.state?.notice ?? '');
  const [confirmingId, setConfirmingId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  // Show a one-time notice passed from the form, then drop it so a reload doesn't repeat it.
  useEffect(() => {
    if (location.state?.notice) navigate(`${location.pathname}${location.search}`, { replace: true, state: null });
  }, [location.state, location.pathname, location.search, navigate]);

  useEffect(() => {
    const controller = new AbortController();
    listCategories({ signal: controller.signal })
      .then(setCategories)
      .catch(() => {}); // the filter is optional; the list itself still loads
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError('');
    listExpenses({ page, pageSize: PAGE_SIZE, month, category }, { signal: controller.signal })
      .then((result) => {
        setData(result);
        setLoading(false);
      })
      .catch((err) => {
        if (err.name === 'AbortError') return;
        if (err.status === 404 && page > 1) {
          // Page no longer exists (e.g. after deleting the last item on it): go to page 1.
          setParams(
            (current) => {
              const next = new URLSearchParams(current);
              next.delete('page');
              return next;
            },
            { replace: true },
          );
          return;
        }
        setError(err.message);
        setLoading(false);
      });
    return () => controller.abort();
  }, [page, month, category, reloadKey, setParams]);

  const setFilter = useCallback(
    (changes) => {
      const next = new URLSearchParams(params);
      for (const [key, value] of Object.entries(changes)) {
        if (key === 'month') {
          // The current month is the default, so it needs no param; '' (all months) does.
          if (value === thisMonth) next.delete('month');
          else next.set('month', value || ALL_MONTHS);
        } else if (value) next.set(key, value);
        else next.delete(key);
      }
      if (!('page' in changes)) next.delete('page'); // a new filter starts at page 1
      setParams(next);
      setConfirmingId(null);
    },
    [params, setParams, thisMonth],
  );

  async function handleDelete(expense) {
    setDeletingId(expense.id);
    setError('');
    try {
      await deleteExpense(expense.id);
      setNotice(`Deleted “${expense.description}”.`);
      setConfirmingId(null);
      setReloadKey((key) => key + 1);
    } catch (err) {
      setError(err.status === 404 ? 'That expense was already deleted.' : err.message);
      if (err.status === 404) setReloadKey((key) => key + 1);
    } finally {
      setDeletingId(null);
    }
  }

  const returnTo = `/expenses${location.search}`;
  const results = data?.results ?? [];
  const totalPages = data ? Math.max(1, Math.ceil(data.count / PAGE_SIZE)) : 1;
  const hasFilters = Boolean(month !== thisMonth || category);
  const categoryName = categories.find((item) => String(item.id) === category)?.name;

  const addButton = (
    <Link
      to="/expenses/new"
      state={{ returnTo }}
      className="inline-flex items-center justify-center rounded-xl bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-emerald-950 transition hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-300"
    >
      + Add expense
    </Link>
  );

  return (
    <div className="space-y-6">
      <PageHeader title="Expenses" description="Add, edit and review your spending." actions={addButton} />

      {notice && <Alert tone="success">{notice}</Alert>}

      <section aria-label="Filters" className="flex flex-col gap-3 rounded-2xl border border-white/10 bg-white/[0.03] p-4 sm:flex-row sm:items-end">
        <label className="block text-sm font-medium text-slate-200 sm:w-48">
          Month
          <input
            type="month"
            name="month"
            max={thisMonth}
            value={month}
            onChange={(event) => setFilter({ month: event.target.value })}
            className={FILTER_CONTROL}
          />
        </label>
        <label className="block text-sm font-medium text-slate-200 sm:w-56">
          Category
          <select
            name="category"
            value={category}
            onChange={(event) => setFilter({ category: event.target.value })}
            className={FILTER_CONTROL}
          >
            <option value="">All categories</option>
            {categories.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
        <div className="flex gap-2 sm:ml-auto">
          {month !== thisMonth && (
            <Button variant="secondary" onClick={() => setFilter({ month: thisMonth })}>
              This month
            </Button>
          )}
          {month && (
            <Button variant="secondary" onClick={() => setFilter({ month: '' })}>
              All months
            </Button>
          )}
          {hasFilters && (
            <Button variant="ghost" onClick={() => setFilter({ month: thisMonth, category: '' })}>
              Clear filters
            </Button>
          )}
        </div>
      </section>

      <Alert>{error}</Alert>

      {loading && !data ? (
        <div className="flex justify-center py-16 text-emerald-400">
          <Spinner className="h-7 w-7" label="Loading expenses" />
        </div>
      ) : results.length === 0 && !error ? (
        !hasFilters ? (
          <EmptyState title={`Nothing spent in ${formatMonth(month)} yet`}>
            Add an expense, or look at earlier months.
            <div className="mt-5 flex flex-wrap justify-center gap-2">
              {addButton}
              <Button variant="secondary" onClick={() => setFilter({ month: '' })}>
                All months
              </Button>
            </div>
          </EmptyState>
        ) : month || category ? (
          <EmptyState title="No matching expenses">
            Nothing found{month ? ` in ${formatMonth(month)}` : ''}
            {categoryName ? ` for ${categoryName}` : ''}. Try another filter.
          </EmptyState>
        ) : (
          <EmptyState title="No expenses yet">
            Add your first expense to start tracking where your money goes.
            <div className="mt-5">{addButton}</div>
          </EmptyState>
        )
      ) : (
        results.length > 0 && (
          <div className={loading ? 'opacity-60 transition-opacity' : 'transition-opacity'} aria-busy={loading || undefined}>
            <p className="mb-3 text-sm text-slate-400" aria-live="polite">
              {data.count} expense{data.count === 1 ? '' : 's'}
              {month ? ` in ${formatMonth(month)}` : ''}
              {categoryName ? ` · ${categoryName}` : ''}
            </p>
            <ul className="divide-y divide-white/5 overflow-hidden rounded-2xl border border-white/10 bg-white/[0.03]">
              {results.map((expense) => (
                <li key={expense.id} className="flex flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:gap-6 sm:px-5">
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium text-white">{expense.description}</p>
                    <p className="mt-1 flex flex-wrap gap-x-2 text-xs text-slate-400">
                      <span>{formatDate(expense.spent_on)}</span>
                      <span aria-hidden="true">·</span>
                      <span className="text-slate-300">{expense.category_name}</span>
                      <span aria-hidden="true">·</span>
                      <span>{paymentMethodLabel(expense.payment_method)}</span>
                    </p>
                    {expense.notes && <p className="mt-1 line-clamp-1 text-xs text-slate-500">{expense.notes}</p>}
                  </div>
                  <p className="text-lg font-semibold tabular-nums text-white sm:text-right">{formatINR(expense.amount)}</p>
                  <div className="flex gap-2 sm:w-44 sm:justify-end">
                    {confirmingId === expense.id ? (
                      <>
                        <Button
                          variant="secondary"
                          className="border-rose-400/40! text-rose-200! hover:bg-rose-500/10!"
                          loading={deletingId === expense.id}
                          loadingText="Deleting…"
                          onClick={() => handleDelete(expense)}
                          aria-label={`Confirm delete ${expense.description}`}
                        >
                          Delete
                        </Button>
                        <Button variant="ghost" onClick={() => setConfirmingId(null)} disabled={deletingId === expense.id}>
                          Keep
                        </Button>
                      </>
                    ) : (
                      <>
                        <Link
                          to={`/expenses/${expense.id}/edit`}
                          state={{ returnTo }}
                          aria-label={`Edit ${expense.description}`}
                          className="rounded-xl px-3 py-2 text-sm font-semibold text-emerald-300 hover:bg-white/5 hover:text-emerald-200"
                        >
                          Edit
                        </Link>
                        <Button
                          variant="ghost"
                          className="px-3! py-2!"
                          onClick={() => {
                            setConfirmingId(expense.id);
                            setNotice('');
                          }}
                          aria-label={`Delete ${expense.description}`}
                        >
                          Delete
                        </Button>
                      </>
                    )}
                  </div>
                </li>
              ))}
            </ul>

            {totalPages > 1 && (
              <nav aria-label="Pagination" className="mt-4 flex items-center justify-between text-sm text-slate-400">
                <Button variant="secondary" disabled={!data.previous || loading} onClick={() => setFilter({ page: page - 1 > 1 ? String(page - 1) : '' })}>
                  ← Newer
                </Button>
                <span>
                  Page {page} of {totalPages}
                </span>
                <Button variant="secondary" disabled={!data.next || loading} onClick={() => setFilter({ page: String(page + 1) })}>
                  Older →
                </Button>
              </nav>
            )}
          </div>
        )
      )}
    </div>
  );
}
