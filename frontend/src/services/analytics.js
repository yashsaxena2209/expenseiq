import { apiRequest } from './api.js';

/** Month totals, comparison with the previous month, budget totals and a trend (see docs/architecture.md). */
export function getMonthlySummary(month, { months = 6, signal } = {}) {
  return apiRequest(`/analytics/summary/?month=${encodeURIComponent(month)}&months=${months}`, { signal });
}

/** Spending per category for one month, with any budget. */
export function getCategoryBreakdown(month, { signal } = {}) {
  return apiRequest(`/analytics/categories/?month=${encodeURIComponent(month)}`, { signal });
}
