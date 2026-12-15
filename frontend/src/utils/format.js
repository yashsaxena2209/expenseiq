// The backend validates dates in Asia/Kolkata, so "today" is computed in that zone too.
const APP_TIME_ZONE = 'Asia/Kolkata';

const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' });
const longDate = new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
const monthName = new Intl.DateTimeFormat('en-IN', { month: 'long', year: 'numeric', timeZone: 'UTC' });

/** "1234.5" -> "₹1,234.50" */
export function formatINR(amount) {
  const value = Number(amount);
  return Number.isFinite(value) ? inr.format(value) : '—';
}

/** "2026-12-15" -> "15 Dec 2026" (date-only values are parsed as UTC so they never shift a day). */
export function formatDate(isoDate) {
  if (!isoDate) return '';
  const date = new Date(`${isoDate}T00:00:00Z`);
  return Number.isNaN(date.getTime()) ? isoDate : longDate.format(date);
}

/** "2026-12" -> "December 2026" */
export function formatMonth(isoMonth) {
  const date = new Date(`${isoMonth}-01T00:00:00Z`);
  return Number.isNaN(date.getTime()) ? isoMonth : monthName.format(date);
}

/** Today as YYYY-MM-DD in the app's time zone. */
export function todayISO() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: APP_TIME_ZONE }).format(new Date());
}

/** This month as YYYY-MM in the app's time zone. */
export function currentMonthISO() {
  return todayISO().slice(0, 7);
}
