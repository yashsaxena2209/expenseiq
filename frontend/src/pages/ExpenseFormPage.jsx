import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router';

import Alert from '../components/Alert.jsx';
import Button from '../components/Button.jsx';
import { SelectField, TextAreaField } from '../components/FormFields.jsx';
import PageHeader from '../components/PageHeader.jsx';
import Spinner from '../components/Spinner.jsx';
import TextField from '../components/TextField.jsx';
import { PAYMENT_METHODS, createExpense, getExpense, listCategories, updateExpense } from '../services/expenses.js';
import { todayISO } from '../utils/format.js';
import { validateExpense } from '../utils/validation.js';

const EMPTY = { amount: '', spentOn: '', description: '', category: '', paymentMethod: 'upi', notes: '' };

// Server field name -> form field name.
const SERVER_FIELDS = {
  amount: 'amount',
  spent_on: 'spentOn',
  description: 'description',
  category: 'category',
  payment_method: 'paymentMethod',
  notes: 'notes',
};

function toForm(expense) {
  return {
    amount: expense.amount,
    spentOn: expense.spent_on,
    description: expense.description,
    category: String(expense.category),
    paymentMethod: expense.payment_method,
    notes: expense.notes ?? '',
  };
}

export default function ExpenseFormPage() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();
  const location = useLocation();
  const returnTo = location.state?.returnTo ?? '/expenses';
  const today = todayISO();

  const [form, setForm] = useState({ ...EMPTY, spentOn: today });
  const [categories, setCategories] = useState([]);
  const [loadState, setLoadState] = useState('loading'); // loading | ready | missing | error
  const [loadError, setLoadError] = useState('');
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    setLoadState('loading');
    Promise.all([listCategories({ signal }), isEdit ? getExpense(id, { signal }) : null])
      .then(([categoryList, expense]) => {
        setCategories(categoryList);
        if (expense) setForm(toForm(expense));
        setLoadState('ready');
      })
      .catch((error) => {
        if (error.name === 'AbortError') return;
        if (error.status === 404) {
          setLoadState('missing');
        } else {
          setLoadError(error.message);
          setLoadState('error');
        }
      });
    return () => controller.abort();
  }, [id, isEdit]);

  function update(field) {
    return (event) => {
      const { value } = event.target;
      setForm((current) => ({ ...current, [field]: value }));
      if (errors[field]) setErrors((current) => ({ ...current, [field]: '' }));
    };
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError('');
    const clientErrors = validateExpense(form, todayISO());
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    const payload = {
      amount: form.amount.trim().replace(/,/g, ''),
      spent_on: form.spentOn,
      description: form.description.trim(),
      category: Number(form.category),
      payment_method: form.paymentMethod,
      notes: form.notes.trim(),
    };

    setSaving(true);
    try {
      if (isEdit) await updateExpense(id, payload);
      else await createExpense(payload);
      navigate(returnTo, { state: { notice: isEdit ? 'Expense updated.' : 'Expense added.' } });
    } catch (error) {
      const mapped = {};
      for (const [field, message] of Object.entries(error.fieldErrors ?? {})) {
        if (SERVER_FIELDS[field]) mapped[SERVER_FIELDS[field]] = message;
      }
      setErrors(mapped);
      setFormError(
        error.status === 404 ? 'This expense no longer exists.' : Object.keys(mapped).length ? 'Please fix the highlighted fields.' : error.message,
      );
      setSaving(false);
    }
  }

  const title = isEdit ? 'Edit expense' : 'Add expense';

  if (loadState === 'loading') {
    return (
      <div className="space-y-8">
        <PageHeader title={title} />
        <div className="flex justify-center py-16 text-emerald-400">
          <Spinner className="h-7 w-7" label="Loading expense form" />
        </div>
      </div>
    );
  }

  if (loadState === 'missing' || loadState === 'error') {
    return (
      <div className="space-y-6">
        <PageHeader title={title} />
        <Alert>{loadState === 'missing' ? "This expense doesn't exist or isn't yours." : loadError}</Alert>
        <Link to={returnTo} className="inline-block text-sm font-semibold text-emerald-300 hover:text-emerald-200">
          ← Back to expenses
        </Link>
      </div>
    );
  }

  const defaults = categories.filter((category) => category.is_default);
  const custom = categories.filter((category) => !category.is_default);

  return (
    <div className="space-y-8">
      <PageHeader title={title} description="Amounts are in Indian rupees (₹)." />

      <form noValidate onSubmit={handleSubmit} className="max-w-2xl space-y-5 rounded-2xl border border-white/10 bg-white/[0.03] p-5 sm:p-7">
        <Alert>{formError}</Alert>

        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="Amount (₹)"
            name="amount"
            inputMode="decimal"
            autoComplete="off"
            placeholder="0.00"
            value={form.amount}
            onChange={update('amount')}
            error={errors.amount}
            autoFocus={!isEdit}
          />
          <TextField
            label="Date"
            name="spent_on"
            type="date"
            max={today}
            value={form.spentOn}
            onChange={update('spentOn')}
            error={errors.spentOn}
          />
        </div>

        <TextField
          label="Description"
          name="description"
          maxLength={255}
          placeholder="e.g. Lunch with team"
          value={form.description}
          onChange={update('description')}
          error={errors.description}
        />

        <div className="grid gap-5 sm:grid-cols-2">
          <SelectField label="Category" name="category" value={form.category} onChange={update('category')} error={errors.category}>
            <option value="">Choose a category</option>
            <optgroup label="Default">
              {defaults.map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}
                </option>
              ))}
            </optgroup>
            {custom.length > 0 && (
              <optgroup label="Your categories">
                {custom.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </optgroup>
            )}
          </SelectField>
          <SelectField
            label="Payment method"
            name="payment_method"
            value={form.paymentMethod}
            onChange={update('paymentMethod')}
            error={errors.paymentMethod}
          >
            {PAYMENT_METHODS.map((method) => (
              <option key={method.value} value={method.value}>
                {method.label}
              </option>
            ))}
          </SelectField>
        </div>

        <TextAreaField
          label="Notes"
          name="notes"
          optional
          value={form.notes}
          onChange={update('notes')}
          error={errors.notes}
        />

        <div className="flex flex-col-reverse gap-3 pt-2 sm:flex-row sm:justify-end">
          <Button variant="secondary" onClick={() => navigate(returnTo)} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" loading={saving} loadingText="Saving…">
            {isEdit ? 'Save changes' : 'Add expense'}
          </Button>
        </div>
      </form>
    </div>
  );
}
