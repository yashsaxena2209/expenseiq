import { apiRequest } from './api.js';

/** Budgets for one month ('YYYY-MM'), each with `spent`, `remaining` and `percent_used`. */
export function listBudgets(month, { signal } = {}) {
  return apiRequest(`/budgets/?month=${encodeURIComponent(month)}`, { signal });
}

export function createBudget({ category, month, amount }) {
  return apiRequest('/budgets/', { method: 'POST', body: { category, month, amount } });
}

export function updateBudget(id, changes) {
  return apiRequest(`/budgets/${encodeURIComponent(id)}/`, { method: 'PATCH', body: changes });
}

export function deleteBudget(id) {
  return apiRequest(`/budgets/${encodeURIComponent(id)}/`, { method: 'DELETE' });
}
