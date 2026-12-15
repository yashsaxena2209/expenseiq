const MONTH_PATTERN = /^\d{4}-(0[1-9]|1[0-2])$/;

export function isMonth(value) {
  return MONTH_PATTERN.test(value ?? '');
}

/** shiftMonth('2026-01', -1) -> '2025-12' */
export function shiftMonth(month, count) {
  const [year, mon] = month.split('-').map(Number);
  const index = year * 12 + (mon - 1) + count;
  return `${Math.floor(index / 12)}-${String((index % 12) + 1).padStart(2, '0')}`;
}
