import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router';

import Alert from '../components/Alert.jsx';
import Button from '../components/Button.jsx';
import EmptyState from '../components/EmptyState.jsx';
import { SelectField } from '../components/FormFields.jsx';
import PageHeader from '../components/PageHeader.jsx';
import Spinner from '../components/Spinner.jsx';
import TextField from '../components/TextField.jsx';
import { createBudget, deleteBudget, listBudgets, updateBudget } from '../services/budgets.js';
import { listCategories } from '../services/expenses.js';
import { currentMonthISO, formatINR, formatMonth } from '../utils/format.js';
import { isMonth, shiftMonth } from '../utils/months.js';
import { validateAmount } from '../utils/validation.js';

function usageTone(percent) {
  if (percent > 100) return { bar: 'bg-rose-400', text: 'text-rose-300' };
  if (percent >= 80) return { bar: 'bg-amber-400', text: 'text-amber-300' };
  return { bar: 'bg-emerald-400', text: 'text-emerald-300' };
}

function UsageBar({ percent, label }) {
  const tone = usageTone(percent);
  return (
    <div
      role="meter"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.min(percent, 100)}
      aria-valuetext={`${percent}% used`}
      className="h-2 w-full overflow-hidden rounded-full bg-white/10"
    >
      <div className={`h-full rounded-full ${tone.bar}`} style={{ width: `${Math.min(percent, 100)}%` }} />
    </div>
  );
}

function BudgetRow({ budget, month, onChanged, onError }) {
  const [editing, setEditing] = useState(false);
  const [amount, setAmount] = useState(budget.amount);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const percent = budget.percent_used;
  const tone = usageTone(percent);
  const over = Number(budget.remaining) < 0;

  async function save(event) {
    event.preventDefault();
    const result = validateAmount(amount, { label: 'budget' });
    if (result.error) return setError(result.error);
    setBusy(true);
    try {
      await updateBudget(budget.id, { amount: result.value });
      setEditing(false);
      onChanged(`Budget for ${budget.category_name} updated.`);
    } catch (err) {
      setError(err.fieldErrors?.amount || err.message);
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setBusy(true);
    try {
      await deleteBudget(budget.id);
      onChanged(`Removed the ${budget.category_name} budget.`);
    } catch (err) {
      onError(err.status === 404 ? 'That budget was already removed.' : err.message);
      if (err.status === 404) onChanged('');
      setBusy(false);
    }
  }

  return (
    <li className="space-y-3 px-4 py-4 sm:px-5">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-baseline sm:justify-between">
        <div>
          <p className="font-medium text-white">{budget.category_name}</p>
          <p className="mt-0.5 text-xs text-slate-400">
            <Link
              to={`/expenses?month=${month}&category=${budget.category}`}
              className="hover:text-slate-200"
            >
              {formatINR(budget.spent)} spent
            </Link>{' '}
            of {formatINR(budget.amount)}
          </p>
        </div>
        <p className={`text-sm font-semibold tabular-nums ${tone.text}`}>
          {over ? `${formatINR(-Number(budget.remaining))} over` : `${formatINR(budget.remaining)} left`}
          <span className="ml-2 font-normal text-slate-400">{percent}%</span>
        </p>
      </div>
      <UsageBar percent={percent} label={`${budget.category_name} budget used`} />

      {editing ? (
        <form noValidate onSubmit={save} className="flex flex-col gap-3 sm:flex-row sm:items-start">
          <TextField
            label={`New budget for ${budget.category_name} (₹)`}
            name="budget_amount"
            inputMode="decimal"
            autoFocus
            value={amount}
            onChange={(event) => {
              setAmount(event.target.value);
              setError('');
            }}
            error={error}
            className="sm:w-64"
          />
          <div className="flex gap-2 sm:mt-7">
            <Button type="submit" loading={busy} loadingText="Saving…">
              Save
            </Button>
            <Button variant="ghost" disabled={busy} onClick={() => { setEditing(false); setAmount(budget.amount); setError(''); }}>
              Cancel
            </Button>
          </div>
        </form>
      ) : (
        <div className="flex gap-2">
          {confirming ? (
            <>
              <Button
                variant="secondary"
                className="border-rose-400/40! text-rose-200! hover:bg-rose-500/10! px-3! py-1.5!"
                loading={busy}
                loadingText="Removing…"
                onClick={remove}
                aria-label={`Confirm remove ${budget.category_name} budget`}
              >
                Remove
              </Button>
              <Button variant="ghost" className="px-3! py-1.5!" disabled={busy} onClick={() => setConfirming(false)}>
                Keep
              </Button>
            </>
          ) : (
            <>
              <Button variant="ghost" className="px-3! py-1.5! text-emerald-300!" onClick={() => setEditing(true)} aria-label={`Edit ${budget.category_name} budget`}>
                Edit
              </Button>
              <Button variant="ghost" className="px-3! py-1.5!" onClick={() => setConfirming(true)} aria-label={`Remove ${budget.category_name} budget`}>
                Remove
              </Button>
            </>
          )}
        </div>
      )}
    </li>
  );
}

export default function BudgetsPage() {
  const [params, setParams] = useSearchParams();
  const thisMonth = currentMonthISO();
  const month = isMonth(params.get('month')) ? params.get('month') : thisMonth;

  const [budgets, setBudgets] = useState(null);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [reloadKey, setReloadKey] = useState(0);

  const [category, setCategory] = useState('');
  const [amount, setAmount] = useState('');
  const [formErrors, setFormErrors] = useState({});
  const [adding, setAdding] = useState(false);
  const [copying, setCopying] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    listCategories({ signal: controller.signal })
      .then(setCategories)
      .catch((err) => err.name !== 'AbortError' && setError(err.message));
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    listBudgets(month, { signal: controller.signal })
      .then((result) => {
        setBudgets(result);
        setLoading(false);
      })
      .catch((err) => {
        if (err.name === 'AbortError') return;
        setError(err.message);
        setLoading(false);
      });
    return () => controller.abort();
  }, [month, reloadKey]);

  function changeMonth(next) {
    setNotice('');
    setError('');
    setFormErrors({});
    // Read the live URL: during a pending navigation, both this render's `month` and the params
    // react-router hands an updater can still be the previous month.
    const live = new URLSearchParams(window.location.search).get('month');
    const from = isMonth(live) ? live : thisMonth;
    const target = typeof next === 'function' ? next(from) : next;
    setParams(target === thisMonth ? {} : { month: target });
  }

  function changed(message) {
    setNotice(message);
    setError('');
    setReloadKey((key) => key + 1);
  }

  const budgeted = new Set((budgets ?? []).map((budget) => budget.category));
  const available = categories.filter((item) => !budgeted.has(item.id));

  async function handleAdd(event) {
    event.preventDefault();
    const errors = {};
    if (!category) errors.category = 'Choose a category.';
    const result = validateAmount(amount, { label: 'budget' });
    if (result.error) errors.amount = result.error;
    setFormErrors(errors);
    if (Object.keys(errors).length) return;

    setAdding(true);
    try {
      const created = await createBudget({ category: Number(category), month, amount: result.value });
      setCategory('');
      setAmount('');
      changed(`Budget added for ${created.category_name}.`);
    } catch (err) {
      setFormErrors({ category: err.fieldErrors?.category, amount: err.fieldErrors?.amount });
      if (!err.fieldErrors?.category && !err.fieldErrors?.amount) setError(err.message);
    } finally {
      setAdding(false);
    }
  }

  async function copyPrevious() {
    const previous = shiftMonth(month, -1);
    setCopying(true);
    setError('');
    try {
      const source = await listBudgets(previous);
      if (!source.length) {
        setNotice(`No budgets in ${formatMonth(previous)} to copy.`);
        return;
      }
      for (const budget of source) {
        await createBudget({ category: budget.category, month, amount: budget.amount });
      }
      changed(`Copied ${source.length} budget${source.length === 1 ? '' : 's'} from ${formatMonth(previous)}.`);
    } catch (err) {
      setError(err.message);
      setReloadKey((key) => key + 1);
    } finally {
      setCopying(false);
    }
  }

  const totals = (budgets ?? []).reduce(
    (sum, budget) => ({ amount: sum.amount + Number(budget.amount), spent: sum.spent + Number(budget.spent) }),
    { amount: 0, spent: 0 },
  );
  const totalPercent = totals.amount ? Math.round((totals.spent / totals.amount) * 1000) / 10 : 0;

  return (
    <div className="space-y-6">
      <PageHeader title="Budgets" description="Monthly spending limits per category, in rupees." />

      <nav aria-label="Month" className="flex items-center gap-2">
        <Button variant="secondary" onClick={() => changeMonth((from) => shiftMonth(from, -1))} aria-label="Previous month">
          ←
        </Button>
        <p className="min-w-40 text-center font-semibold text-white" aria-live="polite">
          {formatMonth(month)}
        </p>
        <Button variant="secondary" onClick={() => changeMonth((from) => shiftMonth(from, 1))} aria-label="Next month">
          →
        </Button>
        {month !== thisMonth && (
          <Button variant="ghost" onClick={() => changeMonth(thisMonth)}>
            This month
          </Button>
        )}
      </nav>

      {notice && <Alert tone="success">{notice}</Alert>}
      <Alert>{error}</Alert>

      {loading && !budgets ? (
        <div className="flex justify-center py-16 text-emerald-400">
          <Spinner className="h-7 w-7" label="Loading budgets" />
        </div>
      ) : (
        budgets && (
          <div className={`space-y-6 ${loading ? 'opacity-60' : ''}`} aria-busy={loading || undefined}>
            {budgets.length > 0 ? (
              <>
                <section aria-label="Month total" className="space-y-3 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <p className="text-sm text-slate-400">
                      <span className="text-2xl font-semibold tabular-nums text-white">{formatINR(totals.spent)}</span> of{' '}
                      {formatINR(totals.amount)} budgeted
                    </p>
                    <p className={`text-sm font-semibold ${usageTone(totalPercent).text}`}>{totalPercent}% used</p>
                  </div>
                  <UsageBar percent={totalPercent} label="Total budget used" />
                  <p className="text-xs text-slate-500">Only spending in budgeted categories counts here.</p>
                </section>
                <ul className="divide-y divide-white/5 overflow-hidden rounded-2xl border border-white/10 bg-white/[0.03]">
                  {budgets.map((budget) => (
                    <BudgetRow key={budget.id} budget={budget} month={month} onChanged={changed} onError={setError} />
                  ))}
                </ul>
              </>
            ) : (
              <EmptyState title={`No budgets for ${formatMonth(month)}`}>
                Set a limit for a category below.
                <div className="mt-4">
                  <Button variant="secondary" loading={copying} loadingText="Copying…" onClick={copyPrevious}>
                    Copy from {formatMonth(shiftMonth(month, -1))}
                  </Button>
                </div>
              </EmptyState>
            )}

            {available.length > 0 && (
              <form noValidate onSubmit={handleAdd} className="space-y-4 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                <h2 className="font-semibold text-white">Add a budget</h2>
                <div className="grid gap-4 sm:grid-cols-[1fr_1fr_auto] sm:items-start">
                  <SelectField
                    label="Category"
                    name="category"
                    value={category}
                    onChange={(event) => {
                      setCategory(event.target.value);
                      setFormErrors((current) => ({ ...current, category: '' }));
                    }}
                    error={formErrors.category}
                  >
                    <option value="">Choose a category</option>
                    {available.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name}
                      </option>
                    ))}
                  </SelectField>
                  <TextField
                    label="Monthly limit (₹)"
                    name="amount"
                    inputMode="decimal"
                    placeholder="5000"
                    value={amount}
                    onChange={(event) => {
                      setAmount(event.target.value);
                      setFormErrors((current) => ({ ...current, amount: '' }));
                    }}
                    error={formErrors.amount}
                  />
                  <Button type="submit" className="sm:mt-7" loading={adding} loadingText="Adding…">
                    Add budget
                  </Button>
                </div>
              </form>
            )}
          </div>
        )
      )}
    </div>
  );
}
