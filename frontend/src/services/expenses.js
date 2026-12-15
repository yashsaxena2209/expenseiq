import { apiRequest } from './api.js';

function query(params) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') search.set(key, value);
  }
  const text = search.toString();
  return text ? `?${text}` : '';
}

/** One page of the signed-in user's expenses, newest first: `{count, next, previous, results}`. */
export function listExpenses({ page, pageSize, month, category, dateFrom, dateTo } = {}, { signal } = {}) {
  return apiRequest(
    `/expenses/${query({ page, page_size: pageSize, month, category, date_from: dateFrom, date_to: dateTo })}`,
    { signal },
  );
}

export function getExpense(id, { signal } = {}) {
  return apiRequest(`/expenses/${encodeURIComponent(id)}/`, { signal });
}

export function createExpense(expense) {
  return apiRequest('/expenses/', { method: 'POST', body: expense });
}

export function updateExpense(id, expense) {
  return apiRequest(`/expenses/${encodeURIComponent(id)}/`, { method: 'PUT', body: expense });
}

export function deleteExpense(id) {
  return apiRequest(`/expenses/${encodeURIComponent(id)}/`, { method: 'DELETE' });
}

/** Default categories followed by the user's own (not paginated). */
export function listCategories({ signal } = {}) {
  return apiRequest('/categories/', { signal });
}

export const PAYMENT_METHODS = [
  { value: 'upi', label: 'UPI' },
  { value: 'card', label: 'Card' },
  { value: 'cash', label: 'Cash' },
  { value: 'bank_transfer', label: 'Bank transfer' },
  { value: 'other', label: 'Other' },
];

export function paymentMethodLabel(value) {
  return PAYMENT_METHODS.find((method) => method.value === value)?.label ?? value;
}
